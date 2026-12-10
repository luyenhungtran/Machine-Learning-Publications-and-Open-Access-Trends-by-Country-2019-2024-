"""Xử lý dữ liệu cá nhân: xoá tên tác giả, orcid và che email trước khi lưu bất kỳ bảng nào.

Crossref trả về họ tên, orcid của từng tác giả; một số chuỗi đơn vị công tác còn kèm email.
Đề tài chỉ cần quốc gia của tác giả, nên các thông tin này không được giữ lại.
"""
from __future__ import annotations

import logging
import re

import pandas as pd

from thu_muc_cong_bo.lop_co_so import BuocLamSach, LoiDuAn

logger = logging.getLogger(__name__)

# Cột chứa thông tin nhận dạng người: xoá nguyên cột.
COT_CA_NHAN = ("tac_gia", "orcid")

# Cột văn bản có thể lẫn email: giữ cột (cần để suy quốc gia), chỉ che email.
COT_VAN_BAN = ("don_vi",)

KHUON_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

THAY_EMAIL = "[email]"


class BoAnDanh:
    """Bỏ cột chứa dữ liệu cá nhân và che email lẫn trong chuỗi đơn vị công tác."""

    def __init__(
        self,
        cot_ca_nhan: tuple[str, ...] = COT_CA_NHAN,
        cot_van_ban: tuple[str, ...] = COT_VAN_BAN,
    ) -> None:
        self._cot_ca_nhan = tuple(cot_ca_nhan)
        self._cot_van_ban = tuple(cot_van_ban)
        self.so_o_da_xoa = 0
        self.so_email_da_che = 0

    def __repr__(self) -> str:
        return f"BoAnDanh(cot_ca_nhan={list(self._cot_ca_nhan)})"

    def an_danh(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tra ve ban sao da bo cot ca nhan va che email.

        Tham so:
            df: bang co the chua cot tac_gia, orcid, don_vi.

        Tra ve:
            Bang moi khong con cot ca nhan; email trong cot van ban thay bang '[email]'.
        """
        cot_can_xoa = []
        for cot in self._cot_ca_nhan:
            if cot in df.columns:
                cot_can_xoa.append(cot)

        # Đếm số ô có dữ liệu ở các cột đó(phải đếm trước khi xoá).
        self.so_o_da_xoa = 0
        for cot in cot_can_xoa:
            so_o_co_du_lieu = int(df[cot].notna().sum())
            self.so_o_da_xoa = self.so_o_da_xoa + so_o_co_du_lieu

        # drop() trả về bảng mới,bảng df gốc không đổi.
        ket_qua = df.drop(columns=cot_can_xoa)

        # Che email trong các cột văn bản.
        self.so_email_da_che = 0
        for cot in self._cot_van_ban:
            if cot not in ket_qua.columns:
                continue
            gia_tri_moi = []
            for o in ket_qua[cot]:
                if isinstance(o, str):
                    cac_email = KHUON_EMAIL.findall(o)
                    self.so_email_da_che = self.so_email_da_che + len(cac_email)
                    o = KHUON_EMAIL.sub(THAY_EMAIL, o)
                gia_tri_moi.append(o)
            ket_qua[cot] = pd.Series(gia_tri_moi, index=ket_qua.index, dtype="string")

        if self.so_o_da_xoa > 0 or self.so_email_da_che > 0:
            logger.info("BoAnDanh: xoá %d ô cá nhân, che %d email",
                        self.so_o_da_xoa, self.so_email_da_che)
        return ket_qua

    def kiem_tra(self, df: pd.DataFrame) -> None:
        """Bao loi neu bang con du lieu ca nhan.

        Tham so:
            df: bang sap ghi ra dia.

        Ngoai le:
            LoiDuAn: khi con cot ca nhan hoac con email trong cot van ban.
        """
        for cot in self._cot_ca_nhan:
            if cot in df.columns:
                raise LoiDuAn(f"Bảng còn cột dữ liệu cá nhân ['{cot}'].")

        for cot in self._cot_van_ban:
            if cot not in df.columns:
                continue
            for o in df[cot]:
                if isinstance(o, str) and KHUON_EMAIL.search(o):
                    raise LoiDuAn(f"Cột '{cot}' còn địa chỉ email.")


class BuocAnDanh(BuocLamSach):
    """Bước làm sạch đầu tiên: ẩn danh bảng; `da_xu_ly` = số ô xoá + số email che."""

    def __init__(self, bo: BoAnDanh | None = None) -> None:
        super().__init__()
        if bo is None:
            bo = BoAnDanh()
        self._bo = bo

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        ket_qua = self._bo.an_danh(df)
        self._da_xu_ly = self._bo.so_o_da_xoa + self._bo.so_email_da_che
        return ket_qua
