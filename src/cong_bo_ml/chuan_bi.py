"""Chuẩn bị dữ liệu theo lô. Giữ DOI đầu tiên trên toàn bộ các trang."""
from collections import Counter
import json

import pandas as pd

from .ghep_doaj import BoGhepNguon
from .lam_sach import doi_chuan, lam_sach, thong_ke_lam_sach
from .lien_quan import danh_gia_lien_quan
from .lop_co_so import DuLieuRongError, LoiDuAn
from .nap import NguonCrossrefJson, NguonDoajCsv, nguon_crossref
from .nhay_cam import affiliation_day_du
from .phan_tich import BoTraLoiCauHoi
from .ror import ChiMucRor


def _gan_quoc_gia(raw, df, ror):
    if ror is not None:
        mapped = ror.enrich(raw, df).set_index('doi')
        for col in mapped:
            df[col] = df.doi.map(mapped[col])
    else:
        df['country_before'] = df['country_after_ror'] = df.country_codes
        df['ror_id_match'] = df['ror_name_match'] = df['place_match'] = False
    df['has_country_before'] = df.country_before.ne('')
    df['has_country_after_ror'] = df.country_after_ror.ne('')
    df['has_country_final'] = df.country_codes.ne('')
    df['num_countries'] = (df.country_codes.str.count(r'\|') + 1).where(df.has_country_final)
    df['is_international'] = df.num_countries.gt(1).astype('boolean').where(df.has_country_final)
    df['affiliation_tat_ca_tac_gia'] = affiliation_day_du(raw, df)


def _kiem_tra_quoc_gia(df, col, out):
    audit = df.groupby(col, dropna=False).agg(
        so_bai=('doi', 'size'), truoc=('has_country_before', 'sum'),
        sau_ror=('has_country_after_ror', 'sum'), sau_cung=('has_country_final', 'sum'))
    audit['khong_ro'] = audit.so_bai - audit.sau_cung
    audit['ty_le_khong_ro'] = audit.khong_ro / audit.so_bai
    audit.sort_values('so_bai', ascending=False).to_csv(out / f'b_quoc_gia_thieu_theo_{col}.csv')


def _loc_cac_lo(source, config, ror, out):
    cfg = config.values
    keywords = cfg['crossref']['tu_khoa'] + cfg['crossref'].get('tu_khoa_bosung_tu_mau', [])
    seen, parts, removed = set(), [], []
    stats, reasons = Counter(), Counter()
    total = outside = unrelated = retracted = 0
    for i, raw in enumerate(source.cac_lo(), start=1):
        total += len(raw)
        if i % 10 == 0:
            print(f'Crossref: {total:,} bản ghi đã đọc', flush=True)
        # Bỏ các DOI đã xử lý ở lô trước. lam_sach xử lý trùng trong lô hiện tại.
        keys = raw.DOI.map(doi_chuan)
        repeated = keys.map(seen.__contains__)
        stats['ban_ghi_trung'] += int(repeated.sum())
        raw = raw.loc[~repeated]
        if raw.empty:
            continue
        df = lam_sach(raw)
        stats.update(thong_ke_lam_sach(raw, df))
        seen.update(df.doi)
        period = df.publication_year.isin(cfg['nam'])
        outside += int((~period).sum())
        df = df.loc[period].copy()
        if cfg.get('loc_chu_de', True) and not df.empty:
            relevant = danh_gia_lien_quan(df, keywords)
            reasons.update(relevant.ly_do)
            unrelated += int((~relevant.lien_quan).sum())
            df = df.loc[relevant.lien_quan].copy()
        if df.empty:
            continue
        mask = df.title.fillna('').str.contains(cfg['retraction_title_pattern'], case=False)
        retracted += int(mask.sum())
        if cfg.get('xuat_bang_chi_tiet', False):
            removed.append(df.loc[mask, ['doi', 'title', 'publication_year']])
        df = df.loc[~mask].copy()
        if not df.empty:
            df['publication_year'] = df.publication_year.astype(int)
            df['nam_chua_du'] = df.publication_year.isin(cfg.get('nam_chua_du_lieu') or [])
            _gan_quoc_gia(raw, df, ror)
            parts.append(df)
    if not parts:
        raise DuLieuRongError('Không còn bài sau khi lọc Crossref')
    cleaned = pd.concat(parts, ignore_index=True)
    counts = {'loai_nam_ngoai_pham_vi': outside, 'loai_ngoai_chu_de': unrelated,
              'loai_tieu_de_rut_bai': retracted, 'giu': len(cleaned)}
    if removed:
        pd.concat(removed).to_csv(out / 'b_loai_tieu_de_rut_bai.csv', index=False)
    if not cfg.get('loc_chu_de', True):
        reasons['khong_loc_chu_de'] = retracted + len(cleaned)
    for values, name in [(counts, 'b_ly_do_loc'), (dict(reasons.most_common()), 'b_ly_do_loc_chu_de')]:
        pd.Series(values, name='so_bai').rename_axis('ly_do').to_csv(out / f'{name}.csv')
    return cleaned, total, dict(stats), counts


