"""微生物培养结果数据加载器单元测试"""
import pytest
from datetime import date, timedelta
from pathlib import Path
import tempfile
import csv

from data_loaders.microbiology_loader import (
    MicrobiologyLoader,
    CultureRecord,
    MicrobiologyLoaderResult,
    MicrobiologyValidationError,
    load_microbiology_data
)


@pytest.fixture
def sample_csv_file():
    """创建临时 CSV 文件用于测试"""
    content = """patient_id,department,specimen_type,culture_date,pathogen,resistance_genes
P001,呼吸内科,blood,2026-03-15,Staphylococcus aureus,MecA+
P002,心内科,urine,2026-03-16,Escherichia coli,
P003,消化内科,sputum,2026-03-17,Klebsiella pneumoniae,ESBL+
P004,神经内科,blood,2026-03-18,Staphylococcus aureus,MecA+
P005,内分泌科,wound,2026-03-19,Pseudomonas aeruginosa,"""

    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.csv', delete=False, encoding='utf-8'
    ) as f:
        f.write(content)
        return Path(f.name)


@pytest.fixture
def invalid_csv_file():
    """创建无效数据的临时 CSV 文件"""
    content = """patient_id,department,specimen_type,culture_date,pathogen,resistance_genes
,呼吸内科,blood,2026-03-15,Staphylococcus aureus,MecA+
P002,心内科,urine,invalid-date,Escherichia coli,
P003,消化内科,urine,2026-03-17,Klebsiella pneumoniae,ESBL+
INVALID,ICU,blood,2026-03-18,Staphylococcus aureus,MecA+"""

    with tempfile.NamedTemporaryFile(
        mode='w', suffix='.csv', delete=False, encoding='utf-8'
    ) as f:
        f.write(content)
        return Path(f.name)


class TestCultureRecord:
    """测试 CultureRecord 数据类"""

    def test_create_valid_record(self):
        """测试创建有效记录"""
        record = CultureRecord(
            patient_id="P001",
            department="呼吸内科",
            specimen_type="blood",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus",
            resistance_genes="MecA+"
        )
        assert record.patient_id == "P001"
        assert record.department == "呼吸内科"
        assert record.specimen_type == "blood"
        assert record.culture_date == date(2026, 3, 15)
        assert record.pathogen == "Staphylococcus aureus"
        assert record.resistance_genes == "MecA+"

    def test_record_strips_whitespace(self):
        """测试记录自动去除空白"""
        record = CultureRecord(
            patient_id="  P001  ",
            department="  呼吸内科  ",
            specimen_type="  blood  ",
            culture_date=date(2026, 3, 15),
            pathogen="  Staphylococcus aureus  ",
            resistance_genes="  MecA+  "
        )
        assert record.patient_id == "P001"
        assert record.department == "呼吸内科"
        assert record.specimen_type == "blood"
        assert record.pathogen == "Staphylococcus aureus"

    def test_record_to_dict(self):
        """测试记录转换为字典"""
        record = CultureRecord(
            patient_id="P001",
            department="呼吸内科",
            specimen_type="blood",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus",
            resistance_genes="MecA+"
        )
        d = record.to_dict()
        assert d["patient_id"] == "P001"
        assert d["culture_date"] == "2026-03-15"
        assert d["resistance_genes"] == "MecA+"


