"""Khớp chuỗi đơn vị công tác (Crossref) với danh bạ tổ chức ROR để suy ra quốc gia tác giả.
Ví dụ: "School of AI, Peking University, Beijing, China" -> CN.
"""
from __future__ import annotations

import io
import logging
import re
import zipfile
from pathlib import Path

import pandas as pd

from thu_muc_cong_bo.lop_co_so import DuLieuRongError, NguonDuLieu, ThieuCotError

logger = logging.getLogger(__name__)

def _tach_ten(o: str) -> list[str]:
    """'en: Tên A; fr: Tên B' -> ['Tên A', 'Tên B'] (cột names.types.* của ROR CSV)."""
    ket_qua = []
    for phan in str(o).split(";"):
        # Bỏ tiền tố ngôn ngữ ở đầu, ví dụ "en: " hay "fr: ".
        phan = re.sub(r"^\s*[a-z_]{2,12}:\s*", "", phan)
        phan = phan.strip()
        if phan != "":
            ket_qua.append(phan)
    return ket_qua


class NguonRor(NguonDuLieu):
    """Đọc bản ROR v2 (tệp zip có CSV): mỗi cặp (tổ chức, tên) một dòng."""

    COT_TEN = ["names.types.ror_display", "names.types.label", "names.types.alias"]
    COT_MA_NUOC = "locations.geonames_details.country_code"
    COT_TEN_NUOC = "locations.geonames_details.country_name"

    def __init__(self, tep_zip: str | Path) -> None:
        self._tep = Path(tep_zip)

    def __repr__(self) -> str:
        return f"NguonRor({self._tep.as_posix()!r})"

    def doc(self) -> pd.DataFrame:
        """Doc CSV trong tep zip ROR.

        Tra ve:
            DataFrame cot ror_id, ten, ma_qg, ten_nuoc.

        Ngoai le:
            DuLieuRongError: khi tep khong ton tai hoac khong co CSV.
            ThieuCotError: khi CSV thieu cot can dung.
        """
        if not self._tep.exists():
            raise DuLieuRongError(f"Không tìm thấy tệp ROR: {self._tep}")

        # Mở tệp zip, tìm tệp CSV bên trong và đọc thẳng
        with zipfile.ZipFile(self._tep) as z:
            ten_csv = None
            for ten_tep in z.namelist():
                if ten_tep.endswith(".csv"):
                    ten_csv = ten_tep
                    break
            if ten_csv is None:
                raise DuLieuRongError(f"Tệp {self._tep.name} không có CSV.")
            noi_dung = z.read(ten_csv)
        df = pd.read_csv(io.BytesIO(noi_dung), dtype=str, keep_default_na=False,
                         encoding="utf-8-sig")

        can = ["id", "status", self.COT_MA_NUOC, self.COT_TEN_NUOC] + self.COT_TEN
        thieu = []
        for cot in can:
            if cot not in df.columns:
                thieu.append(cot)
        if thieu:
            raise ThieuCotError(f"CSV ROR thiếu cột {thieu}.")

        # Chỉ giữ tổ chức còn hoạt động.
        df = df[df["status"] == "active"]
        cac_id = list(df["id"])
        cac_ma = list(df[self.COT_MA_NUOC])
        cac_ten_nuoc = list(df[self.COT_TEN_NUOC])
        cot_ten = [list(df[cot]) for cot in self.COT_TEN]
        dong = []
        for i in range(len(cac_id)):
            # Tổ chức có nhiều địa điểm "US; GB" thì lấy địa điểm đầu (trụ sở chính).
            ma = cac_ma[i].split(";")[0].strip()
            ten_nuoc = cac_ten_nuoc[i].split(";")[0].strip()
            if ma == "":
                continue
            for cot in cot_ten:
                for ten in _tach_ten(cot[i]):
                    dong.append((cac_id[i], ten, ma.upper(), ten_nuoc))
        return pd.DataFrame(dong, columns=["ror_id", "ten", "ma_qg", "ten_nuoc"])

