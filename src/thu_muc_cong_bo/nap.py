from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import time
from typing import Any

import pandas as pd
import requests

from thu_muc_cong_bo.cau_hinh import CauHinh
from thu_muc_cong_bo.lop_co_so import (
    DuLieuRongError,
    LoiApiError,
    NguonDuLieu,
    ThieuCotError,
)

logger = logging.getLogger(__name__)

TRUONG_CAN_LAY = "id,publication_year,publication_date,open_access,authorships"


class KhachApiOpenAlex:
    """Gọi OpenAlex theo cursor và lưu mỗi trang thành một tệp JSON bất biến."""

    def __init__(self, cau_hinh: CauHinh, thu_muc_dem: Path | None = None) -> None:
        self._ch = cau_hinh
        self._dem = thu_muc_dem or cau_hinh.raw_works

    def _lay_headers(self) -> dict[str, str]:
        ten_bien = self._ch.bien_moi_truong_khoa
        khoa = os.environ.get(ten_bien)
        if not khoa:
            raise LoiApiError(
                f"Chưa thiết lập biến môi trường '{ten_bien}' chứa API key OpenAlex."
            )
        return {"Authorization": f"Bearer {khoa}"}

    def _goi_co_thu_lai(
        self, params: dict[str, Any], headers: dict[str, str], so_lan_thu: int = 5
    ) -> dict[str, Any]:
        for lan in range(1, so_lan_thu + 1):
            try:
                resp = requests.get(
                    self._ch.url_goc,
                    headers=headers,
                    params=params,
                    timeout=30,
                )
            except requests.RequestException as exc:
                if lan == so_lan_thu:
                    raise LoiApiError(f"Lỗi kết nối mạng tới OpenAlex: {exc}") from exc
                time.sleep(2**lan)
                continue

            if resp.status_code == 200:
                return resp.json()

            if resp.status_code in (401, 403):
                raise LoiApiError(
                    f"Lỗi xác thực HTTP {resp.status_code} tại {self._ch.url_goc}: {resp.text}"
                )

            if resp.status_code == 429 or resp.status_code >= 500:
                if lan == so_lan_thu:
                    raise LoiApiError(
                        f"Hết {so_lan_thu} lần thử lại (HTTP {resp.status_code}): {resp.text}"
                    )
                cho = 2**lan
                logger.warning(
                    "Gặp HTTP %s, chờ %ss trước khi thử lại (lần %d/%d)...",
                    resp.status_code,
                    cho,
                    lan,
                    so_lan_thu,
                )
                time.sleep(cho)
                continue

            raise LoiApiError(
                f"Lỗi API không mong đợi HTTP {resp.status_code}: {resp.text}"
            )

        raise LoiApiError("Không thể nhận phản hồi hợp lệ từ OpenAlex.")

    def tai_ve(self) -> int:
        """Tải các trang chưa có trong bộ đệm. Trả về số trang mới tải."""
        self._dem.mkdir(parents=True, exist_ok=True)
        headers: dict[str, str] | None = None
        con_tro: str | None = "*"
        so_trang_moi = 0

        for stt in range(1, self._ch.toi_da_trang + 1):
            tep = self._dem / f"trang_{stt:05d}.json"
            if tep.exists():
                noi_dung = json.loads(tep.read_text(encoding="utf-8"))
                con_tro = noi_dung.get("meta", {}).get("next_cursor")
                if con_tro is None:
                    break
                continue

            if headers is None:
                headers = self._lay_headers()

            params = {
                "filter": self._ch.bo_loc,
                "select": TRUONG_CAN_LAY,
                "per-page": self._ch.so_ban_ghi_moi_trang,
                "cursor": con_tro,
            }
            du_lieu = self._goi_co_thu_lai(params=params, headers=headers)
            tep.write_text(
                json.dumps(du_lieu, ensure_ascii=False), encoding="utf-8"
            )
            so_trang_moi += 1

            meta = du_lieu.get("meta", {})
            con_tro = meta.get("next_cursor")
            if so_trang_moi % 10 == 0 or con_tro is None:
                logger.info(
                    "Đã tải trang %d (mới: %d trang, tổng meta.count=%s)",
                    stt,
                    so_trang_moi,
                    meta.get("count"),
                )

            if con_tro is None:
                break
            time.sleep(self._ch.nghi_giua_lan_goi_giay)

        return so_trang_moi


