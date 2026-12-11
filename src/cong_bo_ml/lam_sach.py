from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np
import pandas as pd
import pycountry

from .lop_co_so import (
    BuocLamSach,
    DuLieuRongError,
    LoiDuAn,
    kiem_tra_bang,
)

logger = logging.getLogger(__name__)

KHONG_RO = "khong_ro"
CHUA_PHAN_LOAI = "chua_phan_loai"
COT_MAC_DINH = ["id", "publication_year", "publication_date", "is_oa", "country_code"]
OA_MAC_DINH = {k: k for k in ("gold", "green", "hybrid", "bronze", "diamond", "closed")}
CHUOI_DUNG = {"true", "1", "yes", "y", "co", "có"}
CHUOI_SAI = {"false", "0", "no", "n", "khong", "không"}


def doi_chuan(value):
    if not isinstance(value, str):
        return None
    value = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '',
                   value.strip(), flags=re.I).lower()
    return value or None


def quoc_gia(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return pycountry.countries.lookup(value.strip()).alpha_3
    except LookupError:
        return None


def countries(authors):
    codes = set()
    for author in authors if isinstance(authors, list) else []:
        if not isinstance(author, dict):
            continue
        affs = author.get('affiliation')
        for aff in affs if isinstance(affs, list) else []:
            if not isinstance(aff, dict):
                continue
            name = aff.get('name')
            if isinstance(name, str):
                code = quoc_gia(re.split(r'[,;]', name)[-1].strip().rstrip('.'))
                if code:
                    codes.add(code)
    return sorted(codes), len(codes) if codes else None


def _la_thieu(x: Any) -> bool:
    """Giá trị được coi là thiếu: None, NaN, NA, NaT hoặc chuỗi rỗng."""
    if x is None or x is pd.NA or x is pd.NaT:
        return True
    if isinstance(x, float) and np.isnan(x):
        return True
    return isinstance(x, str) and x.strip() == ""

class BuocChuanDanhMuc(BuocLamSach):
    """Chuẩn hoá danh mục: mã quốc gia viết hoa bỏ khoảng trắng, oa_status theo cấu hình."""

    def __init__(self, chuan_hoa_oa: dict[str, str]) -> None:
        super().__init__()
        self._oa = {str(k).strip().lower(): v for k, v in chuan_hoa_oa.items()}

    def _chuan_oa(self, x: Any) -> Any:
        if _la_thieu(x):
            return None
        return self._oa.get(str(x).strip().lower(), KHONG_RO)

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        dem = 0

        cu = ket_qua["country_code"].astype(object)
        moi = cu.map(
            lambda x: None if _la_thieu(x) else (KHONG_RO if x == KHONG_RO else str(x).strip().upper())
        )
        dem += int(((cu != moi) & moi.notna()).sum())
        ket_qua["country_code"] = moi

        if "oa_status" in ket_qua.columns:
            cu = ket_qua["oa_status"].astype(object)
            moi = cu.map(self._chuan_oa)
            dem += int(((cu != moi) & moi.notna()).sum())
            ket_qua["oa_status"] = moi

        self._da_xu_ly = dem
        return ket_qua


class BuocChuanKieu(BuocLamSach):
    """Ép kiểu: năm về Int64, is_oa về boolean, ngày về datetime; đếm ô sai kiểu."""

    @staticmethod
    def _nam(x: Any) -> tuple[Any, bool]:
        """Trả về (giá trị đã ép, có sai kiểu hay không)."""
        if _la_thieu(x):
            return pd.NA, False
        if isinstance(x, (bool, np.bool_)):
            return pd.NA, True
        if isinstance(x, (int, np.integer)):
            return int(x), False
        if isinstance(x, (float, np.floating)):
            return (int(x), False) if float(x).is_integer() else (pd.NA, True)
        so = pd.to_numeric(str(x).strip(), errors="coerce")
        if pd.isna(so) or not float(so).is_integer():
            return pd.NA, True
        return int(so), True

    @staticmethod
    def _bool(x: Any) -> tuple[Any, bool]:
        if _la_thieu(x):
            return pd.NA, False
        if isinstance(x, (bool, np.bool_)):
            return bool(x), False
        chuoi = str(x).strip().lower()
        if chuoi in CHUOI_DUNG:
            return True, True
        if chuoi in CHUOI_SAI:
            return False, True
        return pd.NA, True

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        dem = 0

        cap = [self._nam(x) for x in ket_qua["publication_year"].astype(object)]
        ket_qua["publication_year"] = pd.array([c[0] for c in cap], dtype="Int64")
        dem += sum(c[1] for c in cap)

        cap = [self._bool(x) for x in ket_qua["is_oa"].astype(object)]
        ket_qua["is_oa"] = pd.array([c[0] for c in cap], dtype="boolean")
        dem += sum(c[1] for c in cap)

        cu = ket_qua["publication_date"].astype(object)
        ngay = pd.to_datetime(cu, errors="coerce", format="%Y-%m-%d")
        dem += int((ngay.isna() & ~cu.map(_la_thieu)).sum())
        ket_qua["publication_date"] = ngay

        if "n_quoc_gia" in ket_qua.columns:
            ket_qua["n_quoc_gia"] = (
                pd.to_numeric(ket_qua["n_quoc_gia"], errors="coerce").fillna(0).astype("Int64")
            )

        self._da_xu_ly = dem
        return ket_qua


class BuocXuLyThieu(BuocLamSach):
    """Thiếu quốc gia: gán 'khong_ro'. Thiếu ngày: lấy 01-01 của năm và đánh cờ ngay_suy_ra."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        thieu_qg = ket_qua["country_code"].map(_la_thieu)
        thieu_ngay = ket_qua["publication_date"].isna()

        ket_qua.loc[thieu_qg, "country_code"] = KHONG_RO
        suy_ra = thieu_ngay & ket_qua["publication_year"].notna()
        ket_qua["ngay_suy_ra"] = suy_ra.astype(bool)
        ket_qua.loc[suy_ra, "publication_date"] = pd.to_datetime(
            ket_qua.loc[suy_ra, "publication_year"].astype(int).astype(str) + "-01-01",
            errors="coerce",
        )

        self._da_xu_ly = int(thieu_qg.sum() + thieu_ngay.sum())
        return ket_qua


class BuocLocMien(BuocLamSach):
    """Loại dòng có năm ngoài miền hợp lệ (hoặc không xác định được năm)."""

    def __init__(self, nam_hop_le: tuple[int, int]) -> None:
        super().__init__()
        self._dau, self._cuoi = nam_hop_le

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        nam = df["publication_year"]
        giu = nam.notna() & nam.between(self._dau, self._cuoi)
        giu = giu.fillna(False).astype(bool)
        self._da_xu_ly = int((~giu).sum())
        if self._da_xu_ly:
            logger.info(
                "BuocLocMien: loại %d dòng có năm ngoài [%d, %d]",
                self._da_xu_ly, self._dau, self._cuoi,
            )
        return df.loc[giu].copy()


class BuocBoTrung(BuocLamSach):
    """Bỏ các dòng trùng theo khoá (id, country_code), giữ dòng đầu."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.drop_duplicates(subset=["id", "country_code"], keep="first").copy()
        self._da_xu_ly = len(df) - len(ket_qua)
        return ket_qua


class QuyTrinhLamSach:
    """Chạy tuần tự các bước làm sạch, ghi nhật ký số dòng vào/ra của từng bước."""

    def __init__(self, cac_buoc: list[BuocLamSach]) -> None:
        if not cac_buoc:
            raise LoiDuAn("QuyTrinhLamSach cần ít nhất một bước.")
        self._cac_buoc = list(cac_buoc)
        self.nhat_ky: list[dict[str, Any]] = []

    def __len__(self) -> int:
        return len(self._cac_buoc)

    def __repr__(self) -> str:
        ten = ", ".join(type(b).__name__ for b in self._cac_buoc)
        return f"QuyTrinhLamSach({len(self)} bước: {ten})"

    def chay(self, df: pd.DataFrame) -> pd.DataFrame:
        self.nhat_ky = []
        ket_qua = df.copy()
        for buoc in self._cac_buoc:
            vao = len(ket_qua)
            ket_qua = buoc.ap_dung(ket_qua)
            dong = {
                "buoc": type(buoc).__name__,
                "dong_vao": vao,
                "dong_ra": len(ket_qua),
                "da_xu_ly": buoc.da_xu_ly,
            }
            self.nhat_ky.append(dong)
            logger.info("%s: vào %d, ra %d, xử lý %d", dong["buoc"], vao, len(ket_qua), buoc.da_xu_ly)
        return ket_qua.reset_index(drop=True)

    def dem(self, lop: type[BuocLamSach]) -> int:
        """Tổng số giá trị đã xử lý của các bước thuộc lớp cho trước."""
        return sum(b.da_xu_ly for b in self._cac_buoc if isinstance(b, lop))


def tao_quy_trinh(
    nam_hop_le: tuple[int, int] = (2019, 2024),
    chuan_hoa_oa: dict[str, str] | None = None,
) -> QuyTrinhLamSach:
    """Thứ tự có chủ đích: chuẩn danh mục trước để 'vn' và 'VN' được bỏ trùng đúng."""
    return QuyTrinhLamSach(
        [
            BuocChuanDanhMuc(chuan_hoa_oa or OA_MAC_DINH),
            BuocChuanKieu(),
            BuocXuLyThieu(),
            BuocLocMien(nam_hop_le),
            BuocBoTrung(),
        ]
    )


def _kiem_tra_dau_vao(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    kiem_tra_bang(df, cot_bat_buoc, "lam_sach")
    for cot in ("id", "publication_year"):
        if df[cot].map(_la_thieu).all():
            raise DuLieuRongError(f"lam_sach: cột '{cot}' thiếu toàn bộ giá trị.")


def lam_sach(
    df: pd.DataFrame,
    nam_hop_le: tuple[int, int] = (2019, 2024),
    chuan_hoa_oa: dict[str, str] | None = None,
    cot_bat_buoc: list[str] | None = None,
) -> pd.DataFrame:
    """Hàm công khai: làm sạch trên bản sao, không sửa bảng đầu vào."""
    _kiem_tra_dau_vao(df, cot_bat_buoc or COT_MAC_DINH)
    return tao_quy_trinh(nam_hop_le, chuan_hoa_oa).chay(df)


def thong_ke_lam_sach(
    truoc: pd.DataFrame,
    sau: pd.DataFrame,
    nam_hop_le: tuple[int, int] = (2019, 2024),
    chuan_hoa_oa: dict[str, str] | None = None,
) -> dict[str, int]:
    """Đếm 4 loại khuyết tật đã xử lý. Chạy lại quy trình trên `truoc` và đối chiếu với `sau`."""
    _kiem_tra_dau_vao(truoc, COT_MAC_DINH)
    quy_trinh = tao_quy_trinh(nam_hop_le, chuan_hoa_oa)
    ket_qua = quy_trinh.chay(truoc)
    if len(ket_qua) != len(sau):
        raise LoiDuAn(
            f"thong_ke_lam_sach: bảng 'sau' có {len(sau)} dòng, "
            f"nhưng chạy lại quy trình cho {len(ket_qua)} dòng."
        )
    return {
        "gia_tri_thieu": quy_trinh.dem(BuocXuLyThieu),
        "ban_ghi_trung": quy_trinh.dem(BuocBoTrung),
        "kieu_sai": quy_trinh.dem(BuocChuanKieu),
        "danh_muc_chuan_hoa": quy_trinh.dem(BuocChuanDanhMuc),
    }

class BoGhepNguon:
    """Ghép bảng công trình với bảng tra theo (mã ISO-2, năm); không bỏ khoá mồ côi im lặng."""

    COT_TRA = ["iso2", "nam", "ten_quoc_gia", "vung", "nhom_thu_nhap"]

    def __init__(self, bang_tra: pd.DataFrame, ma_nhom_quan_tam: list[str] | None = None) -> None:
        kiem_tra_bang(bang_tra, self.COT_TRA, "BoGhepNguon (bảng tra)")
        if bang_tra.duplicated(["iso2", "nam"]).any():
            raise LoiDuAn("BoGhepNguon: bảng tra có cặp (iso2, nam) bị trùng.")
        self._tra = bang_tra[self.COT_TRA].copy()
        self._tra["nam"] = pd.to_numeric(self._tra["nam"]).astype("Int64")
        self._nhom = set(ma_nhom_quan_tam or [])
        self.ma_mo_coi: dict[str, int] = {}

    def ghep(self, df: pd.DataFrame) -> pd.DataFrame:
        kiem_tra_bang(df, ["id", "publication_year", "country_code", "is_oa", "n_quoc_gia"], "BoGhepNguon")
        ket_qua = df.merge(
            self._tra,
            left_on=["country_code", "publication_year"],
            right_on=["iso2", "nam"],
            how="left",
            indicator=True,
        )

        khong_ro = ket_qua["country_code"] == KHONG_RO
        mo_coi = (ket_qua["_merge"] == "left_only") & ~khong_ro
        self.ma_mo_coi = (
            ket_qua.loc[mo_coi, "country_code"].value_counts().sort_index().astype(int).to_dict()
        )
        if self.ma_mo_coi:
            logger.warning("BoGhepNguon: %d dòng có mã không khớp bảng tra: %s", int(mo_coi.sum()), self.ma_mo_coi)

        ket_qua.loc[khong_ro, "nhom_thu_nhap"] = KHONG_RO
        ket_qua.loc[mo_coi, "nhom_thu_nhap"] = CHUA_PHAN_LOAI
        ket_qua["nhom_thu_nhap"] = ket_qua["nhom_thu_nhap"].fillna(CHUA_PHAN_LOAI)

        # Đặc trưng phục vụ phân tích
        ket_qua["la_oa"] = ket_qua["is_oa"].astype("Int64")
        n = pd.to_numeric(ket_qua["n_quoc_gia"]).astype("Float64")
        ket_qua["trong_so"] = (1.0 / n).where((n > 0) & ~khong_ro)
        ket_qua["thuoc_nhom_quan_tam"] = ket_qua["country_code"].isin(self._nhom)

        return ket_qua.drop(columns=["iso2", "nam", "_merge"])


def doc_bang_da_xu_ly(duong_dan) -> pd.DataFrame:
    """Đọc lại CSV đã xử lý mà không biến mã 'NA' (Namibia) thành giá trị thiếu."""
    df = pd.read_csv(duong_dan, encoding="utf-8", keep_default_na=False, na_values=[""])
    df["publication_year"] = df["publication_year"].astype("Int64")
    df["la_oa"] = df["la_oa"].astype("Int64")
    df["country_code"] = df["country_code"].astype(str)
    return df
#lam sach json voi csv
