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

    # ----------------------------------------------------------------- Nhóm quan tâm
    def so_sanh_nhom_quan_tam(self, df: pd.DataFrame) -> pd.DataFrame:
        """Theo năm: thị phần và tỷ lệ OA của nhóm quan tâm (ASEAN) so với toàn bộ.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang moi nam mot dong.
        """
        ct = self.cong_trinh(df)
        ct = ct[ct["la_oa"].notna()].copy()
        id_trong_nhom = set(df.loc[df["country_code"].isin(self._nhom), "id"])
        ct["thuoc_nhom"] = ct["id"].isin(id_trong_nhom)

        tat_ca = ct.groupby("publication_year")
        tong = pd.DataFrame({
            "so_cong_trinh": tat_ca.size(),
            "ty_le_oa_pct": tat_ca["la_oa"].mean(),   # trung bình của 0/1 = tỷ lệ
        })
        trong_nhom = ct[ct["thuoc_nhom"]].groupby("publication_year")
        nhom = pd.DataFrame({
            "so_cong_trinh_nhom": trong_nhom.size(),
            "ty_le_oa_nhom_pct": trong_nhom["la_oa"].mean(),
        })

        # Ghép hai bảng theo năm; năm nhóm không có bài thì số bài = 0.
        bang = tong.join(nhom, how="left")
        bang["so_cong_trinh_nhom"] = bang["so_cong_trinh_nhom"].fillna(0)
        bang["ty_le_oa_pct"] = 100 * bang["ty_le_oa_pct"].astype(float)
        bang["ty_le_oa_nhom_pct"] = 100 * bang["ty_le_oa_nhom_pct"].astype(float)
        bang["thi_phan_nhom_pct"] = 100 * bang["so_cong_trinh_nhom"] / bang["so_cong_trinh"]
        return bang.reset_index()

    # ----------------------------------------------------------------- So sánh phương pháp
    def so_sanh_phuong_phap(self, df: pd.DataFrame, cac_nguong: list[int]) -> pd.DataFrame:
        """Đổi cách đếm và ngưỡng xem kết luận Q1 có đổi không.

        Tỷ số trong top-N thường không đổi theo ngưỡng (nước top-N đều vượt ngưỡng), nên
        bảng ghi thêm tỷ số trên mọi quốc gia đạt ngưỡng: đây mới là chỗ ngưỡng có tác dụng.

        Tham so:
            df: bang da xu ly.
            cac_nguong: cac nguong so cong trinh can thu.

        Tra ve:
            Bang moi (cach dem, nguong) mot dong.
        """
        dong = []
        for cach in CAC_CACH_DEM:
            bang = self.thi_phan(df, cach)
            for nguong in cac_nguong:
                ts = self.ty_so_cao_thap(bang, nguong, self._top)
                ts_toan_bo = self.ty_so_cao_thap(bang, nguong)
                dong.append({
                    "cach_dem": cach,
                    "nguong": nguong,
                    "quoc_gia_1": bang.iloc[0]["country_code"],
                    "thi_phan_1_pct": round(float(bang.iloc[0]["thi_phan_pct"]), 2),
                    "thi_phan_top_cong_lai_pct": round(
                        float(bang.head(self._top)["thi_phan_pct"].sum()), 2),
                    "ty_so_cao_thap_top": ts["ty_so"],
                    "so_quoc_gia_xet": ts["so_quoc_gia_xet"],
                    "ty_so_cao_thap_toan_bo": ts_toan_bo["ty_so"],
                    "so_quoc_gia_xet_toan_bo": ts_toan_bo["so_quoc_gia_xet"],
                })
        return pd.DataFrame(dong)

    def doi_chieu_co_quoc_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """So sánh bài suy được quốc gia với bài 'khong_ro' để xem Q1, Q3 có bị lệch mẫu.

        Q1 và Q3 chỉ dùng bài có quốc gia. Nếu hai nhóm khác nhau rõ về tỷ lệ OA hay hình thức
        OA thì kết luận Q1, Q3 không đại diện cho toàn bộ bài.

        Trả về:
            Bảng hai dòng (co_quoc_gia True/False): so_cong_trinh, ty_trong_pct, ty_le_oa_pct
            và tỷ lệ (%) từng oa_status.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang hai dong: co quoc gia va khong_ro.
        """
        ct = self._gan_co_quoc_gia(df)
        theo_nhom = ct.groupby("co_quoc_gia")
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nhom.size(),
            "ty_le_oa_pct": 100 * theo_nhom["la_oa"].mean().astype(float),
        })
        bang["ty_trong_pct"] = 100 * bang["so_cong_trinh"] / len(ct)
        co_cau = pd.crosstab(ct["co_quoc_gia"], ct["oa_status"], normalize="index") * 100
        co_cau.columns = [f"{cot}_pct" for cot in co_cau.columns]
        bang = bang.join(co_cau)
        return bang.reset_index()

    def _gan_co_quoc_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Mỗi công trình một dòng, thêm cột co_quoc_gia (True nếu suy được ít nhất một nước)."""
        ct = self.cong_trinh(df).copy()
        id_co_qg = set(df.loc[df["country_code"] != KHONG_RO, "id"])
        ct["co_quoc_gia"] = ct["id"].isin(id_co_qg)
        return ct

    def oa_theo_nam_co_quoc_gia(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tỷ lệ OA theo năm, tách bài có quốc gia và bài 'khong_ro'.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang moi (nam, nhom) mot dong.
        """
        ct = self._gan_co_quoc_gia(df)
        ct = ct[ct["la_oa"].notna()]
        theo_nhom = ct.groupby(["co_quoc_gia", "publication_year"])
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nhom.size(),
            "so_oa": theo_nhom["la_oa"].sum(),
        }).reset_index()
        bang["ty_le_oa_pct"] = self._ty_le_oa(bang["so_oa"], bang["so_cong_trinh"])
        return bang

    def theo_nha_xuat_ban(self, df: pd.DataFrame, so_nxb: int = 15) -> pd.DataFrame:
        """Nhà xuất bản nào có (và không có) đơn vị công tác: giải thích vì sao thiếu quốc gia.

        Mỗi dòng một nhà xuất bản (top `so_nxb` theo số bài, còn lại gộp 'Khác'): số bài, tỷ
        trọng trong toàn bộ, % bài suy được quốc gia, tỷ trọng trong mẫu có quốc gia (mẫu của
        Q1, Q3) và tỷ lệ OA.

        Tham so:
            df: bang da xu ly.
            so_nxb: so nha xuat ban lon nhat duoc tach rieng.

        Tra ve:
            Bang moi nha xuat ban mot dong, dong 'Khac' o cuoi.
        """
        ct = self._gan_co_quoc_gia(df)
        nxb = ct["nha_xuat_ban"].fillna("(không rõ)").astype(str)
        top = list(nxb.value_counts().head(so_nxb).index)
        ct["nxb"] = nxb.where(nxb.isin(top), "Khác")

        theo_nxb = ct.groupby("nxb")
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nxb.size(),
            "so_co_quoc_gia": theo_nxb["co_quoc_gia"].sum(),
            "ty_le_oa_pct": 100 * theo_nxb["la_oa"].mean().astype(float),
        })
        bang["ty_trong_toan_bo_pct"] = 100 * bang["so_cong_trinh"] / len(ct)
        bang["ty_le_co_quoc_gia_pct"] = 100 * bang["so_co_quoc_gia"] / bang["so_cong_trinh"]
        tong_co_qg = int(ct["co_quoc_gia"].sum())
        if tong_co_qg:
            bang["ty_trong_mau_co_quoc_gia_pct"] = 100 * bang["so_co_quoc_gia"] / tong_co_qg
        else:
            bang["ty_trong_mau_co_quoc_gia_pct"] = 0.0
        # 'Khác' luôn đứng cuối; các nhà xuất bản khác xếp theo số bài giảm dần.
        bang["_khac"] = bang.index == "Khác"
        bang = bang.sort_values(["_khac", "so_cong_trinh"], ascending=[True, False])
        bang = bang.drop(columns=["_khac"])
        bang.index.name = "nha_xuat_ban"
        return bang.reset_index()

    def tong_quan(self, df: pd.DataFrame) -> pd.DataFrame:
        """Một dòng: số dòng, số bài, số bài không rõ quốc gia, số quốc gia, phạm vi.

        Tham so:
            df: bang da xu ly.

        Tra ve:
            Bang mot dong.
        """
        khong_ro = df["country_code"] == KHONG_RO
        return pd.DataFrame([{
            "so_dong": len(df),
            "so_cong_trinh": int(df["id"].nunique()),
            "so_cong_trinh_khong_ro_quoc_gia": int(df.loc[khong_ro, "id"].nunique()),
            "so_quoc_gia": int(df.loc[~khong_ro, "country_code"].nunique()),
            "pham_vi": self._pham_vi,
        }])

    # ----------------------------------------------------------------- Q3
    def nhom_dan_dau(self, df: pd.DataFrame, cach_dem: str = DEM_DAY_DU) -> list[str]:
        """Ma ISO-2 cua `so_quoc_gia_top` quoc gia co diem cao nhat.

        Tham so:
            df: bang da xu ly.
            cach_dem: 'day_du' hoac 'phan_doan'.

        Tra ve:
            Danh sach ma ISO-2, cao nhat truoc.
        """
        bang = self.thi_phan(df, cach_dem)
        return list(bang.head(self._top)["country_code"])

    @staticmethod
    def gan_nhom_dan_dau(df: pd.DataFrame, dan_dau: list[str]) -> pd.DataFrame:
        """Moi cong trinh mot dong, cot nhom = 'dan_dau' neu co tac gia thuoc nhom dan dau.

        Cong trinh chi co quoc gia 'khong_ro' bi loai vi khong xep duoc nhom.

        Tham so:
            df: bang da xu ly.
            dan_dau: ma ISO-2 cua nhom dan dau.

        Tra ve:
            Bang moi cong trinh mot dong, them cot nhom.
        """
        co_qg = df[df["country_code"] != KHONG_RO]
        id_dan_dau = set(co_qg.loc[co_qg["country_code"].isin(dan_dau), "id"])
        ct = co_qg.drop_duplicates("id").copy()
        cac_nhom = []
        for ma_id in ct["id"]:
            if ma_id in id_dan_dau:
                cac_nhom.append(NHOM_DAN_DAU)
            else:
                cac_nhom.append(NHOM_CON_LAI)
        ct["nhom"] = cac_nhom
        return ct

    def hinh_thuc_oa_theo_nhom(
        self, df: pd.DataFrame, dan_dau: list[str], hinh_thuc: dict[str, str]
    ) -> pd.DataFrame:
        """Co cau hinh thuc truy cap mo (%) cua nhom dan dau va phan con lai theo nam.

        Tham so:
            df: bang da ghep nguon.
            dan_dau: ma quoc gia nhom dan dau.
            hinh_thuc: anh xa oa_status sang hinh thuc (tra_phi, kim_cuong, dong).

        Tra ve:
            Bang dai: nhom, publication_year, hinh_thuc, so_cong_trinh, ty_le_pct;
            dong publication_year = 0 la ca giai doan.
        """
        ct = self.gan_nhom_dan_dau(df, dan_dau)
        ct = ct[ct["oa_status"].notna()].copy()

        # gold/hybrid -> tra_phi; diamond -> kim_cuong; closed -> dong; lạ -> khong_ro.
        cac_hinh_thuc = []
        for oa in ct["oa_status"]:
            cac_hinh_thuc.append(hinh_thuc.get(oa, KHONG_RO))
        ct["hinh_thuc"] = cac_hinh_thuc

        # Mẹo: thêm một bản sao có năm = 0 để một lần groupby ra cả từng năm lẫn cả giai đoạn.
        ca_giai_doan = ct.copy()
        ca_giai_doan["publication_year"] = 0
        bo = pd.concat([ct, ca_giai_doan], ignore_index=True)

        bang = bo.groupby(["nhom", "publication_year", "hinh_thuc"]).size()
        bang = bang.reset_index(name="so_cong_trinh")
        # Tổng số bài theo (nhóm, năm) để chia ra phần trăm.
        tong = bo.groupby(["nhom", "publication_year"]).size()
        cac_ty_le = []
        for nhom, nam, so in zip(bang["nhom"], bang["publication_year"], bang["so_cong_trinh"]):
            cac_ty_le.append(100 * so / tong[(nhom, nam)])
        bang["ty_le_pct"] = cac_ty_le

        return _sap_xep_theo_thu_tu(bang, ["nhom", "publication_year", "hinh_thuc"],
                                    "hinh_thuc", THU_TU_HINH_THUC)

    def oa_theo_nam_theo_nhom(self, df: pd.DataFrame, dan_dau: list[str]) -> pd.DataFrame:
        """Ty le OA (%) theo nam cua nhom dan dau va phan con lai.

        Tham so:
            df: bang da xu ly.
            dan_dau: ma ISO-2 cua nhom dan dau.

        Tra ve:
            Bang moi (nam, nhom) mot dong.
        """
        ct = self.gan_nhom_dan_dau(df, dan_dau)
        ct = ct[ct["la_oa"].notna()]
        theo_nhom = ct.groupby(["nhom", "publication_year"])
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nhom.size(),
            "so_oa": theo_nhom["la_oa"].sum(),
        }).reset_index()
        bang["ty_le_oa_pct"] = self._ty_le_oa(bang["so_oa"], bang["so_cong_trinh"])
        return bang

    # ----------------------------------------------------------------- Đối chiếu nguồn
    @staticmethod
    def _dem_gia_tri(cot: pd.Series) -> pd.DataFrame:
        """Bang 2 cot: nguon, so_cong_trinh (dem moi gia tri xuat hien bao nhieu lan)."""
        dem = cot.value_counts()
        return pd.DataFrame({"nguon": list(dem.index), "so_cong_trinh": list(dem.values)})

    @staticmethod
    def doi_chieu_nguon(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
        """Bang kiem tra nguon: nguon quyet dinh phan loai OA, nguon quoc gia.

        Tham so:
            df: bang da ghep nguon.

        Tra ve:
            {ten bang: DataFrame}; bang nao thieu cot thi bo qua.
        """
        ct = df.drop_duplicates("id")
        bang: dict[str, pd.DataFrame] = {}
        if "nguon_phan_loai" in ct.columns:
            bang["nguon_phan_loai_oa"] = BoTongHop._dem_gia_tri(ct["nguon_phan_loai"])
        if "nguon_quoc_gia" in ct.columns:
            bang["nguon_quoc_gia"] = BoTongHop._dem_gia_tri(ct["nguon_quoc_gia"])
        return bang

    # ----------------------------------------------------------------- Tổng hợp tuỳ ý
    def theo_cot(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tong hop so cong trinh, so OA, ty le OA va diem phan doan theo cac cot cho truoc.

        Tham so:
            df: bang da xu ly.
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            Bang moi nhom mot dong.

        Ngoai le:
            LoiDuAn: khi `theo` rong.
            ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        """
        if len(theo) == 0:
            raise LoiDuAn("tong_hop: danh sách cột 'theo' rỗng.")
        thieu = []
        for cot in theo:
            if cot not in df.columns:
                thieu.append(cot)
        if thieu:
            raise ThieuCotError(f"tong_hop: không có cột {thieu} trong bảng.")

        bo = df.drop_duplicates(["id"] + list(theo))
        # dropna=False: giữ cả nhóm có giá trị thiếu (mặc định pandas lặng lẽ bỏ nhóm đó).
        theo_nhom = bo.groupby(list(theo), dropna=False)
        bang = pd.DataFrame({
            "so_cong_trinh": theo_nhom["id"].nunique(),
            "so_oa": theo_nhom["la_oa"].sum(),
            "diem_phan_doan": theo_nhom["trong_so"].sum(),
        }).reset_index()
        bang["ty_le_oa_pct"] = self._ty_le_oa(bang["so_oa"], bang["so_cong_trinh"])
        return bang.sort_values(list(theo), kind="stable").reset_index(drop=True)


def tao_bang_tong_hop(df: pd.DataFrame, cau_hinh: CauHinh) -> dict[str, pd.DataFrame]:
    """Tao moi bang tong hop phuc vu tra loi cau hoi va ve bieu do.

    Tham so:
        df: bang da lam sach va ghep nguon.
        cau_hinh: tham so phan tich (top, nguong, nhom quan tam, hinh thuc OA).

    Tra ve:
        Tu dien ten bang -> DataFrame.

    Ngoai le:
        DuLieuRongError, ThieuCotError: khi bang dau vao khong hop le.
    """
    _, ma_nhom = cau_hinh.nhom_quan_tam
    bo = BoTongHop(ma_nhom, cau_hinh.pham_vi, cau_hinh.so_quoc_gia_top)
    bo.kiem_tra(df)
    du_lieu = bo.loc_pham_vi(df)
    if du_lieu.empty:
        raise DuLieuRongError("tong_hop: không còn công trình nào trong phạm vi phân tích.")

    # Nhóm dẫn đầu tính một lần, dùng chung cho các bảng Q3.
    dan_dau = bo.nhom_dan_dau(du_lieu, cau_hinh.cach_dem_quoc_gia)
    bang_dan_dau = pd.DataFrame({
        "xep_hang": list(range(1, len(dan_dau) + 1)),
        "country_code": dan_dau,
    })

    bang = {}
    bang["tong_quan"] = bo.tong_quan(du_lieu)
    bang[f"thi_phan_{DEM_DAY_DU}"] = bo.thi_phan(du_lieu, DEM_DAY_DU)
    bang[f"thi_phan_{DEM_PHAN_DOAN}"] = bo.thi_phan(du_lieu, DEM_PHAN_DOAN)
    bang["oa_theo_nam"] = bo.oa_theo_nam(du_lieu)
    bang["co_cau_oa"] = bo.co_cau_oa(du_lieu)
    bang["so_sanh_phuong_phap"] = bo.so_sanh_phuong_phap(du_lieu, cau_hinh.cac_nguong)
    bang["nhom_dan_dau"] = bang_dan_dau
    bang["oa_theo_nam_theo_nhom"] = bo.oa_theo_nam_theo_nhom(du_lieu, dan_dau)
    bang["hinh_thuc_oa_theo_nhom"] = bo.hinh_thuc_oa_theo_nhom(
        du_lieu, dan_dau, cau_hinh.hinh_thuc_oa)

    # Bảng nhóm quan tâm chỉ có khi cấu hình có khai báo nhóm.
    if ma_nhom:
        bang["so_sanh_nhom_quan_tam"] = bo.so_sanh_nhom_quan_tam(df)

    cac_bang_doi_chieu = bo.doi_chieu_nguon(du_lieu)
    for ten, bang_con in cac_bang_doi_chieu.items():
        bang[ten] = bang_con
    bang["doi_chieu_co_quoc_gia"] = bo.doi_chieu_co_quoc_gia(du_lieu)
    bang["oa_theo_nam_co_quoc_gia"] = bo.oa_theo_nam_co_quoc_gia(du_lieu)
    if "nha_xuat_ban" in du_lieu.columns:
        bang["co_quoc_gia_theo_nha_xuat_ban"] = bo.theo_nha_xuat_ban(du_lieu)
    return bang


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach (va ghep nguon).
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem so_cong_trinh, so_oa, diem_phan_doan,
        ty_le_oa_pct.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` hoac cot phan tich khong co trong df.
        DuLieuRongError: khi df rong.
        LoiDuAn: khi `theo` rong.
    """
    kiem_tra_bang(df, ["id", "la_oa", "trong_so"], "tong_hop")
    bo = BoTongHop()
    return bo.theo_cot(df, theo)


class BoTraLoiCauHoi:
    """Rút các con số trả lời Q1–Q3 từ bảng tổng hợp, thành từ điển ghi ra tom_tat.json."""

    def __init__(
        self, cach_dem: str, nguong: int, so_quoc_gia_top: int, seed: int, ten_nhom: str = ""
    ) -> None:
        self._cach_dem = cach_dem
        self._nguong = nguong
        self._top = so_quoc_gia_top
        self._seed = seed
        self._ten_nhom = ten_nhom

    @staticmethod
    def _lam_tron(x: float) -> float:
        """Làm tròn 2 chữ số; ép float vì kiểu số của NumPy không ghi JSON gọn."""
        return round(float(x), 2)

    @classmethod
    def _theo_nam(cls, bang: pd.DataFrame) -> dict[int, float]:
        """{nam: ty_le_oa_pct lam tron} tu bang co cot publication_year, ty_le_oa_pct."""
        ket_qua = {}
        for nam, ty_le in zip(bang["publication_year"], bang["ty_le_oa_pct"]):
            ket_qua[int(nam)] = cls._lam_tron(ty_le)
        return ket_qua

    def _q1(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        tp = bang[f"thi_phan_{self._cach_dem}"]
        top = tp.head(self._top)
        danh_sach_top = []
        for ma, diem, thi_phan in zip(top["country_code"], top["diem"], top["thi_phan_pct"]):
            danh_sach_top.append({
                "quoc_gia": ma,
                "diem": self._lam_tron(diem),
                "thi_phan_pct": self._lam_tron(thi_phan),
            })
        # Đếm đầy đủ: bài nhiều nước tính cho mỗi nước nên tổng thị phần mọi nước > 100%.
        # Ghi tổng này để người đọc không hiểu nhầm thị phần top-N là "% số bài".
        tong_moi_qg = self._lam_tron(tp["thi_phan_pct"].sum())
        if self._cach_dem == DEM_DAY_DU:
            ghi_chu = (f"Đếm đầy đủ: tổng thị phần mọi quốc gia là {tong_moi_qg}% (> 100% do "
                       "bài hợp tác nhiều nước). Thị phần là % số bài có mặt quốc gia đó, "
                       "không cộng dồn thành % số bài.")
        else:
            ghi_chu = "Đếm phân đoạn: tổng thị phần mọi quốc gia bằng 100%."
        return {
            "cach_dem": self._cach_dem,
            "top": danh_sach_top,
            "thi_phan_top_cong_lai_pct": self._lam_tron(top["thi_phan_pct"].sum()),
            "tong_thi_phan_moi_quoc_gia_pct": tong_moi_qg,
            "ghi_chu_thi_phan": ghi_chu,
            "nguong_toi_thieu": self._nguong,
            "ty_so_cao_thap_top": BoTongHop.ty_so_cao_thap(tp, self._nguong, self._top),
            "ty_so_cao_thap_toan_bo": BoTongHop.ty_so_cao_thap(tp, self._nguong),
        }

    def _q2(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        oa = bang["oa_theo_nam"].sort_values("publication_year")
        dau = oa.iloc[0]
        cuoi = oa.iloc[-1]
        return {
            "ty_le_oa_theo_nam_pct": self._theo_nam(oa),
            "nam_dau": int(dau["publication_year"]),
            "nam_cuoi": int(cuoi["publication_year"]),
            "thay_doi_diem_pct": self._lam_tron(cuoi["ty_le_oa_pct"] - dau["ty_le_oa_pct"]),
        }

    def _nhom_quan_tam(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any] | None:
        if "so_sanh_nhom_quan_tam" not in bang:
            return None
        ss = bang["so_sanh_nhom_quan_tam"]
        theo_nam = []
        for i in range(len(ss)):
            hang = ss.iloc[i]
            ty_le_nhom = hang["ty_le_oa_nhom_pct"]
            if pd.isna(ty_le_nhom):
                ty_le_nhom = None
            else:
                ty_le_nhom = self._lam_tron(ty_le_nhom)
            theo_nam.append({
                "nam": int(hang["publication_year"]),
                "thi_phan_nhom_pct": self._lam_tron(hang["thi_phan_nhom_pct"]),
                "ty_le_oa_nhom_pct": ty_le_nhom,
                "ty_le_oa_toan_bo_pct": self._lam_tron(hang["ty_le_oa_pct"]),
            })
        return {"ten": self._ten_nhom, "theo_nam": theo_nam}

    def _doi_chieu_quoc_gia(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any] | None:
        """{co_quoc_gia / khong_ro_quoc_gia: so bai, ty trong, ty le OA, co cau oa_status}."""
        if "doi_chieu_co_quoc_gia" not in bang:
            return None
        ket_qua: dict[str, Any] = {}
        for _, hang in bang["doi_chieu_co_quoc_gia"].iterrows():
            ten = "co_quoc_gia" if bool(hang["co_quoc_gia"]) else "khong_ro_quoc_gia"
            muc: dict[str, Any] = {"so_cong_trinh": int(hang["so_cong_trinh"])}
            for cot, gia_tri in hang.items():
                if cot.endswith("_pct") and not pd.isna(gia_tri):
                    muc[cot] = self._lam_tron(gia_tri)
            ket_qua[ten] = muc
        if "co_quoc_gia_theo_nha_xuat_ban" in bang:
            nxb = bang["co_quoc_gia_theo_nha_xuat_ban"]
            nxb = nxb[nxb["nha_xuat_ban"] != "Khác"].head(5)
            ket_qua["theo_nha_xuat_ban_top5"] = [
                {"nha_xuat_ban": str(h["nha_xuat_ban"]),
                 "so_cong_trinh": int(h["so_cong_trinh"]),
                 "ty_le_co_quoc_gia_pct": self._lam_tron(h["ty_le_co_quoc_gia_pct"]),
                 "ty_trong_mau_co_quoc_gia_pct": self._lam_tron(h["ty_trong_mau_co_quoc_gia_pct"])}
                for _, h in nxb.iterrows()
            ]
        return ket_qua

    def _q3(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any] | None:
        if "hinh_thuc_oa_theo_nhom" not in bang:
            return None
        ht = bang["hinh_thuc_oa_theo_nhom"]
        ca_ky = ht[ht["publication_year"] == 0]           # năm 0 = cả giai đoạn

        # Cơ cấu hình thức OA cả giai đoạn: {nhóm: {hình thức: %}}.
        co_cau: dict[str, dict[str, float]] = {}
        for nhom, g in ca_ky.groupby("nhom", sort=True):
            co_cau[nhom] = {}
            for hinh_thuc, ty_le in zip(g["hinh_thuc"], g["ty_le_pct"]):
                co_cau[nhom][hinh_thuc] = self._lam_tron(ty_le)

        oa_nhom = bang["oa_theo_nam_theo_nhom"]
        ty_le_oa = {}
        so_ct = {}
        for nhom, g in oa_nhom.groupby("nhom", sort=True):
            ty_le_oa[nhom] = self._theo_nam(g)
            so_ct[nhom] = int(g["so_cong_trinh"].sum())

        ket_qua: dict[str, Any] = {
            "nhom_dan_dau": list(bang["nhom_dan_dau"]["country_code"]),
            "so_cong_trinh": so_ct,
            "co_cau_hinh_thuc_oa_ca_giai_doan_pct": co_cau,
            "ty_le_oa_theo_nam_pct": ty_le_oa,
        }
        # Chênh lệch (điểm %) = nhóm dẫn đầu - phần còn lại.
        if NHOM_DAN_DAU in co_cau and NHOM_CON_LAI in co_cau:
            for ten in (TRA_PHI, KIM_CUONG):
                chenh = (co_cau[NHOM_DAN_DAU].get(ten, 0.0)
                         - co_cau[NHOM_CON_LAI].get(ten, 0.0))
                ket_qua[f"chenh_lech_{ten}_dan_dau_tru_con_lai_diem_pct"] = self._lam_tron(chenh)
        return ket_qua

    def tra_loi(self, bang: dict[str, pd.DataFrame]) -> dict[str, Any]:
        """Rut cac con so tra loi tu bang tong hop.

        Tham so:
            bang: tu dien bang do tao_bang_tong_hop tra ve.

        Tra ve:
            Tu dien ket qua san sang ghi JSON.

        Ngoai le:
            LoiDuAn: khi thieu mot bang bat buoc.
        """
        can = ["tong_quan", f"thi_phan_{self._cach_dem}", "oa_theo_nam"]
        thieu = []
        for ten in can:
            if ten not in bang:
                thieu.append(ten)
        if thieu:
            raise LoiDuAn(f"tra_loi_cau_hoi: thiếu bảng {thieu}.")

        tq = bang["tong_quan"].iloc[0]
        so_sanh = []
        if "so_sanh_phuong_phap" in bang:
            so_sanh = bang["so_sanh_phuong_phap"].to_dict(orient="records")
        return {
            "seed": self._seed,
            "pham_vi": str(tq["pham_vi"]),
            "so_dong": int(tq["so_dong"]),
            "so_cong_trinh": int(tq["so_cong_trinh"]),
            "so_quoc_gia": int(tq["so_quoc_gia"]),
            "ket_qua": {
                "q1_thi_phan_quoc_gia": self._q1(bang),
                "q2_oa_theo_nam": self._q2(bang),
                "q3_hinh_thuc_oa_dan_dau_va_con_lai": self._q3(bang),
                "nhom_quan_tam": self._nhom_quan_tam(bang),
                "doi_chieu_co_quoc_gia": self._doi_chieu_quoc_gia(bang),
            },
            "so_sanh_phuong_phap": so_sanh,
        }


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tinh cac con so tra loi cau hoi phan tich.

    Tham so:
        df: bang da lam sach va ghep nguon (cot trong COT_PHAN_TICH).

    Tra ve:
        Tu dien ket qua (seed, so_cong_trinh, ket_qua q1..q3, so_sanh_phuong_phap)
        dung de ghi khoa "ket_qua" cua ket_qua/tom_tat.json.

    Ngoai le:
        DuLieuRongError: khi bang rong hoac la_oa thieu toan bo.
        ThieuCotError: khi thieu cot phan tich.
    """
    cau_hinh = CauHinh.hien_hanh()
    bang = tao_bang_tong_hop(df, cau_hinh)
    ten_nhom, _ = cau_hinh.nhom_quan_tam
    bo = BoTraLoiCauHoi(
        cau_hinh.cach_dem_quoc_gia, cau_hinh.nguong_toi_thieu,
        cau_hinh.so_quoc_gia_top, cau_hinh.seed, ten_nhom,
    )
    return bo.tra_loi(bang)
