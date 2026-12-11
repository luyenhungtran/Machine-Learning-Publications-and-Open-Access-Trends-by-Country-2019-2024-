"""Tổng hợp số liệu: Q1 thị phần quốc gia, Q2 OA theo năm, Q3 hình thức OA của nhóm
dẫn đầu so với phần còn lại.

Lưu ý chung: bảng đầu vào có mỗi dòng là một cặp (công trình, quốc gia). Một bài có tác giả
ở 3 nước sẽ có 3 dòng. Khi tính tỷ lệ OA phải đếm theo BÀI (bỏ trùng theo cột id), không
đếm theo dòng, nếu không bài nhiều nước bị đếm nhiều lần.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from thu_muc_cong_bo.cau_hinh import CauHinh
from thu_muc_cong_bo.mo_hinh import (
    CAC_CACH_DEM, DEM_DAY_DU, DEM_PHAN_DOAN, KHONG_RO, KIM_CUONG, NHOM_CON_LAI, NHOM_DAN_DAU,
    THU_TU_HINH_THUC, TRA_PHI,
)
from thu_muc_cong_bo.lop_co_so import DuLieuRongError, LoiDuAn, ThieuCotError, kiem_tra_bang

COT_PHAN_TICH = [
    "id", "publication_year", "country_code", "oa_status",
    "la_oa", "trong_so", "thuoc_nhom_quan_tam",
]


def _sap_xep_theo_thu_tu(bang: pd.DataFrame, cac_cot: list[str], cot_danh_muc: str,
                         thu_tu: list[str]) -> pd.DataFrame:
    """Sap xep bang theo cac cot; rieng cot_danh_muc xep theo thu tu cho truoc thay vi a-z.

    Ví dụ hình thức OA xếp tra_phi -> kim_cuong -> dong -> khong_ro.
    """
    vi_tri = {}
    for i, gia_tri in enumerate(thu_tu):
        vi_tri[gia_tri] = i
    bang = bang.copy()
    bang["_thu_tu"] = bang[cot_danh_muc].map(vi_tri)
    cot_sap = []
    for cot in cac_cot:
        if cot == cot_danh_muc:
            cot_sap.append("_thu_tu")
        else:
            cot_sap.append(cot)
    bang = bang.sort_values(cot_sap, kind="stable")
    return bang.drop(columns=["_thu_tu"]).reset_index(drop=True)


class BoTongHop:
    """Tính các bảng tổng hợp từ bảng đã làm sạch và ghép nguồn."""

    def __init__(
        self,
        ma_nhom_quan_tam: list[str] | None = None,
        pham_vi: str = "toan_bo",
        so_quoc_gia_top: int = 10,
    ) -> None:
        if pham_vi not in ("toan_bo", "nhom_quan_tam"):
            raise LoiDuAn(f"pham_vi không hợp lệ: {pham_vi}")
        if pham_vi == "nhom_quan_tam" and not ma_nhom_quan_tam:
            raise LoiDuAn("pham_vi 'nhom_quan_tam' cần danh sách mã quốc gia.")
        if ma_nhom_quan_tam is None:
            ma_nhom_quan_tam = []
        self._nhom = list(ma_nhom_quan_tam)
        self._pham_vi = pham_vi
        self._top = so_quoc_gia_top

    def __repr__(self) -> str:
        return f"BoTongHop(pham_vi={self._pham_vi!r}, top={self._top}, nhom={len(self._nhom)} mã)"

    # ----------------------------------------------------------------- Chuẩn bị
    @staticmethod
    def kiem_tra(df: pd.DataFrame) -> None:
        """Kiem tra bang co du cot phan tich va cot la_oa khong thieu toan bo.

        Tham so:
            df: bang da xu ly.

        Ngoai le:
            DuLieuRongError: khi bang rong hoac la_oa thieu toan bo.
            ThieuCotError: khi thieu cot trong COT_PHAN_TICH.
        """
        kiem_tra_bang(df, COT_PHAN_TICH, "tong_hop")
        if df["la_oa"].isna().all():
            raise DuLieuRongError("tong_hop: cột 'la_oa' thiếu toàn bộ giá trị.")

    def loc_pham_vi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Phạm vi 'nhom_quan_tam': chỉ giữ công trình có ít nhất một tác giả trong nhóm.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang da loc theo pham vi trong cau hinh.
        """
        if self._pham_vi == "toan_bo":
            return df
        dong_trong_nhom = df["country_code"].isin(self._nhom)
        id_trong_nhom = df.loc[dong_trong_nhom, "id"].unique()
        # Giữ MỌI dòng của các bài đó (kể cả nước ngoài nhóm) để n_quoc_gia vẫn đúng.
        return df[df["id"].isin(id_trong_nhom)]

    @staticmethod
    def cong_trinh(df: pd.DataFrame) -> pd.DataFrame:
        """Mỗi công trình một dòng: tỷ lệ OA tính theo công trình, không theo cặp với quốc gia.

        Tham so:
            df: bang cong trinh x quoc gia.

        Tra ve:
            Bang moi cong trinh mot dong.
        """
        return df.drop_duplicates("id")

    @staticmethod
    def _ty_le_oa(so_oa: pd.Series, so_cong_trinh: pd.Series) -> pd.Series:
        """Tỷ lệ OA theo phần trăm = 100 * số bài OA / số bài."""
        return 100 * so_oa.astype(float) / so_cong_trinh

    # ----------------------------------------------------------------- Q1
    def thi_phan(self, df: pd.DataFrame, cach_dem: str) -> pd.DataFrame:
        """Diem va thi phan cong bo cua tung quoc gia, xep hang giam dan.

        Tham so:
            df: bang da ghep nguon.
            cach_dem: "day_du" (moi quoc gia 1 diem) hoac "phan_doan" (1/n_quoc_gia).

        Tra ve:
            Bang country_code, diem, thi_phan_pct, xep_hang.

        Ngoai le:
            LoiDuAn: khi cach_dem khong hop le.
            DuLieuRongError: khi khong co dong nao co quoc gia xac dinh.
        """
        if cach_dem not in CAC_CACH_DEM:
            raise LoiDuAn(f"cach_dem không hợp lệ: {cach_dem}")
        co_qg = df[df["country_code"] != KHONG_RO].copy()
        if co_qg.empty:
            raise DuLieuRongError("thi_phan: không có dòng nào có quốc gia xác định.")

        # Mẫu số: số BÀI có quốc gia xác định.
        mau_so = co_qg["id"].nunique()

        # Điểm mỗi dòng: đếm đầy đủ = 1; đếm phân đoạn = 1 / số nước của bài.
        if cach_dem == DEM_PHAN_DOAN:
            co_qg["diem"] = co_qg["trong_so"].astype(float)
        else:
            co_qg["diem"] = 1.0

        bang = co_qg.groupby("country_code")["diem"].sum().reset_index()
        if self._pham_vi == "nhom_quan_tam":
            bang = bang[bang["country_code"].isin(self._nhom)]
        bang["thi_phan_pct"] = 100 * bang["diem"] / mau_so

        # Điểm giảm dần; bằng điểm thì xếp theo mã nước a-z (để chạy lại không đổi thứ tự).
        bang = bang.sort_values(["diem", "country_code"], ascending=[False, True], kind="stable")
        bang["xep_hang"] = list(range(1, len(bang) + 1))
        return bang.reset_index(drop=True)

    @staticmethod
    def ty_so_cao_thap(
        bang_thi_phan: pd.DataFrame, nguong: int, top_n: int | None = None
    ) -> dict[str, Any]:
        """max(S)/min(S) trên tập quốc gia có S ≥ ngưỡng (tuỳ chọn: chỉ trong top-N).

        Tham so:
            bang_thi_phan: bang thi phan theo quoc gia (cot so_cong_trinh, thi_phan_pct).
            nguong: so cong trinh toi thieu cua mot quoc gia.
            top_n: chi xet N quoc gia dau; None la xet moi quoc gia.

        Tra ve:
            Tu dien quoc gia cao nhat, thap nhat, ty so va so quoc gia da xet.
        """
        tap = bang_thi_phan
        if top_n is not None:
            tap = tap.head(top_n)
        tap = tap[tap["diem"] >= nguong]
        if len(tap) < 2:
            return {"ty_so": None, "so_quoc_gia_xet": int(len(tap)),
                    "ghi_chu": f"Cần ít nhất 2 quốc gia đạt ngưỡng {nguong}."}
        # Bảng đã sắp giảm dần: dòng đầu là cao nhất, dòng cuối là thấp nhất.
        cao = tap.iloc[0]
        thap = tap.iloc[-1]
        return {
            "ty_so": round(float(cao["diem"] / thap["diem"]), 4),
            "quoc_gia_cao": cao["country_code"], "diem_cao": round(float(cao["diem"]), 4),
            "quoc_gia_thap": thap["country_code"], "diem_thap": round(float(thap["diem"]), 4),
            "so_quoc_gia_xet": int(len(tap)),
        }

    # ----------------------------------------------------------------- Q2
    def oa_theo_nam(self, df: pd.DataFrame) -> pd.DataFrame:
        """Số bài, số bài OA và tỷ lệ OA (%) của từng năm.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang moi nam mot dong.
        """
        ct = self.cong_trinh(df)
        ct = ct[ct["la_oa"].notna()]
        theo_nam = ct.groupby("publication_year")
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nam.size(),
            "so_oa": theo_nam["la_oa"].sum(),       # la_oa là 0/1 nên tổng = số bài OA
        }).reset_index()
        bang["ty_le_oa_pct"] = self._ty_le_oa(bang["so_oa"], bang["so_cong_trinh"])
        return bang

    def co_cau_oa(self, df: pd.DataFrame) -> pd.DataFrame:
        """Mỗi năm: bao nhiêu % bài là gold, hybrid, diamond, closed; mỗi dòng cộng lại = 100%.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang moi nam mot dong, moi hinh thuc mot cot (%).
        """
        ct = self.cong_trinh(df)
        ct = ct[ct["oa_status"].notna()]
        # crosstab: bảng chéo năm × hình thức; normalize="index" chia mỗi dòng cho tổng dòng.
        bang = pd.crosstab(ct["publication_year"], ct["oa_status"], normalize="index") * 100
        return bang.reset_index()