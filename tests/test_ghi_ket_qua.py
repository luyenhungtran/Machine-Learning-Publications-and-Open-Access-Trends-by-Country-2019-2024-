"""Kiểm tra ghi kết quả khi một CSV đang bị ứng dụng khác khóa (theo review_1 của Luyện)."""
import json
from pathlib import Path

import pytest

from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.lop_co_so import LoiDuAn
from cong_bo_ml.pipeline import KHOA_TOM_TAT, Pipeline


@pytest.fixture
def ket_qua(tmp_path, monkeypatch):
    """Chuẩn bị một tệp cần thay, một tệp mới và một tệp có thể bị khóa."""
    out = tmp_path / 'ket_qua'
    stage = tmp_path / 'tam'
    out.mkdir()
    (stage / 'ket_qua').mkdir(parents=True)
    for name in ('a.csv', 'c.csv', 'tom_tat.json'):
        (out / name).write_text('old')
    for name in ('a.csv', 'b.csv', 'c.csv'):
        (stage / 'ket_qua' / name).write_text('new')
    monkeypatch.setattr('cong_bo_ml.pipeline.time.sleep', lambda _: None)
    return Pipeline(CauHinh({}, tmp_path)), out, stage


@pytest.mark.parametrize('failures', [1, 5])
def test_khoa_csv_khi_ghi(ket_qua, monkeypatch, failures):
    """Một lần bận thì thử lại; vẫn lỗi thì phục hồi mọi tệp cũ, xóa tệp mới."""
    pipeline, out, stage = ket_qua
    original = Path.replace
    attempts = []

    def replace(path, target):
        if target == out / 'c.csv' and len(attempts) < failures:
            attempts.append(path)
            raise PermissionError('Tệp đang mở')
        return original(path, target)

    monkeypatch.setattr(Path, 'replace', replace)
    if failures == 1:
        pipeline._chuyen_ket_qua(stage)
        assert all((out / f'{x}.csv').read_text() == 'new' for x in 'abc')
        summary = json.loads((out / 'tom_tat.json').read_text(encoding='utf-8'))
        assert tuple(summary) == KHOA_TOM_TAT
        assert (out / 'chi_tiet_chay.json').is_file()
    else:
        with pytest.raises(LoiDuAn, match='c.csv'):
            pipeline._chuyen_ket_qua(stage)
        assert not (out / 'b.csv').exists()
        assert not (out / 'chi_tiet_chay.json').exists()
        assert all((out / f).read_text() == 'old' for f in ('a.csv', 'c.csv', 'tom_tat.json'))
    assert len(attempts) == failures


def test_khong_thay_tep_giong_het(ket_qua, monkeypatch):
    """Không thay tệp nếu nội dung đã khớp từng byte."""
    pipeline, out, stage = ket_qua
    (out / 'c.csv').write_text('new')
    original = Path.replace

    def replace(path, target):
        assert target != out / 'c.csv'
        return original(path, target)

    monkeypatch.setattr(Path, 'replace', replace)
    pipeline._chuyen_ket_qua(stage)