def chuan_bi(config, pdir, bdir):
    external = config.root / 'data/external'
    crossref = nguon_crossref(config)
    source = NguonCrossrefJson(crossref / 'raw/crossref_works')
    metadata = {}
    for name in ('crossref_metadata', 'doaj_metadata', 'ror_metadata'):
        folder = crossref / 'external' if name == 'crossref_metadata' else external
        path = folder / f'{name}.json'
        if path.exists():
            metadata[name] = json.loads(path.read_text(encoding='utf-8'))
    ror_path = external / 'ror-v2.16.zip'
    ror = ChiMucRor(ror_path) if ror_path.exists() else None
    cleaned, total, stats, counts = _loc_cac_lo(source, config, ror, bdir)
    years = metadata.get('crossref_metadata', {}).get('years', {})
    if years and total != sum(v['downloaded'] for v in years.values()):
        raise LoiDuAn('Số bản ghi Crossref không khớp metadata. Kiểm tra lại các trang đã tải.')
    _kiem_tra_quoc_gia(cleaned, 'publication_year', bdir)
    if config.values.get('xuat_bang_chi_tiet', False):
        _kiem_tra_quoc_gia(cleaned, 'journal_title', bdir)
    doaj = NguonDoajCsv(external / 'doaj_journals.csv').doc()
    enriched, journals = BoGhepNguon(doaj).ghep(cleaned)
    enriched, wc, _ = BoTraLoiCauHoi().gan_nhom(enriched)
    if not enriched.doi.is_unique or len(enriched) != len(cleaned):
        raise LoiDuAn('Ghép DOAJ làm thay đổi số bài hoặc lặp DOI')
    for frame, name in ((cleaned, 'works'), (enriched, 'works_enriched'),
                        (wc, 'work_country'), (journals, 'journal_lookup')):
        frame.to_csv(pdir / f'{name}.csv', index=False, chunksize=5000)
    return {'nguon_du_lieu': metadata, 'thu_muc_crossref': str(source.path.relative_to(config.root)),
            'so_dong_tho': total, 'so_dong_sach': len(cleaned), 'thong_ke_lam_sach': stats,
            'loai_nam_ngoai_pham_vi': counts['loai_nam_ngoai_pham_vi'],
            'loai_tieu_de_rut_bai': counts['loai_tieu_de_rut_bai'],
            'so_bai_nam_chua_du': int(cleaned.nam_chua_du.sum()),
            'quoc_gia_truoc_ror': int(cleaned.has_country_before.sum()),
            'quoc_gia_sau_ror': int(cleaned.has_country_after_ror.sum()),
            'quoc_gia_sau_cung': int(cleaned.has_country_final.sum()), 'ly_do_loc': counts}
