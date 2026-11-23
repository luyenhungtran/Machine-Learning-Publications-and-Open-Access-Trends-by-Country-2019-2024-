from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

from thu_muc_cong_bo.lop_co_so import LoiDuAn


class CauHinh:
    """Quản lý tham số cấu hình từ tệp YAML."""

    def __init__(self, du_lieu: dict[str, Any], thu_muc_goc: Path) -> None:
        self._dl = du_lieu
        self._goc = thu_muc_goc

    @classmethod
    def tu_tep(cls, duong_dan: str | Path) -> "CauHinh":
        tep = Path(duong_dan).resolve()
        if not tep.exists():
            raise LoiDuAn(f"Không tìm thấy tệp cấu hình: {tep}")
        try:
            noi_dung = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise LoiDuAn(f"Lỗi cú pháp YAML tại {tep}: {exc}") from exc

        if not isinstance(noi_dung, dict):
            raise LoiDuAn(f"Tệp cấu hình rỗng hoặc sai định dạng tại: {tep}")
        return cls(noi_dung, tep.parent)

    def _giai_duong_dan(self, khoa: str) -> Path:
        gia_tri = self._dl.get("duong_dan", {}).get(khoa)
        if not gia_tri:
            raise LoiDuAn(f"Thiếu khóa 'duong_dan.{khoa}' trong tệp cấu hình")
        return (self._goc / gia_tri).resolve()

    @property
    def seed(self) -> int:
        return int(self._dl.get("seed", 20262))

    @property
    def raw_works(self) -> Path:
        return self._giai_duong_dan("raw_works")

    @property
    def bang_quoc_gia(self) -> Path:
        return self._giai_duong_dan("bang_quoc_gia")

    @property
    def processed(self) -> Path:
        return self._giai_duong_dan("processed")

    @property
    def url_goc(self) -> str:
        return str(self._dl["nguon_api"]["url_goc"])

    @property
    def bien_moi_truong_khoa(self) -> str:
        return str(self._dl["nguon_api"]["bien_moi_truong_khoa"])

    @property
    def so_ban_ghi_moi_trang(self) -> int:
        return int(self._dl["nguon_api"].get("so_ban_ghi_moi_trang", 100))

    @property
    def bo_loc(self) -> str:
        return str(self._dl["nguon_api"]["bo_loc"])

    @property
    def toi_da_trang(self) -> int:
        return int(self._dl["nguon_api"].get("toi_da_trang", 800))

    @property
    def nghi_giua_lan_goi_giay(self) -> float:
        return float(self._dl["nguon_api"].get("nghi_giua_lan_goi_giay", 0.05))

    @property
    def cot_bat_buoc(self) -> list[str]:
        return list(self._dl.get("cot_bat_buoc", []))

    @property
    def nam_hop_le(self) -> tuple[int, int]:
        nam = self._dl.get("nam_hop_le", [2019, 2024])
        return int(nam[0]), int(nam[1])

    @property
    def chuan_hoa_oa(self) -> dict[str, str]:
        return dict(self._dl.get("chuan_hoa_oa", {}))

    @property
    def so_quoc_gia_top(self) -> int:
        return int(self._dl.get("so_quoc_gia_top", 10))

    @property
    def cach_dem_quoc_gia(self) -> str:
        return str(self._dl.get("cach_dem_quoc_gia", "day_du"))

    @property
    def dpi(self) -> int:
        return int(self._dl.get("bieu_do", {}).get("dpi", 150))