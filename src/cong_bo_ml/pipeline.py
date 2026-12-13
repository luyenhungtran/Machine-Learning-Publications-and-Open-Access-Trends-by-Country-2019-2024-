"""Điều phối các giai đoạn offline, ghi lại metadata và kết quả."""
import json
import platform
import re
import time
import pandas as pd
from .nap import NguonCrossrefJson, NguonDoajCsv
from .lam_sach import lam_sach, thong_ke_lam_sach, BoGhepNguon
from .phan_tich import BoTraLoiCauHoi
from .bieu_do import NguoiVeBieuDo
from .mo_hinh import MoHinhDuBao
from .lop_co_so import DuLieuRongError
from .ror import ChiMucRor
from .lien_quan import danh_gia_lien_quan
from .nhay_cam import affiliation_day_du, nhay_cam, ve_nhay_cam


def run(config, phase):
    root = config.root
    start = time.monotonic()
    bdir = root / 'ket_qua/bang'; bdir.mkdir(parents=True, exist_ok=True)
    pdir = root / 'data/processed'; pdir.mkdir(parents=True, exist_ok=True)
    raw = NguonCrossrefJson(root / 'data/raw/crossref_works').doc()
    cleaned = lam_sach(raw)
    stats = thong_ke_lam_sach(raw, cleaned)
    in_period = cleaned.publication_year.isin(config.values['nam'])
    outside_period = int((~in_period).sum())
    cleaned = cleaned.loc[in_period].copy()
    # Lọc chủ đề: notebook 1_1 thấy 61% bản ghi tải về không về học máy.
    out_of_topic = 0
    if config.values.get('loc_chu_de', True):
        words = config.values['crossref']['tu_khoa'] + config.values['crossref'].get(
            'tu_khoa_bosung_tu_mau', [])
        relevance = danh_gia_lien_quan(cleaned, words)
        relevance.ly_do.value_counts().rename_axis('ly_do').rename('so_bai').to_csv(
            bdir / 'b_ly_do_loc_chu_de.csv')
        out_of_topic = int((~relevance.lien_quan).sum())
        cleaned = cleaned.loc[relevance.lien_quan].copy()
    retracted = cleaned.title.fillna('').str.contains(config.values['retraction_title_pattern'], case=False, regex=True)
    cleaned.loc[retracted, ['doi', 'title', 'publication_year']].to_csv(
        bdir / 'b_loai_tieu_de_rut_bai.csv', index=False)
    explicit_retractions = int(retracted.sum())
    cleaned = cleaned.loc[~retracted].copy()
    if cleaned.empty:
        raise DuLieuRongError('Không còn bài sau lọc năm và tiêu đề rút bài')
    filter_counts = {'loai_nam_ngoai_pham_vi': outside_period,
                     'loai_ngoai_chu_de': out_of_topic,
                     'loai_tieu_de_rut_bai': explicit_retractions,
                     'giu': len(cleaned)}
    pd.Series(filter_counts, name='so_bai').rename_axis('ly_do').to_csv(bdir / 'b_ly_do_loc.csv')
    # Năm chỉ tải được một phần (2024: 31/192 trang): giữ dòng, đánh cờ.
    partial_years = config.values.get('nam_chua_du_lieu') or []
    cleaned['nam_chua_du'] = cleaned.publication_year.isin(partial_years)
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
    enriched, journals = BoGhepNguon(doaj).ghep(cleaned)
    enriched, wc, tables = BoTraLoiCauHoi().tao_bang(enriched)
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
        paths = NguoiVeBieuDo().ve(*tables, root / 'ket_qua/hinh')
        figures = [str(p.relative_to(root)) for p in paths]
        extra = root / 'ket_qua/hinh/h5_nhay_cam_affiliation.png'
        ve_nhay_cam(sensitivity_trends, extra, config.values['plot']['dpi'])
        figures.append(str(extra.relative_to(root)))
        print('[xong] bieu-do')
    if phase == 'mo-hinh':  # ngoài phạm vi đề (mục 2.2), chỉ chạy khi gọi riêng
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
               'so_bai_nam_chua_du': int(enriched['nam_chua_du'].sum()),
               'ket_qua': BoTraLoiCauHoi().tra_loi(enriched), 'hinh': figures,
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
