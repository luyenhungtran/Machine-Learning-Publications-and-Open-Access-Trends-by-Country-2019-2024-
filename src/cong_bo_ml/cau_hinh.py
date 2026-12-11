"""Đọc cấu hình"""
from pathlib import Path
import yaml

class CauHinh:
    """Cấu hình được đọc từ yaml, các đường dẫn tương đối gốc dự án"""
    def __init__(self, values, root):
        if not isinstance(values, dict):
            raise ValueError('Cấu hình YAML phải là bảng khóa và giá trị.')
        self.values = values #nội dung trong yaml
        self.root = Path(root)

    @classmethod
    def tu_tep(cls, path):
        """Đọc tệp yaml"""
        path = Path(path)
        try:
            with open(path, 'r', encoding='utf-8') as file:
                return cls(yaml.safe_load(file), path.resolve().parent)
        except yaml.YAMLError as err:
            raise ValueError(f"Lỗi định dạng tệp YAML: {err}")

    @property
    def seed(self) -> int:
        return self.values.get("seed", 42)

def mac_dinh():
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / 'cau_hinh.yaml')
