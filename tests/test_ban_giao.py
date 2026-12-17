"""Kiểm thử ngoại tuyến cho hướng dẫn bàn giao và phép so sánh kết quả."""
import csv
import hashlib
import json
from pathlib import Path

import pytest

from tai_lieu.kiem_tra_du_lieu import _bam_json, kiem_tra, kiem_tra_ket_qua

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('prefix', ['data', 'data/toan_bo_crossref/data'])
def test_kiem_tra_hai_bo_cuc_va_loi_dau_vao(tmp_path: Path, prefix: str) -> None:
    """Cả hai bố cục phải phát hiện tệp thiếu, trang dư và lỗi cùng kích thước."""
    docs = tmp_path / 'tai_lieu'
    docs.mkdir()
    raw = tmp_path / prefix / 'raw/crossref_works'
    raw.mkdir(parents=True)
    meta = tmp_path / prefix / 'external/crossref_metadata.json'
    meta.parent.mkdir()
    page = raw / '2019_0000.json'
    digest = hashlib.sha256(b'{}').hexdigest()
    (docs / 'tep_dau_vao.tsv').write_text(
        'duong_dan\tso_byte\tsha256\n'
        f'data/raw/crossref_works/{page.name}\t2\t{digest}\n'
        f'data/external/{meta.name}\t2\t{digest}\n', encoding='utf-8')
    meta.write_bytes(b'{}')
    assert any('Thiếu' in err for err in kiem_tra(tmp_path))
    page.write_bytes(b'{}')
    assert not kiem_tra(tmp_path)
    page.write_bytes(b'[]')
    assert any('Sai SHA-256' in err for err in kiem_tra(tmp_path))
    page.write_bytes(b'123')
    (raw / 'du.json').write_bytes(b'{}')
    errors = kiem_tra(tmp_path)
    assert len(errors) == 2 and errors[0].startswith('Sai kích thước')
    assert 'du.json' in errors[1]


def test_kiem_tra_danh_sach_dau_vao() -> None:
    """Mỗi tệp gốc có đúng một hàng cùng mã băm trong bảng bàn giao."""
    docs = ROOT / 'tai_lieu'
    original = (docs / 'du_lieu_2026-12-12.sha256').read_text(encoding='utf-8')
    expected = [line.replace('data/toan_bo_crossref/data/', 'data/')
                for line in original.splitlines()]
    with (docs / 'tep_dau_vao.tsv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    assert [f"{r['sha256']}  {r['duong_dan']}" for r in rows] == expected
    assert len(set(expected)) == len(expected) > 0
    assert all(int(r['so_byte']) > 0 for r in rows)


def test_kiem_tra_ket_qua_phat_hien_sai_so_lieu(tmp_path: Path) -> None:
    """Thời gian được phép khác, dữ liệu và đường dẫn ngoài hai bố cục thì không."""
    docs = tmp_path / 'tai_lieu'
    docs.mkdir()
    path = tmp_path / 'tom_tat.json'
    source = {'duong_dan': 'data/toan_bo_crossref/data/raw/crossref_works'}
    obj = {'nguon_du_lieu': [source], 'thoi_gian_chay_giay': 10, 'so_dong_sach': 5}
    path.write_text(json.dumps(obj), encoding='utf-8')
    (docs / 'ket_qua_tham_chieu.sha256').write_text(
        f'{_bam_json(path)}  tom_tat.json\n', encoding='utf-8')
    obj['thoi_gian_chay_giay'] = 20
    source['duong_dan'] = 'data/raw/crossref_works'
    path.write_text(json.dumps(obj), encoding='utf-8')
    assert not kiem_tra_ket_qua(tmp_path)
    obj['so_dong_sach'] = 6
    path.write_text(json.dumps(obj), encoding='utf-8')
    assert kiem_tra_ket_qua(tmp_path)
    obj['so_dong_sach'] = 5
    source['duong_dan'] = 'data/raw/khac'
    path.write_text(json.dumps(obj), encoding='utf-8')
    assert kiem_tra_ket_qua(tmp_path)
