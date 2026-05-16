"""床位流转数据加载器 - 从 CSV/HIS 导出数据中读取患者入院/转科/出院数据"""
import json
import csv
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from dataclasses import dataclass, field


@dataclass
class TransferRecord:
    """转科记录"""
    from_dept: str
    to_dept: str
    transfer_date: str
    reason: Optional[str] = None


@dataclass
class BedTransferRecord:
    """床位流转记录"""
    patient_id: str
    department: str
    bed_id: str
    admission_date: str
    discharge_date: Optional[str]
    transfer_records: List[TransferRecord] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "department": self.department,
            "bed_id": self.bed_id,
            "admission_date": self.admission_date,
            "discharge_date": self.discharge_date,
            "transfer_records": [
                {
                    "from_dept": t.from_dept,
                    "to_dept": t.to_dept,
                    "transfer_date": t.transfer_date,
                    "reason": t.reason
                }
                for t in self.transfer_records
            ]
        }


class BedTransferValidationError(Exception):
    """数据验证错误"""
    pass


def parse_transfer_records(json_str: str) -> List[TransferRecord]:
    """解析转科记录 JSON 字符串"""
    if not json_str or json_str.strip() == "":
        return []
    try:
        records = json.loads(json_str)
        if isinstance(records, list):
            return [
                TransferRecord(
                    from_dept=r.get("from_dept", ""),
                    to_dept=r.get("to_dept", ""),
                    transfer_date=r.get("transfer_date", ""),
                    reason=r.get("reason")
                )
                for r in records
            ]
        return []
    except json.JSONDecodeError:
        return []


def validate_date(date_str: str, field_name: str = "date") -> str:
    """验证日期格式"""
    if not date_str:
        return date_str
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return date_str
    except ValueError:
        raise BedTransferValidationError(f"Invalid {field_name} format: {date_str}, expected YYYY-MM-DD")


def validate_required_field(value: str, field_name: str):
    """验证必填字段"""
    if not value or not value.strip():
        raise BedTransferValidationError(f"Missing required field: {field_name}")


class BedTransferLoader:
    """床位流转数据加载器"""

    REQUIRED_COLUMNS = ["patient_id", "department", "bed_id", "admission_date"]

    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path
        self.records: List[BedTransferRecord] = []
        self.errors: List[str] = []

    def load_from_csv(self, file_path: str) -> List[BedTransferRecord]:
        """从 CSV 文件加载数据"""
        self.file_path = file_path
        self.records = []
        self.errors = []

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, start=2):
                try:
                    record = self._parse_row(row)
                    self.records.append(record)
                except BedTransferValidationError as e:
                    self.errors.append(f"Row {row_num}: {str(e)}")
                except Exception as e:
                    self.errors.append(f"Row {row_num}: Unexpected error: {str(e)}")

        return self.records

    def _parse_row(self, row: Dict[str, str]) -> BedTransferRecord:
        """解析单行数据"""
        validate_required_field(row.get("patient_id", ""), "patient_id")
        validate_required_field(row.get("department", ""), "department")
        validate_required_field(row.get("bed_id", ""), "bed_id")
        validate_required_field(row.get("admission_date", ""), "admission_date")

        admission_date = validate_date(row.get("admission_date", ""), "admission_date")
        discharge_date = row.get("discharge_date", "")
        if discharge_date:
            discharge_date = validate_date(discharge_date, "discharge_date")

        transfer_records = parse_transfer_records(row.get("transfer_records", ""))

        return BedTransferRecord(
            patient_id=row["patient_id"].strip(),
            department=row["department"].strip(),
            bed_id=row["bed_id"].strip(),
            admission_date=admission_date,
            discharge_date=discharge_date if discharge_date else None,
            transfer_records=transfer_records
        )

    def get_patient_ids(self) -> List[str]:
        """获取所有患者 ID"""
        return [r.patient_id for r in self.records]

    def get_by_patient_id(self, patient_id: str) -> List[BedTransferRecord]:
        """根据患者 ID 查询记录"""
        return [r for r in self.records if r.patient_id == patient_id]

    def get_by_department(self, department: str) -> List[BedTransferRecord]:
        """根据科室查询记录"""
        return [r for r in self.records if r.department == department]

    def get_by_time_range(self, start_date: str, end_date: str) -> List[BedTransferRecord]:
        """根据时间范围查询记录（基于入院日期）"""
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        result = []
        for r in self.records:
            try:
                admit = datetime.strptime(r.admission_date, "%Y-%m-%d")
                if start <= admit <= end:
                    result.append(r)
            except ValueError:
                continue
        return result

    def get_summary(self) -> Dict[str, Any]:
        """获取数据摘要"""
        departments = set(r.department for r in self.records)
        total_transfers = sum(len(r.transfer_records) for r in self.records)
        return {
            "total_records": len(self.records),
            "total_patients": len(set(r.patient_id for r in self.records)),
            "total_departments": len(departments),
            "total_transfers": total_transfers,
            "errors": len(self.errors)
        }

    def get_all_departments(self) -> List[str]:
        """获取所有科室列表"""
        return list(set(r.department for r in self.records))

    def to_dict_list(self) -> List[Dict[str, Any]]:
        """转换为字典列表（适合 JSON 序列化）"""
        return [r.to_dict() for r in self.records]


def load_bed_transfer_data(file_path: str) -> List[BedTransferRecord]:
    """便捷函数：从 CSV 文件加载床位流转数据"""
    loader = BedTransferLoader()
    return loader.load_from_csv(file_path)


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        loader = BedTransferLoader()
        records = loader.load_from_csv(sys.argv[1])
        print(f"Loaded {len(records)} records")
        if loader.errors:
            print(f"Errors: {len(loader.errors)}")
            for err in loader.errors[:5]:
                print(f"  - {err}")