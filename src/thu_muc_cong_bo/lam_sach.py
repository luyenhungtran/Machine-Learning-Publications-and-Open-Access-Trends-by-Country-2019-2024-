"""Làm sạch bảng công trình thô (Crossref Works) và gán quốc gia tác giả qua ROR.

Mỗi bước làm sạch là một lớp con của BuocLamSach, có hàm ap_dung(df) nhận một bảng và trả
về một bảng MỚI, đồng thời đếm số giá trị đã xử lý vào self._da_xu_ly.
"""
from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np
import pandas as pd

from thu_muc_cong_bo.cau_hinh import CauHinh
from thu_muc_cong_bo.lop_co_so import (
    BuocLamSach,
    DuLieuRongError,
    LoiDuAn,
    kiem_tra_bang,
)
from thu_muc_cong_bo.nhay_cam import BuocAnDanh
from thu_muc_cong_bo.ror import COT_CHI_MUC, BoKhopToChuc, doc_chi_muc

logger = logging.getLogger(__name__)

KHONG_RO = "khong_ro"
COT_MAC_DINH = ["id", "doi", "title", "publication_year", "publication_date"]
TIEN_TO_DOI = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:)", re.IGNORECASE)
KHUON_DOI = re.compile(r"^10\.\d{4,9}/\S+$")
KHUON_ISSN = re.compile(r"^\d{4}-\d{3}[\dX]$")
NGAN = "|"  # ký tự nối nhiều giá trị trong một ô, ví dụ "1234-5678|8765-4321"


# ---------------------------------------------------------------------------
# Hàm phụ dùng chung
# ---------------------------------------------------------------------------

def _la_thieu(x: Any) -> bool:
    """Giá trị được coi là thiếu: None, NaN, NA, NaT hoặc chuỗi rỗng."""
    if x is None or x is pd.NA or x is pd.NaT:
        return True
    if isinstance(x, float) and np.isnan(x):
        return True
    if isinstance(x, str) and x.strip() == "":
        return True
    return False


def chuan_issn(x: Any) -> str | None:
    """Đưa ISSN về dạng 'XXXX-XXXX' viết hoa: '1234567x' -> '1234-567X'; thiếu -> None.

    Chuỗi không đủ 8 ký tự số/X vẫn được trả lại (đã viết hoa) để bước ép kiểu đếm là sai.
    """
    if _la_thieu(x):
        return None
    # Chỉ giữ chữ số và chữ X: "1234-567x" -> "1234567X".
    goc = re.sub(r"[^0-9Xx]", "", str(x)).upper()
    if len(goc) == 8:
        return goc[:4] + "-" + goc[4:]
    return str(x).strip().upper()


def chuan_giay_phep(x: str) -> str:
    """url giấy phép: bỏ khoảng trắng, 'http' -> 'https', bỏ '/' cuối, viết thường."""
    url = str(x).strip().lower()
    if url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    while url.endswith("/"):
        url = url[:-1]
    return url


def _gop_khoang_trang(x: Any) -> str | None:
    """'  A   b\\tc ' -> 'A b c'; thiếu -> None."""
    if _la_thieu(x):
        return None
    return " ".join(str(x).split())


def _chuan_danh_sach(o: Any, ham) -> tuple[str | None, int]:
    """Áp `ham` cho từng phần tử trong chuỗi 'a|b'; trả (chuỗi mới, số phần tử bị đổi).

    Ví dụ: _chuan_danh_sach("12345678|1234-5678", chuan_issn) -> ("1234-5678", 1).
    """
    if _la_thieu(o):
        return None, 0
    so_bi_doi = 0
    moi = []
    for phan in str(o).split(NGAN):
        if phan.strip() == "":
            continue
        phan_moi = ham(phan)
        if phan_moi != phan:
            so_bi_doi = so_bi_doi + 1
        # Bỏ phần tử rỗng và phần tử trùng sau khi chuẩn hoá.
        if phan_moi and phan_moi not in moi:
            moi.append(phan_moi)
    if len(moi) == 0:
        return None, so_bi_doi
    return NGAN.join(moi), so_bi_doi


# Các bước làm sạch

