"""Các phép tổng hợp, xác định nhóm quốc gia và bảng phân tích."""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pycountry

from .lop_co_so import ThieuCotError, DuLieuRongError

STATUSES = ['DOAJ_APC_YES', 'DOAJ_APC_NO', 'DOAJ_APC_UNKNOWN', 'NOT_MATCHED_DOAJ']
COT_BAT_BUOC = ['doi', 'publication_year', 'apc_status', 'country_codes']
# Giá trị mặc định khi cau_hinh.yaml không có khóa phan_tich.
NGUONG_IT_MAU = 30  # nhóm có ít hơn ngưỡng này được đánh cờ duoi_30
SO_NUOC_DAN_DAU = 10
COT_BANG_QUOC_GIA = ['doi', 'country_code', 'country_name',
                     'country_confidence', 'publication_year', 'fractional']


def _tach_ma(gia_tri: Any) -> list[str]:
    """Tách chuỗi mã quốc gia nối bằng ``|``, coi ô thiếu (None, NaN) là rỗng.

    Tham so:
        gia_tri: ô ``country_codes``/``country_before``/``country_after_ror``.
    Tra ve:
        Danh sách mã ISO-3, không có phần tử rỗng.
    """
    if gia_tri is None or (isinstance(gia_tri, float) and np.isnan(gia_tri)):
        return []
    return [x for x in str(gia_tri).split('|') if x]


def _do_tin_cay(code: str, dong: dict[str, Any]) -> str:
    """Cho biết mã quốc gia của một bài được lấy từ nguồn nào.

    Tham so:
        code: mã ISO-3 cần xét.
        dong: một dòng của bảng bài báo.
    Tra ve:
        ``name_country_tail`` nếu đã có từ tên nước cuối affiliation,
        ``ror_exact`` nếu có sau khi khớp ROR, còn lại ``structured_place``.
    """
    truoc = dong['country_before'] if 'country_before' in dong else dong.get('country_codes')
    if code in _tach_ma(truoc):
        return 'name_country_tail'
    if code in _tach_ma(dong.get('country_after_ror')):
        return 'ror_exact'
    return 'structured_place'


def country_table(df: pd.DataFrame) -> pd.DataFrame:
    """Trải bảng bài báo thành bảng (bài × quốc gia).

    Mỗi bài có ``k`` quốc gia sinh ``k`` dòng, cột ``fractional = 1/k`` để
    tổng theo một DOI luôn bằng 1 (đếm phân số).

    Tham so:
        df: bảng một dòng mỗi DOI, có ``doi``, ``publication_year``, ``country_codes``.
    Tra ve:
        Bảng có các cột ``COT_BANG_QUOC_GIA``; rỗng nếu không bài nào có quốc gia.
    """
    rows = []
    names = {}
    columns = ['doi', 'publication_year', 'country_codes']
    columns += [c for c in ('country_before', 'country_after_ror') if c in df]
    selected = df.loc[df.country_codes.fillna('').ne(''), columns]
    for values in selected.itertuples(index=False, name=None):
        row = dict(zip(columns, values))
        codes = _tach_ma(row['country_codes'])
        for code in codes:
            if code not in names:
                obj = pycountry.countries.get(alpha_3=code)
                names[code] = obj.name if obj else code
            rows.append((row['doi'], code, names[code], _do_tin_cay(code, row),
                         row['publication_year'], 1 / len(codes)))
    return pd.DataFrame(rows, columns=COT_BANG_QUOC_GIA)


