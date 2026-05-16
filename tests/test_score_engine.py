"""评分引擎单元测试"""
import pytest
from engine.score_engine import (
    ScoreEngine,
    CheckpointResult,
    ScoreResult,
    calculate_drill_score
)


class TestScoreEngine:
    """ScoreEngine 测试类"""

    def test_initialization(self):
        """测试初始化"""
        engine = ScoreEngine(passing_threshold=60)
        assert engine.passing_threshold == 60
        assert len(engine.checkpoint_results) == 0

    def test_record_checkpoint(self):
        """测试记录检查点"""
        engine = ScoreEngine()
        engine.record_checkpoint(
            clue_id="C001",
            clue_number=1,
            description="测试检查点",
            passed=True
        )

        assert len(engine.checkpoint_results) == 1
        assert engine.checkpoint_results[0].clue_id == "C001"
        assert engine.checkpoint_results[0].passed is True

    def test_calculate_score_all_pass(self):
        """测试全部通过时的评分"""
        engine = ScoreEngine(passing_threshold=60)

        for i in range(5):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", True)

        result = engine.calculate_score()

        assert result.score == 100
        assert result.grade == "A"
        assert result.passed is True
        assert result.passed_checkpoints == 5
        assert result.failed_checkpoints == 0

    def test_calculate_score_all_fail(self):
        """测试全部失败时的评分"""
        engine = ScoreEngine(passing_threshold=60)

        for i in range(5):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", False)

        result = engine.calculate_score()

        assert result.score == 0
        assert result.grade == "F"
        assert result.passed is False
        assert result.passed_checkpoints == 0
        assert result.failed_checkpoints == 5

    def test_calculate_score_partial_pass(self):
        """测试部分通过时的评分"""
        engine = ScoreEngine(passing_threshold=60)

        engine.record_checkpoint("C001", 1, "检查点1", True)
        engine.record_checkpoint("C002", 2, "检查点2", True)
        engine.record_checkpoint("C003", 3, "检查点3", False)
        engine.record_checkpoint("C004", 4, "检查点4", False)

        result = engine.calculate_score()

        assert result.score == 50  # 2/4 = 50%
        assert result.grade == "F"
        assert result.passed is False
        assert result.passed_checkpoints == 2
        assert result.failed_checkpoints == 2

    def test_calculate_score_at_threshold(self):
        """测试恰好及格的评分"""
        engine = ScoreEngine(passing_threshold=60)

        # 4/6 = 66.67% -> 66 (整数除法向下取整)
        for i, passed in enumerate([True, True, True, True, False, False]):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", passed)

        result = engine.calculate_score()

        assert result.score == 66  # 4/6 = 66.67 -> floor to 66
        assert result.passed is True
        assert result.grade == "D"

    def test_calculate_score_empty(self):
        """测试无检查点时的评分"""
        engine = ScoreEngine()
        result = engine.calculate_score()

        assert result.total_checkpoints == 0
        assert result.score == 0
        assert result.passed is False
        assert result.grade == "F"
        assert "无检查结果" in result.recommendations

    def test_grade_a(self):
        """测试A级评分（90-100）"""
        engine = ScoreEngine(passing_threshold=60)
        for i in range(10):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", i < 9)
        result = engine.calculate_score()
        assert result.grade == "A"

    def test_grade_b(self):
        """测试B级评分（80-89）"""
        engine = ScoreEngine(passing_threshold=60)
        for i in range(10):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", i < 8)
        result = engine.calculate_score()
        assert result.grade == "B"

    def test_grade_c(self):
        """测试C级评分（70-79）"""
        engine = ScoreEngine(passing_threshold=60)
        for i in range(10):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", i < 7)
        result = engine.calculate_score()
        assert result.grade == "C"

    def test_grade_d(self):
        """测试D级评分（60-69）"""
        engine = ScoreEngine(passing_threshold=60)
        for i in range(10):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", i < 6)
        result = engine.calculate_score()
        assert result.grade == "D"

    def test_reset(self):
        """测试重置"""
        engine = ScoreEngine()
        engine.record_checkpoint("C001", 1, "检查点1", True)
        engine.record_checkpoint("C002", 2, "检查点2", True)

        assert len(engine.checkpoint_results) == 2

        engine.reset()

        assert len(engine.checkpoint_results) == 0

    def test_get_summary(self):
        """测试获取摘要"""
        engine = ScoreEngine()
        summary = engine.get_summary()

        assert summary["total"] == 0
        assert summary["passed"] == 0

        engine.record_checkpoint("C001", 1, "检查点1", True)
        engine.record_checkpoint("C002", 2, "检查点2", False)

        summary = engine.get_summary()

        assert summary["total"] == 2
        assert summary["passed"] == 1
        assert summary["failed"] == 1
        assert summary["score"] == 50