class BuocChuanDanhMuc(BuocLamSach):
    """Chuẩn hoá danh mục: DOI chữ thường, ISSN 'XXXX-XXXX', URL giấy phép, khoảng trắng
    tên tạp chí. `chi_tiet` = số giá trị bị đổi của từng cột."""

    def __init__(self) -> None:
        super().__init__()
        self.chi_tiet: dict[str, int] = {}

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        self.chi_tiet = {}

        # DOI: bỏ tiền tố "https://doi.org/" rồi viết thường.
        # DOI không phân biệt hoa thường nên "10.1/ABC" và "10.1/abc" là một. Bỏ tiền tố chỉ
        # là đổi cách ghi chứ không phải lỗi, nên chỉ đếm những DOI có chữ hoa bị hạ thường.
        if "doi" in ket_qua.columns:
            moi = []
            dem = 0
            for cu in ket_qua["doi"]:
                if _la_thieu(cu):
                    moi.append(None)
                    continue
                khong_tien_to = TIEN_TO_DOI.sub("", str(cu).strip())
                chu_thuong = khong_tien_to.lower()
                if chu_thuong != khong_tien_to:
                    dem = dem + 1
                moi.append(chu_thuong)
            ket_qua["doi"] = pd.Series(moi, index=ket_qua.index, dtype=object)
            self.chi_tiet["doi"] = dem

        # Các cột chứa nhiều giá trị nối bằng "|": mỗi cột một hàm chuẩn hoá riêng.
        cac_cot_danh_sach = [
            ("issn", chuan_issn),
            ("giay_phep", chuan_giay_phep),
        ]
        for cot, ham in cac_cot_danh_sach:
            if cot not in ket_qua.columns:
                continue
            moi = []
            dem = 0
            for cu in ket_qua[cot]:
                gia_tri, so_bi_doi = _chuan_danh_sach(cu, ham)
                moi.append(gia_tri)
                dem = dem + so_bi_doi
            ket_qua[cot] = pd.Series(moi, index=ket_qua.index, dtype=object)
            self.chi_tiet[cot] = dem

        if "ten_tap_chi" in ket_qua.columns:
            moi = []
            dem = 0
            for cu in ket_qua["ten_tap_chi"]:
                gia_tri = _gop_khoang_trang(cu)
                if gia_tri is not None and gia_tri != cu:
                    dem = dem + 1
                moi.append(gia_tri)
            ket_qua["ten_tap_chi"] = pd.Series(moi, index=ket_qua.index, dtype=object)
            self.chi_tiet["ten_tap_chi"] = dem

        tong = 0
        for so in self.chi_tiet.values():
            tong = tong + so
        self._da_xu_ly = tong
        return ket_qua