class TestMicrobiologyLoader:
    """测试 MicrobiologyLoader 数据加载器"""

    def test_load_valid_csv(self, sample_csv_file):
        """测试加载有效 CSV 文件"""
        loader = MicrobiologyLoader(sample_csv_file)
        result = loader.load()

        assert result.total_count == 5
        assert result.valid_count == 5
        assert result.invalid_count == 0
        assert len(result.records) == 5
        assert len(result.errors) == 0

    def test_load_invalid_csv(self, invalid_csv_file):
        """测试加载包含无效数据的 CSV 文件"""
        loader = MicrobiologyLoader(invalid_csv_file)
        result = loader.load()

        assert result.total_count == 4
        assert result.valid_count == 1  # 只有 P003 那行有效
        assert result.invalid_count == 3
        assert len(result.records) == 1
        assert len(result.errors) == 3

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件"""
        loader = MicrobiologyLoader("nonexistent.csv")
        with pytest.raises(FileNotFoundError):
            loader.load()

    def test_validate_valid_record(self):
        """测试验证有效记录"""
        loader = MicrobiologyLoader()
        record = CultureRecord(
            patient_id="P001",
            department="呼吸内科",
            specimen_type="blood",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus"
        )
        errors = loader.validate_record(record)
        assert len(errors) == 0

    def test_validate_empty_patient_id(self):
        """测试验证空 patient_id"""
        loader = MicrobiologyLoader()
        record = CultureRecord(
            patient_id="",
            department="呼吸内科",
            specimen_type="blood",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus"
        )
        errors = loader.validate_record(record)
        assert "patient_id 不能为空" in errors

    def test_validate_invalid_patient_id_format(self):
        """测试验证无效 patient_id 格式"""
        loader = MicrobiologyLoader()
        record = CultureRecord(
            patient_id="INVALID",
            department="呼吸内科",
            specimen_type="blood",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus"
        )
        errors = loader.validate_record(record)
        assert any("格式错误" in e for e in errors)

    def test_validate_invalid_specimen_type(self):
        """测试验证无效标本类型"""
        loader = MicrobiologyLoader()
        record = CultureRecord(
            patient_id="P001",
            department="呼吸内科",
            specimen_type="invalid_type",
            culture_date=date(2026, 3, 15),
            pathogen="Staphylococcus aureus"
        )
        errors = loader.validate_record(record)
        assert any("标本类型不支持" in e for e in errors)

    def test_get_by_patient(self, sample_csv_file):
        """测试按患者 ID 查询"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        records = loader.get_by_patient("P001")
        assert len(records) == 1
        assert records[0].pathogen == "Staphylococcus aureus"

    def test_get_by_department(self, sample_csv_file):
        """测试按科室查询"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        records = loader.get_by_department("呼吸内科")
        assert len(records) == 1
        assert records[0].patient_id == "P001"

    def test_get_by_pathogen(self, sample_csv_file):
        """测试按病原菌查询"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        records = loader.get_by_pathogen("Staphylococcus")
        assert len(records) == 2
        assert all("Staphylococcus" in r.pathogen for r in records)

    def test_get_by_date_range(self, sample_csv_file):
        """测试按日期范围查询"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        records = loader.get_by_date_range(
            date(2026, 3, 15),
            date(2026, 3, 17)
        )
        assert len(records) == 3

    def test_get_positive_cultures(self, sample_csv_file):
        """测试获取所有阳性培养结果"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        records = loader.get_positive_cultures()
        assert len(records) == 5

    def test_get_resistance_genes(self, sample_csv_file):
        """测试获取耐药基因列表"""
        loader = MicrobiologyLoader(sample_csv_file)
        loader.load()

        genes = loader.get_resistance_genes("P001")
        assert "MecA+" in genes

    def test_get_resistance_genes_multiple(self):
        """测试获取多个耐药基因"""
        loader = MicrobiologyLoader()
        loader.records = [
            CultureRecord(
                patient_id="P001",
                department="呼吸内科",
                specimen_type="blood",
                culture_date=date(2026, 3, 15),
                pathogen="Staphylococcus aureus",
                resistance_genes="MecA+,Kanamycin+"
            )
        ]

        genes = loader.get_resistance_genes("P001")
        assert len(genes) == 2
        assert "MecA+" in genes  # 大小写敏感


class TestLoadMicrobiologyData:
    """测试便捷加载函数"""

    def test_load_from_default_path(self):
        """测试从默认路径加载"""
        # 使用项目内的示例数据
        loader = MicrobiologyLoader()
        result = loader.load()

        assert result.total_count >= 80
        assert result.valid_count >= 80
        assert len(result.errors) == 0


class TestMicrobiologyLoaderResult:
    """测试加载结果类"""

    def test_result_len(self, sample_csv_file):
        """测试结果长度"""
        loader = MicrobiologyLoader(sample_csv_file)
        result = loader.load()

        assert len(result) == 5

    def test_result_iter(self, sample_csv_file):
        """测试结果迭代"""
        loader = MicrobiologyLoader(sample_csv_file)
        result = loader.load()

        count = 0
        for record in result:
            assert isinstance(record, CultureRecord)
            count += 1
        assert count == 5