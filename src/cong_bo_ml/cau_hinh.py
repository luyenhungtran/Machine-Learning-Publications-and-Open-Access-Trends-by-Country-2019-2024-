"""Đọc cấu hình dự án."""
from pathlib import Path
import yaml

from .lop_co_so import LoiDuAn

KHOA_BAT_BUOC = ('nhom', 'thanh_vien', 'seed', 'nam', 'crossref')

# Giá trị dùng khi cau_hinh.yaml chưa có khóa duong_dan (tệp cấu hình cũ vẫn chạy được).
DUONG_DAN_MAC_DINH = {
    'data': 'data',
    'toan_bo_crossref': 'data/toan_bo_crossref/data',
    'external': 'data/external',
    'doaj_csv': 'data/external/doaj_journals.csv',
    'ror_zip': 'data/external/ror-v2.16.zip',
    'processed': 'data/processed',
    'bang': 'ket_qua/bang',
    'hinh': 'ket_qua/hinh',
    'tom_tat': 'ket_qua/tom_tat.json',
    'chi_tiet': 'ket_qua/chi_tiet_chay.json',
    'nhat_ky': 'ket_qua/nhat_ky.log',
}


class CauHinh:
    """Cấu hình được đọc từ YAML, các đường dẫn tương đối gốc dự án."""

    def __init__(self, values: dict, root: str | Path) -> None:
        """Giữ giá trị đã đọc và thư mục gốc kho (nơi đặt cau_hinh.yaml).

        Tham so:
            values: từ điển đọc từ YAML.
            root: thư mục gốc; mọi đường dẫn tương đối tính từ đây.
        """
        self.values = values
        self.root = Path(root)

    @classmethod
    def tu_tep(cls, path: str | Path) -> 'CauHinh':
        """Đọc tệp YAML; gốc kho là thư mục chứa tệp.

        Tham so:
            path: đường dẫn cau_hinh.yaml.

        Tra ve:
            Đối tượng CauHinh.

        Ngoai le:
            FileNotFoundError: khi không có tệp.
            LoiDuAn: khi cấu hình thiếu khóa hoặc sai kiểu.
        """
        path = Path(path)
        with path.open(encoding='utf-8') as f:
            # safe_load đọc YAML thành các cấu trúc Python cơ bản.
            data = yaml.safe_load(f)
            
        if not isinstance(data, dict):
            raise LoiDuAn(f'Tệp cấu hình không hợp lệ: {path.name}')
            
        missing = [k for k in KHOA_BAT_BUOC if k not in data]
        
        if missing:
            raise LoiDuAn(f'Tệp {path.name} thiếu khoá bắt buộc: {missing}')
            
        if type(data['seed']) is not int:
            raise LoiDuAn(f'Khoá seed trong {path.name} phải là số nguyên')
        if not isinstance(data['crossref'], dict):
            raise LoiDuAn('Khoá crossref phải là một nhóm cấu hình')
        for group, key in [('phan_tich', 'so_nuoc_dan_dau'), ('plot', 'so_nuoc_h5')]:
            section = data.get(group, {})
            if not isinstance(section, dict):
                raise LoiDuAn(f'Khoá {group} phải là một nhóm cấu hình')
            if key in section and (type(section[key]) is not int or section[key] < 1):
                raise LoiDuAn(f'{group}.{key} phải là số nguyên dương')
        plot = data.get('plot', {})
        codes = plot.get('quoc_gia_h5', [])
        if not isinstance(codes, list) or not all(
                isinstance(c, str) and c.isascii() and c.isalpha() and len(c) == 3 for c in codes):
            raise LoiDuAn('plot.quoc_gia_h5 phải là danh sách mã quốc gia ba chữ cái')
        if codes:
            plot['quoc_gia_h5'] = [c.upper() for c in codes]
            if len(set(plot['quoc_gia_h5'])) != len(codes):
                raise LoiDuAn('plot.quoc_gia_h5 không được lặp mã quốc gia')
        # Dùng thư mục chứa YAML để mọi đường dẫn ổn định khi đổi nơi chạy lệnh.
        return cls(data, path.resolve().parent)

    @property
    def seed(self) -> int:
        """Seed tái lập (khóa seed).

        Tra ve:
            Số nguyên seed.
        """
        return self.values['seed']

    def duong_dan(self, ten: str) -> Path:
        """Đường dẫn tuyệt đối của mục `ten` trong khóa duong_dan của cau_hinh.yaml.

        Tham so:
            ten: một khóa của DUONG_DAN_MAC_DINH, ví dụ 'processed'.
        Tra ve:
            Gốc kho / giá trị trong YAML (hoặc giá trị mặc định nếu YAML không ghi).
        """
        return self.root / (self.values.get('duong_dan') or {}).get(ten, DUONG_DAN_MAC_DINH[ten])


def mac_dinh() -> CauHinh:
    """Đọc cau_hinh.yaml của dự án cho giao diện không nhận đường dẫn cấu hình.

    Tra ve:
        Đối tượng CauHinh.
    """
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / 'cau_hinh.yaml')