class BoKhopToChuc:
    """Suy quốc gia từ chuỗi đơn vị công tác và mã ROR mà Crossref ghi kèm.

    Thứ tự thử cho mỗi đơn vị (các đơn vị nối bằng ' || '):
    1. mã ROR Crossref ghi sẵn (phương pháp 'ror_id');
    2. một đoạn (tách theo dấu phẩy) trùng tên một tổ chức ROR chỉ thuộc một quốc gia
       ('ten_to_chuc');
    3. tên quốc gia xuất hiện sau cùng trong chuỗi ('ten_nuoc'), gồm tên trong ROR và
       bí danh trong cau_hinh.yaml ('USA', 'INDIA', 'Россия'...).
    """

    def __init__(self, chi_muc: pd.DataFrame, bi_danh_quoc_gia: dict[str, list[str]]) -> None:
        for cot in COT_CHI_MUC:
            if cot not in chi_muc.columns:
                raise ThieuCotError(f"Chỉ mục ROR thiếu cột ['{cot}'].")

        self._theo_id: dict[str, str] = {}
        self._theo_ten: dict[str, str] = {}
        ten_nuoc: dict[str, list[str]] = {}

        cac_loai = list(chi_muc["loai"])
        cac_khoa = list(chi_muc["khoa"])
        cac_ma = list(chi_muc["ma_qg"])
        for i in range(len(cac_loai)):
            if cac_loai[i] == "ror":
                self._theo_id[cac_khoa[i]] = cac_ma[i]
            elif cac_loai[i] == "ten":
                self._theo_ten[cac_khoa[i]] = cac_ma[i]
            elif cac_loai[i] == "nuoc":
                if cac_ma[i] not in ten_nuoc:
                    ten_nuoc[cac_ma[i]] = []
                ten_nuoc[cac_ma[i]].append(cac_khoa[i])

        # Ghép thêm bí danh trong cau_hinh.yaml. Bí danh đứng TRƯỚC, nên tên đầu danh sách
        # (tên chuẩn) là tên trong cấu hình, ví dụ "United States".
        for ma, cac_ten in bi_danh_quoc_gia.items():
            ma = ma.upper()
            gop = []
            for ten in list(cac_ten) + ten_nuoc.get(ma, []):
                if ten not in gop:
                    gop.append(ten)
            ten_nuoc[ma] = gop

        # Danh sách (tên, mã, tên chuẩn), tên DÀI xếp trước để "United States of America"
        # được khớp trước "America".
        self._ten_nuoc: list[tuple[str, str, str]] = []
        for ma, cac_ten in ten_nuoc.items():
            ten_chuan = cac_ten[0]
            for ten in cac_ten:
                self._ten_nuoc.append((ten, ma, ten_chuan))
        self._ten_nuoc.sort(key=self._do_dai_ten, reverse=True)

        # Một biểu thức chính quy gồm mọi tên nước. Mỗi tên là một nhóm có tên g0, g1, ...
        # để biết đã khớp tên nào. Hai đầu kiểm tra ranh giới từ: "India" không khớp "Indiana".
        self._mau_nuoc = None
        self._bo_nho_nuoc: dict[str, tuple[str, bool] | None] = {}
        if self._ten_nuoc:
            cac_nhom = []
            for i, (ten, _, _) in enumerate(self._ten_nuoc):
                cac_nhom.append(f"(?P<g{i}>{re.escape(ten)})")
            mau = "(?<![A-Za-z0-9])(?:" + "|".join(cac_nhom) + ")(?![A-Za-z0-9])"
            self._mau_nuoc = re.compile(mau, re.IGNORECASE)

    @staticmethod
    def _do_dai_ten(bo: tuple[str, str, str]) -> int:
        """Khoa sap xep: do dai cua ten nuoc."""
        return len(bo[0])

    def __repr__(self) -> str:
        return (f"BoKhopToChuc({len(self._theo_id)} mã ROR, {len(self._theo_ten)} tên tổ chức, "
                f"{len(self._ten_nuoc)} tên nước)")

    @staticmethod
    def tao_chi_muc(bang_ror: pd.DataFrame, do_dai_ten_toi_thieu: int = 6) -> pd.DataFrame:
        """Dung chi muc tra cuu tu bang NguonRor.doc().

        Tham so:
            bang_ror: cot ror_id, ten, ma_qg, ten_nuoc.
            do_dai_ten_toi_thieu: ten chuan hoa ngan hon nguong nay bi bo (de trung tu thuong).

        Tra ve:
            DataFrame cot loai ('ror' | 'ten' | 'nuoc'), khoa, ma_qg, ten_chuan. Ten thuoc
            nhieu quoc gia (vd 'Ministry of Health') bi loai vi khong suy duoc quoc gia.
        """
        cac_ror = list(bang_ror["ror_id"])
        cac_ten = list(bang_ror["ten"])
        cac_ma = list(bang_ror["ma_qg"])
        cac_ten_nuoc = list(bang_ror["ten_nuoc"])
        so_dong = len(bang_ror)

        # Phần 1: mỗi mã ROR một dòng (lấy dòng gặp đầu tiên).
        dong_ror = []
        da_gap_ror = set()
        for i in range(so_dong):
            if cac_ror[i] not in da_gap_ror:
                da_gap_ror.add(cac_ror[i])
                dong_ror.append(("ror", cac_ror[i], cac_ma[i], cac_ten[i]))

        # Phần 2: tên tổ chức đã chuẩn hoá. Lượt 1 đếm mỗi tên thuộc những nước nào.
        khoa_ten = []
        nuoc_cua_ten: dict[str, set[str]] = {}
        for i in range(so_dong):
            khoa = chuan_ten(cac_ten[i])
            khoa_ten.append(khoa)
            if len(khoa) < do_dai_ten_toi_thieu:
                continue
            if khoa not in nuoc_cua_ten:
                nuoc_cua_ten[khoa] = set()
            nuoc_cua_ten[khoa].add(cac_ma[i])
        # Lượt 2: chỉ giữ tên thuộc đúng MỘT nước, mỗi tên một dòng.
        dong_ten = []
        da_gap_ten = set()
        for i in range(so_dong):
            khoa = khoa_ten[i]
            if len(khoa) < do_dai_ten_toi_thieu:
                continue
            if len(nuoc_cua_ten[khoa]) != 1:
                continue                                   # tên thuộc nhiều nước: bỏ
            if khoa in da_gap_ten:
                continue
            da_gap_ten.add(khoa)
            dong_ten.append(("ten", khoa, cac_ma[i], cac_ten[i]))

        # Phần 3: mỗi nước một dòng với tên nước theo ROR.
        dong_nuoc = []
        da_gap_nuoc = set()
        for i in range(so_dong):
            if cac_ma[i] not in da_gap_nuoc:
                da_gap_nuoc.add(cac_ma[i])
                dong_nuoc.append(("nuoc", cac_ten_nuoc[i], cac_ma[i], cac_ten_nuoc[i]))

        tat_ca = dong_ror + dong_ten + dong_nuoc
        return pd.DataFrame(tat_ca, columns=COT_CHI_MUC)