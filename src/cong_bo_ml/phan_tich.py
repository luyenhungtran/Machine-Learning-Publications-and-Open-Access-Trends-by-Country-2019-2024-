#Viet cac ham de phan tich roi dung trong notebook
"""Tổng hợp số liệu trả lời Q1 (thị phần quốc gia), Q2 (OA theo năm), Q3 (OA theo nhóm thu nhập)."""
from __future__ import annotations

from typing import Any

import pandas as pd

from .lam_sach import CHUA_PHAN_LOAI, KHONG_RO
from .lop_co_so import DuLieuRongError, LoiDuAn, kiem_tra_bang

STATUSES = ('DOAJ_APC_YES', 'DOAJ_APC_NO', 'DOAJ_APC_UNKNOWN', 'NOT_MATCHED_DOAJ')

COT_PHAN_TICH = [
    "id", "publication_year", "country_code", "oa_status",
    "la_oa", "trong_so", "nhom_thu_nhap", "thuoc_nhom_quan_tam",
]
THU_TU_NHOM = ["thap", "trung_binh_thap", "trung_binh_cao", "cao"]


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
        self._nhom = list(ma_nhom_quan_tam or [])
        self._pham_vi = pham_vi
        self._top = so_quoc_gia_top

    #Chuẩn bị
    @staticmethod
    def kiem_tra(df: pd.DataFrame) -> None:
        kiem_tra_bang(df, COT_PHAN_TICH, "tong_hop")
        if df["la_oa"].isna().all():
            raise DuLieuRongError("tong_hop: cột 'la_oa' thiếu toàn bộ giá trị.")

    def loc_pham_vi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Phạm vi 'nhom_quan_tam': chỉ giữ công trình có ít nhất một tác giả trong nhóm."""
        if self._pham_vi == "toan_bo":
            return df
        id_nhom = df.loc[df["country_code"].isin(self._nhom), "id"].unique()
        return df[df["id"].isin(id_nhom)]

    @staticmethod
    def cong_trinh(df: pd.DataFrame) -> pd.DataFrame:
        """Mỗi công trình một dòng: tỷ lệ OA tính trên công trình, không trên cặp (công trình × quốc gia)."""
        return df.drop_duplicates("id")

    #Q1
    def thi_phan(self, df: pd.DataFrame, cach_dem: str) -> pd.DataFrame:
        if cach_dem not in ("day_du", "phan_doan"):
            raise LoiDuAn(f"cach_dem không hợp lệ: {cach_dem}")
        co_qg = df[df["country_code"] != KHONG_RO]
        if co_qg.empty:
            raise DuLieuRongError("thi_phan: không có dòng nào có quốc gia xác định.")
        mau_so = co_qg["id"].nunique()
        diem = co_qg["trong_so"].astype(float) if cach_dem == "phan_doan" else 1.0
        bang = (
            co_qg.assign(diem=diem)
            .groupby("country_code", as_index=False)
            .agg(diem=("diem", "sum"))
        )
        if self._pham_vi == "nhom_quan_tam":
            bang = bang[bang["country_code"].isin(self._nhom)]
        bang["thi_phan_pct"] = 100 * bang["diem"] / mau_so
        bang = bang.sort_values(["diem", "country_code"], ascending=[False, True], kind="stable")
        bang["xep_hang"] = range(1, len(bang) + 1)
        return bang.reset_index(drop=True)

    @staticmethod
    def ty_so_cao_thap(bang_thi_phan: pd.DataFrame, nguong: int, top_n: int | None = None) -> dict[str, Any]:
        """max(S)/min(S) trên tập quốc gia có S ≥ ngưỡng (tuỳ chọn: chỉ trong top-N)."""
        tap = bang_thi_phan if top_n is None else bang_thi_phan.head(top_n)
        tap = tap[tap["diem"] >= nguong]
        if len(tap) < 2:
            return {"ty_so": None, "so_quoc_gia_xet": int(len(tap)),
                    "ghi_chu": f"Cần ít nhất 2 quốc gia đạt ngưỡng {nguong}."}
        cao, thap = tap.iloc[0], tap.iloc[-1]
        return {
            "ty_so": round(float(cao["diem"] / thap["diem"]), 4),
            "quoc_gia_cao": cao["country_code"], "diem_cao": round(float(cao["diem"]), 4),
            "quoc_gia_thap": thap["country_code"], "diem_thap": round(float(thap["diem"]), 4),
            "so_quoc_gia_xet": int(len(tap)),
        }

    #Q2
    def oa_theo_nam(self, df: pd.DataFrame) -> pd.DataFrame:
        ct = self.cong_trinh(df).dropna(subset=["la_oa"])
        bang = ct.groupby("publication_year", as_index=False).agg(
            so_cong_trinh=("id", "size"), so_oa=("la_oa", "sum")
        )
        bang["ty_le_oa_pct"] = 100 * bang["so_oa"].astype(float) / bang["so_cong_trinh"]
        return bang

    def co_cau_oa(self, df: pd.DataFrame) -> pd.DataFrame:
        ct = self.cong_trinh(df).dropna(subset=["oa_status"])
        bang = pd.crosstab(ct["publication_year"], ct["oa_status"], normalize="index") * 100
        return bang.reset_index()

    #Q3
    def oa_theo_nhom_thu_nhap(self, df: pd.DataFrame) -> pd.DataFrame:
        """Một công trình được tính một lần cho mỗi nhóm thu nhập có tác giả tham gia."""
        bo = df[~df["nhom_thu_nhap"].isin([KHONG_RO, CHUA_PHAN_LOAI])]
        if self._pham_vi == "nhom_quan_tam":
            bo = bo[bo["country_code"].isin(self._nhom)]
        bo = bo.drop_duplicates(["id", "nhom_thu_nhap"]).dropna(subset=["la_oa"])
        bang = bo.groupby(["publication_year", "nhom_thu_nhap"], as_index=False).agg(
            so_cong_trinh=("id", "size"), so_oa=("la_oa", "sum")
        )
        bang["ty_le_oa_pct"] = 100 * bang["so_oa"].astype(float) / bang["so_cong_trinh"]
        thu_tu = {n: i for i, n in enumerate(THU_TU_NHOM)}
        return bang.sort_values(
            ["publication_year", "nhom_thu_nhap"], key=lambda c: c.map(thu_tu) if c.name == "nhom_thu_nhap" else c,
            kind="stable",
        ).reset_index(drop=True)

    #Nhóm quan tâm so với toàn bộ
    def so_sanh_nhom_quan_tam(self, df: pd.DataFrame) -> pd.DataFrame:
        ct = self.cong_trinh(df).dropna(subset=["la_oa"])
        id_nhom = set(df.loc[df["country_code"].isin(self._nhom), "id"])
        ct = ct.assign(thuoc_nhom=ct["id"].isin(id_nhom))
        tong = ct.groupby("publication_year").agg(so_cong_trinh=("id", "size"), ty_le_oa_pct=("la_oa", "mean"))
        nhom = ct[ct["thuoc_nhom"]].groupby("publication_year").agg(
            so_cong_trinh_nhom=("id", "size"), ty_le_oa_nhom_pct=("la_oa", "mean")
        )
        bang = tong.join(nhom, how="left").fillna({"so_cong_trinh_nhom": 0})
        bang["ty_le_oa_pct"] = 100 * bang["ty_le_oa_pct"].astype(float)
        bang["ty_le_oa_nhom_pct"] = 100 * bang["ty_le_oa_nhom_pct"].astype(float)
        bang["thi_phan_nhom_pct"] = 100 * bang["so_cong_trinh_nhom"] / bang["so_cong_trinh"]
        return bang.reset_index()

    #Bảng so sánh phương pháp
    def so_sanh_phuong_phap(self, df: pd.DataFrame, cac_nguong: list[int]) -> pd.DataFrame:
        dong = []
        for cach in ("day_du", "phan_doan"):
            bang = self.thi_phan(df, cach)
            for nguong in cac_nguong:
                ts = self.ty_so_cao_thap(bang, nguong, self._top)
                dong.append({
                    "cach_dem": cach, "nguong": nguong,
                    "quoc_gia_1": bang.iloc[0]["country_code"],
                    "thi_phan_1_pct": round(float(bang.iloc[0]["thi_phan_pct"]), 2),
                    "ty_so_cao_thap_top": ts["ty_so"],
                    "so_quoc_gia_xet": ts["so_quoc_gia_xet"],
                })
        return pd.DataFrame(dong)

    def tong_quan(self, df: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame([{
            "so_dong": len(df),
            "so_cong_trinh": int(df["id"].nunique()),
            "so_cong_trinh_khong_ro_quoc_gia": int(df.loc[df["country_code"] == KHONG_RO, "id"].nunique()),
            "so_quoc_gia": int(df.loc[df["country_code"] != KHONG_RO, "country_code"].nunique()),
            "pham_vi": self._pham_vi,
        }])


def tong_hop(
    df: pd.DataFrame,
    ma_nhom_quan_tam: list[str] | None = None,
    pham_vi: str = "toan_bo",
    so_quoc_gia_top: int = 10,
    cac_nguong: list[int] | None = None,
) -> dict[str, pd.DataFrame]:
    """Hàm công khai: trả về từ điển các bảng tổng hợp."""
    bo = BoTongHop(ma_nhom_quan_tam, pham_vi, so_quoc_gia_top)
    bo.kiem_tra(df)
    du_lieu = bo.loc_pham_vi(df)
    if du_lieu.empty:
        raise DuLieuRongError("tong_hop: không còn công trình nào trong phạm vi phân tích.")
    bang = {
        "tong_quan": bo.tong_quan(du_lieu),
        "thi_phan_day_du": bo.thi_phan(du_lieu, "day_du"),
        "thi_phan_phan_doan": bo.thi_phan(du_lieu, "phan_doan"),
        "oa_theo_nam": bo.oa_theo_nam(du_lieu),
        "co_cau_oa": bo.co_cau_oa(du_lieu),
        "oa_theo_nhom_thu_nhap": bo.oa_theo_nhom_thu_nhap(du_lieu),
        "so_sanh_phuong_phap": bo.so_sanh_phuong_phap(du_lieu, cac_nguong or [100, 500]),
    }
    if ma_nhom_quan_tam:
        bang["so_sanh_nhom_quan_tam"] = bo.so_sanh_nhom_quan_tam(df)
    return bang


class BoTraLoiCauHoi:
    """Rút các con số trả lời Q1–Q3 từ bảng tổng hợp, thành từ điển ghi ra tom_tat.json."""

    def __init__(self, cach_dem: str, nguong: int, so_quoc_gia_top: int, seed: int, ten_nhom: str = "") -> None:
        self._cach_dem = cach_dem
        self._nguong = nguong
        self._top = so_quoc_gia_top
        self._seed = seed
        self._ten_nhom = ten_nhom

    @staticmethod
    def _lam_tron(x: float) -> float:
        return round(float(x), 2)

    def _q1(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        tp = bang[f"thi_phan_{self._cach_dem}"]
        top = tp.head(self._top)
        return {
            "cach_dem": self._cach_dem,
            "top": [
                {"quoc_gia": r.country_code, "diem": self._lam_tron(r.diem), "thi_phan_pct": self._lam_tron(r.thi_phan_pct)}
                for r in top.itertuples()
            ],
            "thi_phan_top_cong_lai_pct": self._lam_tron(top["thi_phan_pct"].sum()),
            "nguong_toi_thieu": self._nguong,
            "ty_so_cao_thap_top": BoTongHop.ty_so_cao_thap(tp, self._nguong, self._top),
            "ty_so_cao_thap_toan_bo": BoTongHop.ty_so_cao_thap(tp, self._nguong),
        }

    def _q2(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        oa = bang["oa_theo_nam"].sort_values("publication_year")
        dau, cuoi = oa.iloc[0], oa.iloc[-1]
        return {
            "ty_le_oa_theo_nam_pct": {int(r.publication_year): self._lam_tron(r.ty_le_oa_pct) for r in oa.itertuples()},
            "nam_dau": int(dau["publication_year"]),
            "nam_cuoi": int(cuoi["publication_year"]),
            "thay_doi_diem_pct": self._lam_tron(cuoi["ty_le_oa_pct"] - dau["ty_le_oa_pct"]),
        }

    def _q3(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        nhom = bang["oa_theo_nhom_thu_nhap"]
        ket_qua: dict[str, Any] = {}
        for ten, g in nhom.groupby("nhom_thu_nhap", sort=False):
            g = g.sort_values("publication_year")
            ket_qua[ten] = {
                "ty_le_oa_theo_nam_pct": {int(r.publication_year): self._lam_tron(r.ty_le_oa_pct) for r in g.itertuples()},
                "ty_le_oa_ca_giai_doan_pct": self._lam_tron(100 * g["so_oa"].sum() / g["so_cong_trinh"].sum()),
                "thay_doi_diem_pct": self._lam_tron(g["ty_le_oa_pct"].iloc[-1] - g["ty_le_oa_pct"].iloc[0]),
                "so_cong_trinh": int(g["so_cong_trinh"].sum()),
            }
        return ket_qua

    def _nhom_quan_tam(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any] | None:
        if "so_sanh_nhom_quan_tam" not in bang:
            return None
        ss = bang["so_sanh_nhom_quan_tam"]
        return {
            "ten": self._ten_nhom,
            "theo_nam": [
                {"nam": int(r.publication_year),
                 "thi_phan_nhom_pct": self._lam_tron(r.thi_phan_nhom_pct),
                 "ty_le_oa_nhom_pct": None if pd.isna(r.ty_le_oa_nhom_pct) else self._lam_tron(r.ty_le_oa_nhom_pct),
                 "ty_le_oa_toan_bo_pct": self._lam_tron(r.ty_le_oa_pct)}
                for r in ss.itertuples()
            ],
        }

    def tra_loi(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        thieu = [k for k in ("tong_quan", f"thi_phan_{self._cach_dem}", "oa_theo_nam", "oa_theo_nhom_thu_nhap") if k not in bang]
        if thieu:
            raise LoiDuAn(f"tra_loi_cau_hoi: thiếu bảng {thieu}.")
        tq = bang["tong_quan"].iloc[0]
        return {
            "seed": self._seed,
            "pham_vi": str(tq["pham_vi"]),
            "so_dong": int(tq["so_dong"]),
            "so_cong_trinh": int(tq["so_cong_trinh"]),
            "so_quoc_gia": int(tq["so_quoc_gia"]),
            "ket_qua": {
                "q1_thi_phan_quoc_gia": self._q1(bang),
                "q2_oa_theo_nam": self._q2(bang),
                "q3_oa_theo_nhom_thu_nhap": self._q3(bang),
                "nhom_quan_tam": self._nhom_quan_tam(bang),
            },
            "so_sanh_phuong_phap": bang["so_sanh_phuong_phap"].to_dict(orient="records")
            if "so_sanh_phuong_phap" in bang else [],
        }


def tra_loi_cau_hoi(
    bang: dict[str, pd.DataFrame],
    cach_dem: str = "day_du",
    nguong: int = 100,
    so_quoc_gia_top: int = 10,
    seed: int = 20262,
    ten_nhom: str = "",
) -> dict[str, Any]:
    """Hàm công khai: từ điển kết quả cho tom_tat.json."""
    return BoTraLoiCauHoi(cach_dem, nguong, so_quoc_gia_top, seed, ten_nhom).tra_loi(bang)
