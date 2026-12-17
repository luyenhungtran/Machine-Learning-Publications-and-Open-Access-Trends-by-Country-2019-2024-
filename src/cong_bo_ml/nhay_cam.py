"""Độ nhạy theo độ đầy đủ affiliation và mẫu tạp chí cố định.

Tỷ lệ bài biết quốc gia tăng mạnh theo năm. Để xem xu hướng thị phần có phải chỉ do
metadata đầy đủ dần, so ba tập: toàn bộ mẫu, các cặp tạp chí–năm có affiliation đủ,
và nhóm tạp chí cố định đạt điều kiện ở mọi năm của panel.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .cau_hinh import mac_dinh
from .lam_sach import doi_chuan

COT_XU_HUONG = ['tap', 'nam', 'country_code', 'country_name', 'so_doi_trong_tap',
                'so_doi_biet_quoc_gia', 'so_luot_gan_quoc_gia', 'full', 'fractional',
                'full_share', 'fractional_share']


def _co_affiliation(author: Any) -> bool:
    """Tác giả có ít nhất một affiliation có tên, ID hoặc place."""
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


def affiliation_day_du(raw: pd.DataFrame, df: pd.DataFrame) -> pd.Series:
    """Một bài đầy đủ nếu có tác giả và mọi tác giả có ít nhất một affiliation không rỗng.

    Tham so:
        raw: bảng Crossref thô (cột DOI, author); DOI lặp thì lấy bản đầu.
        df: bảng đã làm sạch (cột doi).
    Tra ve:
        Series bool theo thứ tự dòng của df.
    """
    values = {}
    for key, authors in zip(raw.DOI, raw.get('author', [None] * len(raw))):
        doi = doi_chuan(key)
        if not doi or doi in values:
            continue
        if not isinstance(authors, list) or not authors:
            values[doi] = False
            continue
        values[doi] = all(_co_affiliation(a) for a in authors)
    return df.doi.map(values).fillna(False).astype(bool)


def _nhom_tap_chi_nam(df: pd.DataFrame, cfg: dict[str, Any]) -> pd.DataFrame:
    """Mỗi cặp (tạp chí, năm): số bài, tỷ lệ đầy đủ affiliation, có đủ điều kiện không.

    Đủ điều kiện: ít nhất min_bai_moi_tap_chi_nam bài và tỷ lệ đầy đủ
    >= min_ty_le_affiliation (cau_hinh.yaml, khóa phan_tich_nhay_cam).
    """
    grouped = df.groupby(['journal_title', 'publication_year'], dropna=False).agg(
        n_doi=('doi', 'size'), n_day_du_tat_ca_tac_gia=('affiliation_tat_ca_tac_gia', 'sum'),
        n_biet_quoc_gia=('num_countries', 'count')).reset_index()
    grouped['ty_le_day_du'] = grouped.n_day_du_tat_ca_tac_gia / grouped.n_doi
    grouped['ty_le_biet_quoc_gia'] = grouped.n_biet_quoc_gia / grouped.n_doi
    grouped['du_dieu_kien'] = ((grouped.n_doi >= cfg['min_bai_moi_tap_chi_nam']) &
                               (grouped.ty_le_day_du >= cfg['min_ty_le_affiliation']))
    return grouped


def _chon_tap(eligible: pd.DataFrame, grouped: pd.DataFrame,
              panel_years: list[int]) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Tách tập "tạp chí–năm đủ dữ liệu" và tập "tạp chí cố định".

    Tra ve:
        (bài thuộc cặp đủ điều kiện, bài của tạp chí cố định trong các năm panel,
        danh sách tạp chí cố định đã sắp xếp).
    """
    qualifying = grouped.loc[grouped.du_dieu_kien, ['journal_title', 'publication_year']]
    valid = eligible.merge(qualifying, on=['journal_title', 'publication_year'], how='inner')
    panel = (qualifying[qualifying.publication_year.isin(panel_years)]
             .groupby('journal_title').publication_year.nunique())
    common = sorted(panel[panel == len(panel_years)].index.tolist())
    fixed = valid[valid.journal_title.isin(common) & valid.publication_year.isin(panel_years)]
    return valid, fixed, common


