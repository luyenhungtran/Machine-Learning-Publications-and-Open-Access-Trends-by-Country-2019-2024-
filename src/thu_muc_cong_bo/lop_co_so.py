"""Giao diện nguồn, bước làm sạch và ngoại lệ dự án"""
import pandas as pd
from abc import ABC, abstractmethod

class LoiDuAn(Exception):
    """Lỗi có thể thông báo cho user"""

class ThieuCotError(LoiDuAn):
    """Lỗi thiếu cột bắt buộc"""

class LoiApiError(LoiDuAn):
    """Lỗi Api, không thể tải hoặc kiểm tra nguồn"""

class DuLieuRongError(LoiDuAn):
    """Data rỗng """

class NguonDuLieu(ABC):
    """Nguồn dữ liệu dọc thành dataframe"""
    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc nguồn"""
        raise NotImplementedError

class BuocLamSach(ABC):
    """Xử lý data"""
    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về dữ liệu đã biến đổi"""
        raise NotImplementedError   



