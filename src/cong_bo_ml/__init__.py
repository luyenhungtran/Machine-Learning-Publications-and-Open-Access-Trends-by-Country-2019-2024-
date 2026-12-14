"""Sáu giao diện công khai; không tải mạng ngoài CLI nap."""
from pathlib import Path
import pandas as pd
from .nap import NguonCrossrefJson
from .lam_sach import lam_sach, thong_ke_lam_sach
from .phan_tich import BoTongHop, BoTraLoiCauHoi
from .bieu_do import NguoiVeBieuDo


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc một tệp hoặc thư mục JSON Crossref đã lưu trên máy."""
    return NguonCrossrefJson(duong_dan).doc()


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Đếm bài báo theo các cột được chọn."""
    return BoTongHop().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tổng hợp sản lượng, hợp tác và trạng thái DOAJ từ dữ liệu đã ghép."""
    return BoTraLoiCauHoi().tra_loi(df)


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Tạo bốn biểu đồ chính và trả lại đường dẫn của từng hình."""
    _, _, tables = BoTraLoiCauHoi().tao_bang(df)
    return NguoiVeBieuDo().ve(*tables, thu_muc_ra)
