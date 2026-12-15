"""Kiểm thử sáu hàm công khai (đề mục 5.2, 5.5): mỗi hàm một ca thường và ca biên."""
from pathlib import Path

import pandas as pd
import pytest

from cong_bo_ml import (lam_sach, nap_du_lieu, thong_ke_lam_sach, tong_hop,
                        tra_loi_cau_hoi, ve_bieu_do)
from cong_bo_ml.bieu_do import MAU, NHAN_STATUS
from cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError
from cong_bo_ml.phan_tich import STATUSES

MAU_DIR = Path(__file__).parent / 'du_lieu_mau'


def bang_tay() -> pd.DataFrame:
    """Ba bản ghi Crossref viết tay, đáp số thong_ke_lam_sach tính trước (xem test bất biến)."""
    aff = [{'affiliation': [{'name': 'Hanoi, Vietnam'}]}]
    return pd.DataFrame([
        {'DOI': 'https://doi.org/10.1000/ABC', 'title': ['A  b'], 'container-title': ['J\u2122'],
         'issued': {'date-parts': [[2020, 1, 1]]}, 'is-referenced-by-count': 5,
         'references-count': 3, 'abstract': '<jats:p>x</jats:p>', 'author': aff},
        {'DOI': '10.1000/abc', 'title': ['A b'], 'issued': {'date-parts': [[2020]]},
         'is-referenced-by-count': 2, 'author': aff},
        {'DOI': '10.1000/xyz', 'title': ['C'], 'is-referenced-by-count': 'abc'},
    ])


# nap_du_lieu

def test_nap_du_lieu_tep_mau():
    df = nap_du_lieu(MAU_DIR / 'crossref.json')
    assert len(df) > 0 and 'DOI' in df


def test_nap_du_lieu_thu_muc_rong(tmp_path):
    with pytest.raises(DuLieuRongError):
        nap_du_lieu(tmp_path)


# lam_sach

def test_lam_sach_ban_ghi_tay():
    sach = lam_sach(bang_tay())
    assert sach.doi.tolist() == ['10.1000/abc', '10.1000/xyz']
    assert sach.loc[0, 'journal_title'] == 'J' and sach.loc[0, 'abstract'] == 'x'
    assert sach.loc[0, 'country_codes'] == 'VNM'


def test_lam_sach_bang_rong():
    with pytest.raises(DuLieuRongError):
        lam_sach(pd.DataFrame())


def test_lam_sach_thieu_cot_doi():
    with pytest.raises(ThieuCotError):
        lam_sach(bang_tay().drop(columns='DOI'))


def test_lam_sach_cot_doi_toan_gia_tri_thieu():
    df = bang_tay().assign(DOI=None)
    with pytest.raises(DuLieuRongError):
        lam_sach(df)


def test_lam_sach_khong_sua_dau_vao_va_lap_lai():
    df = bang_tay()
    truoc = df.copy(deep=True)
    pd.testing.assert_frame_equal(lam_sach(df), lam_sach(df))
    pd.testing.assert_frame_equal(df, truoc)


# thong_ke_lam_sach

def test_thong_ke_lam_sach_bat_bien_tinh_tay():
    # Tính tay trên bang_tay():
    # ban_ghi_trung = 1: dòng 2 trùng dòng 1 sau khi chuẩn DOI.
    # kieu_sai = 1: is-referenced-by-count = 'abc'.
    # gia_tri_thieu = 4: bài xyz thiếu ngày, trích dẫn, tham khảo, quốc gia.
    # danh_muc_chuan_hoa = 3: DOI có tiền tố/viết hoa, tên tạp chí có (TM), abstract có thẻ JATS.
    truoc = bang_tay()
    assert thong_ke_lam_sach(truoc, lam_sach(truoc)) == {
        'gia_tri_thieu': 4, 'ban_ghi_trung': 1, 'kieu_sai': 1, 'danh_muc_chuan_hoa': 3}


def test_thong_ke_lam_sach_bang_da_sach():
    sach = lam_sach(bang_tay())
    tk = thong_ke_lam_sach(sach, lam_sach(sach))
    assert set(tk) == {'gia_tri_thieu', 'ban_ghi_trung', 'kieu_sai', 'danh_muc_chuan_hoa'}
    assert tk['ban_ghi_trung'] == 0 and tk['danh_muc_chuan_hoa'] == 0
    assert all(isinstance(v, int) for v in tk.values())


# tong_hop

def test_tong_hop_theo_nam(merged):
    kq = tong_hop(merged, ['publication_year'])
    assert kq.so_bai.sum() == len(merged)


def test_tong_hop_bang_rong(merged):
    with pytest.raises(DuLieuRongError):
        tong_hop(merged.iloc[0:0], ['publication_year'])


def test_tong_hop_thieu_cot(merged):
    with pytest.raises(ThieuCotError):
        tong_hop(merged, ['khong_co_cot_nay'])


# tra_loi_cau_hoi

def test_tra_loi_cau_hoi_mau(merged):
    kq = tra_loi_cau_hoi(merged)
    assert kq['so_bai'] == len(merged)
    so_doaj = sum(kq['so_bai_' + s.lower()] for s in STATUSES)
    assert so_doaj == len(merged)
    assert all(isinstance(v, (int, float, str, type(None))) for v in kq.values())


def test_tra_loi_cau_hoi_thieu_cot(merged):
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(merged.drop(columns='apc_status'))


def test_tra_loi_cau_hoi_bang_rong(merged):
    with pytest.raises(DuLieuRongError):
        tra_loi_cau_hoi(merged.iloc[0:0])


# ve_bieu_do

def test_ve_bieu_do_chi_ghi_vao_thu_muc_ra(merged, tmp_path):
    out = tmp_path / 'hinh'
    paths = ve_bieu_do(merged, out)
    assert len(paths) == 4 and all(p.parent == out and p.suffix == '.png' for p in paths)
    assert sorted(p.name for p in tmp_path.rglob('*') if p.is_file()) == sorted(
        p.name for p in paths)


def test_ve_bieu_do_thieu_cot(merged, tmp_path):
    with pytest.raises(ThieuCotError):
        ve_bieu_do(merged.drop(columns='country_codes'), tmp_path)


def test_ve_bieu_do_mau_khop_trang_thai():
    assert set(MAU) == set(NHAN_STATUS) == set(STATUSES)
