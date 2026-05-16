"""微生物培养结果数据加载器"""
import csv
from dataclasses import dataclass, field
from datetime import date
from typing import Optional
from pathlib import Path


class MicrobiologyValidationError(Exception):
    """微生物数据验证错误"""
    pass


@dataclass
class CultureRecord:
    """培养记录"""
    patient_id: str
    department: str
    specimen_type: str
    culture_date: date
    pathogen: str
    resistance_genes: str = ""

    def __post_init__(self):
        # 清理字段中的空格
        self.patient_id = self.patient_id.strip()
        self.department = self.department.strip()
        self.specimen_type = self.specimen_type.strip()
        self.pathogen = self.pathogen.strip()
        self.resistance_genes = self.resistance_genes.strip() if self.resistance_genes else ""

    def to_dict(self) -> dict:
        return {
            "patient_id": self.patient_id,
            "department": self.department,
            "specimen_type": self.specimen_type,
            "culture_date": self.culture_date.isoformat() if isinstance(self.culture_date, date) else str(self.culture_date),
            "pathogen": self.pathogen,
            "resistance_genes": self.resistance_genes
        }


@dataclass
class MicrobiologyLoaderResult:
    """加载结果"""
    records: list[CultureRecord]
    total_count: int
    valid_count: int
    invalid_count: int
    errors: list[str] = field(default_factory=list)

    def __len__(self):
        return len(self.records)

    def __iter__(self):
        return iter(self.records)


class MicrobiologyLoader:
    """微生物培养结果数据加载器"""

    VALID_SPECIMEN_TYPES = {
        "blood", "urine", "sputum", "wound", "catheter",
        "cerebrospinal_fluid", "pleural_fluid", "ascites",
        "bile", "pus", "tissue"
    }

    def __init__(self, csv_path: str | Path | None = None):
        self.csv_path = csv_path or self._get_default_path()
        self.records: list[CultureRecord] = []
        self.errors: list[str] = []

    def _get_default_path(self) -> Path:
        return Path(__file__).parent.parent / "data" / "microbiology_culture_sample.csv"

    def validate_record(self, record: CultureRecord) -> list[str]:
        """验证单条记录，返回错误列表"""
        errors = []

        if not record.patient_id:
            errors.append("patient_id 不能为空")
        elif not record.patient_id.startswith("P"):
            errors.append(f"patient_id 格式错误: {record.patient_id}")

        if not record.department:
            errors.append("department 不能为空")

        if not record.specimen_type:
            errors.append("specimen_type 不能为空")
        elif record.specimen_type.lower() not in self.VALID_SPECIMEN_TYPES:
            errors.append(f"标本类型不支持: {record.specimen_type}")

        if not record.culture_date:
            errors.append("culture_date 不能为空")

        if not record.pathogen:
            errors.append("pathogen 不能为空")

        return errors

    def parse_date(self, date_str: str) -> date | None:
        """解析日期字符串"""
        date_str = date_str.strip()
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"):
            try:
                return date.fromisoformat(date_str.replace("/", "-").replace(".", "-"))
            except ValueError:
                continue
        return None

    def load(self, csv_path: str | Path | None = None) -> MicrobiologyLoaderResult:
        """加载CSV数据"""
        path = csv_path or self.csv_path
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"文件不存在: {path}")

        records = []
        invalid_count = 0
        errors = []

        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                try:
                    culture_date = self.parse_date(row["culture_date"])
                    if not culture_date:
                        errors.append(f"行 {row_num}: 日期格式错误: {row['culture_date']}")
                        invalid_count += 1
                        continue

                    record = CultureRecord(
                        patient_id=row["patient_id"],
                        department=row["department"],
                        specimen_type=row["specimen_type"],
                        culture_date=culture_date,
                        pathogen=row["pathogen"],
                        resistance_genes=row.get("resistance_genes", "")
                    )

                    record_errors = self.validate_record(record)
                    if record_errors:
                        for err in record_errors:
                            errors.append(f"行 {row_num}: {err}")
                        invalid_count += 1
                        continue

                    records.append(record)

                except Exception as e:
                    errors.append(f"行 {row_num}: 解析错误: {str(e)}")
                    invalid_count += 1

        self.records = records
        self.errors = errors

        return MicrobiologyLoaderResult(
            records=records,
            total_count=len(records) + invalid_count,
            valid_count=len(records),
            invalid_count=invalid_count,
            errors=errors
        )

    def get_by_patient(self, patient_id: str) -> list[CultureRecord]:
        """获取指定患者的所有培养记录"""
        return [r for r in self.records if r.patient_id == patient_id]

    def get_by_department(self, department: str) -> list[CultureRecord]:
        """获取指定科室的所有培养记录"""
        return [r for r in self.records if r.department == department]

    def get_by_pathogen(self, pathogen: str) -> list[CultureRecord]:
        """获取指定病原菌的所有培养记录"""
        return [r for r in self.records if pathogen.lower() in r.pathogen.lower()]

    def get_by_date_range(self, start_date: date, end_date: date) -> list[CultureRecord]:
        """获取日期范围内的培养记录"""
        return [
            r for r in self.records
            if start_date <= r.culture_date <= end_date
        ]

    def get_positive_cultures(self) -> list[CultureRecord]:
        """获取所有阳性培养结果"""
        return [r for r in self.records if r.pathogen]

    def get_resistance_genes(self, patient_id: str) -> list[str]:
        """获取指定患者的耐药基因列表"""
        records = self.get_by_patient(patient_id)
        genes = []
        for record in records:
            if record.resistance_genes:
                gene_list = [g.strip() for g in record.resistance_genes.split(",")]
                genes.extend(gene_list)
        return list(set(genes))


def load_microbiology_data(csv_path: str | Path | None = None) -> MicrobiologyLoaderResult:
    """便捷函数：加载微生物培养数据"""
    loader = MicrobiologyLoader(csv_path)
    return loader.load()