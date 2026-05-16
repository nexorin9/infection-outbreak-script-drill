"""
院感暴发时间窗规则引擎
对 unified_patient_timeline 执行规则检测，输出命中规则的 patient_id 集合和时间点
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from rule_parser import RuleParser, OutbreakRule, load_rules
from data_loaders.unified_timeline_builder import (
    UnifiedTimelineBuilder,
    UnifiedPatientTimeline,
    UnifiedEvent
)


@dataclass
class RuleMatch:
    """规则命中结果"""
    rule_id: str
    rule_name: str
    matched_patients: List[str]
    matched_time_points: List[str]  # YYYY-MM-DD 格式
    matched_events: List[Dict[str, Any]]  # 详细信息
    severity: str
    department_scope: str
    pathogen_filter: List[str]


@dataclass
class RuleEngineResult:
    """规则引擎执行结果"""
    rule_id: str
    rule_name: str
    matched_patients: List[str]
    matched_time_points: List[str]
    severity: str
    details: Dict[str, Any] = field(default_factory=dict)


class OutbreakRuleEngine:
    """院感暴发规则引擎"""

    def __init__(self, rules_path: Optional[str] = None):
        self.rules_path = rules_path
        self.parser: Optional[RuleParser] = None
        self.rules: List[OutbreakRule] = []
        self._load_rules()

    def _load_rules(self):
        """加载规则"""
        if self.rules_path:
            self.parser = load_rules(self.rules_path)
        else:
            # 默认路径
            import os
            default_path = os.path.join(
                os.path.dirname(__file__),
                '..',
                'rules_schema.yaml'
            )
            if os.path.exists(default_path):
                self.parser = load_rules(default_path)
            else:
                self.parser = None
                return

        self.rules = self.parser.get_enabled_rules()

    def detect_outbreak(
        self,
        timeline_builder: UnifiedTimelineBuilder,
        rule_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[RuleMatch]:
        """
        检测暴发

        Args:
            timeline_builder: 统一时间线构建器
            rule_id: 可选，指定规则 ID，不指定则检测所有规则
            start_date: 可选，起始日期 (YYYY-MM-DD)
            end_date: 可选，结束日期 (YYYY-MM-DD)

        Returns:
            命中的规则列表
        """
        results: List[RuleMatch] = []
        timelines = timeline_builder.timelines

        # 根据 rule_id 筛选规则
        target_rules = []
        if rule_id:
            rule = self.parser.get_rule(rule_id) if self.parser else None
            if rule:
                target_rules = [rule]
        else:
            target_rules = self.rules

        for rule in target_rules:
            match = self._check_rule(
                rule,
                timelines,
                start_date,
                end_date
            )
            if match:
                results.append(match)

        return results

    def _check_rule(
        self,
        rule: OutbreakRule,
        timelines: Dict[str, UnifiedPatientTimeline],
        start_date: Optional[str],
        end_date: Optional[str]
    ) -> Optional[RuleMatch]:
        """检查单条规则"""
        matched_patients: List[str] = []
        matched_time_points: List[str] = []
        matched_events: List[Dict[str, Any]] = []

        # 病原菌过滤
        pathogen_include = rule.pathogen_filter.include
        pathogen_exclude = rule.pathogen_filter.exclude

        # 按科室筛选
        dept_scope_type = rule.department_scope.type
        dept_specific = rule.department_scope.specific

        # 时间窗口
        time_window_days = rule.time_window_days

        # 遍历所有患者时间线
        for patient_id, timeline in timelines.items():
            # 获取培养阳性事件
            culture_events = timeline.get_events_by_type("culture_positive")

            for culture_event in culture_events:
                # 检查病原菌过滤
                pathogen = culture_event.details.get("pathogen", "")
                if pathogen_include and pathogen not in pathogen_include:
                    continue
                if pathogen_exclude and pathogen in pathogen_exclude:
                    continue

                # 检查时间范围
                event_date = culture_event.event_date
                if start_date and event_date < start_date:
                    continue
                if end_date and event_date > end_date:
                    continue

                # 查找时间窗口内的其他病例
                window_start = (
                    datetime.strptime(event_date, "%Y-%m-%d") -
                    timedelta(days=time_window_days)
                ).strftime("%Y-%m-%d")

                # 收集同科室、同病原菌的病例
                same_dept_pathogen_cases: List[Dict[str, Any]] = []

                for other_id, other_timeline in timelines.items():
                    other_culture_events = other_timeline.get_events_by_type("culture_positive")
                    for other_event in other_culture_events:
                        other_date = other_event.event_date
                        other_pathogen = other_event.details.get("pathogen", "")
                        other_dept = other_event.department

                        # 时间窗口检查
                        if other_date < window_start or other_date > event_date:
                            continue

                        # 病原菌匹配
                        if other_pathogen != pathogen:
                            continue

                        # 科室匹配
                        if dept_scope_type == "same":
                            if other_dept != culture_event.department:
                                continue
                        elif dept_scope_type == "specific":
                            if other_dept not in dept_specific:
                                continue

                        same_dept_pathogen_cases.append({
                            "patient_id": other_id,
                            "event_date": other_date,
                            "department": other_dept,
                            "pathogen": other_pathogen
                        })

                # 检查是否满足最小病例数
                # 包含当前病例本身
                total_cases = len(same_dept_pathogen_cases) + 1
                if total_cases >= rule.min_cases:
                    if patient_id not in matched_patients:
                        matched_patients.append(patient_id)
                    if event_date not in matched_time_points:
                        matched_time_points.append(event_date)
                    matched_events.append({
                        "patient_id": patient_id,
                        "event_date": event_date,
                        "department": culture_event.department,
                        "pathogen": pathogen,
                        "related_cases": same_dept_pathogen_cases
                    })

        if matched_patients:
            return RuleMatch(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                matched_patients=matched_patients,
                matched_time_points=matched_time_points,
                matched_events=matched_events,
                severity=rule.severity,
                department_scope=dept_scope_type,
                pathogen_filter=pathogen_include
            )

        return None

    def detect_chained(
        self,
        timeline_builder: UnifiedTimelineBuilder,
        combo_id: str = "C001"
    ) -> Dict[str, Any]:
        """
        检测规则链式触发（多规则组合）

        Args:
            timeline_builder: 统一时间线构建器
            combo_id: 规则组合 ID

        Returns:
            链式触发结果
        """
        if not self.parser:
            return {"triggered": False, "reason": "规则解析器未初始化"}

        combo = self.parser.get_combination(combo_id)
        if not combo:
            return {"triggered": False, "reason": f"未找到规则组合: {combo_id}"}

        # 检测组合中的每条规则
        rule_scores: Dict[str, float] = {}
        for req in combo.requires:
            rule_id = req["rule_id"]
            weight = req.get("weight", 1.0)

            # 检测该规则
            matches = self.detect_outbreak(timeline_builder, rule_id=rule_id)
            if matches:
                rule_scores[rule_id] = weight

        # 计算总权重
        total_score = sum(rule_scores.values())

        return {
            "triggered": total_score >= combo.threshold,
            "combo_id": combo_id,
            "combo_name": combo.name,
            "total_score": total_score,
            "threshold": combo.threshold,
            "matched_rules": rule_scores,
            "severity": combo.severity if total_score >= combo.threshold else None
        }

    def get_alert_level(
        self,
        timeline_builder: UnifiedTimelineBuilder
    ) -> Dict[str, Any]:
        """
        获取整体预警级别

        Returns:
            预警级别信息
        """
        all_matches = self.detect_outbreak(timeline_builder)

        if not all_matches:
            return {
                "level": "normal",
                "message": "未检测到暴发迹象",
                "matched_rules": []
            }

        # 计算最高严重程度
        severity_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        max_severity = "low"
        max_score = 0

        for match in all_matches:
            score = len(match.matched_patients)
            if severity_order.get(match.severity, 0) > severity_order.get(max_severity, 0):
                max_severity = match.severity
                max_score = score
            elif severity_order.get(match.severity, 0) == severity_order.get(max_severity, 0):
                max_score = max(max_score, score)

        level_map = {
            "critical": "outbreak",
            "high": "warning",
            "medium": "attention",
            "low": "normal"
        }

        return {
            "level": level_map.get(max_severity, "normal"),
            "severity": max_severity,
            "matched_count": len(all_matches),
            "total_affected_patients": sum(len(m.matched_patients) for m in all_matches),
            "matched_rules": [
                {
                    "rule_id": m.rule_id,
                    "rule_name": m.rule_name,
                    "patients": m.matched_patients,
                    "severity": m.severity
                }
                for m in all_matches
            ]
        }


def create_rule_engine(rules_path: Optional[str] = None) -> OutbreakRuleEngine:
    """创建规则引擎的便捷函数"""
    return OutbreakRuleEngine(rules_path=rules_path)


if __name__ == '__main__':
    # 测试
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    # 加载测试数据
    from data_loaders import load_bed_transfer_data, load_antibiotic_data, load_microbiology_data
    from data_loaders import UnifiedTimelineBuilder

    # 数据路径
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')

    # 加载数据
    bed_records = load_bed_transfer_data(os.path.join(data_dir, 'bed_transfer_sample.csv'))
    antibiotic_records = load_antibiotic_data(os.path.join(data_dir, 'antibiotic_orders_sample.csv')).records
    culture_records = load_microbiology_data(os.path.join(data_dir, 'microbiology_culture_sample.csv')).records

    # 构建时间线
    builder = UnifiedTimelineBuilder(
        bed_transfer_records=bed_records,
        antibiotic_records=antibiotic_records,
        culture_records=culture_records
    )
    builder.build()

    # 创建规则引擎
    rules_path = os.path.join(os.path.dirname(__file__), '..', 'rules_schema.yaml')
    engine = create_rule_engine(rules_path)

    # 检测暴发
    print("=== 暴发检测结果 ===")
    results = engine.detect_outbreak(builder)
    for result in results:
        print(f"\n规则: {result.rule_id} - {result.rule_name}")
        print(f"  严重程度: {result.severity}")
        print(f"  匹配患者: {result.matched_patients}")
        print(f"  匹配时间点: {result.matched_time_points}")

    # 获取预警级别
    print("\n=== 预警级别 ===")
    alert = engine.get_alert_level(builder)
    print(f"级别: {alert['level']}")
    print(f"严重程度: {alert.get('severity', 'N/A')}")
    print(f"匹配规则数: {alert.get('matched_count', 0)}")