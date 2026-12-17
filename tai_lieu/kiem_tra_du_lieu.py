"""Kiểm tra bộ dữ liệu ngày 12/12/2026 và kết quả tham chiếu, chỉ đọc tệp cục bộ."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def _doi_chieu(path: Path, digest: str, size: int | None = None) -> str:
    if not path.is_file():
        return 'Thiếu'
    if size is not None and path.stat().st_size != size:
        return 'Sai kích thước'
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
            return 'Sai SHA-256'
    return ''


def kiem_tra(root: Path) -> list[str]:
    """Đối chiếu tệp đầu vào theo bố cục bàn giao hoặc bố cục tải đầy đủ trước đây.

    Tham so:
        root: Thư mục chứa chay.py.
    Tra ve:
        Danh sách tệp thiếu, sai kích thước, sai mã băm hoặc trang Crossref dư.
    """
    data = root / 'data'
    full = data / 'toan_bo_crossref/data'
    raw = Path('raw/crossref_works')
    meta = Path('external/crossref_metadata.json')
    # Ưu tiên cùng bộ với chương trình khi có metadata của bản tải đầy đủ.
    source = full if (full / meta).is_file() else data
    expected = set()
    errors = []
    with (root / 'tai_lieu/tep_dau_vao.tsv').open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            rel = Path(row['duong_dan']).relative_to('data')
            base = source if rel.parent == raw or rel == meta else data
            path = base / rel
            expected.add(path)
            error = _doi_chieu(path, row['sha256'], int(row['so_byte']))
            if error:
                errors.append(f'{error} {path.relative_to(root).as_posix()}')
    for path in sorted((source / raw).glob('*.json')):
        if path not in expected:
            errors.append(f'Trang ngoài danh sách {path.relative_to(root).as_posix()}')
    if not expected:
        errors.append('Danh sách tệp đầu vào rỗng')
    return errors


def _bam_json(path: Path) -> str:
    # Cùng một bộ dữ liệu có hai vị trí hợp lệ. Chỉ quy đổi đúng vị trí cũ.
    obj = json.loads(path.read_text(encoding='utf-8'))
    old = 'data/toan_bo_crossref/data/raw/crossref_works'
    new = 'data/raw/crossref_works'
    if path.name == 'tom_tat.json':
        obj.pop('thoi_gian_chay_giay')
        for source in obj['nguon_du_lieu']:
            if source['duong_dan'] == old:
                source['duong_dan'] = new
    else:
        obj.pop('thoi_gian_tung_buoc')
        if obj['thu_muc_crossref'] == old:
            obj['thu_muc_crossref'] = new
    canonical = json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def kiem_tra_ket_qua(root: Path) -> list[str]:
    """So sánh tệp nhị phân và nội dung JSON với kết quả gốc đã kiểm chứng.

    Tham so:
        root: Thư mục chứa chay.py.
    Tra ve:
        Danh sách chênh lệch của các tệp được công bố.
    """
    errors = []
    manifest = root / 'tai_lieu/ket_qua_tham_chieu.sha256'
    lines = manifest.read_text(encoding='utf-8').splitlines()
    if not lines:
        return ['Danh sách tệp kết quả rỗng']
    for line in lines:
        digest, rel = line.split('  ', 1)
        path = root / rel
        if path.suffix == '.json' and path.is_file():
            try:
                error = '' if _bam_json(path) == digest else 'Khác nội dung JSON'
            except (KeyError, ValueError, TypeError):
                error = 'JSON sai cấu trúc'
        else:
            error = _doi_chieu(path, digest)
        if error:
            errors.append(f'{error} {rel}')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ket-qua', action='store_true', help='Đối chiếu đầu ra thay cho đầu vào')
    args = parser.parse_args()
    goc = Path(__file__).resolve().parents[1]
    try:
        loi = kiem_tra_ket_qua(goc) if args.ket_qua else kiem_tra(goc)
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f'Không đọc được dữ liệu đối chiếu. {exc}') from None
    if loi:
        print(*loi[:10], sep='\n')
        raise SystemExit(f'Có {len(loi)} khác biệt so với bộ tham chiếu.')
    print('Kết quả khớp bộ tham chiếu.' if args.ket_qua else 'Dữ liệu khớp bộ tham chiếu.')
