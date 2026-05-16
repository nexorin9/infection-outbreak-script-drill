"""
院感暴发 SimPy 仿真引擎
模拟患者流转和感染传播时间窗，生成暴发链假设场景
"""

import simpy
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from collections import defaultdict
import random

from data_loaders.unified_timeline_builder import (
    UnifiedTimelineBuilder,
    UnifiedPatientTimeline,
    UnifiedEvent
)


@dataclass
class OutbreakChain:
    """暴发链"""
    chain_id: str
    patient_ids: List[str]
    start_date: str
    end_date: str
    department: str
    pathogen: str
    transmission_events: List[Dict[str, Any]]
    simulation_params: Dict[str, Any]


@dataclass
class SimulationResult:
    """仿真结果"""
    chains: List[OutbreakChain]
    stats: Dict[str, Any]
    patients_affected: int
    transmission_probability: float


@dataclass
class SimulationConfig:
    """仿真配置"""
    time_unit: str = "day"  # day/hour
    seed: Optional[int] = None  # 随机种子
    transmission_rate: float = 0.15  # 基础传播率
    incubation_days: Tuple[int, int] = (1, 5)  # 潜伏期范围
    detection_threshold: int = 2  # 检测阈值（最少病例数）
    simulation_speed: float = 1.0  # 仿真速度


class OutbreakSimulator:
    """院感暴发仿真器"""

    def __init__(
        self,
        timeline_builder: Optional[UnifiedTimelineBuilder] = None,
        config: Optional[SimulationConfig] = None
    ):
        self.timeline_builder = timeline_builder
        self.config = config or SimulationConfig()
        self._setup_random_seed()
        self.env: Optional[simpy.Environment] = None
        self.patients: Dict[str, PatientState] = {}
        self.events_log: List[Dict[str, Any]] = []

    def _setup_random_seed(self):
        """设置随机种子"""
        if self.config.seed is not None:
            random.seed(self.config.seed)

    def simulate(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        department_filter: Optional[List[str]] = None,
        pathogen_filter: Optional[List[str]] = None
    ) -> SimulationResult:
        """
        运行仿真

        Args:
            start_date: 仿真起始日期 (YYYY-MM-DD)
            end_date: 仿真结束日期 (YYYY-MM-DD)
            department_filter: 科室过滤列表
            pathogen_filter: 病原菌过滤列表

        Returns:
            仿真结果
        """
        self.env = simpy.Environment()
        self.patients = {}
        self.events_log = []

        # 初始化患者状态
        self._initialize_patients(department_filter, pathogen_filter)

        # 调度事件
        self._schedule_events(start_date, end_date)

        # 运行仿真
        self.env.run()

        # 生成暴发链
        chains = self._extract_chains()

        # 统计信息
        stats = self._compute_stats(chains)

        return SimulationResult(
            chains=chains,
            stats=stats,
            patients_affected=len(self.patients),
            transmission_probability=self.config.transmission_rate
        )

    def _initialize_patients(
        self,
        department_filter: Optional[List[str]],
        pathogen_filter: Optional[List[str]]
    ):
        """初始化患者状态"""
        if not self.timeline_builder:
            return

        for patient_id, timeline in self.timeline_builder.timelines.items():
            # 获取培养阳性事件（感染事件）
            culture_events = [
                e for e in timeline.events
                if e.event_type == "culture_positive"
            ]

            for event in culture_events:
                dept = event.department
                pathogen = event.details.get("pathogen", "")

                # 应用过滤
                if department_filter and dept not in department_filter:
                    continue
                if pathogen_filter and pathogen not in pathogen_filter:
                    continue

                # 创建患者状态
                if patient_id not in self.patients:
                    self.patients[patient_id] = PatientState(
                        patient_id=patient_id,
                        department=dept,
                        infection_date=event.event_date,
                        pathogen=pathogen,
                        status="susceptible",
                        exposed_date=None,
                        infectious=False
                    )

    def _schedule_events(
        self,
        start_date: Optional[str],
        end_date: Optional[str]
    ):
        """调度仿真事件"""
        if not self.env:
            return

        # 为每个患者调度事件
        for patient_id, state in self.patients.items():
            # 感染暴露事件
            self.env.process(
                self._simulate_exposure(patient_id, state)
            )

        # 监控事件（检测异常）
        if self.config.detection_threshold > 0:
            self.env.process(
                self._monitor_outbreak()
            )

    def _simulate_exposure(self, patient_id: str, state: 'PatientState'):
        """模拟暴露事件"""
        if not state.infection_date:
            return

        # 计算潜伏期
        incubation_min, incubation_max = self.config.incubation_days
        incubation = random.uniform(incubation_min, incubation_max)

        # 等待潜伏期
        try:
            yield self.env.timeout(int(incubation))
        except simpy.Interrupt:
            return

        # 随机决定是否发病（基于传播率）
        if random.random() < self.config.transmission_rate:
            state.status = "exposed"
            state.exposed_date = self.env.now
            state.infectious = True

            self.events_log.append({
                "event_type": "exposure",
                "patient_id": patient_id,
                "date": self.env.now,
                "pathogen": state.pathogen,
                "department": state.department
            })

            # 尝试传播给其他易感患者
            self._try_transmission(patient_id, state)

    def _try_transmission(self, source_patient_id: str, source_state: 'PatientState'):
        """尝试传播给其他患者"""
        for target_id, target_state in self.patients.items():
            if target_id == source_patient_id:
                continue
            if target_state.status != "susceptible":
                continue
            if target_state.department != source_state.department:
                continue

            # 基于科室接触概率传播
            contact_prob = 0.3  # 床位接触概率
            if random.random() < contact_prob:
                target_state.status = "exposed"
                target_state.exposed_date = self.env.now
                target_state.infectious = True

                self.events_log.append({
                    "event_type": "transmission",
                    "source_patient": source_patient_id,
                    "target_patient": target_id,
                    "date": self.env.now,
                    "pathogen": source_state.pathogen,
                    "department": source_state.department
                })

                # 递归传播
                self.env.process(
                    self._simulate_exposure(target_id, target_state)
                )

    def _monitor_outbreak(self):
        """监控暴发"""
        check_interval = 1  # 每天检查一次
        max_checks = 30  # 最多检查30次（约一个月），防止无限循环
        check_count = 0
        while check_count < max_checks:
            try:
                yield self.env.timeout(check_interval)
                check_count += 1
            except simpy.Interrupt:
                break

            # 统计当前感染人数
            infected_count = sum(
                1 for p in self.patients.values()
                if p.status in ("exposed", "infected")
            )

            if infected_count >= self.config.detection_threshold:
                self.events_log.append({
                    "event_type": "outbreak_detected",
                    "date": self.env.now,
                    "infected_count": infected_count
                })

    def _extract_chains(self) -> List[OutbreakChain]:
        """提取暴发链"""
        chains: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        # 按科室和病原菌分组
        for event in self.events_log:
            if event["event_type"] == "transmission":
                key = f"{event['department']}_{event['pathogen']}"
                chains[key].append(event)

        # 构建暴发链对象
        result: List[OutbreakChain] = []
        chain_id_counter = 1

        for key, events in chains.items():
            if not events:
                continue

            dept, pathogen = key.rsplit("_", 1)
            patient_ids = list(set(
                [e["source_patient"] for e in events] +
                [e["target_patient"] for e in events]
            ))

            dates = [e["date"] for e in events]
            start_date = min(dates) if dates else None
            end_date = max(dates) if dates else None

            chain = OutbreakChain(
                chain_id=f"CH{chain_id_counter:03d}",
                patient_ids=patient_ids,
                start_date=str(start_date) if start_date else "",
                end_date=str(end_date) if end_date else "",
                department=dept,
                pathogen=pathogen,
                transmission_events=events,
                simulation_params={
                    "transmission_rate": self.config.transmission_rate,
                    "incubation_days": self.config.incubation_days,
                    "detection_threshold": self.config.detection_threshold
                }
            )
            result.append(chain)
            chain_id_counter += 1

        return result

    def _compute_stats(self, chains: List[OutbreakChain]) -> Dict[str, Any]:
        """计算统计信息"""
        total_transmissions = sum(
            len(c.transmission_events)
            for c in chains
        )

        return {
            "total_chains": len(chains),
            "total_transmissions": total_transmissions,
            "chain_lengths": [len(c.patient_ids) for c in chains],
            "departments_affected": list(set(c.department for c in chains)),
            "pathogens": list(set(c.pathogen for c in chains))
        }


