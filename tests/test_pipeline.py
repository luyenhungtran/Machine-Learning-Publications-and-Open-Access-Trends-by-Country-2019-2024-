from pathlib import Path

import pytest

from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.lop_co_so import LoiDuAn
from cong_bo_ml.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_duong_dan_mac_dinh_va_ghi_de(tmp_path):
    assert CauHinh({}, tmp_path).duong_dan('processed') == tmp_path / 'data/processed'
    cfg = CauHinh({'duong_dan': {'bang': 'ra/bang'}}, tmp_path)
    assert cfg.duong_dan('bang') == tmp_path / 'ra/bang'


def test_thieu_dau_vao_khong_de_lai_gi(tmp_path):
    # phan-tich khi chưa có works_enriched.csv: báo lỗi, không tạo tom_tat, xóa thư mục tạm.
    with pytest.raises(LoiDuAn):
        Pipeline(CauHinh({}, tmp_path)).run('phan-tich')
    assert not (tmp_path / 'ket_qua/tom_tat.json').exists()
    assert not list(tmp_path.glob('.pipeline-*'))


def test_duong_dan_ngoai_kho_bi_tu_choi(tmp_path):
    cfg = CauHinh({'duong_dan': {'bang': str(tmp_path.parent / 'ngoai')}}, tmp_path)
    with pytest.raises(LoiDuAn):
        Pipeline(cfg)


def test_giai_doan_sai_thoat_ma_2():
    import sys
    sys.path.insert(0, str(ROOT))
    from chay import doc_tham_so
    with pytest.raises(SystemExit) as loi:
        doc_tham_so(['--giai-doan', 'sai'])
    assert loi.value.code == 2
    assert doc_tham_so(['--giai-doan', 'tat-ca']).cau_hinh == ROOT / 'cau_hinh.yaml'

def test_nam_chua_tai_du_lay_tu_metadata():
    from cong_bo_ml.chuan_bi import BoChuanBi
    meta = {'crossref_metadata': {'years': {'2023': {'not_downloaded': 0},
                                            '2024': {'not_downloaded': 5}}}}
    assert BoChuanBi.nam_chua_tai_du(meta, [2019]) == [2024]
    assert BoChuanBi.nam_chua_tai_du({}, [2024]) == [2024]
