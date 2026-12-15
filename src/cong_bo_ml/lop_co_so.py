"""Giao diện nguồn, bước làm sạch và ngoại lệ dự án.

Các ngoại lệ nghiệp vụ cùng kế thừa LoiDuAn để CLI xử lý thống nhất.
Hai lớp trừu tượng (ABC) quy định giao diện cho từng nguồn và bước làm sạch.
Lớp con phải triển khai phương thức đánh dấu @abstractmethod trước khi khởi tạo.
"""
from abc import ABC, abstractmethod
import pandas as pd


class LoiDuAn(Exception):
    """Lỗi có thể thông báo cho người dùng."""


class ThieuCotError(LoiDuAn):
    """Thiếu cột bắt buộc."""


class DuLieuRongError(LoiDuAn):
    """Không có bản ghi để phân tích."""


class LoiApiError(LoiDuAn):
    """Không thể tải hoặc kiểm tra nguồn."""


class NguonDuLieu(ABC):
    """Nguồn dữ liệu đọc thành DataFrame."""

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc nguồn.

        Tra ve:
            Bảng dữ liệu thô của nguồn.
        """
        raise NotImplementedError


class BuocLamSach(ABC):
    """Một phép biến đổi DataFrame."""

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Biến đổi df, không sửa df truyền vào.

        Tham so:
            df: bảng đầu vào.

        Tra ve:
            Bảng mới đã biến đổi.
        """
        raise NotImplementedError
