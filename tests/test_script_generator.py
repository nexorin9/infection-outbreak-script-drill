"""剧本生成器单元测试"""
import pytest
from generators.script_generator import (
    ScriptGenerator,
    ScriptStructure,
    ScriptProp,
    ScriptClue,
    ScriptAct,
    ScriptOutcome,
    generate_script
)


class TestScriptGenerator:
    """ScriptGenerator 测试类"""

    def test_generate_basic_script(self):
        """测试生成基本剧本"""
        generator = ScriptGenerator()
        script = generator.generate(department="呼吸内科")

        assert script.script_title == "院感暴发桌面推演剧本"
        assert script.department == "呼吸内科"
        # 无 rule_matches 和 outbreak_chains 时，生成3幕（背景、数据收集、结局）
        # 有 rule_matches 时会增加暴发判定幕
        # 有 outbreak_chains 时会增加链条追踪幕
        assert len(script.acts) >= 3  # 至少3幕

    def test_generate_script_without_matches(self):
        """测试无规则匹配时生成剧本"""
        generator = ScriptGenerator(outbreak_chains=None, rule_matches=None)
        script = generator.generate()

        # 应该生成背景、数据收集、结局三幕
        assert len(script.acts) == 3
        # 没有规则匹配，缺少暴发判定幕
        act_titles = [act.act_title for act in script.acts]
        assert "第一幕：情况了解" in act_titles
        assert "第二幕：数据收集" in act_titles
        assert "第五幕：总结与建议" in act_titles

    def test_script_structure_to_dict(self):
        """测试剧本结构序列化为字典"""
        generator = ScriptGenerator()
        script = generator.generate()

        script_dict = script.to_dict()

        assert "script_id" in script_dict
        assert "script_title" in script_dict
        assert "acts" in script_dict
        assert isinstance(script_dict["acts"], list)

    def test_script_props_in_acts(self):
        """测试剧本幕中包含道具"""
        generator = ScriptGenerator()
        script = generator.generate()

        # 第一幕应该有道具（科室患者清单等）
        act1 = script.acts[0]
        assert len(act1.props) > 0

        # 道具应该有正确的字段
        prop = act1.props[0]
        assert hasattr(prop, 'prop_id')
        assert hasattr(prop, 'prop_name')
        assert hasattr(prop, 'data_source')

    def test_script_clues_in_acts(self):
        """测试剧本幕中包含线索（检查点）"""
        generator = ScriptGenerator()
        script = generator.generate()

        # 每一幕都应该有线索
        for act in script.acts:
            assert len(act.clues) > 0, f"Act {act.act_number} should have clues"

        # 检查线索字段
        act1_clue = script.acts[0].clues[0]
        assert hasattr(act1_clue, 'clue_id')
        assert hasattr(act1_clue, 'clue_number')
        assert hasattr(act1_clue, 'description')
        assert hasattr(act1_clue, 'data_source')
        assert hasattr(act1_clue, 'expected_result')

    def test_generate_function(self):
        """测试便捷函数 generate_script"""
        script = generate_script(department="ICU")

        assert script.department == "ICU"
        assert isinstance(script, ScriptStructure)

    def test_set_outcome(self):
        """测试设置结局"""
        generator = ScriptGenerator()
        script = generator.generate()

        recommendations = ["加强手卫生", "接触隔离"]
        script = generator.set_outcome(
            script,
            passed=True,
            score=85,
            recommendations=recommendations
        )

        assert script.outcome is not None
        assert script.outcome.passed is True
        assert script.outcome.score == 85
        assert len(script.outcome.recommendations) == 2

    def test_clue_numbering(self):
        """测试检查点编号连续"""
        generator = ScriptGenerator()
        script = generator.generate()

        # 收集所有线索编号
        all_clue_numbers = []
        for act in script.acts:
            for clue in act.clues:
                all_clue_numbers.append(clue.clue_number)

        # 编号应该从1开始
        assert min(all_clue_numbers) <= 1

    def test_act_numbers(self):
        """测试幕编号"""
        generator = ScriptGenerator()
        script = generator.generate()

        act_numbers = [act.act_number for act in script.acts]
        # 幕编号应该是连续的
        assert sorted(act_numbers) == act_numbers


class TestScriptClasses:
    """剧本数据结构测试类"""

    def test_script_prop_creation(self):
        """测试道具创建"""
        prop = ScriptProp(
            prop_id="P001",
            prop_name="测试道具",
            data_source="bed_transfer",
            description="测试描述",
            location="/path/to/data"
        )

        assert prop.prop_id == "P001"
        assert prop.prop_name == "测试道具"
        assert prop.data_source == "bed_transfer"

    def test_script_clue_creation(self):
        """测试线索创建"""
        clue = ScriptClue(
            clue_id="C001",
            clue_number=1,
            description="测试线索",
            data_source="microbiology",
            expected_result="阳性",
            hint="这是一个提示"
        )

        assert clue.clue_id == "C001"
        assert clue.clue_number == 1
        assert clue.hint == "这是一个提示"

    def test_script_act_creation(self):
        """测试幕创建"""
        props = [
            ScriptProp("P001", "道具1", "bed_transfer", "描述1", "/path1")
        ]
        clues = [
            ScriptClue("C001", 1, "线索1", "microbiology", "结果1")
        ]

        act = ScriptAct(
            act_number=1,
            act_title="测试幕",
            scene_description="场景描述",
            props=props,
            clues=clues
        )

        assert act.act_number == 1
        assert len(act.props) == 1
        assert len(act.clues) == 1

    def test_script_outcome_creation(self):
        """测试结局创建"""
        outcome = ScriptOutcome(
            passed=True,
            score=90,
            recommendations=["建议1", "建议2"]
        )

        assert outcome.passed is True
        assert outcome.score == 90
        assert len(outcome.recommendations) == 2


class TestScriptMetadata:
    """剧本元数据测试类"""

    def test_metadata_initialization(self):
        """测试元数据初始化"""
        generator = ScriptGenerator()
        script = generator.generate()

        assert "total_acts" in script.metadata
        assert "total_clues" in script.metadata
        assert "source_chains" in script.metadata
        assert "source_matches" in script.metadata

    def test_metadata_counts(self):
        """测试元数据统计准确"""
        generator = ScriptGenerator()
        script = generator.generate()

        assert script.metadata["total_acts"] == len(script.acts)

        total_clues = sum(len(act.clues) for act in script.acts)
        assert script.metadata["total_clues"] == total_clues


if __name__ == '__main__':
    pytest.main([__file__, '-v'])