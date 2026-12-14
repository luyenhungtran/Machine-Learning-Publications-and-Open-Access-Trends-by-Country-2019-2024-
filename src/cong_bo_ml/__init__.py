"""Sáu giao diện công khai; không tải mạng ngoài CLI nap."""
from pathlib import Path
import pandas as pd
from .nap import NguonCrossrefJson
from .lam_sach import lam_sach, thong_ke_lam_sach
from .phan_tich import BoTongHop, BoTraLoiCauHoi
from .bieu_do import NguoiVeBieuDo


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    return NguonCrossrefJson(duong_dan).doc()


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    return BoTongHop().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    return BoTraLoiCauHoi().tra_loi(df)


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    _, _, tables = BoTraLoiCauHoi().tao_bang(df)
    return NguoiVeBieuDo().ve(*tables, thu_muc_ra)
