"""
测试院感暴发仿真引擎
"""

import pytest
from datetime import datetime, timedelta
from simulation.outbreak_simulator import (
    OutbreakSimulator,
    SimulationConfig,
    SimulationResult,
    OutbreakChain,
    PatientState,
    create_simulator
)
from data_loaders import (
    load_bed_transfer_data,
    load_antibiotic_data,
    load_microbiology_data,
    UnifiedTimelineBuilder
)
import os


class TestSimulationConfig:
    """测试仿真配置"""

    def test_default_config(self):
        """测试默认配置"""
        config = SimulationConfig()
        assert config.time_unit == "day"
        assert config.seed is None
        assert config.transmission_rate == 0.15
        assert config.incubation_days == (1, 5)
        assert config.detection_threshold == 2

    def test_custom_config(self):
        """测试自定义配置"""
        config = SimulationConfig(
            seed=42,
            transmission_rate=0.25,
            incubation_days=(2, 7),
            detection_threshold=3
        )
        assert config.seed == 42
        assert config.transmission_rate == 0.25
        assert config.incubation_days == (2, 7)
        assert config.detection_threshold == 3


class TestPatientState:
    """测试患者状态"""

    def test_patient_state_creation(self):
        """测试患者状态创建"""
        state = PatientState(
            patient_id="P001",
            department="ICU",
            infection_date="2026-05-01",
            pathogen="MRSA",
            status="susceptible"
        )
        assert state.patient_id == "P001"
        assert state.department == "ICU"
        assert state.infection_date == "2026-05-01"
        assert state.pathogen == "MRSA"
        assert state.status == "susceptible"
        assert state.infectious is False

    def test_patient_state_infection(self):
        """测试感染状态变化"""
        state = PatientState(
            patient_id="P001",
            department="ICU"
        )
        state.status = "exposed"
        state.infectious = True
        assert state.status == "exposed"
        assert state.infectious is True


class TestOutbreakChain:
    """测试暴发链"""

    def test_outbreak_chain_creation(self):
        """测试暴发链创建"""
        chain = OutbreakChain(
            chain_id="CH001",
            patient_ids=["P001", "P002"],
            start_date="2026-05-01",
            end_date="2026-05-05",
            department="ICU",
            pathogen="MRSA",
            transmission_events=[],
            simulation_params={}
        )
        assert chain.chain_id == "CH001"
        assert len(chain.patient_ids) == 2
        assert chain.department == "ICU"
        assert chain.pathogen == "MRSA"


class TestOutbreakSimulator:
    """测试暴发仿真器"""

    @pytest.fixture
    def data_dir(self):
        """获取数据目录路径"""
        return os.path.join(
            os.path.dirname(__file__),
            '..',
            'data'
        )

    @pytest.fixture
    def timeline_builder(self, data_dir):
        """创建时间线构建器"""
        bed_path = os.path.join(data_dir, 'bed_transfer_sample.csv')
        antibiotic_path = os.path.join(data_dir, 'antibiotic_orders_sample.csv')
        culture_path = os.path.join(data_dir, 'microbiology_culture_sample.csv')

        bed_records = load_bed_transfer_data(bed_path)
        antibiotic_records = load_antibiotic_data(antibiotic_path).records
        culture_records = load_microbiology_data(culture_path).records

        builder = UnifiedTimelineBuilder(
            bed_transfer_records=bed_records,
            antibiotic_records=antibiotic_records,
            culture_records=culture_records
        )
        builder.build()
        return builder

    def test_simulator_creation(self):
        """测试仿真器创建"""
        simulator = create_simulator()
        assert simulator is not None
        assert simulator.config is not None

    def test_simulator_with_config(self):
        """测试带配置创建仿真器"""
        config = SimulationConfig(seed=42, transmission_rate=0.3)
        simulator = OutbreakSimulator(config=config)
        assert simulator.config.seed == 42
        assert simulator.config.transmission_rate == 0.3

    def test_simulator_with_timeline(self, timeline_builder):
        """测试带时间线创建仿真器"""
        simulator = OutbreakSimulator(timeline_builder=timeline_builder)
        assert simulator.timeline_builder is not None
        assert len(simulator.timeline_builder.timelines) > 0

    def test_simulate_no_data(self):
        """测试无数据仿真"""
        simulator = create_simulator()
        result = simulator.simulate()
        assert result is not None
        assert isinstance(result, SimulationResult)
        assert len(result.chains) == 0

    def test_simulate_with_data(self, timeline_builder):
        """测试带数据仿真"""
        config = SimulationConfig(
            seed=42,
            transmission_rate=0.2,
            incubation_days=(1, 3)
        )
        simulator = create_simulator(timeline_builder, config)
        result = simulator.simulate()

        assert result is not None
        assert isinstance(result, SimulationResult)
        assert result.stats is not None
        assert "total_chains" in result.stats

    def test_simulate_with_filters(self, timeline_builder):
        """测试带过滤条件仿真"""
        config = SimulationConfig(seed=42)
        simulator = create_simulator(timeline_builder, config)

        # 按科室过滤
        result = simulator.simulate(department_filter=["ICU"])
        assert result is not None

        # 按病原菌过滤
        result = simulator.simulate(pathogen_filter=["MRSA"])
        assert result is not None

    def test_simulate_result_structure(self, timeline_builder):
        """测试仿真结果结构"""
        config = SimulationConfig(seed=42)
        simulator = create_simulator(timeline_builder, config)
        result = simulator.simulate()

        assert hasattr(result, 'chains')
        assert hasattr(result, 'stats')
        assert hasattr(result, 'patients_affected')
        assert hasattr(result, 'transmission_probability')
        assert isinstance(result.stats, dict)

    def test_random_seed_reproducibility(self, timeline_builder):
        """测试随机种子可重现性"""
        config1 = SimulationConfig(seed=123)
        config2 = SimulationConfig(seed=123)

        sim1 = create_simulator(timeline_builder, config1)
        sim2 = create_simulator(timeline_builder, config2)

        result1 = sim1.simulate()
        result2 = sim2.simulate()

        # 相同种子应该产生相同数量的暴发链（结构一致性）
        assert len(result1.chains) == len(result2.chains)
        # 传播率应该一致
        assert result1.transmission_probability == result2.transmission_probability


class TestSimulatorEdgeCases:
    """测试边界情况"""

    def test_empty_timeline_builder(self):
        """测试空时间线"""
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=[],
            antibiotic_records=[],
            culture_records=[]
        )
        builder.build()

        simulator = create_simulator(builder)
        result = simulator.simulate()

        assert len(result.chains) == 0
        assert result.patients_affected == 0

    def test_no_culture_events(self):
        """测试无培养事件的时间线"""
        # 使用空的时间线构建器
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=[],
            antibiotic_records=[],
            culture_records=[]
        )
        builder.build()

        config = SimulationConfig(transmission_rate=0.5)
        simulator = create_simulator(builder, config)
        result = simulator.simulate()

        assert result.patients_affected == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])