@dataclass
class PatientState:
    """患者状态"""
    patient_id: str
    department: str
    infection_date: Optional[str] = None
    pathogen: str = ""
    status: str = "susceptible"  # susceptible, exposed, infected, recovered
    exposed_date: Optional[int] = None
    infectious: bool = False


def create_simulator(
    timeline_builder: Optional[UnifiedTimelineBuilder] = None,
    config: Optional[SimulationConfig] = None
) -> OutbreakSimulator:
    """创建仿真器的便捷函数"""
    return OutbreakSimulator(
        timeline_builder=timeline_builder,
        config=config
    )


def run_simulation_demo():
    """运行仿真演示"""
    import os
    import sys

    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from data_loaders import (
        load_bed_transfer_data,
        load_antibiotic_data,
        load_microbiology_data,
        UnifiedTimelineBuilder
    )

    # 数据路径
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')

    # 加载数据
    bed_records = load_bed_transfer_data(
        os.path.join(data_dir, 'bed_transfer_sample.csv')
    )
    antibiotic_records = load_antibiotic_data(
        os.path.join(data_dir, 'antibiotic_orders_sample.csv')
    ).records
    culture_records = load_microbiology_data(
        os.path.join(data_dir, 'microbiology_culture_sample.csv')
    ).records

    # 构建时间线
    builder = UnifiedTimelineBuilder(
        bed_transfer_records=bed_records,
        antibiotic_records=antibiotic_records,
        culture_records=culture_records
    )
    builder.build()

    # 创建仿真器
    config = SimulationConfig(
        seed=42,
        transmission_rate=0.2,
        incubation_days=(1, 3),
        detection_threshold=2
    )
    simulator = create_simulator(builder, config)

    # 运行仿真
    print("=== 开始仿真 ===")
    result = simulator.simulate()

    # 输出结果
    print(f"\n仿真完成:")
    print(f"  暴发链数量: {len(result.chains)}")
    print(f"  受影响患者数: {result.patients_affected}")
    print(f"  传播概率: {result.transmission_probability}")

    for chain in result.chains:
        print(f"\n链 {chain.chain_id}:")
        print(f"  科室: {chain.department}")
        print(f"  病原菌: {chain.pathogen}")
        print(f"  患者数: {len(chain.patient_ids)}")
        print(f"  传播事件数: {len(chain.transmission_events)}")


if __name__ == '__main__':
    run_simulation_demo()