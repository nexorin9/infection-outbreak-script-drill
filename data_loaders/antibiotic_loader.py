"""
抗菌药物医嘱数据加载器
从 mock CSV/HIS 导出数据中读取住院患者抗菌药物使用记录
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field


@dataclass
class AntibioticOrder:
    """抗菌药物医嘱记录"""
    patient_id: str
    department: str
    drug_name: str
    start_date: datetime
    end_date: datetime
    dosage: str
    route: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "department": self.department,
            "drug_name": self.drug_name,
            "start_date": self.start_date.strftime("%Y-%m-%d"),
            "end_date": self.end_date.strftime("%Y-%m-%d"),
            "dosage": self.dosage,
            "route": self.route,
        }


@dataclass
class AntibioticLoaderResult:
    """加载结果"""
    records: List[AntibioticOrder]
    errors: List[str] = field(default_factory=list)
    total_loaded: int = 0
    total_errors: int = 0


class AntibioticLoader:
    """抗菌药物医嘱数据加载器"""

    REQUIRED_FIELDS = [
        "patient_id",
        "department",
        "drug_name",
        "start_date",
        "end_date",
        "dosage",
        "route",
    ]

    DATE_FORMAT = "%Y-%m-%d"

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        self._records: List[AntibioticOrder] = []
        self._errors: List[str] = []

    def load(self) -> AntibioticLoaderResult:
        """加载 CSV 文件"""
        if not self.file_path.exists():
            return AntibioticLoaderResult(
                records=[],
                errors=[f"文件不存在: {self.file_path}"],
                total_loaded=0,
                total_errors=1,
            )

        records = []
        errors = []

        with open(self.file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                try:
                    record = self._parse_row(row)
                    if record:
                        records.append(record)
                except ValueError as e:
                    errors.append(f"行 {row_num}: {str(e)}")

        self._records = records
        self._errors = errors

        return AntibioticLoaderResult(
            records=records,
            errors=errors,
            total_loaded=len(records),
            total_errors=len(errors),
        )

    def _parse_row(self, row: Dict[str, str]) -> AntibioticOrder:
        """解析单行数据"""
        missing = [f for f in self.REQUIRED_FIELDS if f not in row or not row[f]]
        if missing:
            raise ValueError(f"缺少必填字段: {', '.join(missing)}")

        try:
            start_date = datetime.strptime(row["start_date"], self.DATE_FORMAT)
        except ValueError:
            raise ValueError(f"开始日期格式错误: {row['start_date']}")

        try:
            end_date = datetime.strptime(row["end_date"], self.DATE_FORMAT)
        except ValueError:
            raise ValueError(f"结束日期格式错误: {row['end_date']}")

        if end_date < start_date:
            raise ValueError(
                f"结束日期早于开始日期: {row['start_date']} > {row['end_date']}"
            )

        return AntibioticOrder(
            patient_id=row["patient_id"].strip(),
            department=row["department"].strip(),
            drug_name=row["drug_name"].strip(),
            start_date=start_date,
            end_date=end_date,
            dosage=row["dosage"].strip(),
            route=row["route"].strip(),
        )

    def get_records(self) -> List[AntibioticOrder]:
        """获取所有记录"""
        return self._records

    def get_patient_orders(self, patient_id: str) -> List[AntibioticOrder]:
        """获取指定患者的抗菌药物医嘱"""
        return [r for r in self._records if r.patient_id == patient_id]

    def get_department_orders(
        self, department: str
    ) -> List[AntibioticOrder]:
        """获取指定科室的抗菌药物医嘱"""
        return [r for r in self._records if r.department == department]

    def get_drug_usage(
        self, drug_name: str
    ) -> List[AntibioticOrder]:
        """获取指定药物的使用记录（模糊匹配）"""
        return [
            r for r in self._records
            if drug_name.lower() in r.drug_name.lower()
        ]

    def get_date_range_orders(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[AntibioticOrder]:
        """获取指定日期范围内的医嘱"""
        result = self._records
        if start_date:
            result = [r for r in result if r.start_date >= start_date]
        if end_date:
            result = [r for r in result if r.end_date <= end_date]
        return result

    def get_unique_drugs(self) -> List[str]:
        """获取所有不重复的药物名称"""
        return list(set(r.drug_name for r in self._records))

    def get_unique_departments(self) -> List[str]:
        """获取所有不重复的科室"""
        return list(set(r.department for r in self._records))

    def get_patient_ids(self) -> List[str]:
        """获取所有不重复的患者ID"""
        return list(set(r.patient_id for r in self._records))

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "total_orders": len(self._records),
            "unique_patients": len(self.get_patient_ids()),
            "unique_drugs": len(self.get_unique_drugs()),
            "unique_departments": len(self.get_unique_departments()),
            "errors": len(self._errors),
        }


def load_antibiotic_data(file_path: str) -> AntibioticLoaderResult:
    """便捷函数：加载抗菌药物数据"""
    loader = AntibioticLoader(file_path)
    return loader.load()