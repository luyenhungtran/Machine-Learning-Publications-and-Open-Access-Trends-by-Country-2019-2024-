"""Bảng và hình được công bố phải cùng xuất phát từ một lần chạy đầy đủ."""
import csv
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'ket_qua'


def doc_bang(name):
    with (OUT / 'bang' / f'{name}.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


@pytest.mark.skipif(not (OUT / 'tom_tat.json').exists(), reason='Chưa xuất kết quả')
def test_ket_qua_cong_bo_dong_nhat():
    summary = json.loads((OUT / 'tom_tat.json').read_text(encoding='utf-8'))
    detail = json.loads((OUT / 'chi_tiet_chay.json').read_text(encoding='utf-8'))
    if not summary['hinh'] or not detail.get('nhay_cam_affiliation'):
        pytest.skip('Chưa chạy đủ ba giai đoạn')
    for rel in summary['hinh'] + summary['bang']:
        assert (ROOT / rel).stat().st_size > 0

    n = summary['so_dong_sach']
    counts = {r['ly_do']: int(r['so_bai']) for r in doc_bang('b_ly_do_loc')}
    assert counts == detail['ly_do_loc']
    assert sum(counts.values()) == summary['so_dong_tho']
    assert counts['giu'] == n == summary['ket_qua']['so_bai']
    for name, column in [('b2_xu_huong_oa_theo_nam', 'total'),
                         ('b3_co_cau_oa_theo_nhom_quoc_gia', 'n')]:
        assert sum(int(r[column]) for r in doc_bang(name)) == n
    sizes = {r['bang']: int(r['so_doi']) for r in doc_bang('b_co_mau')}
    assert sum(int(r['n']) for r in doc_bang('b4_trich_dan_theo_hinh_thuc')) == sizes[
        'b4_trich_dan_theo_hinh_thuc']
    if 'ket_qua/bang/b_nhay_cam_affiliation_panel.csv' not in detail['csv_theo_buoc']['phan-tich']:
        return
    panel = detail['nhay_cam_affiliation']['tap_chi_panel_co_dinh']
    panel_bang = doc_bang('b_nhay_cam_affiliation_panel')
    assert sorted(r['journal_title'] for r in panel_bang) == sorted(panel)
    assert len(doc_bang('b_loai_tieu_de_rut_bai')) == counts['loai_tieu_de_rut_bai']
    groups = doc_bang('b_nhay_cam_affiliation_tap_chi_nam')
    eligible = sum(int(r['n_doi']) for r in groups if r['du_dieu_kien'] == 'True')
    assert eligible == sizes['nhay_cam_tap_chi_nam_day_du']
    assert sum(int(r['n_doi']) for r in groups) == sum(
        int(r['so_bai']) for r in doc_bang('b_quoc_gia_thieu_theo_journal_title')
        if r['journal_title'].strip()
    )
