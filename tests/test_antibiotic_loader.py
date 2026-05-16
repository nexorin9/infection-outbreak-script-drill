"""抗菌药物医嘱数据加载器单元测试"""

import pytest
import sys
from pathlib import Path
from datetime import datetime

# 将项目根目录添加到 path
sys.path.insert(0, str(Path(__file__).parent.parent))

from data_loaders.antibiotic_loader import (
    AntibioticLoader,
    AntibioticOrder,
    AntibioticLoaderResult,
    load_antibiotic_data,
)


class TestAntibioticOrder:
    """测试 AntibioticOrder 数据类"""

    def test_to_dict(self):
        order = AntibioticOrder(
            patient_id="P001",
            department="呼吸内科",
            drug_name="阿莫西林克拉维酸钾",
            start_date=datetime(2026, 5, 1),
            end_date=datetime(2026, 5, 5),
            dosage="1.2g",
            route="q8h",
        )
        result = order.to_dict()
        assert result["patient_id"] == "P001"
        assert result["department"] == "呼吸内科"
        assert result["drug_name"] == "阿莫西林克拉维酸钾"
        assert result["start_date"] == "2026-05-01"
        assert result["end_date"] == "2026-05-05"
        assert result["dosage"] == "1.2g"
        assert result["route"] == "q8h"


