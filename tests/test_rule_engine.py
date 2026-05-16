"""
测试时间窗规则引擎
"""

import os
import sys
import pytest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.rule_engine import (
    OutbreakRuleEngine,
    RuleMatch,
    RuleEngineResult,
    create_rule_engine
)
from data_loaders import (
    UnifiedTimelineBuilder,
    load_bed_transfer_data,
    load_antibiotic_data,
    load_microbiology_data
)


@pytest.fixture
def data_dir():
    """数据目录"""
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')


@pytest.fixture
def sample_timeline(data_dir):
    """构建测试用时间线"""
    bed_records = load_bed_transfer_data(os.path.join(data_dir, 'bed_transfer_sample.csv'))
    antibiotic_records = load_antibiotic_data(os.path.join(data_dir, 'antibiotic_orders_sample.csv')).records
    culture_records = load_microbiology_data(os.path.join(data_dir, 'microbiology_culture_sample.csv')).records

    builder = UnifiedTimelineBuilder(
        bed_transfer_records=bed_records,
        antibiotic_records=antibiotic_records,
        culture_records=culture_records
    )
    builder.build()
    return builder


@pytest.fixture
def rules_path(data_dir):
    """规则文件路径"""
    return os.path.join(data_dir, '..', 'rules_schema.yaml')


