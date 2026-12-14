"""Phân tích và trực quan hóa từ các bảng đã lưu, không cần đọc lại JSON."""
import json

import numpy as np
import pandas as pd

from .bieu_do import NguoiVeBieuDo
from .lop_co_so import LoiDuAn
from .nhay_cam import nhay_cam, ve_nhay_cam
from .phan_tich import BoTraLoiCauHoi

BANG = ('b1_san_luong_quoc_gia', 'b2_xu_huong_oa_theo_nam',
        'b3_co_cau_oa_theo_nhom_quoc_gia', 'b4_trich_dan_theo_hinh_thuc')
COT_CHUNG = ['doi', 'publication_year', 'citation_count', 'country_group', 'num_countries',
             'is_international', 'apc_status']


def _doc_bai(pdir, columns, summary):
    df = pd.read_csv(pdir / 'works_enriched.csv', usecols=COT_CHUNG + columns,
                     keep_default_na=False, na_values=[''], dtype={'is_international': 'boolean'})
    if df.empty or df.doi.isna().any() or not df.doi.is_unique:
        raise LoiDuAn('Bảng bài báo rỗng, thiếu DOI hoặc có DOI trùng')
    if len(df) != summary.get('so_dong_sach', len(df)):
        raise LoiDuAn('Số bài khác tom_tat.json. Hãy chạy lại lam-sach.')
    return df


def _kiem_tra(df, wc, tables):
    b1, b2, b3, b4 = tables
    known = df.num_countries.notna()
    if wc.duplicated(['doi', 'country_code']).any():
        raise LoiDuAn('Trùng cặp DOI và quốc gia')
    weights = wc.groupby('doi').fractional.sum()
    by_doi = df.set_index('doi')
    if not wc.publication_year.eq(wc.doi.map(by_doi.publication_year)).all():
        raise LoiDuAn('Năm xuất bản trong work_country không khớp works_enriched')
    if not wc.groupby('doi').size().eq(by_doi.num_countries.dropna()).all():
        raise LoiDuAn('Số quốc gia theo DOI không khớp works_enriched')
    if (len(weights) != known.sum() or not df.doi[known].isin(weights.index).all()
            or not np.allclose(weights, 1) or b1.full.sum() != len(wc)):
        raise LoiDuAn('Bảng quốc gia không khớp DOI hoặc tổng trọng số khác 1')
    if (b2.total.sum() != len(df) or b3.n.sum() != len(df)
            or b4.n.sum() != df.citation_count.notna().sum()
            or (b2.known_collaboration + b2.collaboration_unknown).ne(b2.total).any()):
        raise LoiDuAn('Cỡ mẫu các bảng phân tích không khớp dữ liệu đã xử lý')


def _co_mau(df, wc, tables, sensitivity, cfg):
    rows = []
    notes = ['Mỗi DOI có quốc gia tính một lần trong cỡ mẫu.',
             'Tất cả DOI theo năm.', 'Bao gồm nhóm chưa rõ quốc gia.',
             'Chỉ tính DOI có số trích dẫn.']
    counts = [wc.doi.nunique(), len(df), len(df), df.citation_count.notna().sum()]
    for name, table, count, note in zip(BANG, tables, counts, notes):
        rows.append((name, count, len(table), note))
    for label in ('tap_chi_nam_day_du', 'tap_chi_co_dinh'):
        name = 'panel_co_dinh' if label == 'tap_chi_co_dinh' else label
        n = sensitivity.loc[sensitivity.tap.eq(label), 'so_doi'].sum()
        rows.append((f'nhay_cam_{name}', n, None, 'Xem mẫu số theo từng năm.'))
    for split in ('train', 'test'):
        years = cfg['model'][split + '_years']
        n = (df.publication_year.isin(years) & df.citation_count.notna()).sum()
        rows.append(('ML_' + split, n, None, 'Đủ điều kiện theo cấu hình năm ' + ', '.join(map(str, years))))
    table = pd.DataFrame(rows, columns=['bang', 'so_doi', 'so_dong_nhom', 'ghi_chu'])
    table['so_dong_nhom'] = table.so_dong_nhom.astype('Int64')
    return table


def _apc(df):
    # Một bài có thể niêm yết phí theo nhiều đơn vị tiền tệ.
    amounts = df.apc_amount_raw.astype('string').str.extractall(r'(?P<amount>\d+(?:[.,]\d+)?)\s+(?P<currency>[A-Z]{3})')
    amounts['country_group'] = df.country_group.reindex(amounts.index.get_level_values(0)).to_numpy()
    amounts['amount'] = amounts.amount.str.replace(',', '.', regex=False).astype(float)
    return amounts.groupby(['country_group', 'currency']).amount.agg(['count', 'median']).reset_index()


def phan_tich(config, pdir, out, summary):
    df = _doc_bai(pdir, ['country_codes', 'journal_title', 'affiliation_tat_ca_tac_gia',
                         'apc_amount_raw'], summary)
    wc = pd.read_csv(pdir / 'work_country.csv')
    bo = BoTraLoiCauHoi()
    b1, _ = bo._bang_quoc_gia(wc)
    tables = bo.tong_hop_bang(df, b1)
    _kiem_tra(df, wc, tables)
    sensitivity, _, panel = nhay_cam(df, wc, config, out)
    for name, table in zip(BANG, tables):
        table.to_csv(out / f'{name}.csv', index=False)
    _co_mau(df, wc, tables, sensitivity, config.values).to_csv(out / 'b_co_mau.csv', index=False)
    _apc(df).to_csv(out / 'b_apc_theo_don_vi.csv', index=False)
    if config.values.get('xuat_bang_chi_tiet', False):
        rank = wc.groupby(['publication_year', 'country_code']).doi.nunique().reset_index(name='full')
        rank['rank'] = rank.groupby('publication_year').full.rank(method='min', ascending=False)
        rank.to_csv(out / 'b_nhay_cam_top10_tung_nam.csv', index=False)
    summary['ket_qua'] = bo.tra_loi(df, b1)
    summary['bang'] = [f'ket_qua/bang/{name}.csv' for name in BANG]
    summary['nhay_cam_affiliation'] = {
        'cau_hinh': config.values['phan_tich_nhay_cam'],
        'so_tap_chi_panel_co_dinh': len(panel), 'tap_chi_panel_co_dinh': panel,
        'mau_so_theo_nam': json.loads(sensitivity.to_json(orient='records', double_precision=15))}
    summary['hinh'] = []


def bieu_do(config, bdir, out, summary):
    tables = [pd.read_csv(bdir / f'{name}.csv') for name in BANG]
    trends = pd.read_csv(bdir / 'b_nhay_cam_affiliation_quoc_gia.csv')
    paths = NguoiVeBieuDo().ve(*tables, out)
    extra = out / 'h5_nhay_cam_affiliation.png'
    ve_nhay_cam(trends, extra, config.values['plot']['dpi'])
    summary['hinh'] = [f'ket_qua/hinh/{p.name}' for p in [*paths, extra]]


def mo_hinh(config, pdir, out, summary):
    from .mo_hinh import MoHinhDuBao
    df = _doc_bai(pdir, ['author_count', 'reference_count'], summary)
    scores = MoHinhDuBao(config).chay(df, out)
    summary['mo_hinh'] = {'cau_hinh': config.values['model'],
                          'train_n': int(scores.train_n.iloc[0]), 'test_n': int(scores.test_n.iloc[0])}
