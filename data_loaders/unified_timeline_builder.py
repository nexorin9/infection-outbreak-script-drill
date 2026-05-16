"""多源数据关联引擎 - 将床位流转、抗菌药物、微生物培养三源数据按 patient_id 和时间窗口关联"""
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from data_loaders.bed_transfer_loader import BedTransferRecord
from data_loaders.antibiotic_loader import AntibioticOrder
from data_loaders.microbiology_loader import CultureRecord


@dataclass
class UnifiedEvent:
    """统一事件记录（可以是入院、转科、出院、用药、阳性培养等）"""
    event_id: str
    patient_id: str
    event_type: str  # "admission" | "transfer" | "discharge" | "antibiotic_start" | "antibiotic_end" | "culture_positive"
    event_date: str  # YYYY-MM-DD
    department: str
    details: Dict[str, Any] = field(default_factory=dict)
    source: str = ""  # "bed_transfer" | "antibiotic" | "microbiology"


@dataclass
class UnifiedPatientTimeline:
    """统一患者时间线"""
    patient_id: str
    events: List[UnifiedEvent] = field(default_factory=list)

    def add_event(self, event: UnifiedEvent):
        self.events.append(event)
        self.events.sort(key=lambda e: e.event_date)

    def get_events_by_type(self, event_type: str) -> List[UnifiedEvent]:
        return [e for e in self.events if e.event_type == event_type]

    def get_events_in_window(self, start_date: str, end_date: str) -> List[UnifiedEvent]:
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        return [
            e for e in self.events
            if start <= datetime.strptime(e.event_date, "%Y-%m-%d") <= end
        ]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "events": [
                {
                    "event_id": e.event_id,
                    "patient_id": e.patient_id,
                    "event_type": e.event_type,
                    "event_date": e.event_date,
                    "department": e.department,
                    "details": e.details,
                    "source": e.source
                }
                for e in self.events
            ]
        }


