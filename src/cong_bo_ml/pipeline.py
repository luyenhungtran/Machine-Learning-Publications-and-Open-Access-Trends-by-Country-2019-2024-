"""Điều phối các giai đoạn offline, ghi lại metadata và kết quả."""
import json
import platform
import re
import time
import pandas as pd
from .nap import NguonCrossrefJson, NguonDoajCsv
from .lam_sach import doi_chuan, countries
from .phan_tich import STATUSES
from .bieu_do import NguoiVeBieuDo
from .lop_co_so import DuLieuRongError, LoiDuAn
from .ror import ChiMucRor
from .nhay_cam import affiliation_day_du, nhay_cam, ve_nhay_cam


def _lam_sach_crossref(raw):
    """Chuẩn hóa bản ghi Crossref sang các cột mà pipeline sử dụng."""
    rows = []
    def text(value):
        if isinstance(value, list):
            return ' | '.join(str(v) for v in value)
        return value if isinstance(value, str) else ''
    for item in raw.to_dict('records'):
        doi = doi_chuan(item.get('DOI'))
        if not doi:
            continue
        date = None
        for key in ('published-print', 'published-online', 'issued'):
            field = item.get(key)
            parts = field.get('date-parts') if isinstance(field, dict) else None
            if isinstance(parts, list) and parts and parts[0]:
                date = parts[0]
                break
        year = pd.to_numeric(date[0], errors='coerce') if date else float('nan')
        codes, n = countries(item.get('author'))
        rows.append({'doi': doi, 'title': text(item.get('title')),
                     'abstract': text(item.get('abstract')), 'subject': text(item.get('subject')),
                     'publication_year': year, 'journal_title': text(item.get('container-title')),
                     'issn': text(item.get('ISSN')), 'country_codes': '|'.join(codes),
                     'num_countries': n, 'is_international': n > 1 if n else None,
                     'citation_count': pd.to_numeric(item.get('is-referenced-by-count'), errors='coerce')})
    if not rows:
        raise DuLieuRongError('Không có bản ghi Crossref có DOI.')
    frame = pd.DataFrame(rows)
    missing = int(frame.publication_year.isna().sum())
    duplicates = int(frame.duplicated('doi').sum())
    frame = frame.drop_duplicates('doi').reset_index(drop=True)
    return frame, {'ban_ghi_trung': duplicates, 'thieu_doi': len(raw) - len(rows),
                   'thieu_nam': missing}


def _ghep_doaj(cleaned, doaj):
    """Ghép chính xác ISSN với snapshot DOAJ, giữ bài không khớp."""
    def issns(value):
        return set(re.findall(r'\d{4}-?\d{3}[\dX]', str(value).upper().replace(' ', '')))
    def normalize(value):
        return value.replace('-', '')
    lookup = {}
    for row in doaj.to_dict('records'):
        keys = issns(row.get('Journal ISSN (print version)', '')) | issns(row.get('Journal EISSN (online version)', ''))
        for key in keys:
            lookup.setdefault(normalize(key), []).append(row)
    rows = []
    for row in cleaned.to_dict('records'):
        matches = [journal for key in issns(row['issn']) for journal in lookup.get(normalize(key), [])]
        apcs = {str(j.get('APC', '')).strip().lower() for j in matches}
        status = ('NOT_MATCHED_DOAJ' if not matches else
                  'DOAJ_APC_YES' if apcs == {'yes'} else
                  'DOAJ_APC_NO' if apcs == {'no'} else 'DOAJ_APC_UNKNOWN')
        row.update(apc_status=status, apc_amount_raw=' | '.join(sorted({str(j.get('APC amount', '')) for j in matches})))
        rows.append(row)
    journals = doaj.drop_duplicates().copy()
    return pd.DataFrame(rows), journals


