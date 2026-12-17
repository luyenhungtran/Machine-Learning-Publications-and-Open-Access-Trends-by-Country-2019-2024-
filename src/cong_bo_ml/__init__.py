"""Sáu giao diện công khai (đề mục 5.2); không tải mạng ngoài CLI nap.

Mỗi hàm là lớp vỏ mỏng: tạo đối tượng của lớp tương ứng rồi gọi phương thức.
"""
from pathlib import Path

import pandas as pd

from .bieu_do import NguoiVeBieuDo
from .cau_hinh import mac_dinh
from .lam_sach import lam_sach, thong_ke_lam_sach
from .nap import NguonCrossrefJson, NguonDoajCsv
from .phan_tich import BoTongHop, BoTraLoiCauHoi

__all__ = ["nap_du_lieu", "lam_sach", "thong_ke_lam_sach",
           "tong_hop", "tra_loi_cau_hoi", "ve_bieu_do"]


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc CSV DOAJ, một tệp hoặc một thư mục JSON Crossref thành bảng thô.

    Tham so:
        duong_dan: tệp .csv, tệp .json hoặc thư mục chứa các trang .json.

    Tra ve:
        Bảng mỗi dòng một bản ghi Crossref, cột giữ tên gốc (DOI, title, author, ...).

    Ngoai le:
        DuLieuRongError: khi thư mục không có trang JSON nào.
    """
    path = Path(duong_dan)
    if path.is_file() and path.suffix.lower() == '.csv':
        return NguonDoajCsv(path).doc()
    return NguonCrossrefJson(path).doc()


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Đếm số bài theo các cột được chỉ định, mỗi DOI một lần.

    Tham so:
        df: bảng đã làm sạch.
        theo: danh sách tên cột dùng để nhóm.

    Tra ve:
        Bảng các cột ``theo`` và cột so_bai.

    Ngoai le:
        ThieuCotError: khi một tên cột trong ``theo`` không có trong df.
        DuLieuRongError: khi df rỗng.
    """
    return BoTongHop().tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Các con số trả lời câu hỏi phân tích (khóa ket_qua của tom_tat.json).

    Tham so:
        df: bảng bài đã ghép DOAJ (cột doi, publication_year, apc_status, country_codes).

    Tra ve:
        Từ điển phẳng: số bài, quốc gia dẫn đầu, CR5/CR10, số bài theo trạng thái DOAJ, ...

    Ngoai le:
        ThieuCotError: khi thiếu cột bắt buộc. DuLieuRongError: khi df rỗng.
    """
    return BoTraLoiCauHoi(mac_dinh()).tra_loi(df)


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Tính bốn bảng b1-b4 từ df rồi vẽ bốn hình PNG vào thu_muc_ra (chỉ ghi ở đó).

    Tham so:
        df: bảng bài đã ghép DOAJ.
        thu_muc_ra: thư mục ghi hình; tự tạo nếu chưa có.

    Tra ve:
        Danh sách đường dẫn các tệp PNG đã ghi.

    Ngoai le:
        ThieuCotError: khi thiếu cột bắt buộc. DuLieuRongError: khi df rỗng.
    """
    config = mac_dinh()
    bo = BoTraLoiCauHoi(config)
    _, _, tables = bo.tao_bang(df)
    renderer = NguoiVeBieuDo(config.values['plot']['dpi'], bo.so_nuoc_dan_dau)
    return renderer.ve(*tables, thu_muc_ra)
