"""
院感暴发规则解析器
从 YAML 文件解析暴发判断规则
"""

import yaml
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field


@dataclass
class PathogenFilter:
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)


@dataclass
class DepartmentScope:
    type: str = "any"  # "same" | "adjacent" | "any"
    specific: list[str] = field(default_factory=list)


@dataclass
class OutbreakRule:
    rule_id: str
    name: str
    description: str
    time_window_days: int
    pathogen_filter: PathogenFilter
    bed_contact_required: bool
    min_cases: int
    department_scope: DepartmentScope
    severity: str
    transmission_route: str
    check_interval_hours: int = 24
    enabled: bool = True


@dataclass
class RuleCombination:
    combo_id: str
    name: str
    description: str
    requires: list[dict]
    threshold: float
    severity: str


class RuleParseError(Exception):
    """规则解析错误"""
    pass


class RuleParser:
    """暴发规则解析器"""

    def __init__(self, schema_path: Optional[str] = None):
        self.schema_path = schema_path
        self.rules: list[OutbreakRule] = []
        self.combinations: list[RuleCombination] = []
        self.schema_version: str = "1.0"

    def load_from_file(self, yaml_path: str) -> None:
        """从 YAML 文件加载规则"""
        path = Path(yaml_path)
        if not path.exists():
            raise RuleParseError(f"规则文件不存在: {yaml_path}")

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        if not data:
            raise RuleParseError(f"规则文件为空: {yaml_path}")

        self.schema_version = data.get('rules_schema_version', '1.0')

        # 解析内置规则
        for rule_data in data.get('builtin_rules', []):
            rule = self._parse_rule(rule_data)
            self.rules.append(rule)

        # 解析规则组合
        for combo_data in data.get('rule_combinations', []):
            combo = self._parse_combination(combo_data)
            self.combinations.append(combo)

    def _parse_rule(self, data: dict) -> OutbreakRule:
        """解析单条规则"""
        pathogen_filter_data = data.get('pathogen_filter', {})
        pathogen_filter = PathogenFilter(
            include=pathogen_filter_data.get('include', []),
            exclude=pathogen_filter_data.get('exclude', [])
        )

        dept_scope_data = data.get('department_scope', {})
        department_scope = DepartmentScope(
            type=dept_scope_data.get('type', 'any'),
            specific=dept_scope_data.get('specific', [])
        )

        return OutbreakRule(
            rule_id=data['rule_id'],
            name=data['name'],
            description=data.get('description', ''),
            time_window_days=data.get('time_window_days', 3),
            pathogen_filter=pathogen_filter,
            bed_contact_required=data.get('bed_contact_required', False),
            min_cases=data.get('min_cases', 2),
            department_scope=department_scope,
            severity=data.get('severity', 'medium'),
            transmission_route=data.get('transmission_route', 'contact'),
            check_interval_hours=data.get('check_interval_hours', 24),
            enabled=data.get('enabled', True)
        )

    def _parse_combination(self, data: dict) -> RuleCombination:
        """解析规则组合"""
        return RuleCombination(
            combo_id=data['combo_id'],
            name=data['name'],
            description=data.get('description', ''),
            requires=data.get('requires', []),
            threshold=data.get('threshold', 1.0),
            severity=data.get('severity', 'high')
        )

    def get_rule(self, rule_id: str) -> Optional[OutbreakRule]:
        """根据 rule_id 获取规则"""
        for rule in self.rules:
            if rule.rule_id == rule_id:
                return rule
        return None

    def get_enabled_rules(self) -> list[OutbreakRule]:
        """获取所有启用的规则"""
        return [rule for rule in self.rules if rule.enabled]

    def get_rules_by_severity(self, severity: str) -> list[OutbreakRule]:
        """根据严重程度获取规则"""
        return [rule for rule in self.rules if rule.severity == severity]

    def get_combination(self, combo_id: str) -> Optional[RuleCombination]:
        """根据 combo_id 获取规则组合"""
        for combo in self.combinations:
            if combo.combo_id == combo_id:
                return combo
        return None

    def to_dict(self) -> dict:
        """将规则转换为字典"""
        return {
            'schema_version': self.schema_version,
            'rules': [
                {
                    'rule_id': r.rule_id,
                    'name': r.name,
                    'description': r.description,
                    'time_window_days': r.time_window_days,
                    'pathogen_filter': {
                        'include': r.pathogen_filter.include,
                        'exclude': r.pathogen_filter.exclude
                    },
                    'bed_contact_required': r.bed_contact_required,
                    'min_cases': r.min_cases,
                    'department_scope': {
                        'type': r.department_scope.type,
                        'specific': r.department_scope.specific
                    },
                    'severity': r.severity,
                    'transmission_route': r.transmission_route,
                    'check_interval_hours': r.check_interval_hours,
                    'enabled': r.enabled
                }
                for r in self.rules
            ],
            'combinations': [
                {
                    'combo_id': c.combo_id,
                    'name': c.name,
                    'description': c.description,
                    'requires': c.requires,
                    'threshold': c.threshold,
                    'severity': c.severity
                }
                for c in self.combinations
            ]
        }


def load_rules(yaml_path: str) -> RuleParser:
    """加载规则的便捷函数"""
    parser = RuleParser()
    parser.load_from_file(yaml_path)
    return parser


if __name__ == '__main__':
    # 测试
    import os
    schema_path = os.path.join(
        os.path.dirname(__file__),
        'rules_schema.yaml'
    )
    if os.path.exists(schema_path):
        parser = load_rules(schema_path)
        print(f"加载了 {len(parser.rules)} 条规则")
        for rule in parser.rules:
            print(f"  - {rule.rule_id}: {rule.name}")
    else:
        print(f"规则文件不存在: {schema_path}")