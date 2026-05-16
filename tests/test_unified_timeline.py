"""测试统一时间线构建器"""
import pytest
from datetime import datetime
from data_loaders.unified_timeline_builder import (
    UnifiedTimelineBuilder,
    UnifiedPatientTimeline,
    UnifiedEvent,
    build_unified_timeline
)
from data_loaders.bed_transfer_loader import BedTransferRecord, TransferRecord
from data_loaders.antibiotic_loader import AntibioticOrder
from data_loaders.microbiology_loader import CultureRecord


class TestUnifiedEvent:
    def test_event_creation(self):
        event = UnifiedEvent(
            event_id="test_001",
            patient_id="P001",
            event_type="admission",
            event_date="2024-01-01",
            department="内科",
            details={"bed_id": "B101"},
            source="bed_transfer"
        )
        assert event.event_id == "test_001"
        assert event.patient_id == "P001"
        assert event.event_type == "admission"
        assert event.event_date == "2024-01-01"
        assert event.department == "内科"

    def test_event_to_dict(self):
        event = UnifiedEvent(
            event_id="test_001",
            patient_id="P001",
            event_type="culture_positive",
            event_date="2024-01-05",
            department="ICU",
            details={"pathogen": "MRSA", "specimen_type": "blood"},
            source="microbiology"
        )
        d = {
            "event_id": event.event_id,
            "patient_id": event.patient_id,
            "event_type": event.event_type,
            "event_date": event.event_date,
            "department": event.department,
            "details": event.details,
            "source": event.source
        }
        assert d["event_type"] == "culture_positive"
        assert d["details"]["pathogen"] == "MRSA"


class TestUnifiedPatientTimeline:
    def test_timeline_creation(self):
        timeline = UnifiedPatientTimeline(patient_id="P001")
        assert timeline.patient_id == "P001"
        assert len(timeline.events) == 0

    def test_add_event(self):
        timeline = UnifiedPatientTimeline(patient_id="P001")
        event = UnifiedEvent(
            event_id="e1",
            patient_id="P001",
            event_type="admission",
            event_date="2024-01-01",
            department="内科",
            details={},
            source="bed_transfer"
        )
        timeline.add_event(event)
        assert len(timeline.events) == 1

    def test_events_sorted_by_date(self):
        timeline = UnifiedPatientTimeline(patient_id="P001")
        event1 = UnifiedEvent("e1", "P001", "admission", "2024-01-01", "内科", {}, "bed")
        event2 = UnifiedEvent("e2", "P001", "culture_positive", "2024-01-05", "内科", {}, "micro")
        event3 = UnifiedEvent("e3", "P001", "discharge", "2024-01-10", "内科", {}, "bed")
        timeline.add_event(event3)
        timeline.add_event(event1)
        timeline.add_event(event2)
        assert timeline.events[0].event_date == "2024-01-01"
        assert timeline.events[1].event_date == "2024-01-05"
        assert timeline.events[2].event_date == "2024-01-10"

    def test_get_events_by_type(self):
        timeline = UnifiedPatientTimeline(patient_id="P001")
        timeline.add_event(UnifiedEvent("e1", "P001", "admission", "2024-01-01", "内科", {}, "bed"))
        timeline.add_event(UnifiedEvent("e2", "P001", "culture_positive", "2024-01-05", "内科", {}, "micro"))
        timeline.add_event(UnifiedEvent("e3", "P001", "culture_positive", "2024-01-07", "内科", {}, "micro"))
        cultures = timeline.get_events_by_type("culture_positive")
        assert len(cultures) == 2

    def test_get_events_in_window(self):
        timeline = UnifiedPatientTimeline(patient_id="P001")
        timeline.add_event(UnifiedEvent("e1", "P001", "admission", "2024-01-01", "内科", {}, "bed"))
        timeline.add_event(UnifiedEvent("e2", "P001", "culture_positive", "2024-01-05", "内科", {}, "micro"))
        timeline.add_event(UnifiedEvent("e3", "P001", "discharge", "2024-01-15", "内科", {}, "bed"))
        window_events = timeline.get_events_in_window("2024-01-01", "2024-01-10")
        assert len(window_events) == 2