def _dong_mau_so(cohort: str, year: int, part: pd.DataFrame) -> dict[str, Any]:
    """Một dòng bảng mẫu số: số bài, số tạp chí, tỷ lệ đầy đủ và tỷ lệ biết quốc gia."""
    n = len(part)
    countries = int(part.num_countries.notna().sum())
    return {'tap': cohort, 'nam': year, 'so_doi': n,
            'so_tap_chi': int(part.journal_title.nunique()),
            'so_day_du_tat_ca_tac_gia': int(part.affiliation_tat_ca_tac_gia.sum()),
            'ty_le_day_du_tat_ca_tac_gia': (part.affiliation_tat_ca_tac_gia.mean()
                                            if n else np.nan),
            'so_doi_biet_quoc_gia': countries,
            'ty_le_biet_quoc_gia': countries / n if n else np.nan}


def _dong_quoc_gia(cohort: str, year: int, part: pd.DataFrame, wc: pd.DataFrame,
                   top: list[str], names: dict[str, str]) -> list[dict[str, Any]]:
    """Thị phần của từng nước top trong một tập × năm (NaN khi không bài nào biết nước).

    full_share chia số lượt gán nước; fractional_share chia số bài biết nước.
    """
    n = len(part)
    countries = int(part.num_countries.notna().sum())
    country_records = wc.loc[wc.doi.isin(set(part.doi))]
    full_denominator = len(country_records)
    by_country = country_records.groupby('country_code').agg(
        full=('doi', 'nunique'), fractional=('fractional', 'sum'))
    rows = []
    for country in top:
        co = country in by_country.index
        full = int(by_country.loc[country, 'full']) if co else 0
        frac = float(by_country.loc[country, 'fractional']) if co else 0.0
        rows.append({'tap': cohort, 'nam': year, 'country_code': country,
                     'country_name': names.get(country, country), 'so_doi_trong_tap': n,
                     'so_doi_biet_quoc_gia': countries, 'so_luot_gan_quoc_gia': full_denominator,
                     'full': full if countries else np.nan,
                     'fractional': frac if countries else np.nan,
                     'full_share': full / full_denominator if full_denominator else np.nan,
                     'fractional_share': frac / countries if countries else np.nan})
    return rows