class BuocBoKhoangTrangTieuDe(BuocLamSach):
    """Gộp khoảng trắng thừa trong tiêu đề: bỏ đầu/cuối, nhiều dấu cách, tab, xuống dòng
    thành một dấu cách. `da_xu_ly` = số tiêu đề bị đổi."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        self._da_xu_ly = 0
        if "title" not in ket_qua.columns:
            return ket_qua
        moi = []
        for cu in ket_qua["title"]:
            gia_tri = _gop_khoang_trang(cu)
            if gia_tri is not None and gia_tri != cu:
                self._da_xu_ly = self._da_xu_ly + 1
            moi.append(gia_tri)
        ket_qua["title"] = pd.Series(moi, index=ket_qua.index, dtype=object)
        return ket_qua


class BuocChuanKieu(BuocLamSach):
    """Ép kiểu: năm về Int64, ngày về datetime, doi/issn sai khuôn bỏ đi; đếm ô sai kiểu."""

    @staticmethod
    def _nam(x: Any) -> tuple[Any, bool]:
        """Trả về (giá trị đã ép, có sai kiểu hay không).

        2024 -> (2024, False); "2024" -> (2024, True); "abc" -> (NA, True); None -> (NA, False).
        """
        if _la_thieu(x):
            return pd.NA, False                 # thiếu chứ không phải sai kiểu
        # Phải xét bool trước, vì trong True cũng là một số nguyên.
        if isinstance(x, (bool, np.bool_)):
            return pd.NA, True
        if isinstance(x, (int, np.integer)):
            return int(x), False
        if isinstance(x, (float, np.floating)):
            if float(x).is_integer():
                return int(x), False
            return pd.NA, True
        so = pd.to_numeric(str(x).strip(), errors="coerce")
        if pd.isna(so) or not float(so).is_integer():
            return pd.NA, True
        return int(so), True                    # đổi được nhưng vẫn tính là sai kiểu

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        dem = 0

        cac_nam = []
        for x in ket_qua["publication_year"].astype(object):
            gia_tri, sai = self._nam(x)
            cac_nam.append(gia_tri)
            if sai:
                dem = dem + 1
        ket_qua["publication_year"] = pd.array(cac_nam, dtype="Int64")

        # Ngày -> datetime. Ô có giá trị mà không đọc được ngày thì tính là sai kiểu.
        cu = ket_qua["publication_date"].astype(object)
        ngay = pd.to_datetime(cu, errors="coerce", format="%Y-%m-%d")
        for gia_tri_cu, gia_tri_moi in zip(cu, ngay):
            if pd.isna(gia_tri_moi) and not _la_thieu(gia_tri_cu):
                dem = dem + 1
        ket_qua["publication_date"] = ngay

        # DOI không đúng khuôn "10.xxxx/..."-> bỏ.
        if "doi" in ket_qua.columns:
            moi = []
            for x in ket_qua["doi"]:
                if not _la_thieu(x) and not KHUON_DOI.match(str(x)):
                    dem = dem + 1
                    moi.append(None)
                else:
                    moi.append(x)
            ket_qua["doi"] = pd.Series(moi, index=ket_qua.index, dtype=object)

        # ISSN không đúng "XXXX-XXXX" bị bỏ khỏi danh sách.
        if "issn" in ket_qua.columns:
            moi = []
            for o in ket_qua["issn"]:
                if _la_thieu(o):
                    moi.append(None)
                    continue
                dung = []
                for issn in str(o).split(NGAN):
                    if KHUON_ISSN.match(issn):
                        dung.append(issn)
                    else:
                        dem = dem + 1
                if len(dung) == 0:
                    moi.append(None)
                else:
                    moi.append(NGAN.join(dung))
            ket_qua["issn"] = pd.Series(moi, index=ket_qua.index, dtype=object)

        if "so_tac_gia" in ket_qua.columns:
            so = pd.to_numeric(ket_qua["so_tac_gia"], errors="coerce")
            ket_qua["so_tac_gia"] = so.astype("Int64")

        self._da_xu_ly = dem
        return ket_qua


class BuocXuLyThieu(BuocLamSach):
    """Thiếu ngày (Crossref chỉ ghi năm hoặc năm-tháng): lấy 01-01 của năm, đánh cờ
    ngay_suy_ra. `da_xu_ly` = số ngày thiếu."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df.copy()
        dem = 0

        cac_ngay = []
        cac_co = []
        for ngay, nam in zip(ket_qua["publication_date"], ket_qua["publication_year"]):
            if pd.isna(ngay):
                dem = dem + 1
                if not pd.isna(nam):
                    cac_ngay.append(pd.Timestamp(f"{int(nam)}-01-01"))
                    cac_co.append(True)
                    continue
            cac_ngay.append(ngay)
            cac_co.append(False)
        ket_qua["publication_date"] = pd.to_datetime(pd.Series(cac_ngay, index=ket_qua.index))
        ket_qua["ngay_suy_ra"] = cac_co

        self._da_xu_ly = dem
        return ket_qua


class BuocLocMien(BuocLamSach):
    """Loại dòng có năm ngoài miền hợp lệ (hoặc không xác định được năm)."""

    def __init__(self, nam_hop_le: tuple[int, int]) -> None:
        super().__init__()
        self._dau = nam_hop_le[0]
        self._cuoi = nam_hop_le[1]

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        giu = []
        for nam in df["publication_year"]:
            if pd.isna(nam):
                giu.append(False)
            elif self._dau <= nam <= self._cuoi:
                giu.append(True)
            else:
                giu.append(False)

        self._da_xu_ly = giu.count(False)
        if self._da_xu_ly > 0:
            logger.info("BuocLocMien: loại %d dòng có năm ngoài [%d, %d]",
                        self._da_xu_ly, self._dau, self._cuoi)
        return df[giu].copy()


