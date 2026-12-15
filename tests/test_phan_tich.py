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


class _CauHinhGia:
    def __init__(self, values):
        self.values = values


def test_nguong_lay_tu_cau_hinh(merged):
    bo = BoTraLoiCauHoi(_CauHinhGia({'phan_tich': {'nguong_it_mau': 1, 'so_nuoc_dan_dau': 2}}))
    assert (bo.nguong_it_mau, bo.so_nuoc_dan_dau) == (1, 2)
    _, wc, (b1, *_) = bo.tao_bang(merged)
    if not wc.empty:
        assert len(bo.bang_quoc_gia(wc)[1]) == min(2, len(b1))
        assert not b1.duoi_30.any()


def test_mac_dinh_khi_khong_co_cau_hinh():
    bo = BoTraLoiCauHoi()
    assert (bo.nguong_it_mau, bo.so_nuoc_dan_dau) == (30, 10)


def test_ba_mau_so_cua_b1():
    import pandas as pd
    wc = pd.DataFrame({'doi': ['a', 'a', 'b'], 'country_code': ['CHN', 'USA', 'CHN'],
                       'country_name': ['China', 'United States', 'China'],
                       'publication_year': [2020, 2020, 2021], 'fractional': [.5, .5, 1]})
    b1 = BoTraLoiCauHoi().bang_quoc_gia(wc)[0].set_index('country_code')
    assert b1.loc['CHN', 'full_share'] == 2 / 3        # trên 3 lượt gán nước
    assert b1.loc['CHN', 'paper_share'] == 1           # có mặt ở 2/2 bài
    assert b1.loc['CHN', 'fractional_share'] == 0.75   # 1,5 trên 2 bài


def test_apc_tach_nhieu_don_vi_tien():
    import pandas as pd
    df = pd.DataFrame({'apc_amount_raw': ['1500 USD; 1200 EUR', '2000 USD', None],
                       'country_group': ['rest', 'rest', 'unknown']})
    kq = BoTraLoiCauHoi.bang_apc_theo_don_vi(df).set_index('currency')
    assert kq.loc['USD', 'count'] == 2 and kq.loc['USD', 'median'] == 1750
    assert kq.loc['EUR', 'count'] == 1