def nhay_cam(df: pd.DataFrame, wc: pd.DataFrame, config: Any, target: str | Path,
             *, top: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """So sánh toàn mẫu, nhóm tạp chí–năm đủ dữ liệu và panel tạp chí cố định.

    Tham so:
        df: bảng bài (journal_title, publication_year, num_countries,
            affiliation_tat_ca_tac_gia).
        wc: bảng bài × quốc gia có cột is_top10 (từ BoTraLoiCauHoi.gan_nhom).
        config: CauHinh (khóa phan_tich_nhay_cam, nam, xuat_bang_chi_tiet).
        target: thư mục ghi các bảng b_nhay_cam_*.csv.
        top: mã các nước dẫn đầu theo thứ tự của b1; None thì lấy từ cột is_top10 của wc.
    Tra ve:
        (bảng mẫu số theo tập × năm, bảng thị phần nước top, danh sách tạp chí cố định).
    """
    target = Path(target)
    cfg = config.values['phan_tich_nhay_cam']
    chi_tiet = config.values.get('xuat_bang_chi_tiet', False)
    eligible = df[df.journal_title.notna() & df.journal_title.str.strip().ne('')].copy()
    grouped = _nhom_tap_chi_nam(eligible, cfg)
    if chi_tiet:
        grouped.to_csv(target / 'b_nhay_cam_affiliation_tap_chi_nam.csv', index=False)
    valid, fixed, common = _chon_tap(eligible, grouped, cfg['nam_panel_co_dinh'])
    cohorts = {'toan_bo': df, 'tap_chi_nam_day_du': valid, 'tap_chi_co_dinh': fixed}
    # Ưu tiên danh sách top của b1 (đúng thứ tự b1). Gọi riêng không có b1 thì lấy từ cột
    # is_top10 (BoTraLoiCauHoi.gan_nhom), sắp ổn định để đồng hạng giữ thứ tự mã nước.
    if top is None:
        top = (wc.loc[wc.is_top10].groupby('country_code').doi.nunique()
               .sort_values(ascending=False, kind='stable').index.tolist())
    names = wc.drop_duplicates('country_code').set_index('country_code').country_name.to_dict()
    # Chỉ mở rộng bảng độ nhạy cho nước chỉ định có dữ liệu, giữ nguyên nhóm B1/B3.
    extra = config.values.get('plot', {}).get('quoc_gia_h5', [])
    countries = top + [code for code in extra if code in names and code not in top]
    summary_rows, country_rows = [], []
    for cohort, frame in cohorts.items():
        for year in config.values['nam']:
            part = frame.loc[frame.publication_year.eq(year)]
            summary_rows.append(_dong_mau_so(cohort, year, part))
            country_rows.extend(_dong_quoc_gia(cohort, year, part, wc, countries, names))
    summary = pd.DataFrame(summary_rows)
    trends = pd.DataFrame(country_rows, columns=COT_XU_HUONG)
    summary.to_csv(target / 'b_nhay_cam_affiliation_mau_so.csv', index=False)
    trends.to_csv(target / 'b_nhay_cam_affiliation_quoc_gia.csv', index=False)
    if chi_tiet:
        pd.DataFrame({'journal_title': common}).to_csv(
            target / 'b_nhay_cam_affiliation_panel.csv', index=False)
    return summary, trends, common


def ve_nhay_cam(trends: pd.DataFrame, out: str | Path, dpi: int,
                *, plot: dict[str, Any] | None = None) -> None:
    """Hình H5: so sánh tỷ trọng phân số của các nước theo năm trong ba tập.

    Tham so:
        trends: bảng thị phần từ nhay_cam, giữ thứ tự xếp hạng của B1 trong từng năm.
        out: tệp PNG ra.
        dpi: độ phân giải (plot.dpi trong cau_hinh.yaml).
        plot: cấu hình hình vẽ. Ưu tiên quoc_gia_h5, nếu trống lấy so_nuoc_h5 nước đầu.
    Tra ve:
        None. Tệp PNG được ghi vào out.
    """
    if plot is None:
        plot = mac_dinh().values['plot']
    countries = plot.get('quoc_gia_h5')
    if not countries:
        ranked = trends.country_code.dropna().drop_duplicates().tolist()
        countries = ranked[:plot.get('so_nuoc_h5')]
    panels = countries or [None]
    cols = min(3, len(panels))
    rows = (len(panels) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(6 * cols, 4.8 * rows),
                             sharey=True, squeeze=False)
    labels = {'toan_bo': 'Toàn bộ mẫu', 'tap_chi_nam_day_du': 'Tạp chí đủ dữ liệu theo năm',
              'tap_chi_co_dinh': 'Nhóm tạp chí cố định'}
    for ax in axes.flat[len(panels):]:
        ax.set_visible(False)
    for ax, country in zip(axes.flat, panels):
        data = trends[trends.country_code.eq(country)]
        if data.empty:
            ax.text(.5, .5, 'Không có dữ liệu trong bảng độ nhạy',
                    transform=ax.transAxes, ha='center', va='center', fontsize=9)
        for group, vals in data.groupby('tap'):
            vals = vals.sort_values('nam')
            ax.plot(vals.nam, vals.fractional_share * 100, marker='o',
                    label=labels.get(group, group))
        ax.set_title(country or '')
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