class TestCalculateDrillScore:
    """便捷函数测试类"""

    def test_calculate_drill_score_basic(self):
        """测试基本评分计算"""
        checkpoint_results = [
            {"clue_id": "C001", "clue_number": 1, "description": "检查点1", "passed": True},
            {"clue_id": "C002", "clue_number": 2, "description": "检查点2", "passed": True},
            {"clue_id": "C003", "clue_number": 3, "description": "检查点3", "passed": False},
        ]

        result = calculate_drill_score(checkpoint_results)

        assert result["total_checkpoints"] == 3
        assert result["passed_checkpoints"] == 2
        assert result["failed_checkpoints"] == 1
        assert result["score"] == 66  # 2/3 = 66.67 -> floor to 66
        assert result["passed"] is True

    def test_calculate_drill_score_with_threshold(self):
        """测试自定义及格线"""
        checkpoint_results = [
            {"clue_id": "C001", "clue_number": 1, "description": "检查点1", "passed": True},
            {"clue_id": "C002", "clue_number": 2, "description": "检查点2", "passed": True},
            {"clue_id": "C003", "clue_number": 3, "description": "检查点3", "passed": False},
        ]

        # 70分及格线，2/3 = 66.67% -> 66
        result = calculate_drill_score(checkpoint_results, passing_threshold=70)

        assert result["score"] == 66
        assert result["passed"] is False

    def test_calculate_drill_score_all_pass(self):
        """测试全部通过"""
        checkpoint_results = [
            {"clue_id": "C001", "clue_number": 1, "description": "检查点1", "passed": True},
            {"clue_id": "C002", "clue_number": 2, "description": "检查点2", "passed": True},
        ]

        result = calculate_drill_score(checkpoint_results)

        assert result["score"] == 100
        assert result["passed"] is True
        assert result["grade"] == "A"

    def test_calculate_drill_score_with_results(self):
        """测试包含实际结果的评分"""
        checkpoint_results = [
            {
                "clue_id": "C001",
                "clue_number": 1,
                "description": "检查点1",
                "passed": True,
                "actual_result": "找到3例阳性",
                "expected_result": "找到阳性病例"
            },
            {
                "clue_id": "C002",
                "clue_number": 2,
                "description": "检查点2",
                "passed": False,
                "actual_result": "未找到转科记录",
                "expected_result": "应有转科记录"
            },
        ]

        result = calculate_drill_score(checkpoint_results)

        assert result["failed_checkpoints"] == 1


class TestRecommendations:
    """建议生成测试类"""

    def test_recommendations_all_pass(self):
        """测试全部通过时的建议"""
        engine = ScoreEngine()
        for i in range(5):
            engine.record_checkpoint(f"C00{i+1}", i+1, f"检查点{i+1}", True)

        result = engine.calculate_score()

        assert any("所有检查点均已通过" in r for r in result.recommendations)

    def test_recommendations_partial_fail(self):
        """测试部分失败时的建议"""
        engine = ScoreEngine()
        engine.record_checkpoint("C001", 1, "检查点1", True)
        engine.record_checkpoint("C002", 2, "检查点2", True)
        engine.record_checkpoint("C003", 3, "检查点3", False)
        engine.record_checkpoint("C004", 4, "检查点4", False)

        result = engine.calculate_score()

        assert len(result.recommendations) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])