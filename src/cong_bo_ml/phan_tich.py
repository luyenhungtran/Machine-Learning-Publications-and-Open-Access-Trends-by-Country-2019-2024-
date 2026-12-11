"""Các phép tổng hợp, xác định nhóm quốc gia và bảng phân tích."""
import numpy as np
import pandas as pd
import pycountry
from .lop_co_so import ThieuCotError, DuLieuRongError

STATUSES = ['DOAJ_APC_YES', 'DOAJ_APC_NO', 'DOAJ_APC_UNKNOWN', 'NOT_MATCHED_DOAJ']


def country_table(df):
    rows = []
    for r in df.to_dict('records'):
        codes = [x for x in str(r.get('country_codes', '')).split('|') if x]
        for code in codes:
            obj = pycountry.countries.get(alpha_3=code)
            rows.append({'doi': r['doi'], 'country_code': code,
                         'country_name': obj.name if obj else code,
                         'country_confidence': ('name_country_tail' if code in str(r.get('country_before', r.get('country_codes', ''))).split('|')
                                                else 'ror_exact' if code in str(r.get('country_after_ror', '')).split('|')
                                                else 'structured_place'),
                         'publication_year': r['publication_year'],
                         'fractional': 1 / len(codes)})
    return pd.DataFrame(rows, columns=['doi', 'country_code', 'country_name',
                                       'country_confidence', 'publication_year', 'fractional'])


class BoTongHop:
    """Nhóm bài theo các cột chỉ định, mỗi DOI một lần."""
    def tong_hop(self, df, theo):
        missing = set(theo) - set(df.columns)
        if missing:
            raise ThieuCotError(f'Thiếu cột: {sorted(missing)}')
        if df.empty:
            raise DuLieuRongError('Không có dữ liệu')
        return df.groupby(theo, dropna=False).size().reset_index(name='so_bai')


class BoTraLoiCauHoi:
    """Tính bảng sản lượng, xuất bản và trích dẫn theo năm."""
    def tao_bang(self, works):
        df = works.copy()
        wc = country_table(df)
        if wc.empty:
            b1 = pd.DataFrame(columns=['country_code', 'country_name', 'full', 'fractional'])
            top = []
        else:
            b1 = wc.groupby(['country_code', 'country_name']).agg(full=('doi', 'nunique'),
                                                                  fractional=('fractional', 'sum')).reset_index()
            b1 = b1.sort_values(['full', 'country_code'], ascending=[False, True]).reset_index(drop=True)
            b1['rank'] = np.arange(1, len(b1) + 1)
            b1['duoi_30'] = b1['full'] < 30
            b1['full_share'] = b1['full'] / b1['full'].sum()
            b1['fractional_share'] = b1['fractional'] / b1['fractional'].sum()
            b1['CR5_full'] = b1['full_share'].head(5).sum()
            b1['CR10_full'] = b1['full_share'].head(10).sum()
            b1['CR5_fractional'] = b1['fractional_share'].nlargest(5).sum()
            b1['CR10_fractional'] = b1['fractional_share'].nlargest(10).sum()
            top = b1['country_code'].head(10).tolist()
            b1['is_top10'] = b1['country_code'].isin(top)
            yearly = wc.groupby(['country_code', 'publication_year']).doi.nunique().unstack(fill_value=0)
            yearly.columns = [f'year_{int(y)}' for y in yearly.columns]
            b1 = b1.merge(yearly, on='country_code', how='left')
        wc['is_top10'] = wc['country_code'].isin(top)
        df['country_group'] = df['country_codes'].fillna('').map(
            lambda s: 'unknown' if not s else ('top10_any' if set(s.split('|')) & set(top) else 'rest'))
        grouped = df.groupby(['publication_year', 'apc_status'], dropna=False).size().unstack(fill_value=0)
        grouped = grouped.reindex(columns=STATUSES, fill_value=0)
        b2 = grouped.reset_index()
        b2['total'] = b2[STATUSES].sum(axis=1)
        for s in STATUSES:
            b2[s + '_share'] = b2[s] / b2['total']
            b2[s + '_duoi_30'] = b2[s] < 30
        collab = df.groupby('publication_year')['is_international'].agg(
            international=lambda x: (x == True).sum(), domestic=lambda x: (x == False).sum(),
            collaboration_unknown=lambda x: x.isna().sum()).reset_index()
        b2 = b2.merge(collab, on='publication_year')
        b3 = df.groupby(['country_group', 'is_international', 'apc_status'], dropna=False).size().reset_index(name='n')
        b3['duoi_30'] = b3['n'] < 30
        b3['share'] = b3['n'] / b3.groupby(['country_group', 'is_international'], dropna=False)['n'].transform('sum')
        citation = df.dropna(subset=['citation_count', 'publication_year']).copy()
        citation['threshold'] = citation.groupby('publication_year')['citation_count'].transform(lambda x: x.quantile(.8))
        citation['top20'] = citation['citation_count'] >= citation['threshold']
        b4 = citation.groupby(['publication_year', 'apc_status']).agg(
            n=('doi', 'size'), median=('citation_count', 'median'),
            q1=('citation_count', lambda x: x.quantile(.25)),
            q3=('citation_count', lambda x: x.quantile(.75)),
            top20_rate=('top20', 'mean'), zero_count=('citation_count', lambda x: (x == 0).sum()),
            international_rate=('is_international', 'mean')).reset_index()
        b4['iqr'] = b4['q3'] - b4['q1']
        b4['duoi_30'] = b4['n'] < 30
        return df, wc, [b1, b2, b3, b4]

    def tra_loi(self, df):
        enriched, wc, tables = self.tao_bang(df)
        b1 = tables[0]
        return {'so_bai': len(df), 'so_bai_co_quoc_gia': int(df['num_countries'].notna().sum()),
                'so_bai_hop_tac_quoc_te': int((df['is_international'] == True).sum()),
                'quoc_gia_dan_dau': b1.iloc[0]['country_name'] if not b1.empty else None,
                'cr5_full': float(b1.iloc[0]['CR5_full']) if not b1.empty else None,
                'doaj': df['apc_status'].value_counts().to_dict()}