class BuocBoTrung(BuocLamSach):
    """Bỏ công trình trùng theo DOI, rồi theo (tiêu đề chuẩn hoá, năm); cuối cùng bỏ dòng
    lặp cùng id (bản ghi lặp giữa các trang). Giữ id xuất hiện trước."""

    def __init__(self, do_dai_tieu_de_toi_thieu: int = 60) -> None:
        super().__init__()
        self._toi_thieu = do_dai_tieu_de_toi_thieu
        self.so_cong_trinh_trung: dict[str, int] = {}

    def khoa_tieu_de(self, tieu_de: Any) -> str | None:
        """Bo the HTML, viet thuong, chi giu chu va so; tieu de qua ngan (vd 'Editorial')
        tra ve None de khong gop nham cac bai khac nhau."""
        if _la_thieu(tieu_de):
            return None
        chuoi = re.sub(r"<[^>]+>", " ", str(tieu_de))   # bỏ thẻ HTML
        chuoi = chuoi.casefold()
        chuoi = re.sub(r"[\W_]+", " ", chuoi)          # chỉ giữ chữ và số
        chuoi = " ".join(chuoi.split())
        if len(chuoi) < self._toi_thieu:
            return None
        return chuoi

    @staticmethod
    def _id_trung(cac_id: list[str], cac_khoa: list[Any]) -> set[str]:
        """Cac id co cung khoa voi mot id khac xuat hien truoc no.

        Ví dụ: id ["a", "b"], khoá ["tieu de x|2020", "tieu de x|2020"] -> {"b"}.
        """
        id_dau_tien: dict[Any, str] = {}   # khoá -> id gặp đầu tiên có khoá đó
        da_xet: set[str] = set()           # id đã xét (một id chỉ xét lần đầu)
        trung: set[str] = set()
        for ma_id, khoa in zip(cac_id, cac_khoa):
            if _la_thieu(khoa) or ma_id in da_xet:
                continue
            da_xet.add(ma_id)
            if khoa not in id_dau_tien:
                id_dau_tien[khoa] = ma_id
            elif id_dau_tien[khoa] != ma_id:
                trung.add(ma_id)
        return trung

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = df
        self.so_cong_trinh_trung = {}

        if "doi" in ket_qua.columns:
            bo = self._id_trung(list(ket_qua["id"]), list(ket_qua["doi"]))
            self.so_cong_trinh_trung["doi"] = len(bo)
            ket_qua = ket_qua[~ket_qua["id"].isin(bo)]

        # Tầng 2: trùng (tiêu đề chuẩn hoá, năm). Khoá dạng "tieu de chuan|2019".
        if "title" in ket_qua.columns:
            cac_khoa = []
            for tieu_de, nam in zip(ket_qua["title"], ket_qua["publication_year"]):
                khoa = self.khoa_tieu_de(tieu_de)
                if khoa is None:
                    cac_khoa.append(None)
                else:
                    cac_khoa.append(khoa + "|" + str(nam))
            bo = self._id_trung(list(ket_qua["id"]), cac_khoa)
            self.so_cong_trinh_trung["tieu_de_nam"] = len(bo)
            ket_qua = ket_qua[~ket_qua["id"].isin(bo)]

        if self.so_cong_trinh_trung.get("doi", 0) or \
                self.so_cong_trinh_trung.get("tieu_de_nam", 0):
            logger.info("BuocBoTrung: id trùng với công trình khác %s", self.so_cong_trinh_trung)

        # Tầng 3: cùng một id lặp lại nhiều dòng -> giữ dòng đầu.
        if "country_code" in ket_qua.columns:
            khoa = ["id", "country_code"]
        else:
            khoa = ["id"]
        ket_qua = ket_qua.drop_duplicates(subset=khoa, keep="first").copy()

        self._da_xu_ly = len(df) - len(ket_qua)
        return ket_qua


