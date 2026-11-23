from __future__ import annotations

from abc import ABC, abstractmethod
import pandas as pd


class LoiDuAn(Exception):
    """Ngoại lệ gốc cho toàn bộ lỗi nghiệp vụ và dữ liệu của đồ án."""


class ThieuCotError(LoiDuAn):
    """Báo lỗi khi bảng dữ liệu thiếu cột bắt buộc."""


class DuLieuRongError(LoiDuAn):
    """Báo lỗi khi nguồn dữ liệu rỗng hoặc không có bản ghi hợp lệ."""


class LoiApiError(LoiDuAn):
    """Báo lỗi khi gọi API thất bại, thiếu khóa hoặc vượt hạn mức."""


class NguonDuLieu(ABC):
    """Lớp trừu tượng quy định giao diện đọc dữ liệu thành DataFrame."""

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc nguồn dữ liệu và trả về DataFrame chuẩn hóa cột cơ bản."""


class BuocLamSach(ABC):
    """Lớp trừu tượng cho từng bước tiền xử lý dữ liệu."""

    def __init__(self) -> None:
        self._da_xu_ly: int = 0

    @property
    def da_xu_ly(self) -> int:
        return self._da_xu_ly

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Áp dụng quy tắc làm sạch lên bản sao DataFrame và cập nhật bộ đếm."""