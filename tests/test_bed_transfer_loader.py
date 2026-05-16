"""测试床位流转数据加载器"""
import pytest
import json
from pathlib import Path
import sys
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from data_loaders.bed_transfer_loader import (
    BedTransferLoader,
    BedTransferRecord,
    TransferRecord,
    BedTransferValidationError,
    parse_transfer_records,
    validate_date,
    load_bed_transfer_data
)


class TestParseTransferRecords:
    """测试转科记录解析"""

    def test_parse_valid_json(self):
        json_str = '[{"from_dept":"急诊","to_dept":"内科","transfer_date":"2026-04-01","reason":"住院"}]'
        records = parse_transfer_records(json_str)
        assert len(records) == 1
        assert records[0].from_dept == "急诊"
        assert records[0].to_dept == "内科"
        assert records[0].transfer_date == "2026-04-01"
        assert records[0].reason == "住院"

    def test_parse_empty_string(self):
        records = parse_transfer_records("")
        assert len(records) == 0

    def test_parse_invalid_json(self):
        records = parse_transfer_records("not valid json")
        assert len(records) == 0

    def test_parse_multiple_records(self):
        json_str = '[{"from_dept":"A","to_dept":"B","transfer_date":"2026-04-01"},{"from_dept":"B","to_dept":"C","transfer_date":"2026-04-05"}]'
        records = parse_transfer_records(json_str)
        assert len(records) == 2


class TestValidateDate:
    """测试日期验证"""

    def test_valid_date(self):
        assert validate_date("2026-04-01") == "2026-04-01"

    def test_empty_date(self):
        assert validate_date("") == ""

    def test_invalid_format(self):
        with pytest.raises(BedTransferValidationError):
            validate_date("04-01-2026", "test_date")


class TestBedTransferLoader:
    """测试床位流转数据加载器"""

    @pytest.fixture
    def sample_csv_path(self, tmp_path):
        """创建临时 CSV 文件"""
        csv_content = """patient_id,department,bed_id,admission_date,discharge_date,transfer_records
P001,内科-消化内科,bed_101,2026-04-01,2026-04-15,"[{""from_dept"":""急诊"",""to_dept"":""内科-消化内科"",""transfer_date"":""2026-04-01""}]"
P002,内科-呼吸内科,bed_102,2026-04-02,2026-04-20,"[{""from_dept"":""门诊"",""to_dept"":""内科-呼吸内科"",""transfer_date"":""2026-04-02""}]"
P003,外科-普外科,bed_201,2026-04-03,2026-04-18,"[{""from_dept"":""外科-普外科"",""to_dept"":""外科-骨科"",""transfer_date"":""2026-04-10""}]"
"""
        csv_file = tmp_path / "test_bed_transfer.csv"
        csv_file.write_text(csv_content, encoding="utf-8")
        return str(csv_file)

    def test_load_from_csv(self, sample_csv_path):
        loader = BedTransferLoader()
        records = loader.load_from_csv(sample_csv_path)
        assert len(records) == 3
        assert records[0].patient_id == "P001"
        assert records[0].department == "内科-消化内科"
        assert records[0].bed_id == "bed_101"
        assert len(records[0].transfer_records) == 1

    def test_load_missing_file(self):
        loader = BedTransferLoader()
        with pytest.raises(FileNotFoundError):
            loader.load_from_csv("nonexistent.csv")

    def test_get_patient_ids(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        patient_ids = loader.get_patient_ids()
        assert "P001" in patient_ids
        assert "P002" in patient_ids
        assert "P003" in patient_ids

    def test_get_by_patient_id(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        records = loader.get_by_patient_id("P001")
        assert len(records) == 1
        assert records[0].patient_id == "P001"

    def test_get_by_department(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        records = loader.get_by_department("内科-消化内科")
        assert len(records) == 1
        assert records[0].patient_id == "P001"

    def test_get_summary(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        summary = loader.get_summary()
        assert summary["total_records"] == 3
        assert summary["total_patients"] == 3
        assert summary["total_departments"] == 3
        assert summary["total_transfers"] == 3

    def test_get_all_departments(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        depts = loader.get_all_departments()
        assert "内科-消化内科" in depts
        assert "内科-呼吸内科" in depts
        assert "外科-普外科" in depts

    def test_to_dict_list(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        dict_list = loader.to_dict_list()
        assert len(dict_list) == 3
        assert dict_list[0]["patient_id"] == "P001"

    def test_get_by_time_range(self, sample_csv_path):
        loader = BedTransferLoader()
        loader.load_from_csv(sample_csv_path)
        records = loader.get_by_time_range("2026-04-01", "2026-04-02")
        assert len(records) == 2

    def test_load_bed_transfer_data_function(self, sample_csv_path):
        """测试便捷函数"""
        records = load_bed_transfer_data(sample_csv_path)
        assert len(records) == 3


class TestBedTransferRecord:
    """测试 BedTransferRecord 数据类"""

    def test_to_dict(self):
        record = BedTransferRecord(
            patient_id="P001",
            department="内科",
            bed_id="bed_101",
            admission_date="2026-04-01",
            discharge_date="2026-04-15",
            transfer_records=[
                TransferRecord(
                    from_dept="急诊",
                    to_dept="内科",
                    transfer_date="2026-04-01",
                    reason="住院"
                )
            ]
        )
        d = record.to_dict()
        assert d["patient_id"] == "P001"
        assert d["department"] == "内科"
        assert len(d["transfer_records"]) == 1
        assert d["transfer_records"][0]["from_dept"] == "急诊"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])