import unittest

import pandas as pd

from src.cong_bo_ml.lam_sach import BoGhepNguon, lam_sach
from src.cong_bo_ml.phan_tich import tong_hop, tra_loi_cau_hoi
from src.cong_bo_ml.pipeline import _lam_sach_crossref, _ghep_doaj, _tao_bang


class PhanTichTests(unittest.TestCase):
    def test_phan_doan_va_oa_tinh_tren_cong_trinh(self):
        raw = pd.DataFrame({
            'id': ['a', 'a', 'b'], 'publication_year': [2020] * 3,
            'publication_date': [None] * 3, 'is_oa': [True, True, False],
            'country_code': ['VN', 'US', 'VN'], 'n_quoc_gia': [2, 2, 1],
            'oa_status': ['gold', 'gold', 'closed'],
        })
        lookup = pd.DataFrame({
            'iso2': ['VN', 'US'], 'nam': [2020, 2020],
            'ten_quoc_gia': ['Vietnam', 'USA'], 'vung': ['Asia', 'America'],
            'nhom_thu_nhap': ['trung_binh_thap', 'cao'],
        })
        tables = tong_hop(BoGhepNguon(lookup).ghep(lam_sach(raw)))
        self.assertEqual(tables['thi_phan_phan_doan'].diem.sum(), 2)
        self.assertEqual(tables['oa_theo_nam'].iloc[0].ty_le_oa_pct, 50)
        self.assertEqual(tra_loi_cau_hoi(tables)['so_cong_trinh'], 2)

    def test_crossref_doaj_khong_suy_dien_bai_khong_khop(self):
        raw = pd.DataFrame([
            {'DOI': '10.test/A', 'issued': {'date-parts': [[2020]]}, 'ISSN': ['1234-567X']},
            {'DOI': 'https://doi.org/10.test/a', 'issued': {'date-parts': [[2020]]}},
            {'DOI': '10.test/b', 'issued': {'date-parts': [[2020]]}},
        ])
        cleaned, stats = _lam_sach_crossref(raw)
        doaj = pd.DataFrame([{'Journal ISSN (print version)': '1234-567X', 'APC': 'No'}])
        enriched, _ = _ghep_doaj(cleaned, doaj)
        enriched, wc, tables = _tao_bang(enriched)
        self.assertEqual(stats['ban_ghi_trung'], 1)
        self.assertEqual(enriched.apc_status.tolist(), ['DOAJ_APC_NO', 'NOT_MATCHED_DOAJ'])
        self.assertTrue(wc.empty)
        self.assertAlmostEqual(tables[1].filter(like='_share').sum(axis=1).iloc[0], 1)