def _tao_bang(enriched):
    """Tạo đúng bốn bảng đầu vào của bộ vẽ DOAJ/APC."""
    import pycountry
    enriched = enriched.copy()
    records = []
    for row in enriched.to_dict('records'):
        codes = sorted(set(filter(None, row['country_codes'].split('|'))))
        for code in codes:
            country = pycountry.countries.get(alpha_3=code)
            records.append({'doi': row['doi'], 'publication_year': row['publication_year'],
                            'country_code': code, 'country_name': country.name if country else code,
                            'fractional': 1 / len(codes)})
    wc = pd.DataFrame(records, columns=['doi', 'publication_year', 'country_code', 'country_name', 'fractional'])
    b1 = wc.groupby(['country_code', 'country_name'], as_index=False).agg(full=('doi', 'nunique'), fractional=('fractional', 'sum'))
    b1 = b1.sort_values(['full', 'country_code'], ascending=[False, True]).reset_index(drop=True)
    top = set(b1.head(10).country_code)
    enriched['country_group'] = enriched.country_codes.map(
        lambda s: 'unknown' if not s else 'top10_any' if top.intersection(s.split('|')) else 'rest')
    b2 = pd.crosstab(enriched.publication_year, enriched.apc_status).reindex(columns=STATUSES, fill_value=0)
    total = b2.sum(axis=1)
    for status in STATUSES:
        b2[status + '_share'] = b2[status] / total
    b2 = b2.reset_index()
    b3 = enriched.groupby(['country_group', 'is_international', 'apc_status'], dropna=False).size().reset_index(name='count')
    b3['share'] = b3['count'] / b3.groupby(['country_group', 'is_international'], dropna=False)['count'].transform('sum')
    b4 = enriched.groupby(['publication_year', 'apc_status'], as_index=False).agg(
        median=('citation_count', 'median'), q1=('citation_count', lambda s: s.quantile(.25)),
        q3=('citation_count', lambda s: s.quantile(.75)))
    return enriched, wc, [b1, b2, b3, b4]