class BuocGanQuocGia(BuocLamSach):
    """Gán quốc gia tác giả từ đơn vị công tác Crossref (qua ROR) và tách bảng thành
    (công trình × quốc gia).

    Công trình không suy được quốc gia nào thành một dòng 'khong_ro'. Cột nguon_quoc_gia
    ghi nguồn đã dùng: crossref_ror hoặc khong_ro.

    `da_xu_ly`: số công trình không rõ quốc gia. `da_chuan_hoa`: số tên nước viết khác
    tên chuẩn đã quy về mã ISO-2.
    """

    def __init__(self, bo_khop: BoKhopToChuc) -> None:
        super().__init__()
        self._bo = bo_khop
        self._da_chuan_hoa = 0
        self.thong_ke: dict[str, Any] = {}

    @property
    def da_chuan_hoa(self) -> int:
        """So ten nuoc viet khac ten chuan duoc quy ve ma ISO-2."""
        return self._da_chuan_hoa

    @staticmethod
    def _lay_cot(df: pd.DataFrame, cot: str) -> list[Any]:
        """Lay cot thanh list; bang khong co cot thi tra list toan None."""
        if cot in df.columns:
            return list(df[cot])
        return [None] * len(df)

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        cac_don_vi = self._lay_cot(df, "don_vi")
        cac_ror = self._lay_cot(df, "ror_crossref")

        cac_ma = []          # mỗi công trình một danh sách mã nước, ví dụ ["CN", "US"]
        cac_nguon = []
        bien_the = 0
        phuong_phap: dict[str, int] = {}   # đếm ror_id / ten_to_chuc / ten_nuoc

        for i in range(len(df)):
            don_vi = cac_don_vi[i]
            if _la_thieu(don_vi):
                don_vi = None
            ror = cac_ror[i]
            if _la_thieu(ror):
                ror = None
            tu_crossref, bt = self._bo.quoc_gia(don_vi, ror)
            bien_the = bien_the + bt

            if len(tu_crossref) > 0:
                cac_ma.append(sorted(tu_crossref.keys()))
                cac_nguon.append("crossref_ror")
                for pp in tu_crossref.values():
                    phuong_phap[pp] = phuong_phap.get(pp, 0) + 1
            else:
                cac_ma.append([KHONG_RO])
                cac_nguon.append(KHONG_RO)

        # Số nước của mỗi bài.
        cac_n = []
        for ds in cac_ma:
            if ds == [KHONG_RO]:
                cac_n.append(0)
            else:
                cac_n.append(len(ds))

        cot_phu = []
        for cot in ("don_vi", "ror_crossref"):
            if cot in df.columns:
                cot_phu.append(cot)
        ket_qua = df.drop(columns=cot_phu)
        ket_qua["country_code"] = cac_ma
        ket_qua["nguon_quoc_gia"] = cac_nguon
        ket_qua["n_quoc_gia"] = cac_n
        # explode: ô chứa danh sách ["CN", "US"] tách thành 2 dòng, các cột khác lặp lại.
        ket_qua = ket_qua.explode("country_code", ignore_index=True)
        ket_qua["n_quoc_gia"] = ket_qua["n_quoc_gia"].astype("Int64")

        self._da_xu_ly = cac_nguon.count(KHONG_RO)
        self._da_chuan_hoa = bien_the
        self.thong_ke = {
            "theo_nguon": pd.Series(cac_nguon).value_counts().to_dict(),
            "theo_phuong_phap_crossref": phuong_phap,
        }
        logger.info("BuocGanQuocGia: %s", self.thong_ke)
        return ket_qua

# Quy trình: chạy lần lượt các bước

