import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from cong_bo_ml import lam_sach, thong_ke_lam_sach
from cong_bo_ml.lam_sach import (BuocChuanKieu, BuocChuanVanBan, QuyTrinhLamSach,
                                ThongKeLamSach, countries, issn_chuan, tao_quy_trinh)
from cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError


def test_quy_trinh_len_repr_phan_anh_dung_thu_tu():
    quy_trinh = tao_quy_trinh()
    assert len(quy_trinh) == 5
    assert repr(quy_trinh) == (
        'QuyTrinhLamSach(BuocChuanKieu, BuocChuanVanBan, BuocBoTrung, '
        'BuocXuLyThieu, BuocChuanDanhMuc)')


def test_quy_trinh_loi_co_vi_tri_va_giu_nguyen_ngoai_le():
    quy_trinh = QuyTrinhLamSach([BuocChuanVanBan(), BuocChuanKieu()])
    with pytest.raises(ThieuCotError, match='Thiếu DOI') as loi:
        quy_trinh.ap_dung(pd.DataFrame({'khac': [1]}))
    assert loi.value.__notes__ == [f'Bước 2/2 (BuocChuanKieu) trong {quy_trinh!r}']


def test_thong_ke_lam_sach_lap_lai_khong_tich_luy(raw, clean):
    truoc, sau = raw.copy(deep=True), clean.copy(deep=True)
    thong_ke = ThongKeLamSach(raw, clean)
    assert thong_ke.tinh() == thong_ke.tinh() == thong_ke_lam_sach(raw, clean)
    assert_frame_equal(raw, truoc)
    assert_frame_equal(clean, sau)


def test_lam_sach_khong_sua_dau_vao(raw):
    before = raw.copy(deep=True)
    lam_sach(raw)
    assert_frame_equal(raw, before)


def test_lam_sach_idempotent(clean):
    assert_frame_equal(lam_sach(clean), clean)


def test_lam_sach_bang_rong():
    with pytest.raises(DuLieuRongError):
        lam_sach(pd.DataFrame())


def test_lam_sach_thieu_cot(raw):
    with pytest.raises(ThieuCotError):
        lam_sach(raw.drop(columns=['DOI']))


def test_lam_sach_cot_doi_toan_thieu(raw):
    bad = raw.copy()
    bad['DOI'] = None
    with pytest.raises(DuLieuRongError):
        lam_sach(bad)


def test_lam_sach_cot_trich_dan_toan_thieu(raw):
    part = raw.copy()
    part['is-referenced-by-count'] = None
    cleaned = lam_sach(part)
    assert len(cleaned) > 0 and cleaned['citation_count'].isna().all()


def test_lam_sach_doi_duy_nhat(clean):
    assert clean.doi.is_unique


def test_thong_ke_lam_sach_bat_bien_tinh_tay():
    """Kiểm thử bất biến: so sánh cả 4 khoá với đáp số tính tay trên mẫu 3 dòng."""
    sample = pd.DataFrame([
        {
            'DOI': 'https://doi.org/10.1000/ABC',  # chuẩn hoá DOI (+1 danh_muc)
            'title': ['Paper A'],
            'container-title': ['Journal\nOne™'],  # chuẩn hoá tên tạp chí (+1 danh_muc)
            'abstract': '<jats:p>Deep learning</jats:p>',  # bỏ thẻ JATS (+1 danh_muc)
            'issued': {'date-parts': [[2022, 5, 1]]},
            'is-referenced-by-count': 'khong_phai_so',  # sai kiểu (+1 kieu_sai, thành NA -> +1 thiếu)
            'references-count': 10,
            'author': [{'affiliation': [{'name': 'MIT, USA'}]}],
            'ISSN': ['1234-5679'],
        },
        {
            'DOI': '10.1000/abc',  # trùng DOI với dòng 1 (+1 ban_ghi_trung)
            'title': ['Paper A dup'],
            'container-title': ['Journal One'],
            'abstract': 'Clean abstract',
            'issued': {'date-parts': [[2022, 5, 1]]},
            'is-referenced-by-count': 5,
            'references-count': 10,
            'author': [{'affiliation': [{'name': 'MIT, USA'}]}],
            'ISSN': ['1234-5679'],
        },
        {
            'DOI': '10.1000/def',  # đã chuẩn DOI, tạp chí, abstract
            'title': ['Paper B'],
            'container-title': ['Clean Journal'],
            'abstract': 'Plain text',
            'issued': None,  # thiếu ngày (+1 thiếu)
            'is-referenced-by-count': 7,
            'references-count': 'abc',  # sai kiểu (+1 kieu_sai, thành NA -> +1 thiếu)
            'author': [{'affiliation': []}],  # thiếu quốc gia (+1 thiếu)
            'ISSN': [],
        },
    ])
    cleaned = lam_sach(sample)
    stats = thong_ke_lam_sach(sample, cleaned)
    # Tính tay:
    # - gia_tri_thieu: dòng 1 thiếu citation_count (1); dòng 3 thiếu publication_date,
    #   reference_count, num_countries (3) => tổng = 4.
    # - ban_ghi_trung: dòng 2 trùng DOI '10.1000/abc' => 1.
    # - kieu_sai: 'khong_phai_so' và 'abc' => 2.
    # - danh_muc_chuan_hoa: DOI dòng 1 (1) + journal_title dòng 1 (1) + abstract dòng 1 (1) => 3.
    assert stats == {
        'gia_tri_thieu': 4,
        'ban_ghi_trung': 1,
        'kieu_sai': 2,
        'danh_muc_chuan_hoa': 3,
    }


def test_thong_ke_lam_sach_trung_tu_ban_ghi_that(raw):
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
