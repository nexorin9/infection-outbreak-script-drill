"""剧本格式生成器 - 将暴发链检测结果转换为分幕剧本+道具清单格式"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime
from engine.rule_engine import RuleMatch, OutbreakRuleEngine
from simulation.outbreak_simulator import OutbreakChain


@dataclass
class ScriptProp:
    """道具（数据来源）"""
    prop_id: str
    prop_name: str
    data_source: str  # "bed_transfer" | "antibiotic" | "microbiology"
    description: str
    location: str  # 文件路径或位置


@dataclass
class ScriptClue:
    """线索（检查点）"""
    clue_id: str
    clue_number: int
    description: str
    data_source: str
    expected_result: str
    hint: Optional[str] = None


@dataclass
class ScriptAct:
    """幕（场景）"""
    act_number: int
    act_title: str
    scene_description: str
    props: List[ScriptProp] = field(default_factory=list)
    clues: List[ScriptClue] = field(default_factory=list)


@dataclass
class ScriptOutcome:
    """结局"""
    passed: bool
    score: int  # 0-100
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ScriptStructure:
    """剧本结构"""
    script_id: str
    script_title: str
    created_date: str
    department: str
    acts: List[ScriptAct] = field(default_factory=list)
    outcome: Optional[ScriptOutcome] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "script_id": self.script_id,
            "script_title": self.script_title,
            "created_date": self.created_date,
            "department": self.department,
            "acts": [
                {
                    "act_number": act.act_number,
                    "act_title": act.act_title,
                    "scene_description": act.scene_description,
                    "props": [
                        {
                            "prop_id": p.prop_id,
                            "prop_name": p.prop_name,
                            "data_source": p.data_source,
                            "description": p.description,
                            "location": p.location
                        }
                        for p in act.props
                    ],
                    "clues": [
                        {
                            "clue_id": c.clue_id,
                            "clue_number": c.clue_number,
                            "description": c.description,
                            "data_source": c.data_source,
                            "expected_result": c.expected_result,
                            "hint": c.hint
                        }
                        for c in act.clues
                    ]
                }
                for act in self.acts
            ],
            "outcome": {
                "passed": self.outcome.passed,
                "score": self.outcome.score,
                "recommendations": self.outcome.recommendations
            } if self.outcome else None,
            "metadata": self.metadata
        }


class ScriptGenerator:
    """剧本生成器"""

    def __init__(
        self,
        outbreak_chains: Optional[List[OutbreakChain]] = None,
        rule_matches: Optional[List[RuleMatch]] = None,
        rule_engine: Optional[OutbreakRuleEngine] = None
    ):
        self.outbreak_chains = outbreak_chains or []
        self.rule_matches = rule_matches or []
        self.rule_engine = rule_engine

    def generate(self, department: str = "通用科室") -> ScriptStructure:
        """生成剧本结构"""
        script_id = f"SCRIPT_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        script = ScriptStructure(
            script_id=script_id,
            script_title=f"院感暴发桌面推演剧本",
            created_date=datetime.now().strftime("%Y-%m-%d"),
            department=department,
            metadata={
                "total_acts": 0,
                "total_clues": 0,
                "source_chains": len(self.outbreak_chains),
                "source_matches": len(self.rule_matches)
            }
        )

        # 生成第一幕：背景介绍
        act1 = self._generate_background_act()
        script.acts.append(act1)

        # 生成第二幕：数据收集（道具展示）
        act2 = self._generate_data_collection_act()
        script.acts.append(act2)

        # 生成第三幕：暴发判定
        if self.rule_matches:
            act3 = self._generate_outbreak_determination_act()
            script.acts.append(act3)

        # 生成第四幕：链条追踪
        if self.outbreak_chains:
            act4 = self._generate_chain_tracing_act()
            script.acts.append(act4)

        # 生成第五幕：结局
        act5 = self._generate_conclusion_act()
        script.acts.append(act5)

        # 更新元数据
        script.metadata["total_acts"] = len(script.acts)
        script.metadata["total_clues"] = sum(len(act.clues) for act in script.acts)

        return script

    def _generate_background_act(self) -> ScriptAct:
        """生成背景介绍幕"""
        props = [
            ScriptProp(
                prop_id="P001",
                prop_name="科室患者清单",
                data_source="bed_transfer",
                description="近30天内科室患者入院/转科/出院记录",
                location="data/bed_transfer_sample.csv"
            ),
            ScriptProp(
                prop_id="P002",
                prop_name="抗菌药物使用清单",
                data_source="antibiotic",
                description="近期抗菌药物使用记录，含药品名称、剂量、途径",
                location="data/antibiotic_orders_sample.csv"
            ),
        ]

        clues = [
            ScriptClue(
                clue_id="C001",
                clue_number=1,
                description="查看科室近30天患者流转情况",
                data_source="bed_transfer",
                expected_result="了解患者入出院时间、科室分布",
                hint="重点关注转科记录和出院时间"
            ),
            ScriptClue(
                clue_id="C002",
                clue_number=2,
                description="查阅近期抗菌药物使用概况",
                data_source="antibiotic",
                expected_result="了解抗菌药物使用强度和种类",
                hint="关注广谱抗菌药物使用情况"
            ),
        ]

        return ScriptAct(
            act_number=1,
            act_title="第一幕：情况了解",
            scene_description="感控专员收到预警，需要了解科室近期患者情况和抗菌药物使用情况，以便进行初步分析。",
            props=props,
            clues=clues
        )

    def _generate_data_collection_act(self) -> ScriptAct:
        """生成数据收集幕"""
        props = [
            ScriptProp(
                prop_id="P003",
                prop_name="微生物培养结果",
                data_source="microbiology",
                description="所有阳性培养结果，含病原菌名称和培养日期",
                location="data/microbiology_culture_sample.csv"
            ),
            ScriptProp(
                prop_id="P004",
                prop_name="床位流转详情",
                data_source="bed_transfer",
                description="患者详细转科记录，包含转科时间、来源科室、目标科室",
                location="data/bed_transfer_sample.csv"
            ),
        ]

        clues = [
            ScriptClue(
                clue_id="C003",
                clue_number=3,
                description="识别所有阳性培养病例",
                data_source="microbiology",
                expected_result="列出所有阳性培养患者及病原菌",
                hint="注意同病原菌的聚集性"
            ),
            ScriptClue(
                clue_id="C004",
                clue_number=4,
                description="追踪阳性病例的床位流转路径",
                data_source="bed_transfer",
                expected_result="还原患者的转科路径和时间线",
                hint="关注转科时间与培养阳性时间的关系"
            ),
        ]

        return ScriptAct(
            act_number=2,
            act_title="第二幕：数据收集",
            scene_description="收集并整理所有相关数据，进行初步筛选和分类。",
            props=props,
            clues=clues
        )

    def _generate_outbreak_determination_act(self) -> ScriptAct:
        """生成暴发判定幕"""
        props = []
        clue_descriptions = []
        for match in self.rule_matches[:3]:  # 最多取前3条规则
            props.append(ScriptProp(
                prop_id=f"P_OUTBREAK_{match.rule_id}",
                prop_name=f"规则：{match.rule_name}",
                data_source="rule_engine",
                description=f"严重程度：{match.severity}，匹配病例数：{len(match.matched_patients)}",
                location="rules_schema.yaml"
            ))
            clue_descriptions.append(f"应用规则 {match.rule_id}：{match.rule_name}")

        clues = [
            ScriptClue(
                clue_id="C005",
                clue_number=5,
                description="根据院感暴发判定标准进行判断",
                data_source="rule_engine",
                expected_result="确定是否达到暴发标准",
                hint="参考《医院感染暴发报告及处置管理规范》"
            ),
            ScriptClue(
                clue_id="C006",
                clue_number=6,
                description="识别暴发相关的关键病例",
                data_source="rule_engine",
                expected_result="锁定疑似指示病例",
                hint="关注首发病例和聚集性"
            ),
        ]

        return ScriptAct(
            act_number=3,
            act_title="第三幕：暴发判定",
            scene_description="根据院感暴发判定标准，判断是否构成暴发。",
            props=props,
            clues=clues
        )

    def _generate_chain_tracing_act(self) -> ScriptAct:
        """生成链条追踪幕"""
        props = [
            ScriptProp(
                prop_id="P005",
                prop_name="传播链条分析",
                data_source="simulation",
                description="基于SimPy仿真的传播链条假设",
                location="simulation/outbreak_simulator.py"
            ),
        ]

        clues = []
        for i, chain in enumerate(self.outbreak_chains[:3]):  # 最多取前3条链
            clues.append(ScriptClue(
                clue_id=f"C_TRACE_{i+1}",
                clue_number=7 + i,
                description=f"分析传播链条 #{i+1}",
                data_source="simulation",
                expected_result=f"传播链：{' -> '.join(chain.patient_ids[:5])}..." if len(chain.patient_ids) > 5 else f"传播链：{' -> '.join(chain.patient_ids)}",
                hint="关注时间顺序和空间聚集性"
            ))

        return ScriptAct(
            act_number=4,
            act_title="第四幕：链条追踪",
            scene_description="基于仿真结果，分析可能的传播链条。",
            props=props,
            clues=clues
        )

    def _generate_conclusion_act(self) -> ScriptAct:
        """生成结局幕"""
        return ScriptAct(
            act_number=5,
            act_title="第五幕：总结与建议",
            scene_description="汇总分析结果，给出控制措施建议。",
            props=[],
            clues=[
                ScriptClue(
                    clue_id="C_LAST",
                    clue_number=99,
                    description="完成推演并记录结果",
                    data_source="manual",
                    expected_result="填写检查点记录表",
                    hint="对照剧本要求逐项检查"
                ),
            ]
        )

    def set_outcome(self, script: ScriptStructure, passed: bool, score: int, recommendations: List[str]) -> ScriptStructure:
        """设置结局"""
        script.outcome = ScriptOutcome(
            passed=passed,
            score=score,
            recommendations=recommendations
        )
        return script


def generate_script(
    outbreak_chains: Optional[List[OutbreakChain]] = None,
    rule_matches: Optional[List[RuleMatch]] = None,
    department: str = "通用科室"
) -> ScriptStructure:
    """便捷函数：生成剧本"""
    generator = ScriptGenerator(
        outbreak_chains=outbreak_chains,
        rule_matches=rule_matches
    )
    return generator.generate(department=department)


if __name__ == '__main__':
    # 测试
    script = generate_script(department="呼吸内科")
    print(f"生成剧本：{script.script_title}")
    print(f"幕数：{len(script.acts)}")
    for act in script.acts:
        print(f"\n{act.act_title}")
        print(f"  线索数：{len(act.clues)}")
        print(f"  道具数：{len(act.props)}")