class UnifiedTimelineBuilder:
    """多源数据关联引擎"""

    def __init__(
        self,
        bed_transfer_records: Optional[List[BedTransferRecord]] = None,
        antibiotic_records: Optional[List[AntibioticOrder]] = None,
        culture_records: Optional[List[CultureRecord]] = None,
        time_window_tolerance_days: int = 1
    ):
        self.bed_transfer_records = bed_transfer_records or []
        self.antibiotic_records = antibiotic_records or []
        self.culture_records = culture_records or []
        self.time_window_tolerance = timedelta(days=time_window_tolerance_days)
        self.timelines: Dict[str, UnifiedPatientTimeline] = {}

    def build(self) -> Dict[str, UnifiedPatientTimeline]:
        """构建所有患者的时间线"""
        self.timelines = {}

        # 处理床位流转记录
        for record in self.bed_transfer_records:
            if record.patient_id not in self.timelines:
                self.timelines[record.patient_id] = UnifiedPatientTimeline(
                    patient_id=record.patient_id
                )
            timeline = self.timelines[record.patient_id]

            # 入院事件
            timeline.add_event(UnifiedEvent(
                event_id=f"bt_admission_{record.patient_id}_{record.admission_date}",
                patient_id=record.patient_id,
                event_type="admission",
                event_date=record.admission_date,
                department=record.department,
                details={"bed_id": record.bed_id},
                source="bed_transfer"
            ))

            # 转科记录
            for transfer in record.transfer_records:
                timeline.add_event(UnifiedEvent(
                    event_id=f"bt_transfer_{record.patient_id}_{transfer.transfer_date}",
                    patient_id=record.patient_id,
                    event_type="transfer",
                    event_date=transfer.transfer_date,
                    department=transfer.to_dept,
                    details={
                        "from_dept": transfer.from_dept,
                        "to_dept": transfer.to_dept,
                        "reason": transfer.reason
                    },
                    source="bed_transfer"
                ))

            # 出院记录（如果有）
            if record.discharge_date:
                timeline.add_event(UnifiedEvent(
                    event_id=f"bt_discharge_{record.patient_id}_{record.discharge_date}",
                    patient_id=record.patient_id,
                    event_type="discharge",
                    event_date=record.discharge_date,
                    department=record.department,
                    details={},
                    source="bed_transfer"
                ))

        # 处理抗菌药物记录
        for record in self.antibiotic_records:
            if record.patient_id not in self.timelines:
                self.timelines[record.patient_id] = UnifiedPatientTimeline(
                    patient_id=record.patient_id
                )
            timeline = self.timelines[record.patient_id]

            # 用药开始
            start_date_str = record.start_date.strftime("%Y-%m-%d") if hasattr(record.start_date, 'strftime') else str(record.start_date)
            timeline.add_event(UnifiedEvent(
                event_id=f"ab_start_{record.patient_id}_{start_date_str}_{record.drug_name}",
                patient_id=record.patient_id,
                event_type="antibiotic_start",
                event_date=start_date_str,
                department=record.department,
                details={
                    "drug_name": record.drug_name,
                    "dosage": record.dosage,
                    "route": record.route
                },
                source="antibiotic"
            ))

            # 用药结束
            if record.end_date:
                end_date_str = record.end_date.strftime("%Y-%m-%d") if hasattr(record.end_date, 'strftime') else str(record.end_date)
                timeline.add_event(UnifiedEvent(
                    event_id=f"ab_end_{record.patient_id}_{end_date_str}_{record.drug_name}",
                    patient_id=record.patient_id,
                    event_type="antibiotic_end",
                    event_date=end_date_str,
                    department=record.department,
                    details={
                        "drug_name": record.drug_name,
                        "dosage": record.dosage,
                        "route": record.route
                    },
                    source="antibiotic"
                ))

        # 处理微生物培养记录
        for record in self.culture_records:
            if record.patient_id not in self.timelines:
                self.timelines[record.patient_id] = UnifiedPatientTimeline(
                    patient_id=record.patient_id
                )
            timeline = self.timelines[record.patient_id]

            # 阳性培养
            culture_date_str = record.culture_date.strftime("%Y-%m-%d") if hasattr(record.culture_date, 'strftime') else str(record.culture_date)
            timeline.add_event(UnifiedEvent(
                event_id=f"mc_positive_{record.patient_id}_{culture_date_str}_{record.pathogen}",
                patient_id=record.patient_id,
                event_type="culture_positive",
                event_date=culture_date_str,
                department=record.department,
                details={
                    "specimen_type": record.specimen_type,
                    "pathogen": record.pathogen,
                    "resistance_genes": record.resistance_genes
                },
                source="microbiology"
            ))

        return self.timelines

    def get_timeline(self, patient_id: str) -> Optional[UnifiedPatientTimeline]:
        """获取指定患者的时间线"""
        return self.timelines.get(patient_id)

    def get_all_patient_ids(self) -> List[str]:
        """获取所有有数据的患者 ID"""
        return list(self.timelines.keys())

    def get_timelines_with_culture_positive(self) -> Dict[str, UnifiedPatientTimeline]:
        """获取有阳性培养记录的患者时间线"""
        result = {}
        for pid, timeline in self.timelines.items():
            if timeline.get_events_by_type("culture_positive"):
                result[pid] = timeline
        return result

    def find_patients_by_department_and_date_range(
        self,
        department: str,
        start_date: str,
        end_date: str
    ) -> List[str]:
        """按科室和时间范围查找患者 ID"""
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        result = set()

        for pid, timeline in self.timelines.items():
            for event in timeline.events:
                if event.department == department:
                    try:
                        event_date = datetime.strptime(event.event_date, "%Y-%m-%d")
                        if start <= event_date <= end:
                            result.add(pid)
                            break
                    except ValueError:
                        continue

        return list(result)

    def get_cross_source_events(
        self,
        patient_id: str,
        event_type: str
    ) -> List[UnifiedEvent]:
        """获取患者在所有来源中的特定类型事件"""
        timeline = self.timelines.get(patient_id)
        if not timeline:
            return []
        return timeline.get_events_by_type(event_type)

    def get_department_sequence(self, patient_id: str) -> List[str]:
        """获取患者的科室流转顺序"""
        timeline = self.timelines.get(patient_id)
        if not timeline:
            return []

        # 按时间排序的事件
        events = sorted(timeline.events, key=lambda e: e.event_date)
        departments = []

        for event in events:
            if event.event_type in ("admission", "transfer") and event.department:
                if not departments or departments[-1] != event.department:
                    departments.append(event.department)

        return departments

    def get_antibiotic_exposure_before_culture(
        self,
        patient_id: str,
        culture_date: str,
        days_before: int = 7
    ) -> List[UnifiedEvent]:
        """查找培养阳性前指定天数内的抗生素暴露"""
        timeline = self.timelines.get(patient_id)
        if not timeline:
            return []

        cutoff_date = datetime.strptime(culture_date, "%Y-%m-%d") - timedelta(days=days_before)
        cutoff_str = cutoff_date.strftime("%Y-%m-%d")

        events = timeline.get_events_in_window(cutoff_str, culture_date)
        return [e for e in events if e.event_type in ("antibiotic_start", "antibiotic_end")]

    def to_dict(self) -> Dict[str, Any]:
        """导出所有时间线为字典"""
        return {
            pid: timeline.to_dict()
            for pid, timeline in self.timelines.items()
        }

    def get_summary(self) -> Dict[str, Any]:
        """获取统计摘要"""
        total_patients = len(self.timelines)
        patients_with_culture = len(self.get_timelines_with_culture_positive())
        total_events = sum(len(t.events) for t in self.timelines.values())

        event_types = {}
        for timeline in self.timelines.values():
            for event in timeline.events:
                event_types[event.event_type] = event_types.get(event.event_type, 0) + 1

        return {
            "total_patients": total_patients,
            "patients_with_culture_positive": patients_with_culture,
            "total_events": total_events,
            "events_by_type": event_types
        }


def build_unified_timeline(
    bed_records: Optional[List[BedTransferRecord]] = None,
    antibiotic_records: Optional[List[AntibioticOrder]] = None,
    culture_records: Optional[List[CultureRecord]] = None,
    time_window_tolerance_days: int = 1
) -> Dict[str, UnifiedPatientTimeline]:
    """便捷函数：构建统一时间线"""
    builder = UnifiedTimelineBuilder(
        bed_transfer_records=bed_records,
        antibiotic_records=antibiotic_records,
        culture_records=culture_records,
        time_window_tolerance_days=time_window_tolerance_days
    )
    return builder.build()