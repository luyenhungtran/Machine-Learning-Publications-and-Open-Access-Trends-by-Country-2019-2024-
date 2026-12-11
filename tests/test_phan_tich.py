import pytest
from cong_bo_ml.phan_tich import BoTraLoiCauHoi, BoTongHop
from cong_bo_ml.lop_co_so import ThieuCotError


def test_ghep_khong_nhan_doi(merged, clean):
    assert merged.doi.is_unique and len(merged) == len(clean)


def test_ca_khong_khop(merged):
    assert (merged.apc_status == 'NOT_MATCHED_DOAJ').any()


def test_full_fractional(merged):
    _, wc, _ = BoTraLoiCauHoi().tao_bang(merged)
    if not wc.empty:
        assert wc.groupby('doi').fractional.sum().round(10).eq(1).all()


def test_tong_hop_mot_nam(merged):
    result = BoTongHop().tong_hop(merged, ['publication_year'])
    assert result.so_bai.sum() == len(merged)


def test_tong_hop_thieu_cot(merged):
    with pytest.raises(ThieuCotError):
        BoTongHop().tong_hop(merged, ['not_a_column'])
