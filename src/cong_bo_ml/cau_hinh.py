"""Đọc cấu hình dự án."""
from pathlib import Path
import yaml


class CauHinh:
    """Cấu hình được đọc từ YAML, các đường dẫn tương đối gốc dự án."""

    def __init__(self, values, root):
        """Lưu các giá trị YAML và thư mục gốc để xác định đường dẫn dữ liệu."""
        self.values = values
        self.root = Path(root)

    @classmethod
    def tu_tep(cls, path):
        """Đọc tệp YAML."""
        path = Path(path)
        with path.open(encoding='utf-8') as f:
            return cls(yaml.safe_load(f), path.resolve().parent)

    @property
    def seed(self):
        """Seed tái lập."""
        return self.values['seed']


def mac_dinh():
    """Nạp cau_hinh.yaml ở thư mục gốc của dự án."""
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / 'cau_hinh.yaml')
