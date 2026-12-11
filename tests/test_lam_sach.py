import unittest

import pandas as pd

from src.cong_bo_ml.lam_sach import lam_sach, thong_ke_lam_sach, doi_chuan
from src.cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError


class LamSachTests(unittest.TestCase):
    def test_chuan_hoa_bo_trung_va_nam_ngoai_mien(self):
        raw = pd.DataFrame({
            'id': ['a', 'a', 'b'], 'publication_year': ['2020', 2020, 9999],
            'publication_date': [None, None, None], 'is_oa': ['yes', True, False],
            'country_code': ['vn', 'VN', 'US'],
        })
        before = raw.copy(deep=True)
        result = lam_sach(raw)
        self.assertEqual(len(result), 1)
        self.assertEqual(result.loc[0, 'country_code'], 'VN')
        self.assertEqual(result.loc[0, 'publication_date'], pd.Timestamp('2020-01-01'))
        self.assertEqual(thong_ke_lam_sach(raw, result)['ban_ghi_trung'], 1)
        pd.testing.assert_frame_equal(raw, before)

    def test_bao_loi_du_lieu_dau_vao(self):
        with self.assertRaises(ThieuCotError):
            lam_sach(pd.DataFrame({'id': ['a']}))
        with self.assertRaises(DuLieuRongError):
            lam_sach(pd.DataFrame(columns=['id', 'publication_year', 'publication_date', 'is_oa', 'country_code']))

    def test_doi_chuan(self):
        self.assertEqual(doi_chuan(' HTTPS://doi.org/10.1234/ABC '), '10.1234/abc')
        self.assertIsNone(doi_chuan(float('nan')))
