"""Đọc cấu hình dự án."""
from pathlib import Path
import yaml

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
        """
        path = Path(path)
        with path.open(encoding='utf-8') as f:
            return cls(yaml.safe_load(f), path.resolve().parent)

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
    """Đọc cau_hinh.yaml ở gốc kho (dùng trong kiểm thử).

    Tra ve:
        Đối tượng CauHinh.
    """
    return CauHinh.tu_tep(Path(__file__).resolve().parents[2] / 'cau_hinh.yaml')