class NguonOpenAlexJson(NguonDuLieu):
    """Đọc bộ đệm JSON OpenAlex từ đĩa và làm phẳng theo cặp (công trình x quốc gia)."""

    def __init__(self, thu_muc_raw: Path) -> None:
        self._thu_muc = thu_muc_raw

    @staticmethod
    def _lam_phang(cong_trinh: dict[str, Any]) -> list[dict[str, Any]]:
        authorships = cong_trinh.get("authorships") or []
        quoc_gia = {
            ma
            for tg in authorships
            if isinstance(tg, dict)
            for ma in (tg.get("countries") or [])
            if ma
        }
        oa = cong_trinh.get("open_access") or {}
        goc = {
            "id": cong_trinh.get("id"),
            "publication_year": cong_trinh.get("publication_year"),
            "publication_date": cong_trinh.get("publication_date"),
            "is_oa": oa.get("is_oa"),
            "oa_status": oa.get("oa_status"),
            "n_quoc_gia": len(quoc_gia),
        }
        if quoc_gia:
            return [{**goc, "country_code": ma} for ma in sorted(quoc_gia)]
        return [{**goc, "country_code": None}]

    def doc(self) -> pd.DataFrame:
        if not self._thu_muc.exists():
            raise DuLieuRongError(f"Thư mục dữ liệu thô không tồn tại: {self._thu_muc}")

        danh_sach_tep = sorted(self._thu_muc.glob("trang_*.json"))
        if not danh_sach_tep:
            raise DuLieuRongError(f"Không có tệp trang_*.json nào trong {self._thu_muc}")

        cac_dong: list[dict[str, Any]] = []
        for tep in danh_sach_tep:
            noi_dung = json.loads(tep.read_text(encoding="utf-8"))
            for cong_trinh in noi_dung.get("results", []):
                cac_dong.extend(self._lam_phang(cong_trinh))

        if not cac_dong:
            raise DuLieuRongError(f"Các tệp JSON trong {self._thu_muc} không có bản ghi nào.")

        return pd.DataFrame(cac_dong)


class NguonBangTraCsv(NguonDuLieu):
    """Đọc bảng tra quốc gia (mã ISO-2, vùng, nhóm thu nhập) từ CSV."""

    def __init__(self, duong_dan_csv: Path, cot_khoa: str = "iso2") -> None:
        self._tep = duong_dan_csv
        self._cot_khoa = cot_khoa

    def doc(self) -> pd.DataFrame:
        if not self._tep.exists():
            raise DuLieuRongError(f"Không tìm thấy bảng tra quốc gia: {self._tep}")

        df = pd.read_csv(self._tep, encoding="utf-8", keep_default_na=False)
        if df.empty:
            raise DuLieuRongError(f"Bảng tra quốc gia rỗng: {self._tep}")

        if self._cot_khoa not in df.columns:
            raise ThieuCotError(
                f"Tệp {self._tep} thiếu cột khóa '{self._cot_khoa}'."
            )
        return df


def nap_du_lieu(cau_hinh: CauHinh) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hàm công khai chỉ đọc dữ liệu từ bộ đệm JSON và CSV ngoại vi."""
    df_works = NguonOpenAlexJson(cau_hinh.raw_works).doc()
    df_quoc_gia = NguonBangTraCsv(cau_hinh.bang_quoc_gia).doc()
    return df_works, df_quoc_gia