class TestAntibioticLoader:
    """测试 AntibioticLoader 加载器"""

    @pytest.fixture
    def valid_csv(self, tmp_path):
        """有效的测试 CSV 文件"""
        csv_file = tmp_path / "antibiotic_orders.csv"
        content = (
            "patient_id,department,drug_name,start_date,end_date,dosage,route\n"
            "P001,呼吸内科,阿莫西林克拉维酸钾,2026-05-01,2026-05-05,1.2g,q8h\n"
            "P002,心内科,Amoxicillin,2026-05-02,2026-05-06,1.5g,q12h\n"
        )
        csv_file.write_bytes(content.encode("utf-8"))
        return str(csv_file)

    @pytest.fixture
    def invalid_csv(self, tmp_path):
        """无效的测试 CSV 文件（缺少必填字段）"""
        csv_file = tmp_path / "invalid.csv"
        content = (
            "patient_id,drug_name,start_date\n"
            "P001,阿莫西林克拉维酸钾,2026-05-01\n"
        )
        csv_file.write_bytes(content.encode("utf-8"))
        return str(csv_file)

    @pytest.fixture
    def bad_dates_csv(self, tmp_path):
        """日期错误的 CSV 文件"""
        csv_file = tmp_path / "bad_dates.csv"
        content = (
            "patient_id,department,drug_name,start_date,end_date,dosage,route\n"
            "P001,呼吸内科,阿莫西林克拉维酸钾,2026-05-05,2026-05-01,1.2g,q8h\n"
        )
        csv_file.write_bytes(content.encode("utf-8"))
        return str(csv_file)

    def test_load_valid_data(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        result = loader.load()
        assert result.total_loaded == 2
        assert result.total_errors == 0
        assert len(result.records) == 2
        assert result.records[0].patient_id == "P001"
        assert result.records[0].drug_name == "阿莫西林克拉维酸钾"
        assert result.records[1].patient_id == "P002"

    def test_load_file_not_found(self, tmp_path):
        loader = AntibioticLoader(str(tmp_path / "nonexistent.csv"))
        result = loader.load()
        assert result.total_loaded == 0
        assert result.total_errors == 1
        assert "文件不存在" in result.errors[0]

    def test_load_missing_fields(self, invalid_csv):
        loader = AntibioticLoader(invalid_csv)
        result = loader.load()
        assert result.total_errors > 0

    def test_load_bad_dates(self, bad_dates_csv):
        loader = AntibioticLoader(bad_dates_csv)
        result = loader.load()
        assert result.total_errors > 0
        assert any("早于" in err for err in result.errors)

    def test_get_records(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        records = loader.get_records()
        assert len(records) == 2

    def test_get_patient_orders(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_patient_orders("P001")
        assert len(orders) == 1
        assert orders[0].drug_name == "阿莫西林克拉维酸钾"

    def test_get_patient_orders_not_found(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_patient_orders("P999")
        assert len(orders) == 0

    def test_get_department_orders(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_department_orders("呼吸内科")
        assert len(orders) == 1
        assert orders[0].patient_id == "P001"

    def test_get_drug_usage(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_drug_usage("阿莫西林")
        assert len(orders) == 1

    def test_get_drug_usage_case_insensitive(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_drug_usage("amoxicillin")
        assert len(orders) == 1

    def test_get_date_range_orders(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        orders = loader.get_date_range_orders(
            start_date=datetime(2026, 5, 2),
            end_date=datetime(2026, 5, 6),
        )
        assert len(orders) == 1
        assert orders[0].patient_id == "P002"

    def test_get_unique_drugs(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        drugs = loader.get_unique_drugs()
        assert len(drugs) == 2
        assert "阿莫西林克拉维酸钾" in drugs
        assert "Amoxicillin" in drugs

    def test_get_unique_departments(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        depts = loader.get_unique_departments()
        assert len(depts) == 2
        assert "呼吸内科" in depts
        assert "心内科" in depts

    def test_get_patient_ids(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        ids = loader.get_patient_ids()
        assert len(ids) == 2
        assert "P001" in ids
        assert "P002" in ids

    def test_get_statistics(self, valid_csv):
        loader = AntibioticLoader(valid_csv)
        loader.load()
        stats = loader.get_statistics()
        assert stats["total_orders"] == 2
        assert stats["unique_patients"] == 2
        assert stats["unique_drugs"] == 2
        assert stats["unique_departments"] == 2
        assert stats["errors"] == 0

    def test_load_antibiotic_data_function(self, valid_csv):
        """测试便捷函数"""
        result = load_antibiotic_data(valid_csv)
        assert isinstance(result, AntibioticLoaderResult)
        assert result.total_loaded == 2


class TestAntibioticLoaderEdgeCases:
    """边界情况测试"""

    def test_empty_csv(self, tmp_path):
        """空 CSV 文件"""
        csv_file = tmp_path / "empty.csv"
        content = "patient_id,department,drug_name,start_date,end_date,dosage,route\n"
        csv_file.write_bytes(content.encode("utf-8"))
        loader = AntibioticLoader(str(csv_file))
        result = loader.load()
        assert result.total_loaded == 0
        assert result.total_errors == 0

    def test_whitespace_handling(self, tmp_path):
        """空白字符处理"""
        csv_file = tmp_path / "whitespace.csv"
        content = (
            "patient_id,department,drug_name,start_date,end_date,dosage,route\n"
            " P001 , 呼吸内科 , 阿莫西林克拉维酸钾 ,2026-05-01,2026-05-05,1.2g,q8h\n"
        )
        csv_file.write_bytes(content.encode("utf-8"))
        loader = AntibioticLoader(str(csv_file))
        result = loader.load()
        assert result.total_loaded == 1
        assert result.records[0].patient_id == "P001"
        assert result.records[0].department == "呼吸内科"

    def test_same_day_order(self, tmp_path):
        """同日开始和结束的医嘱"""
        csv_file = tmp_path / "same_day.csv"
        content = (
            "patient_id,department,drug_name,start_date,end_date,dosage,route\n"
            "P001,呼吸内科,阿莫西林克拉维酸钾,2026-05-01,2026-05-01,1.2g,q8h\n"
        )
        csv_file.write_bytes(content.encode("utf-8"))
        loader = AntibioticLoader(str(csv_file))
        result = loader.load()
        assert result.total_loaded == 1
        assert result.records[0].start_date == result.records[0].end_date