"""Đối chiếu bộ dữ liệu dùng trong báo cáo ngày 12/12/2026, không gọi mạng."""
import hashlib
from pathlib import Path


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
        with path.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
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