class QuyTrinhLamSach:
    """Chạy tuần tự các bước làm sạch, ghi nhật ký số dòng vào/ra của từng bước."""

    def __init__(self, cac_buoc: list[BuocLamSach]) -> None:
        if len(cac_buoc) == 0:
            raise LoiDuAn("QuyTrinhLamSach cần ít nhất một bước.")
        self._cac_buoc = list(cac_buoc)
        self.nhat_ky: list[dict[str, Any]] = []

    def __len__(self) -> int:
        return len(self._cac_buoc)

    def __repr__(self) -> str:
        cac_ten = []
        for buoc in self._cac_buoc:
            cac_ten.append(type(buoc).__name__)
        return f"QuyTrinhLamSach({len(self)} bước: {', '.join(cac_ten)})"

    def chay(self, df: pd.DataFrame) -> pd.DataFrame:
        self.nhat_ky = []
        ket_qua = df.copy()
        for buoc in self._cac_buoc:
            so_dong_vao = len(ket_qua)
            # Mọi bước đều có ap_dung(df): không cần biết đó là bước gì
            ket_qua = buoc.ap_dung(ket_qua)
            dong = {
                "buoc": type(buoc).__name__,
                "dong_vao": so_dong_vao,
                "dong_ra": len(ket_qua),
                "da_xu_ly": buoc.da_xu_ly,
            }
            self.nhat_ky.append(dong)
            logger.info("%s: vào %d, ra %d, xử lý %d",
                        dong["buoc"], so_dong_vao, len(ket_qua), buoc.da_xu_ly)
        return ket_qua.reset_index(drop=True)

    def dem(self, lop: type[BuocLamSach], thuoc_tinh: str = "da_xu_ly") -> int:
        """Tổng một bộ đếm (mặc định da_xu_ly) của các bước thuộc lớp cho trước."""
        tong = 0
        for buoc in self._cac_buoc:
            if isinstance(buoc, lop):
                tong = tong + getattr(buoc, thuoc_tinh)
        return tong


def tao_quy_trinh(
    nam_hop_le: tuple[int, int] = (2019, 2024),
    bo_khop: BoKhopToChuc | None = None,
    do_dai_tieu_de_toi_thieu: int = 60,
) -> QuyTrinhLamSach:
    """Thứ tự có chủ đích: ẩn danh trước mọi thứ; chuẩn danh mục trước để DOI viết hoa và
    viết thường được bỏ trùng đúng; bỏ trùng trước khi tách theo quốc gia."""
    if bo_khop is None:
        # Không có chỉ mục ROR: bộ khớp rỗng, chỉ dò được tên nước có trong bí danh.
        bo_khop = BoKhopToChuc(pd.DataFrame(columns=COT_CHI_MUC), {})
    cac_buoc = [
        BuocAnDanh(),
        BuocChuanDanhMuc(),
        BuocBoKhoangTrangTieuDe(),
        BuocChuanKieu(),
        BuocXuLyThieu(),
        BuocLocMien(nam_hop_le),
        BuocBoTrung(do_dai_tieu_de_toi_thieu),
        BuocGanQuocGia(bo_khop),
    ]
    return QuyTrinhLamSach(cac_buoc)


def _kiem_tra_dau_vao(df: pd.DataFrame, cot_bat_buoc: list[str]) -> None:
    """Bảng rỗng / thiếu cột / cột id hoặc năm thiếu toàn bộ -> báo lỗi."""
    kiem_tra_bang(df, cot_bat_buoc, "lam_sach")
    for cot in ("id", "publication_year"):
        con_gia_tri = False
        for x in df[cot]:
            if not _la_thieu(x):
                con_gia_tri = True
                break
        if not con_gia_tri:
            raise DuLieuRongError(f"lam_sach: cột '{cot}' thiếu toàn bộ giá trị.")


# Bộ nhớ đệm: đọc chỉ mục ROR một lần rồi dùng lại.
_BO_KHOP_DEM: dict[tuple[str, float, int], BoKhopToChuc] = {}


def tao_bo_khop(cau_hinh: CauHinh) -> BoKhopToChuc:
    """Bo khop to chuc tu chi muc ROR trong cau hinh (doc mot lan, giu trong bo nho).

    Tham so:
        cau_hinh: cau hinh dang dung.

    Tra ve:
        BoKhopToChuc; neu chua co chi muc ROR thi chi khop theo ten nuoc (co canh bao).
    """
    tep = cau_hinh.duong_dan("ror_chi_muc")
    if not tep.exists():
        logger.warning("Chưa có chỉ mục ROR %s: chỉ khớp quốc gia theo tên nước.", tep)
        chi_muc_rong = pd.DataFrame(columns=COT_CHI_MUC)
        return BoKhopToChuc(chi_muc_rong, cau_hinh.bi_danh_quoc_gia)

    # Khoá của bộ đệm: đường dẫn + thời điểm sửa tệp + cấu hình. Tệp đổi thì đọc lại.
    khoa = (str(tep), tep.stat().st_mtime, id(cau_hinh))
    if khoa not in _BO_KHOP_DEM:
        _BO_KHOP_DEM.clear()
        _BO_KHOP_DEM[khoa] = BoKhopToChuc(doc_chi_muc(tep), cau_hinh.bi_danh_quoc_gia)
    return _BO_KHOP_DEM[khoa]


