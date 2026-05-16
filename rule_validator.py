"""
院感暴发规则验证器
验证规则语义的正确性
"""

from typing import List, Optional
from dataclasses import dataclass


@dataclass
class ValidationError:
    """验证错误"""
    rule_id: str
    field: str
    message: str
    severity: str = "error"  # "error" | "warning"


class RuleValidator:
    """规则验证器"""

    VALID_SEVERITIES = {"low", "medium", "high", "critical"}
    VALID_TRANSMISSION_ROUTES = {"contact", "airborne", "droplet", "surgical", "blood", "food", "water"}
    VALID_DEPARTMENT_SCOPE_TYPES = {"same", "adjacent", "any"}

    def __init__(self):
        self.errors: List[ValidationError] = []
        self.warnings: List[ValidationError] = []

    def validate_rule(self, rule) -> bool:
        """
        验证单条规则
        rule: OutbreakRule 对象
        返回: 是否通过验证
        """
        self.errors = []
        self.warnings = []

        # 基础字段验证
        if not rule.rule_id:
            self.errors.append(ValidationError(
                rule_id=getattr(rule, 'rule_id', 'unknown'),
                field="rule_id",
                message="规则ID不能为空"
            ))

        if not rule.name:
            self.errors.append(ValidationError(
                rule_id=getattr(rule, 'rule_id', 'unknown'),
                field="name",
                message="规则名称不能为空"
            ))

        # 时间窗口验证
        if rule.time_window_days <= 0:
            self.errors.append(ValidationError(
                rule_id=rule.rule_id,
                field="time_window_days",
                message=f"时间窗口必须大于0，当前值: {rule.time_window_days}"
            ))
        elif rule.time_window_days > 365:
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="time_window_days",
                message=f"时间窗口超过365天，可能不合理: {rule.time_window_days}",
                severity="warning"
            ))

        # 最小病例数验证
        if rule.min_cases < 1:
            self.errors.append(ValidationError(
                rule_id=rule.rule_id,
                field="min_cases",
                message=f"最小病例数必须大于等于1，当前值: {rule.min_cases}"
            ))
        elif rule.min_cases > 100:
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="min_cases",
                message=f"最小病例数较大({rule.min_cases})，请确认场景合理",
                severity="warning"
            ))

        # 病原菌过滤验证
        if not rule.pathogen_filter.include and not rule.pathogen_filter.exclude:
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="pathogen_filter",
                message="病原菌过滤条件为空，将匹配所有病原菌",
                severity="warning"
            ))

        # 严重程度验证
        if rule.severity not in self.VALID_SEVERITIES:
            self.errors.append(ValidationError(
                rule_id=rule.rule_id,
                field="severity",
                message=f"严重程度无效: {rule.severity}，有效值: {self.VALID_SEVERITIES}"
            ))

        # 传播途径验证
        if rule.transmission_route not in self.VALID_TRANSMISSION_ROUTES:
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="transmission_route",
                message=f"传播途径不是标准值: {rule.transmission_route}",
                severity="warning"
            ))

        # 检查间隔验证
        if rule.check_interval_hours <= 0:
            self.errors.append(ValidationError(
                rule_id=rule.rule_id,
                field="check_interval_hours",
                message=f"检查间隔必须大于0，当前值: {rule.check_interval_hours}"
            ))
        elif rule.check_interval_hours > 168:  # 7天
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="check_interval_hours",
                message=f"检查间隔超过一周({rule.check_interval_hours}小时)，可能无法及时发现暴发",
                severity="warning"
            ))

        # 病区范围验证
        if rule.department_scope.type not in self.VALID_DEPARTMENT_SCOPE_TYPES:
            self.errors.append(ValidationError(
                rule_id=rule.rule_id,
                field="department_scope.type",
                message=f"病区范围类型无效: {rule.department_scope.type}"
            ))

        # 特定病区验证
        if rule.department_scope.type == "same" and not rule.department_scope.specific:
            self.warnings.append(ValidationError(
                rule_id=rule.rule_id,
                field="department_scope.specific",
                message="病区范围为same但未指定特定病区，将使用任何病区",
                severity="warning"
            ))

        return len(self.errors) == 0

    def validate_combination(self, combo) -> bool:
        """验证规则组合"""
        self.errors = []
        self.warnings = []

        if not combo.combo_id:
            self.errors.append(ValidationError(
                rule_id='unknown',
                field="combo_id",
                message="组合ID不能为空"
            ))

        if not combo.requires:
            self.errors.append(ValidationError(
                rule_id=combo.combo_id,
                field="requires",
                message="规则组合必须包含至少一条规则"
            ))
            return False

        for req in combo.requires:
            if 'rule_id' not in req:
                self.errors.append(ValidationError(
                    rule_id=combo.combo_id,
                    field="requires.rule_id",
                    message="规则组合中的规则必须指定rule_id"
                ))

        if combo.threshold <= 0:
            self.errors.append(ValidationError(
                rule_id=combo.combo_id,
                field="threshold",
                message=f"组合阈值必须大于0，当前值: {combo.threshold}"
            ))

        return len(self.errors) == 0

    def get_errors(self) -> List[ValidationError]:
        """获取所有错误"""
        return self.errors

    def get_warnings(self) -> List[ValidationError]:
        """获取所有警告"""
        return self.warnings

    def get_all_issues(self) -> List[ValidationError]:
        """获取所有问题（错误+警告）"""
        return self.errors + self.warnings

    def is_valid(self) -> bool:
        """是否通过验证（无错误）"""
        return len(self.errors) == 0


def validate_rules(rules: List, combinations: Optional[List] = None) -> RuleValidator:
    """
    验证规则列表
    rules: OutbreakRule 对象列表
    combinations: RuleCombination 对象列表（可选）
    返回: RuleValidator 实例
    """
    validator = RuleValidator()

    for rule in rules:
        validator.validate_rule(rule)

    if combinations:
        for combo in combinations:
            validator.validate_combination(combo)

    return validator


if __name__ == '__main__':
    # 测试
    import sys
    sys.path.insert(0, str(__file__.replace('rule_validator.py', '')))
    from rule_parser import load_rules, OutbreakRule

    schema_path = 'rules_schema.yaml'
    if __name__ == '__file__':
        import os
        schema_path = os.path.join(os.path.dirname(__file__), 'rules_schema.yaml')

    try:
        parser = load_rules(schema_path)
        validator = RuleValidator()

        all_valid = True
        for rule in parser.rules:
            if not validator.validate_rule(rule):
                all_valid = False
                print(f"规则 {rule.rule_id} 验证失败:")
                for error in validator.get_errors():
                    print(f"  ERROR: {error.message}")

        if all_valid:
            print("所有规则验证通过")
    except Exception as e:
        print(f"验证过程出错: {e}")