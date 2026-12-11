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
    def __init__(self):
        self._da_xu_ly = 0

    @property
    def da_xu_ly(self):
        return self._da_xu_ly

    @abstractmethod
    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về dữ liệu đã biến đổi"""
        raise NotImplementedError   


def kiem_tra_bang(df, cot_bat_buoc, nguon):
    if not isinstance(df, pd.DataFrame):
        raise LoiDuAn(f'{nguon}: dữ liệu phải là DataFrame.')
    thieu = [cot for cot in cot_bat_buoc if cot not in df.columns]
    if thieu:
        raise ThieuCotError(f'{nguon}: thiếu cột {thieu}.')
    if df.empty:
        raise DuLieuRongError(f'{nguon}: dữ liệu rỗng.')



