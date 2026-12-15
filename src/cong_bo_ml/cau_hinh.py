"""Đọc và kiểm tra cấu hình dự án từ cau_hinh.yaml."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .lop_co_so import LoiDuAn

KHOA_BAT_BUOC = ('nhom', 'thanh_vien', 'seed', 'nam', 'crossref')


class CauHinh:
    """Cấu hình được đọc từ YAML, các đường dẫn tương đối gốc dự án."""

    def __init__(self, values: dict[str, Any], root: str | Path) -> None:
        self.values = values
        self.root = Path(root)

    @classmethod
    def tu_tep(cls, path: str | Path) -> CauHinh:
        """Đọc tệp YAML cấu hình và kiểm tra các khoá bắt buộc.

        Tham so:
            path: đường dẫn tới tệp cau_hinh.yaml.

        Tra ve:
            Đối tượng CauHinh đã kiểm tra hợp lệ.

        Ngoai le:
            LoiDuAn: khi tệp rỗng, sai cấu trúc hoặc thiếu khoá bắt buộc.
        """
        path = Path(path)
        with path.open(encoding='utf-8') as f:
            data = yaml.safe_load(f)
        if not isinstance(data, dict):
            raise LoiDuAn(f'Tệp cấu hình không hợp lệ: {path.name}')
        missing = [k for k in KHOA_BAT_BUOC if k not in data]
        if missing:
            raise LoiDuAn(f'Tệp {path.name} thiếu khoá bắt buộc: {missing}')
        if not isinstance(data['seed'], int):
            raise LoiDuAn(f'Khoá seed trong {path.name} phải là số nguyên')
        return cls(data, path.resolve().parent)

    @property
    def seed(self) -> int:
        """Seed tái lập dùng cho mọi phép tính có yếu tố ngẫu nhiên.

        Tra ve:
            Giá trị seed nguyên từ cấu hình.
        """
        return int(self.values['seed'])


def mac_dinh() -> CauHinh:
    """Đọc tệp cau_hinh.yaml mặc định ở thư mục gốc dự án.

    Tra ve:
        Đối tượng CauHinh mặc định.
    """
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / 'cau_hinh.yaml')