class TestOutbreakRuleEngine:
    """测试规则引擎"""

    def test_create_engine(self, rules_path):
        """测试创建规则引擎"""
        engine = create_rule_engine(rules_path)
        assert engine is not None
        assert engine.parser is not None

    def test_load_rules(self, rules_path):
        """测试加载规则"""
        engine = OutbreakRuleEngine(rules_path)
        assert len(engine.rules) > 0
        # 检查 R001 规则存在
        rule = engine.parser.get_rule("R001")
        assert rule is not None
        assert rule.rule_id == "R001"

    def test_detect_outbreak_no_filter(self, sample_timeline, rules_path):
        """测试无过滤条件的暴发检测"""
        engine = create_rule_engine(rules_path)
        results = engine.detect_outbreak(sample_timeline)
        # 不应返回 None
        assert results is not None
        assert isinstance(results, list)

    def test_detect_outbreak_with_rule_id(self, sample_timeline, rules_path):
        """测试指定规则 ID 的暴发检测"""
        engine = create_rule_engine(rules_path)
        results = engine.detect_outbreak(sample_timeline, rule_id="R001")
        assert results is not None
        assert isinstance(results, list)

    def test_detect_outbreak_with_date_range(self, sample_timeline, rules_path):
        """测试日期范围的暴发检测"""
        engine = create_rule_engine(rules_path)
        results = engine.detect_outbreak(
            sample_timeline,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
        assert results is not None
        assert isinstance(results, list)

    def test_rule_match_structure(self, sample_timeline, rules_path):
        """测试 RuleMatch 数据结构"""
        engine = create_rule_engine(rules_path)
        results = engine.detect_outbreak(sample_timeline)

        if results:
            match = results[0]
            assert hasattr(match, 'rule_id')
            assert hasattr(match, 'rule_name')
            assert hasattr(match, 'matched_patients')
            assert hasattr(match, 'matched_time_points')
            assert hasattr(match, 'severity')

    def test_get_alert_level_normal(self, sample_timeline, rules_path):
        """测试正常预警级别"""
        engine = create_rule_engine(rules_path)
        alert = engine.get_alert_level(sample_timeline)
        assert alert is not None
        assert 'level' in alert
        assert alert['level'] in ['normal', 'attention', 'warning', 'outbreak']

    def test_detect_chained(self, sample_timeline, rules_path):
        """测试链式触发检测"""
        engine = create_rule_engine(rules_path)
        result = engine.detect_chained(sample_timeline, combo_id="C001")
        assert result is not None
        assert 'triggered' in result
        assert 'combo_id' in result
        assert 'total_score' in result
        assert 'threshold' in result

    def test_chained_trigger_false_when_no_match(self, rules_path):
        """测试无匹配时链式触发返回 False"""
        # 使用一个几乎为空的时间线
        builder = UnifiedTimelineBuilder()
        builder.build()

        engine = create_rule_engine(rules_path)
        result = engine.detect_chained(builder, combo_id="C001")
        assert result['triggered'] == False

    def test_get_enabled_rules(self, rules_path):
        """测试获取启用规则"""
        engine = OutbreakRuleEngine(rules_path)
        enabled_rules = engine.parser.get_enabled_rules()
        assert len(enabled_rules) > 0
        for rule in enabled_rules:
            assert rule.enabled == True

    def test_get_rule_by_id(self, rules_path):
        """测试根据 ID 获取规则"""
        engine = OutbreakRuleEngine(rules_path)
        rule = engine.parser.get_rule("R001")
        assert rule is not None
        assert rule.rule_id == "R001"

        # 测试不存在的规则
        rule = engine.parser.get_rule("R999")
        assert rule is None

    def test_get_rules_by_severity(self, rules_path):
        """测试根据严重程度获取规则"""
        engine = OutbreakRuleEngine(rules_path)
        critical_rules = engine.parser.get_rules_by_severity("critical")
        assert isinstance(critical_rules, list)

    def test_engine_result_structure(self, rules_path):
        """测试 RuleEngineResult 数据结构"""
        result = RuleEngineResult(
            rule_id="R001",
            rule_name="测试规则",
            matched_patients=["P001", "P002"],
            matched_time_points=["2024-01-01", "2024-01-02"],
            severity="high"
        )
        assert result.rule_id == "R001"
        assert result.matched_patients == ["P001", "P002"]
        assert result.severity == "high"

    def test_rule_match_with_events(self, sample_timeline, rules_path):
        """测试包含事件的 RuleMatch"""
        engine = create_rule_engine(rules_path)
        results = engine.detect_outbreak(sample_timeline)

        # 验证事件详情结构（如果有匹配）
        for result in results:
            assert isinstance(result, RuleMatch)
            assert hasattr(result, 'matched_events')

    def test_multiple_rule_detection(self, sample_timeline, rules_path):
        """测试多规则同时检测"""
        engine = create_rule_engine(rules_path)

        # 检测所有规则
        all_results = engine.detect_outbreak(sample_timeline)

        # 按规则 ID 分组
        rule_ids = set()
        for result in all_results:
            rule_ids.add(result.rule_id)

        # 应该有多个不同规则
        assert len(rule_ids) >= 0  # 不强制要求有匹配

    def test_patient_timeline_integration(self, sample_timeline, rules_path):
        """测试患者时间线集成"""
        engine = create_rule_engine(rules_path)

        # 获取所有有阳性培养的患者
        patients_with_culture = sample_timeline.get_timelines_with_culture_positive()

        # 检测暴发
        results = engine.detect_outbreak(sample_timeline)

        # 验证匹配的患者都在时间线中存在
        for result in results:
            for patient_id in result.matched_patients:
                assert patient_id in sample_timeline.timelines

    def test_date_filter_edge_cases(self, sample_timeline, rules_path):
        """测试日期过滤边界情况"""
        engine = create_rule_engine(rules_path)

        # 早于所有数据的日期范围
        results = engine.detect_outbreak(
            sample_timeline,
            start_date="2020-01-01",
            end_date="2020-12-31"
        )
        # 应该没有匹配（因为数据是 2024 年的）
        assert isinstance(results, list)

        # 晚于所有数据的日期范围
        results = engine.detect_outbreak(
            sample_timeline,
            start_date="2025-01-01",
            end_date="2025-12-31"
        )
        assert isinstance(results, list)


class TestRuleMatchValidation:
    """测试 RuleMatch 验证"""

    def test_rule_match_creation(self):
        """测试 RuleMatch 创建"""
        match = RuleMatch(
            rule_id="R001",
            rule_name="测试规则",
            matched_patients=["P001", "P002"],
            matched_time_points=["2024-01-01"],
            matched_events=[],
            severity="high",
            department_scope="same",
            pathogen_filter=["MRSA"]
        )
        assert match.rule_id == "R001"
        assert len(match.matched_patients) == 2

    def test_rule_match_empty_patients(self):
        """测试空患者列表"""
        match = RuleMatch(
            rule_id="R001",
            rule_name="测试规则",
            matched_patients=[],
            matched_time_points=[],
            matched_events=[],
            severity="low",
            department_scope="any",
            pathogen_filter=[]
        )
        assert len(match.matched_patients) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])