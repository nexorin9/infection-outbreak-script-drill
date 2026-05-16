"""
院感暴发规则解析器单元测试
"""

import pytest
import sys
import os

# 添加项目根目录到 path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rule_parser import RuleParser, load_rules, RuleParseError, OutbreakRule, PathogenFilter, DepartmentScope


class TestRuleParser:
    """规则解析器测试"""

    @pytest.fixture
    def schema_path(self):
        """获取规则 schema 文件路径"""
        return os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'rules_schema.yaml'
        )

    def test_load_from_file(self, schema_path):
        """测试从文件加载规则"""
        parser = RuleParser()
        parser.load_from_file(schema_path)

        assert parser.schema_version == "1.0"
        assert len(parser.rules) == 5
        assert len(parser.combinations) == 1

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        parser = RuleParser()
        with pytest.raises(RuleParseError):
            parser.load_from_file('nonexistent.yaml')

    def test_get_rule(self, schema_path):
        """测试获取单条规则"""
        parser = load_rules(schema_path)

        rule = parser.get_rule('R001')
        assert rule is not None
        assert rule.rule_id == 'R001'
        assert rule.name == '同病区聚集性感染'
        assert rule.time_window_days == 3

    def test_get_nonexistent_rule(self, schema_path):
        """测试获取不存在的规则"""
        parser = load_rules(schema_path)
        rule = parser.get_rule('R999')
        assert rule is None

    def test_get_enabled_rules(self, schema_path):
        """测试获取启用的规则"""
        parser = load_rules(schema_path)
        enabled = parser.get_enabled_rules()
        assert len(enabled) == 5
        assert all(r.enabled for r in enabled)

    def test_get_rules_by_severity(self, schema_path):
        """测试根据严重程度获取规则"""
        parser = load_rules(schema_path)

        critical_rules = parser.get_rules_by_severity('critical')
        assert len(critical_rules) == 2
        assert all(r.severity == 'critical' for r in critical_rules)

    def test_rule_attributes(self, schema_path):
        """测试规则属性"""
        parser = load_rules(schema_path)
        rule = parser.get_rule('R001')

        assert rule.rule_id == 'R001'
        assert rule.name == '同病区聚集性感染'
        assert rule.description == '3天内同一病区出现2例及以上相同病原菌感染'
        assert rule.time_window_days == 3
        assert 'MRSA' in rule.pathogen_filter.include
        assert rule.bed_contact_required is True
        assert rule.min_cases == 2
        assert rule.department_scope.type == 'same'
        assert rule.severity == 'high'
        assert rule.transmission_route == 'contact'
        assert rule.check_interval_hours == 24
        assert rule.enabled is True

    def test_pathogen_filter(self, schema_path):
        """测试病原菌过滤"""
        parser = load_rules(schema_path)
        rule = parser.get_rule('R005')

        assert 'MRSA' in rule.pathogen_filter.include
        assert 'VRE' in rule.pathogen_filter.include
        assert 'CRE' in rule.pathogen_filter.include
        assert 'CRAB' in rule.pathogen_filter.include
        assert len(rule.pathogen_filter.exclude) == 0

    def test_department_scope(self, schema_path):
        """测试病区范围"""
        parser = load_rules(schema_path)

        # R001: same type, any department
        rule1 = parser.get_rule('R001')
        assert rule1.department_scope.type == 'same'
        assert len(rule1.department_scope.specific) == 0

        # R002: same type, specific ICUs
        rule2 = parser.get_rule('R002')
        assert rule2.department_scope.type == 'same'
        assert 'ICU' in rule2.department_scope.specific
        assert 'CCU' in rule2.department_scope.specific
        assert 'NICU' in rule2.department_scope.specific

    def test_rule_combinations(self, schema_path):
        """测试规则组合"""
        parser = load_rules(schema_path)

        combo = parser.get_combination('C001')
        assert combo is not None
        assert combo.combo_id == 'C001'
        assert combo.name == '院感暴发标准组合'
        assert len(combo.requires) == 2
        assert combo.threshold == 1.5
        assert combo.severity == 'critical'

    def test_to_dict(self, schema_path):
        """测试转换为字典"""
        parser = load_rules(schema_path)
        data = parser.to_dict()

        assert 'schema_version' in data
        assert 'rules' in data
        assert 'combinations' in data
        assert len(data['rules']) == 5
        assert len(data['combinations']) == 1


class TestLoadRules:
    """便捷函数测试"""

    def test_load_rules_function(self):
        """测试 load_rules 便捷函数"""
        schema_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'rules_schema.yaml'
        )
        parser = load_rules(schema_path)
        assert len(parser.rules) == 5


if __name__ == '__main__':
    pytest.main([__file__, '-v'])