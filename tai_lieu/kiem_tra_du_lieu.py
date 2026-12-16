"""Đối chiếu bộ dữ liệu dùng trong báo cáo ngày 12/12/2026, không gọi mạng."""
import hashlib
from pathlib import Path


def ma_bam(path: Path) -> str:
    """SHA-256 của tệp. JSON được đổi CRLF thành LF trước khi băm.

    Giải nén hoặc chép trên Windows có thể đổi xuống dòng LF thành CRLF. Nội dung JSON
    không đổi nhưng mã băm theo byte sẽ khác, nên JSON được đưa về LF như lúc tải.
    """
    data = path.read_bytes()
    if path.suffix.lower() == '.json':
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def kiem_tra(root: Path) -> list[str]:
    """Liệt kê tệp thiếu, dư hoặc sai mã băm trong bộ đầu vào tham chiếu."""
    manifest = root / 'tai_lieu/du_lieu_2026-12-12.sha256'
    expected = {}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        digest, rel = line.split('  ', 1)
        expected[rel] = digest

    errors = []
    for rel, digest in expected.items():
        path = root / rel
        if not path.is_file():
            errors.append(f'Thiếu {rel}')
            continue
        if ma_bam(path) != digest:
            errors.append(f'Sai SHA-256 {rel}')

    raw = root / 'data/toan_bo_crossref/data/raw/crossref_works'
    for path in raw.glob('*.json'):
        rel = path.relative_to(root).as_posix()
        if rel not in expected:
            errors.append(f'Trang ngoài danh sách {rel}')
    return errors


if __name__ == '__main__':
    loi = kiem_tra(Path(__file__).resolve().parents[1])
    if loi:
        print(*loi[:10], sep='\n')
        raise SystemExit(f'Có {len(loi)} khác biệt so với dữ liệu báo cáo.')
    print('Đã đối chiếu SHA-256 của 767 trang Crossref, DOAJ, ROR và metadata.')
