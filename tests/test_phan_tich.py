import pandas as pd
import pytest
from cong_bo_ml import tong_hop, tra_loi_cau_hoi
from cong_bo_ml.phan_tich import BoTraLoiCauHoi
from cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError


def test_ghep_khong_nhan_doi(merged, clean):
    assert merged.doi.is_unique and len(merged) == len(clean)


def test_ca_khong_khop(merged):
    assert (merged.apc_status == 'NOT_MATCHED_DOAJ').any()


def test_full_fractional(merged):
    _, wc, _ = BoTraLoiCauHoi().tao_bang(merged)
    if not wc.empty:
        assert wc.groupby('doi').fractional.sum().round(10).eq(1).all()


def test_tong_hop_mot_nam(merged):
    result = tong_hop(merged, ['publication_year'])
    assert result.so_bai.sum() == len(merged)


def test_tong_hop_thieu_cot(merged):
    with pytest.raises(ThieuCotError):
        tong_hop(merged, ['not_a_column'])


def test_tong_hop_bang_rong(merged):
    with pytest.raises(DuLieuRongError):
        tong_hop(merged.iloc[0:0], ['publication_year'])


def test_tra_loi_cau_hoi_binh_thuong(merged):
    kq = tra_loi_cau_hoi(merged)
    assert len(kq) >= 5
    assert kq['so_bai'] == len(merged)
    assert all(isinstance(v, (int, float, str)) for v in kq.values())


def test_tra_loi_cau_hoi_bang_rong(merged):
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(merged.iloc[0:0])


def test_tra_loi_cau_hoi_thieu_cot(merged):
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(merged.drop(columns=['apc_status']))


def test_tra_loi_cau_hoi_cot_quoc_gia_toan_thieu(merged):
    no_country = merged.copy()
    no_country['country_codes'] = None
    kq = tra_loi_cau_hoi(no_country)
    assert kq['so_bai_co_quoc_gia'] == 0
    assert kq['quoc_gia_dan_dau'] == 'khong_xac_dinh'