def _tao_quy_trinh_tu_cau_hinh(cau_hinh: CauHinh) -> QuyTrinhLamSach:
    return tao_quy_trinh(cau_hinh.nam_hop_le, tao_bo_khop(cau_hinh),
                         cau_hinh.do_dai_tieu_de_toi_thieu)


def _cot_bat_buoc(cau_hinh: CauHinh) -> list[str]:
    if cau_hinh.cot_bat_buoc:
        return cau_hinh.cot_bat_buoc
    return COT_MAC_DINH

# Hàm công khai 

def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang cong trinh tho tren ban sao, khong sua bang dau vao.

    Tham so:
        df: bang tho do nap_du_lieu tra ve (moi cong trinh mot dong).

    Tra ve:
        Bang moi dong la mot cap (cong trinh, quoc gia): da an danh, chuan hoa danh muc
        (DOI, ISSN, giay phep), ep kieu, xu ly thieu, loc nam, bo cong trinh trung
        (id, DOI, tieu de + nam), gan quoc gia qua ROR; them cot ngay_suy_ra, country_code,
        n_quoc_gia, nguon_quoc_gia.

    Ngoai le:
        DuLieuRongError: khi bang rong hoac cot id/publication_year thieu toan bo.
        ThieuCotError: khi thieu cot bat buoc ghi trong cau_hinh.yaml.
    """
    ket_qua, _ = chay_va_dem(df)
    return ket_qua


def chay_va_dem(df: pd.DataFrame) -> tuple[pd.DataFrame, QuyTrinhLamSach]:
    """Chay quy trinh lam sach va tra ve ca quy trinh de doc bo dem tung buoc.

    Tham so:
        df: bang tho.

    Tra ve:
        (bang sach, quy trinh da chay).

    Ngoai le:
        Nhu lam_sach.
    """
    cau_hinh = CauHinh.hien_hanh()
    _kiem_tra_dau_vao(df, _cot_bat_buoc(cau_hinh))
    quy_trinh = _tao_quy_trinh_tu_cau_hinh(cau_hinh)
    ket_qua = quy_trinh.chay(df)
    return ket_qua, quy_trinh


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem so o hoac so dong da xu ly cho bon loai khuyet tat.

    Tham so:
        truoc: bang tho dua vao lam_sach.
        sau: bang lam_sach(truoc) tra ve.

    Tra ve:
        Tu dien bon khoa gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

    Ngoai le:
        DuLieuRongError, ThieuCotError: nhu lam_sach khi `truoc` khong hop le.
        LoiDuAn: khi `sau` khong khop so dong voi ket qua lam sach `truoc`.
    """
    # Chạy lại quy trình trên bảng thô để đọc bộ đếm của từng bước.
    ket_qua, quy_trinh = chay_va_dem(truoc)
    if len(ket_qua) != len(sau):
        raise LoiDuAn(
            f"thong_ke_lam_sach: bảng 'sau' có {len(sau)} dòng, "
            f"nhưng chạy lại quy trình cho {len(ket_qua)} dòng."
        )
    gia_tri_thieu = quy_trinh.dem(BuocXuLyThieu) + quy_trinh.dem(BuocGanQuocGia)
    ban_ghi_trung = quy_trinh.dem(BuocBoTrung)
    kieu_sai = quy_trinh.dem(BuocChuanKieu)
    danh_muc = (quy_trinh.dem(BuocChuanDanhMuc)
                + quy_trinh.dem(BuocBoKhoangTrangTieuDe)
                + quy_trinh.dem(BuocGanQuocGia, "da_chuan_hoa"))
    return {
        "gia_tri_thieu": gia_tri_thieu,
        "ban_ghi_trung": ban_ghi_trung,
        "kieu_sai": kieu_sai,
        "danh_muc_chuan_hoa": danh_muc,
    }
