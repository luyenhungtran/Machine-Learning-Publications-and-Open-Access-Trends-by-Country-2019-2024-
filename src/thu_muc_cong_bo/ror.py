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