def run(config, phase):
    if phase not in ['lam-sach', 'phan-tich', 'bieu-do', 'mo-hinh', 'tat-ca']:
        raise LoiDuAn(f'Giai đoạn không hợp lệ: {phase}')
    if phase in ['mo-hinh', 'tat-ca']:
        try:
            from .mo_hinh import MoHinhDuBao
        except ModuleNotFoundError as exc:
            if exc.name != __package__ + '.mo_hinh':
                raise
            raise LoiDuAn('Project chưa có mo_hinh.py; không thể chạy giai đoạn mô hình.') from exc
    root = config.root
    start = time.monotonic()
    bdir = root / 'ket_qua/bang'; bdir.mkdir(parents=True, exist_ok=True)
    pdir = root / 'data/processed'; pdir.mkdir(parents=True, exist_ok=True)
    raw = NguonCrossrefJson(root / 'data/raw/crossref_works').doc()
    cleaned, stats = _lam_sach_crossref(raw)
    in_period = cleaned.publication_year.isin(config.values['nam'])
    outside_period = int((~in_period).sum())
    cleaned = cleaned.loc[in_period].copy()
    retracted = cleaned.title.fillna('').str.contains(config.values['retraction_title_pattern'], case=False, regex=True)
    cleaned.loc[retracted, ['doi', 'title', 'publication_year']].to_csv(
        bdir / 'b_loai_tieu_de_rut_bai.csv', index=False)
    explicit_retractions = int(retracted.sum())
    cleaned = cleaned.loc[~retracted].copy()
    if cleaned.empty:
        raise DuLieuRongError('Không còn bài sau lọc năm và tiêu đề rút bài')
    filter_counts = {'loai_nam_ngoai_pham_vi': outside_period,
                     'loai_tieu_de_rut_bai': explicit_retractions,
                     'giu': len(cleaned)}
    pd.Series(filter_counts, name='so_bai').rename_axis('ly_do').to_csv(bdir / 'b_ly_do_loc.csv')
    ror_path = root / 'data/external/ror-v2.16.zip'
    if ror_path.exists():
        ror = ChiMucRor(ror_path)
        mapped = ror.enrich(raw, cleaned).set_index('doi')
        for col in ['country_before', 'country_after_ror', 'country_codes', 'ror_id_match',
                    'ror_name_match', 'place_match']:
            cleaned[col] = cleaned.doi.map(mapped[col])
        cleaned['num_countries'] = cleaned.country_codes.map(lambda x: len(x.split('|')) if x else None)
        cleaned['is_international'] = cleaned.num_countries.map(lambda x: x > 1 if pd.notna(x) else None)
        cleaned['has_country_before'] = cleaned.country_before.ne('')
        cleaned['has_country_after_ror'] = cleaned.country_after_ror.ne('')
        cleaned['has_country_final'] = cleaned.country_codes.ne('')
        for col in ['publication_year', 'journal_title']:
            audit = cleaned.groupby(col, dropna=False).agg(
                so_bai=('doi', 'size'), truoc=('has_country_before', 'sum'),
                sau_ror=('has_country_after_ror', 'sum'), sau_cung=('has_country_final', 'sum'))
            audit['khong_ro'] = audit.so_bai - audit.sau_cung
            audit['ty_le_khong_ro'] = audit.khong_ro / audit.so_bai
            audit.sort_values('so_bai', ascending=False).to_csv(bdir / f'b_quoc_gia_thieu_theo_{col}.csv')
    cleaned['affiliation_tat_ca_tac_gia'] = affiliation_day_du(raw, cleaned)
    doaj = NguonDoajCsv(root / 'data/external/doaj_journals.csv').doc()
    enriched, journals = _ghep_doaj(cleaned, doaj)
    enriched, wc, tables = _tao_bang(enriched)
    sensitivity_summary, sensitivity_trends, panel = nhay_cam(enriched, wc, config, bdir)
    enriched.to_csv(pdir / 'works_enriched.csv', index=False)
    cleaned.to_csv(pdir / 'works.csv', index=False)
    wc.to_csv(pdir / 'work_country.csv', index=False)
    if not wc.empty:
        year_rank = wc.groupby(['publication_year', 'country_code']).doi.nunique().reset_index(name='full')
        year_rank['rank'] = year_rank.groupby('publication_year')['full'].rank(method='min', ascending=False)
        year_rank.to_csv(bdir / 'b_nhay_cam_top10_tung_nam.csv', index=False)
    apc_rows = []
    for row in enriched.to_dict('records'):
        for amount, currency in re.findall(r'(\d+(?:[.,]\d+)?)\s+([A-Z]{3})', str(row['apc_amount_raw'])):
            apc_rows.append({'doi': row['doi'], 'country_group': row['country_group'],
                             'currency': currency, 'amount': float(amount.replace(',', '.'))})
    apc = pd.DataFrame(apc_rows)
    if not apc.empty:
        apc.groupby(['country_group', 'currency']).amount.agg(['count', 'median']).reset_index().to_csv(
            bdir / 'b_apc_theo_don_vi.csv', index=False)
    journals.to_csv(pdir / 'journal_lookup.csv', index=False)
    print('[xong] lam-sach')
    names = ['b1_san_luong_quoc_gia.csv', 'b2_xu_huong_oa_theo_nam.csv',
             'b3_co_cau_oa_theo_nhom_quoc_gia.csv', 'b4_trich_dan_theo_hinh_thuc.csv']
    for t, name in zip(tables, names):
        t.to_csv(bdir / name, index=False)
    print('[xong] phan-tich')
    figures = []
    if phase in ['bieu-do', 'tat-ca']:
        figures = [str(p.relative_to(root)) for p in NguoiVeBieuDo().ve(*tables, root / 'ket_qua/hinh')]
        extra = root / 'ket_qua/hinh/h5_nhay_cam_affiliation.png'
        ve_nhay_cam(sensitivity_trends, extra, config.values['plot']['dpi'])
        figures.append(str(extra.relative_to(root)))
        print('[xong] bieu-do')
    if phase in ['mo-hinh', 'tat-ca']:
        MoHinhDuBao(config).chay(enriched, bdir)
        print('[xong] mo-hinh')
    metadata = {}
    for name in ['crossref_metadata', 'doaj_metadata', 'ror_metadata']:
        path = root / 'data/external' / (name + '.json')
        if path.exists():
            metadata[name] = json.loads(path.read_text(encoding='utf-8'))
    summary = {'nhom': config.values['nhom'], 'thanh_vien': config.values['thanh_vien'],
               'cau_hoi': 'Quốc gia, hợp tác và trích dẫn theo DOAJ/APC trong mẫu truy vấn machine learning',
               'nguon_du_lieu': metadata, 'so_dong_tho': len(raw), 'so_dong_sach': len(enriched),
               'thong_ke_lam_sach': stats,
               'loai_nam_ngoai_pham_vi': outside_period,
               'loai_tieu_de_rut_bai': explicit_retractions,
               'ket_qua': {name: table.astype(object).where(pd.notna(table), None).to_dict('records')
                           for name, table in zip(names, tables)}, 'hinh': figures,
               'quoc_gia_truoc_ror': int(enriched['has_country_before'].sum()) if 'has_country_before' in enriched else None,
               'quoc_gia_sau_ror': int(enriched['has_country_after_ror'].sum()) if 'has_country_after_ror' in enriched else None,
               'quoc_gia_sau_cung': int(enriched['has_country_final'].sum()) if 'has_country_final' in enriched else None,
               'ly_do_loc': filter_counts,
               'nhay_cam_affiliation': {'cau_hinh': config.values['phan_tich_nhay_cam'],
                   'so_tap_chi_panel_co_dinh': len(panel), 'tap_chi_panel_co_dinh': panel,
                   'mau_so_theo_nam': sensitivity_summary.astype(object).where(pd.notna(sensitivity_summary), None).to_dict('records')},
               'bang': [str((bdir / n).relative_to(root)) for n in names], 'seed': config.seed,
               'phien_ban_python': platform.python_version(), 'thoi_gian_chay_giay': time.monotonic() - start}
    (root / 'ket_qua/tom_tat.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