class BoTongHop:
    """Nhóm bài theo các cột chỉ định, mỗi DOI một lần."""

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Đếm số bài theo các cột ``theo``.

        Tham so:
            df: bảng một dòng mỗi DOI.
            theo: tên các cột dùng để nhóm.
        Tra ve:
            Bảng các cột ``theo`` và ``so_bai``.
        Ngoai le:
            ThieuCotError: thiếu cột trong ``theo``.
            DuLieuRongError: ``df`` rỗng.
        """
        missing = set(theo) - set(df.columns)
        if missing:
            raise ThieuCotError(f'Thiếu cột: {sorted(missing)}')
        if df.empty:
            raise DuLieuRongError('Không có dữ liệu')
        return df.groupby(theo, dropna=False).size().reset_index(name='so_bai')


class BoTraLoiCauHoi:
    """Tính bốn bảng trả lời câu hỏi: sản lượng quốc gia, xu hướng OA,
    cơ cấu OA theo nhóm quốc gia và trích dẫn theo hình thức xuất bản.

    Hai ngưỡng (ít mẫu, số nước dẫn đầu) là thuộc tính của đối tượng, đọc từ cau_hinh.yaml.
    Các hàm không cần ngưỡng để là staticmethod.
    """

    def __init__(self, config: Any = None) -> None:
        """Đọc ngưỡng từ khóa phan_tich của cấu hình.

        Tham so:
            config: CauHinh; None thì dùng NGUONG_IT_MAU và SO_NUOC_DAN_DAU.
        """
        cfg = (config.values.get('phan_tich') or {}) if config is not None else {}
        self.nguong_it_mau = int(cfg.get('nguong_it_mau', NGUONG_IT_MAU))
        self.so_nuoc_dan_dau = int(cfg.get('so_nuoc_dan_dau', SO_NUOC_DAN_DAU))

    @staticmethod
    def _kiem_tra(works: pd.DataFrame) -> None:
        """Báo lỗi sớm nếu thiếu cột bắt buộc hoặc bảng rỗng."""
        missing = set(COT_BAT_BUOC) - set(works.columns)
        if missing:
            raise ThieuCotError(f'Thiếu cột: {sorted(missing)}')
        if works.empty:
            raise DuLieuRongError('Không có bài để phân tích')

    def bang_quoc_gia(self, wc: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
        """b1: số bài theo quốc gia (đếm nguyên và đếm phân số), thị phần, CR5/CR10.

        Ba mẫu số khác nhau: full_share chia tổng lượt gán nước (bài nhiều nước tính nhiều
        lần); paper_share chia số bài biết nước; fractional_share chia tổng phân số (cũng
        bằng số bài biết nước).

        Tham so:
            wc: bảng (bài × quốc gia) từ ``country_table``.
        Tra ve:
            (b1, danh sách mã ``so_nuoc_dan_dau`` nước dẫn đầu theo đếm nguyên).
        """
        if wc.empty:
            cot = ['country_code', 'country_name', 'full', 'fractional']
            return pd.DataFrame(columns=cot), []
        b1 = wc.groupby(['country_code', 'country_name']).agg(
            full=('doi', 'nunique'), fractional=('fractional', 'sum')).reset_index()
        b1 = b1.sort_values(['full', 'country_code'], ascending=[False, True])
        b1 = b1.reset_index(drop=True)
        b1['rank'] = np.arange(1, len(b1) + 1)
        b1['duoi_30'] = b1['full'] < self.nguong_it_mau
        b1['full_share'] = b1['full'] / b1['full'].sum()
        b1['fractional_share'] = b1['fractional'] / b1['fractional'].sum()
        b1['paper_share'] = b1['full'] / wc['doi'].nunique()
        # b1 đã xếp theo full giảm dần nên head(5) là 5 nước lớn nhất theo đếm nguyên.
        b1['CR5_full'] = b1['full_share'].head(5).sum()
        b1['CR10_full'] = b1['full_share'].head(10).sum()
        b1['CR5_fractional'] = b1['fractional_share'].nlargest(5).sum()
        b1['CR10_fractional'] = b1['fractional_share'].nlargest(10).sum()
        top = b1['country_code'].head(self.so_nuoc_dan_dau).tolist()
        b1['is_top10'] = b1['country_code'].isin(top)
        yearly = wc.groupby(['country_code', 'publication_year']).doi.nunique()
        yearly = yearly.unstack(fill_value=0)
        yearly.columns = [f'year_{int(y)}' for y in yearly.columns]
        return b1.merge(yearly, on='country_code', how='left'), top

    @staticmethod
    def _nhom_quoc_gia(codes: Any, top: list[str]) -> str:
        """Xếp bài vào ``top10_any`` (có ít nhất một nước top 10), ``rest`` hoặc ``unknown``."""
        tach = _tach_ma(codes)
        if not tach:
            return 'unknown'
        return 'top10_any' if set(tach) & set(top) else 'rest'

    def _bang_xu_huong_oa(self, df: pd.DataFrame) -> pd.DataFrame:
        """b2: số bài và tỷ lệ theo ``apc_status`` từng năm, kèm số bài hợp tác quốc tế."""
        grouped = df.groupby(['publication_year', 'apc_status'], dropna=False).size().unstack(
            fill_value=0)
        b2 = grouped.reindex(columns=STATUSES, fill_value=0).reset_index()
        b2['total'] = b2[STATUSES].sum(axis=1)
        for s in STATUSES:
            b2[s + '_share'] = b2[s] / b2['total']
            b2[s + '_duoi_30'] = b2[s] < self.nguong_it_mau
        collab = df.groupby('publication_year')['is_international'].agg(
            international=lambda x: (x == True).sum(),  # noqa: E712 (cột object có None)
            domestic=lambda x: (x == False).sum(),  # noqa: E712
            collaboration_unknown=lambda x: x.isna().sum()).reset_index()
        b2 = b2.merge(collab, on='publication_year')
        b2['known_collaboration'] = b2.international + b2.domestic
        b2['international_rate_known'] = (b2.international
                                          / b2.known_collaboration.replace(0, np.nan))
        b2['unknown_collaboration_rate'] = b2.collaboration_unknown / b2.total
        b2['doaj_matched'] = b2.total - b2.NOT_MATCHED_DOAJ
        b2['doaj_matched_share'] = b2.doaj_matched / b2.total
        return b2

    def _bang_co_cau_oa(self, df: pd.DataFrame) -> pd.DataFrame:
        """b3: cơ cấu ``apc_status`` trong từng (nhóm quốc gia × có hợp tác quốc tế)."""
        nhom = ['country_group', 'is_international']
        b3 = df.groupby(nhom + ['apc_status'], dropna=False).size().reset_index(name='n')
        b3['duoi_30'] = b3['n'] < self.nguong_it_mau
        b3['group_total'] = b3.groupby(nhom, dropna=False)['n'].transform('sum')
        b3['share'] = b3['n'] / b3.group_total
        return b3

    def _bang_trich_dan(self, df: pd.DataFrame) -> pd.DataFrame:
        """b4: phân phối trích dẫn theo năm × ``apc_status``.

        ``top20_rate`` là tỷ lệ bài thuộc 20% trích dẫn cao nhất *của cùng năm*,
        để không so bài cũ (có nhiều thời gian được trích) với bài mới. Bài bằng đúng
        ngưỡng phân vị 80% cũng được tính (>=), nên khi nhiều bài đồng hạng ở ngưỡng thì
        tỷ lệ chung có thể hơn 20%.
        """
        citation = df.dropna(subset=['citation_count', 'publication_year']).copy()
        citation['threshold'] = citation.groupby('publication_year')['citation_count'].transform(
            lambda x: x.quantile(.8))
        citation['top20'] = citation['citation_count'] >= citation['threshold']
        b4 = citation.groupby(['publication_year', 'apc_status']).agg(
            n=('doi', 'size'), median=('citation_count', 'median'),
            q1=('citation_count', lambda x: x.quantile(.25)),
            q3=('citation_count', lambda x: x.quantile(.75)),
            top20_rate=('top20', 'mean'), zero_count=('citation_count', lambda x: (x == 0).sum()),
            n_known_collaboration=('is_international', 'count'),
            international_rate=('is_international', 'mean')).reset_index()
        b4['n_unknown_collaboration'] = b4.n - b4.n_known_collaboration
        b4['iqr'] = b4['q3'] - b4['q1']
        b4['duoi_30'] = b4['n'] < self.nguong_it_mau
        return b4

    @staticmethod
    def bang_quoc_gia_thieu(df: pd.DataFrame, theo: str) -> pd.DataFrame:
        """Tỷ lệ bài chưa rõ quốc gia theo một cột (năm hoặc tạp chí).

        Thiếu quốc gia dồn vào năm/tạp chí nào thì kết quả theo quốc gia bị lệch.

        Tham so:
            df: bảng bài có has_country_before, has_country_after_ror, has_country_final.
            theo: cột nhóm, ví dụ 'publication_year' hoặc 'journal_title'.
        Tra ve:
            Mỗi nhóm một dòng, xếp theo số bài giảm dần.
        """
        audit = df.groupby(theo, dropna=False).agg(
            so_bai=('doi', 'size'), truoc=('has_country_before', 'sum'),
            sau_ror=('has_country_after_ror', 'sum'), sau_cung=('has_country_final', 'sum'))
        audit['khong_ro'] = audit.so_bai - audit.sau_cung
        audit['ty_le_khong_ro'] = audit.khong_ro / audit.so_bai
        return audit.sort_values('so_bai', ascending=False)

    @staticmethod
    def bang_hang_theo_nam(wc: pd.DataFrame) -> pd.DataFrame:
        """Xếp hạng quốc gia trong từng năm theo đếm nguyên (đồng hạng lấy hạng nhỏ nhất).

        Tham so:
            wc: bảng bài × quốc gia.
        Tra ve:
            Bảng (publication_year, country_code, full, rank).
        """
        rank = (wc.groupby(['publication_year', 'country_code']).doi.nunique()
                .reset_index(name='full'))
        rank['rank'] = rank.groupby('publication_year').full.rank(method='min', ascending=False)
        return rank

    @staticmethod
    def bang_apc_theo_don_vi(df: pd.DataFrame) -> pd.DataFrame:
        """Số lượt và trung vị APC theo nhóm quốc gia và đơn vị tiền tệ.

        Chuỗi DOAJ dạng "1500 USD; 1200 EUR" tách thành từng cặp (số, mã tiền 3 chữ hoa).
        Không đổi tiền tệ nên tính trung vị riêng cho từng đơn vị.

        Tham so:
            df: bảng bài có apc_amount_raw và country_group.
        Tra ve:
            Bảng (country_group, currency, count, median).
        """
        mau = r'(?P<amount>\d+(?:[.,]\d+)?)\s+(?P<currency>[A-Z]{3})'
        amounts = df.apc_amount_raw.astype('string').str.extractall(mau)
        amounts['country_group'] = df.country_group.reindex(
            amounts.index.get_level_values(0)).to_numpy()
        amounts['amount'] = amounts.amount.str.replace(',', '.', regex=False).astype(float)
        return (amounts.groupby(['country_group', 'currency']).amount.agg(['count', 'median'])
                .reset_index())

    def tao_bang(self, works: pd.DataFrame
                 ) -> tuple[pd.DataFrame, pd.DataFrame, list[pd.DataFrame]]:
        """Tính bốn bảng phân tích.

        Tham so:
            works: bảng một dòng mỗi DOI đã ghép DOAJ (có ``apc_status``).
        Tra ve:
            (works thêm cột ``country_group``, bảng bài × quốc gia, [b1, b2, b3, b4]).
        Ngoai le:
            ThieuCotError, DuLieuRongError: dữ liệu đầu vào không dùng được.
        """
        self._kiem_tra(works)
        df = works.copy()
        if 'is_international' not in df:  # chưa chạy ROR: chưa biết hợp tác
            df['is_international'] = None
        df, wc, b1 = self.gan_nhom(df)
        return df, wc, self.tong_hop_bang(df, b1)

    def tong_hop_bang(self, df: pd.DataFrame, b1: pd.DataFrame) -> list[pd.DataFrame]:
        """Tính b2, b3, b4 từ bảng bài đã gắn nhóm, ghép với b1 đã có.

        Tham so:
            df: bảng bài có country_group (từ gan_nhom).
            b1: bảng sản lượng quốc gia (từ bang_quoc_gia).
        Tra ve:
            [b1, b2, b3, b4].
        """
        return [b1, self._bang_xu_huong_oa(df), self._bang_co_cau_oa(df),
                self._bang_trich_dan(df)]

    def gan_nhom(self, df: pd.DataFrame
                 ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Gắn nhóm quốc gia và trả bảng B1 để tái sử dụng khi cần.

        Tham so:
            df: bảng bài có country_codes (sửa tại chỗ: thêm cột country_group).
        Tra ve:
            (df, bảng bài × quốc gia có cột is_top10, b1).
        """
        wc = country_table(df)
        b1, top = self.bang_quoc_gia(wc)
        wc['is_top10'] = wc['country_code'].isin(top)
        df['country_group'] = df['country_codes'].map(lambda s: self._nhom_quoc_gia(s, top))
        return df, wc, b1

    def tra_loi(self, df: pd.DataFrame, b1: pd.DataFrame | None = None) -> dict[str, Any]:
        """Tóm tắt các con số chính cho ``tom_tat.json``.

        Tham so:
            df: bảng một dòng mỗi DOI đã ghép DOAJ.
        Tra ve:
            Từ điển phẳng (mỗi giá trị là số hoặc chuỗi): số bài, số bài có quốc gia, số bài
            hợp tác quốc tế, quốc gia dẫn đầu và tỷ lệ bài của nước đó, CR5/CR10 (đếm
            nguyên), số bài theo từng trạng thái DOAJ.
        Ngoai le:
            ThieuCotError, DuLieuRongError: dữ liệu đầu vào không dùng được.
        """
        self._kiem_tra(df)
        if b1 is None:
            b1, _ = self.bang_quoc_gia(country_table(df))
        co_quoc_gia = df['country_codes'].map(lambda s: bool(_tach_ma(s)))
        hop_tac = df['is_international'] if 'is_international' in df else pd.Series(dtype=object)
        dau = b1.iloc[0] if not b1.empty else None
        trang_thai = df['apc_status'].value_counts()
        kq = {'so_bai': len(df), 'so_bai_co_quoc_gia': int(co_quoc_gia.sum()),
              'so_bai_hop_tac_quoc_te': int((hop_tac == True).sum()),  # noqa: E712
              'quoc_gia_dan_dau': (dau['country_name'] if dau is not None
                                   else 'khong_xac_dinh'),
              'ty_le_bai_quoc_gia_dan_dau': (float(dau['paper_share'])
                                             if dau is not None else None),
              'cr5_full': float(dau['CR5_full']) if dau is not None else None,
              'cr10_full': float(dau['CR10_full']) if dau is not None else None}
        for status in STATUSES:
            kq['so_bai_' + status.lower()] = int(trang_thai.get(status, 0))
        return kq
