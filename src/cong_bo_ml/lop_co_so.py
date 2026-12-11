"""Giao diện nguồn, bước làm sạch và ngoại lệ dự án."""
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
        """Đọc nguồn."""
        raise NotImplementedError


class BuocLamSach(ABC):
    """Một phép biến đổi DataFrame."""

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về dữ liệu đã biến đổi."""
        raise NotImplementedError