class TestUnifiedTimelineBuilder:
    def test_build_empty(self):
        builder = UnifiedTimelineBuilder()
        timelines = builder.build()
        assert len(timelines) == 0

    def test_build_with_bed_transfer(self):
        records = [
            BedTransferRecord(
                patient_id="P001",
                department="内科",
                bed_id="B101",
                admission_date="2024-01-01",
                discharge_date="2024-01-10",
                transfer_records=[
                    TransferRecord("内科", "ICU", "2024-01-05")
                ]
            )
        ]
        builder = UnifiedTimelineBuilder(bed_transfer_records=records)
        timelines = builder.build()
        assert "P001" in timelines
        timeline = timelines["P001"]
        assert len(timeline.events) == 3  # admission, transfer, discharge

    def test_build_with_antibiotic(self):
        records = [
            BedTransferRecord(
                patient_id="P001",
                department="内科",
                bed_id="B101",
                admission_date="2024-01-01",
                discharge_date=None,
                transfer_records=[]
            )
        ]
        antibiotic_records = [
            AntibioticOrder(
                patient_id="P001",
                department="内科",
                drug_name="头孢",
                start_date="2024-01-02",
                end_date="2024-01-07",
                dosage="1g",
                route="iv"
            )
        ]
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=records,
            antibiotic_records=antibiotic_records
        )
        timelines = builder.build()
        assert "P001" in timelines
        events_by_type = {e.event_type for e in timelines["P001"].events}
        assert "antibiotic_start" in events_by_type
        assert "antibiotic_end" in events_by_type

    def test_build_with_culture(self):
        records = [
            BedTransferRecord(
                patient_id="P001",
                department="内科",
                bed_id="B101",
                admission_date="2024-01-01",
                discharge_date=None,
                transfer_records=[]
            )
        ]
        culture_records = [
            CultureRecord(
                patient_id="P001",
                department="内科",
                specimen_type="blood",
                culture_date="2024-01-05",
                pathogen="MRSA",
                resistance_genes="mecA"
            )
        ]
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=records,
            culture_records=culture_records
        )
        timelines = builder.build()
        assert "P001" in timelines
        events_by_type = {e.event_type for e in timelines["P001"].events}
        assert "culture_positive" in events_by_type

    def test_get_timeline(self):
        records = [BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, [])]
        builder = UnifiedTimelineBuilder(bed_transfer_records=records)
        builder.build()
        timeline = builder.get_timeline("P001")
        assert timeline is not None
        assert timeline.patient_id == "P001"

    def test_get_timeline_not_found(self):
        builder = UnifiedTimelineBuilder()
        builder.build()
        timeline = builder.get_timeline("NONEXISTENT")
        assert timeline is None

    def test_get_all_patient_ids(self):
        records = [
            BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, []),
            BedTransferRecord("P002", "外科", "B201", "2024-01-02", None, [])
        ]
        builder = UnifiedTimelineBuilder(bed_transfer_records=records)
        builder.build()
        patient_ids = builder.get_all_patient_ids()
        assert "P001" in patient_ids
        assert "P002" in patient_ids

    def test_get_timelines_with_culture_positive(self):
        records = [
            BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, []),
            BedTransferRecord("P002", "外科", "B201", "2024-01-02", None, [])
        ]
        culture_records = [
            CultureRecord("P001", "内科", "blood", "2024-01-05", "MRSA", "")
        ]
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=records,
            culture_records=culture_records
        )
        builder.build()
        result = builder.get_timelines_with_culture_positive()
        assert "P001" in result
        assert "P002" not in result

    def test_find_patients_by_department_and_date_range(self):
        records = [
            BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, []),
            BedTransferRecord("P002", "外科", "B201", "2024-01-02", None, []),
            BedTransferRecord("P003", "内科", "B301", "2024-01-10", None, [])
        ]
        builder = UnifiedTimelineBuilder(bed_transfer_records=records)
        builder.build()
        result = builder.find_patients_by_department_and_date_range("内科", "2024-01-01", "2024-01-05")
        assert "P001" in result
        assert "P003" not in result

    def test_get_department_sequence(self):
        records = [
            BedTransferRecord(
                "P001", "内科", "B101", "2024-01-01", None,
                [TransferRecord("内科", "ICU", "2024-01-03")]
            )
        ]
        builder = UnifiedTimelineBuilder(bed_transfer_records=records)
        builder.build()
        seq = builder.get_department_sequence("P001")
        assert seq == ["内科", "ICU"]

    def test_get_antibiotic_exposure_before_culture(self):
        records = [
            BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, [])
        ]
        antibiotic_records = [
            AntibioticOrder("P001", "内科", "头孢", "2024-01-02", "2024-01-07", "1g", "iv")
        ]
        culture_records = [
            CultureRecord("P001", "内科", "blood", "2024-01-10", "MRSA", "")
        ]
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=records,
            antibiotic_records=antibiotic_records,
            culture_records=culture_records
        )
        builder.build()
        exposure = builder.get_antibiotic_exposure_before_culture("P001", "2024-01-10", days_before=7)
        assert len(exposure) > 0

    def test_get_summary(self):
        records = [
            BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, []),
            BedTransferRecord("P002", "外科", "B201", "2024-01-02", None, [])
        ]
        culture_records = [
            CultureRecord("P001", "内科", "blood", "2024-01-05", "MRSA", "")
        ]
        builder = UnifiedTimelineBuilder(
            bed_transfer_records=records,
            culture_records=culture_records
        )
        builder.build()
        summary = builder.get_summary()
        assert summary["total_patients"] == 2
        assert summary["patients_with_culture_positive"] == 1
        assert summary["total_events"] > 0
        assert "admission" in summary["events_by_type"]
        assert "culture_positive" in summary["events_by_type"]


class TestBuildUnifiedTimeline:
    def test_convenience_function(self):
        records = [BedTransferRecord("P001", "内科", "B101", "2024-01-01", None, [])]
        timelines = build_unified_timeline(bed_records=records)
        assert "P001" in timelines

    def test_convenience_function_empty(self):
        timelines = build_unified_timeline()
        assert len(timelines) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])