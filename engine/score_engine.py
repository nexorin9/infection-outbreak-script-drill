"""通关评分引擎 - 根据检查点通过情况计算培训评分"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime


@dataclass
class CheckpointResult:
    """检查点结果"""
    clue_id: str
    clue_number: int
    description: str
    passed: bool
    actual_result: Optional[str] = None
    expected_result: Optional[str] = None
    timestamp: Optional[str] = None


@dataclass
class ScoreResult:
    """评分结果"""
    total_checkpoints: int
    passed_checkpoints: int
    failed_checkpoints: int
    score: int  # 0-100
    passed: bool
    grade: str  # "A", "B", "C", "D", "F"
    checkpoint_results: List[CheckpointResult] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ScoreEngine:
    """评分引擎"""

    def __init__(self, passing_threshold: int = 60):
        """
        初始化评分引擎

        Args:
            passing_threshold: 及格分数线（默认60分）
        """
        self.passing_threshold = passing_threshold
        self.checkpoint_results: List[CheckpointResult] = []

    def record_checkpoint(
        self,
        clue_id: str,
        clue_number: int,
        description: str,
        passed: bool,
        actual_result: Optional[str] = None,
        expected_result: Optional[str] = None
    ) -> None:
        """记录单个检查点结果"""
        result = CheckpointResult(
            clue_id=clue_id,
            clue_number=clue_number,
            description=description,
            passed=passed,
            actual_result=actual_result,
            expected_result=expected_result,
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.checkpoint_results.append(result)

    def calculate_score(self) -> ScoreResult:
        """计算总分和评级"""
        total = len(self.checkpoint_results)
        if total == 0:
            return ScoreResult(
                total_checkpoints=0,
                passed_checkpoints=0,
                failed_checkpoints=0,
                score=0,
                passed=False,
                grade="F",
                checkpoint_results=[],
                recommendations=["无检查结果"]
            )

        passed = sum(1 for r in self.checkpoint_results if r.passed)
        failed = total - passed

        # 计算分数
        score = int((passed / total) * 100)

        # 确定评级
        if score >= 90:
            grade = "A"
        elif score >= 80:
            grade = "B"
        elif score >= 70:
            grade = "C"
        elif score >= 60:
            grade = "D"
        else:
            grade = "F"

        # 是否通过
        passed_flag = score >= self.passing_threshold

        # 生成建议
        recommendations = self._generate_recommendations(passed, failed, total)

        return ScoreResult(
            total_checkpoints=total,
            passed_checkpoints=passed,
            failed_checkpoints=failed,
            score=score,
            passed=passed_flag,
            grade=grade,
            checkpoint_results=self.checkpoint_results,
            recommendations=recommendations,
            metadata={
                "passing_threshold": self.passing_threshold,
                "calculated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        )

    def _generate_recommendations(
        self,
        passed: int,
        failed: int,
        total: int
    ) -> List[str]:
        """生成建议列表"""
        recommendations = []

        if passed == total:
            recommendations.append("恭喜！所有检查点均已通过，请继续保持。")
        elif passed >= total * 0.8:
            recommendations.append("表现优秀！有少量检查点未通过，建议针对性复习。")
        elif passed >= total * 0.6:
            recommendations.append("基本达标。建议回顾未通过的检查点，加强相关知识。")
        else:
            recommendations.append("需要加强学习。建议重新阅读相关规范和指南。")

        # 针对失败检查点的具体建议
        failed_results = [r for r in self.checkpoint_results if not r.passed]
        if failed_results:
            # 按类别分组失败
            by_source: Dict[str, List[str]] = {}
            for r in failed_results:
                # 从 clue_id 提取来源（如 C001 -> C）
                source = r.clue_id.split('_')[0] if '_' in r.clue_id else r.clue_id
                if source not in by_source:
                    by_source[source] = []
                by_source[source].append(r.description[:20])

            if len(by_source) == 1:
                recommendations.append("建议加强某一类知识点的学习。")
            else:
                recommendations.append("建议加强多个知识领域的学习。")

        return recommendations

    def reset(self) -> None:
        """重置评分引擎，清空所有记录"""
        self.checkpoint_results = []

    def get_summary(self) -> Dict[str, Any]:
        """获取评分摘要"""
        if not self.checkpoint_results:
            return {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "score": 0,
                "passed_flag": False
            }

        result = self.calculate_score()
        return {
            "total": result.total_checkpoints,
            "passed": result.passed_checkpoints,
            "failed": result.failed_checkpoints,
            "score": result.score,
            "grade": result.grade,
            "passed_flag": result.passed
        }


def calculate_drill_score(
    checkpoint_results: List[Dict[str, Any]],
    passing_threshold: int = 60
) -> Dict[str, Any]:
    """
    便捷函数：计算推演评分

    Args:
        checkpoint_results: 检查点结果列表，每项包含：
            - clue_id: 线索ID
            - clue_number: 线索编号
            - description: 描述
            - passed: 是否通过
            - actual_result: 实际结果（可选）
            - expected_result: 预期结果（可选）
        passing_threshold: 及格分数线

    Returns:
        评分结果字典
    """
    engine = ScoreEngine(passing_threshold=passing_threshold)

    for cp in checkpoint_results:
        engine.record_checkpoint(
            clue_id=cp.get("clue_id", ""),
            clue_number=cp.get("clue_number", 0),
            description=cp.get("description", ""),
            passed=cp.get("passed", False),
            actual_result=cp.get("actual_result"),
            expected_result=cp.get("expected_result")
        )

    result = engine.calculate_score()

    return {
        "total_checkpoints": result.total_checkpoints,
        "passed_checkpoints": result.passed_checkpoints,
        "failed_checkpoints": result.failed_checkpoints,
        "score": result.score,
        "passed": result.passed,
        "grade": result.grade,
        "recommendations": result.recommendations
    }


if __name__ == '__main__':
    # 测试
    engine = ScoreEngine(passing_threshold=60)

    # 模拟通过3个检查点，失败1个
    engine.record_checkpoint("C001", 1, "查看患者流转情况", True)
    engine.record_checkpoint("C002", 2, "查阅抗菌药物使用", True)
    engine.record_checkpoint("C003", 3, "识别阳性培养病例", True)
    engine.record_checkpoint("C004", 4, "追踪转科路径", False, "未找到转科记录", "应有转科记录")

    result = engine.calculate_score()

    print(f"总分: {result.score}")
    print(f"评级: {result.grade}")
    print(f"通过: {result.passed}")
    print(f"通过检查点: {result.passed_checkpoints}/{result.total_checkpoints}")
    print("建议:")
    for rec in result.recommendations:
        print(f"  - {rec}")