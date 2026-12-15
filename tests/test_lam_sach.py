import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from cong_bo_ml.lam_sach import lam_sach, thong_ke_lam_sach, issn_chuan, countries
from cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError


def test_khong_sua_dau_vao(raw):
    before = raw.copy(deep=True)
    lam_sach(raw)
    assert_frame_equal(raw, before)


def test_idempotent(clean):
    assert_frame_equal(lam_sach(clean), clean)


def test_rong():
    with pytest.raises(DuLieuRongError):
        lam_sach(pd.DataFrame())


def test_thieu_cot(raw):
    with pytest.raises(ThieuCotError):
        lam_sach(raw.drop(columns=['DOI']))


def test_doi_duy_nhat(clean):
    assert clean.doi.is_unique


def test_thong_ke_trung_tu_ban_ghi_that(raw):
    duplicate = pd.concat([raw, raw.iloc[[0]]], ignore_index=True)
    stats = thong_ke_lam_sach(duplicate, lam_sach(duplicate))
    assert stats['ban_ghi_trung'] == 1
    assert set(stats) == {'gia_tri_thieu', 'ban_ghi_trung', 'kieu_sai', 'danh_muc_chuan_hoa'}


def test_issn_nguon_that(raw):
    samples = [v for vals in raw.ISSN.dropna() for v in vals]
    assert samples and all(issn_chuan(v) for v in samples)


def test_quoc_gia_dedup(raw):
    for authors in raw.author.dropna():
        codes, _ = countries(authors)
        assert len(codes) == len(set(codes))


def test_ga_khong_phai_gabon(raw):
    found = []
    for authors in raw.author.dropna():
        if any('GA, USA' in a.get('name', '') for author in authors
               for a in author.get('affiliation', [])):
            found.append(countries(authors)[0])
    assert found and all('USA' in codes and 'GAB' not in codes for codes in found)


def test_georgia_khong_doan_tu_ten_nuoc():
    # "Atlanta, Georgia" có thể là bang Mỹ: tên nước cuối không đủ để gán GEO.
    from cong_bo_ml.lam_sach import quoc_gia
    assert quoc_gia('Georgia') is None
    assert quoc_gia(' Georgia.') is None
    assert quoc_gia('USA') == 'USA'


def test_so_quoc_gia_na_khi_khong_ro():
    from cong_bo_ml.lam_sach import gan_so_quoc_gia
    df = gan_so_quoc_gia(pd.DataFrame({'country_codes': ['CHN|USA', 'VNM', '']}))
    assert df.num_countries.tolist()[:2] == [2, 1]
    assert pd.isna(df.num_countries.iloc[2]) and pd.isna(df.is_international.iloc[2])
    assert df.is_international.iloc[0] and not df.is_international.iloc[1]
