"""Độ nhạy theo độ đầy đủ affiliation và mẫu tạp chí cố định."""
from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .lam_sach import doi_chuan


def affiliation_day_du(raw: pd.DataFrame, df: pd.DataFrame) -> pd.Series:
    """Một bài đầy đủ nếu có tác giả và mọi tác giả có ít nhất một affiliation không rỗng."""
    values = {}
    for key, authors in zip(raw.DOI, raw.get('author', [None] * len(raw))):
        doi = doi_chuan(key)
        if not doi or doi in values:
            continue
        if not isinstance(authors, list) or not authors:
            values[doi] = False
            continue
        def has_aff(author):
            """Kiểm tra tên, mã tổ chức hoặc địa điểm trong địa chỉ của tác giả."""
            if not isinstance(author, dict):
                return False
            affs = author.get('affiliation')
            if not isinstance(affs, list):
                return False
            for aff in affs:
                if not isinstance(aff, dict):
                    continue
                name = aff.get('name')
                if isinstance(name, str) and name.strip():
                    return True
                if aff.get('id') or aff.get('place'):
                    return True
            return False
        values[doi] = all(has_aff(a) for a in authors)
    return df.doi.map(values).fillna(False).astype(bool)


def nhay_cam(df: pd.DataFrame, wc: pd.DataFrame, config: Any, target: str | Path,
             *, top: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """So sánh toàn mẫu, nhóm tạp chí–năm đủ và panel tạp chí cố định."""
    target = Path(target)
    cfg = config.values['phan_tich_nhay_cam']
    eligible = df[df.journal_title.notna() & df.journal_title.str.strip().ne('')].copy()
    grouped = eligible.groupby(['journal_title', 'publication_year'], dropna=False).agg(
        n_doi=('doi', 'size'), n_day_du_tat_ca_tac_gia=('affiliation_tat_ca_tac_gia', 'sum'),
        n_biet_quoc_gia=('num_countries', 'count')).reset_index()
    grouped['ty_le_day_du'] = grouped.n_day_du_tat_ca_tac_gia / grouped.n_doi
    grouped['ty_le_biet_quoc_gia'] = grouped.n_biet_quoc_gia / grouped.n_doi
    grouped['du_dieu_kien'] = ((grouped.n_doi >= cfg['min_bai_moi_tap_chi_nam']) &
                               (grouped.ty_le_day_du >= cfg['min_ty_le_affiliation']))
    if config.values.get('xuat_bang_chi_tiet', True):
        grouped.to_csv(target / 'b_nhay_cam_affiliation_tap_chi_nam.csv', index=False)
    qualifying = grouped.loc[grouped.du_dieu_kien, ['journal_title', 'publication_year']]
    valid = eligible.merge(qualifying, on=['journal_title', 'publication_year'], how='inner')
    panel_years = cfg['nam_panel_co_dinh']
    panel = (qualifying[qualifying.publication_year.isin(panel_years)]
             .groupby('journal_title').publication_year.nunique())
    common = sorted(panel[panel == len(panel_years)].index.tolist())
    fixed = valid[valid.journal_title.isin(common) & valid.publication_year.isin(panel_years)]
    cohorts = {'toan_bo': df, 'tap_chi_nam_day_du': valid, 'tap_chi_co_dinh': fixed}
    # Khi gọi riêng không có B1, dùng cờ đã lưu trên bảng bài × quốc gia.
    if top is None:
        top = wc.loc[wc.is_top10, 'country_code'].drop_duplicates().tolist()
    names = wc.drop_duplicates('country_code').set_index('country_code').country_name.to_dict()
    summary_rows, country_rows = [], []
    for cohort, frame in cohorts.items():
        for year in config.values['nam']:
            part = frame.loc[frame.publication_year.eq(year)]
            n = len(part)
            countries = int(part.num_countries.notna().sum())
            id_set = set(part.doi)
            country_records = wc.loc[wc.doi.isin(id_set)]
            full_denominator = len(country_records)
            summary_rows.append({'tap': cohort, 'nam': year, 'so_doi': n,
                'so_tap_chi': int(part.journal_title.nunique()),
                'so_day_du_tat_ca_tac_gia': int(part.affiliation_tat_ca_tac_gia.sum()),
                'ty_le_day_du_tat_ca_tac_gia': (part.affiliation_tat_ca_tac_gia.mean()
                                                if n else np.nan),
                'so_doi_biet_quoc_gia': countries,
                'ty_le_biet_quoc_gia': countries / n if n else np.nan})
            by_country = country_records.groupby('country_code').agg(
                full=('doi', 'nunique'), fractional=('fractional', 'sum'))
            for country in top:
                full = int(by_country.loc[country, 'full']) if country in by_country.index else 0
                frac = (float(by_country.loc[country, 'fractional'])
                        if country in by_country.index else 0.0)
                country_rows.append({'tap': cohort, 'nam': year, 'country_code': country,
                    'country_name': names.get(country, country), 'so_doi_trong_tap': n,
                    'so_doi_biet_quoc_gia': countries, 'so_luot_gan_quoc_gia': full_denominator,
                    'full': full if countries else np.nan,
                    'fractional': frac if countries else np.nan,
                    'full_share': full / full_denominator if full_denominator else np.nan,
                    'fractional_share': frac / countries if countries else np.nan})
    summary = pd.DataFrame(summary_rows)
    trends = pd.DataFrame(country_rows, columns=[
        'tap', 'nam', 'country_code', 'country_name', 'so_doi_trong_tap',
        'so_doi_biet_quoc_gia', 'so_luot_gan_quoc_gia', 'full', 'fractional',
        'full_share', 'fractional_share'])
    summary.to_csv(target / 'b_nhay_cam_affiliation_mau_so.csv', index=False)
    trends.to_csv(target / 'b_nhay_cam_affiliation_quoc_gia.csv', index=False)
    if config.values.get('xuat_bang_chi_tiet', True):
        pd.DataFrame({'journal_title': common}).to_csv(
            target / 'b_nhay_cam_affiliation_panel.csv', index=False)
    return summary, trends, common


def ve_nhay_cam(trends: pd.DataFrame, out: str | Path, dpi: int) -> None:
    """Đường tỷ trọng fractional có khoảng trống khi không có mẫu."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    labels = {'toan_bo': 'Toàn bộ mẫu', 'tap_chi_nam_day_du': 'Tạp chí đủ dữ liệu theo năm',
              'tap_chi_co_dinh': 'Nhóm tạp chí cố định'}
    for ax, country in zip(axes, ['CHN', 'USA']):
        data = trends[trends.country_code.eq(country)]
        if data.empty:
            ax.text(.5, .5, 'Không có dữ liệu trong nhóm 10 nước dẫn đầu',
                    transform=ax.transAxes, ha='center', va='center', fontsize=9)
        for group, vals in data.groupby('tap'):
            vals = vals.sort_values('nam')
            ax.plot(vals.nam, vals.fractional_share * 100, marker='o',
                    label=labels.get(group, group))
        ax.set_title(country)
        ax.set_xlabel('Năm xuất bản')
        ax.set_ylabel('Tỷ trọng theo cách đếm phân số (%)')
        ax.set_ylim(bottom=0, top=100)
        ax.set_xticks(sorted(trends.nam.unique()))
        if not data.empty:
            ax.legend(fontsize=8, loc='upper left')
    fig.suptitle('Độ nhạy theo độ đầy đủ affiliation — các tập chọn khác nhau')
    fig.tight_layout()
    fig.savefig(out, dpi=dpi)
    plt.close(fig)
