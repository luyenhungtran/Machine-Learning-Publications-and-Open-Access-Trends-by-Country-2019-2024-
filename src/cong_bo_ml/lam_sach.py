"""Chuẩn hóa bản ghi Crossref và ghép snapshot DOAJ."""
import json
import re
from collections import Counter
import pandas as pd
import pycountry
from .lop_co_so import BuocLamSach, DuLieuRongError, ThieuCotError


def doi_chuan(x):
    if not isinstance(x, str):
        return None
    x = re.sub(r'^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', x, flags=re.I).strip().lower()
    return x if re.match(r'^10\.\d{4,9}/\S+$', x) else None


def issn_chuan(x):
    if not isinstance(x, str):
        return None
    value = re.sub(r'[^0-9Xx]', '', x).upper()
    if not re.fullmatch(r'\d{7}[\dX]', value):
        return None
    total = sum(int(v) * (8 - i) for i, v in enumerate(value[:7]))
    check = (11 - total % 11) % 11
    return value if value[-1] == ('X' if check == 10 else str(check)) else None


def quoc_gia(name):
    if not isinstance(name, str):
        return None
    aliases = {'usa': 'USA', 'u.s.a.': 'USA', 'united states': 'USA', 'uk': 'GBR',
               'u.k.': 'GBR', 'england': 'GBR', 'scotland': 'GBR', 'wales': 'GBR',
               'p.r. china': 'CHN', 'pr china': 'CHN', 'china': 'CHN',
               'vietnam': 'VNM', 'viet nam': 'VNM', 'south korea': 'KOR',
               'republic of korea': 'KOR', 'taiwan': 'TWN', 'iran': 'IRN'}
    part = name.strip().strip('.').strip()
    if part.lower() in aliases:
        return aliases[part.lower()]
    # Mã hai/ba ký tự có thể là bang hoặc địa phương; chỉ chấp nhận alias đã định nghĩa.
    if len(part) <= 3:
        return None
    try:
        return pycountry.countries.lookup(part).alpha_3
    except LookupError:
        return None


def countries(authors):
    found = set()
    has_aff = False
    if not isinstance(authors, list):
        return [], False
    for author in authors:
        for a in author.get('affiliation', []) if isinstance(author, dict) else []:
            name = a.get('name', '') if isinstance(a, dict) else ''
            if name:
                has_aff = True
                # Thành phần cuối hạn chế nhầm mã bang như GA thành mã quốc gia Gabon.
                part = re.split(r'[,;]', name)[-1]
                code = quoc_gia(part)
                if code:
                    found.add(code)
    return sorted(found), has_aff


def first(x):
    return x[0] if isinstance(x, list) and x else (x if isinstance(x, str) else None)


def date(x):
    if not isinstance(x, dict):
        return None
    try:
        parts = x['date-parts'][0]
        return '-'.join([str(int(parts[0])).zfill(4)] + [str(int(v)).zfill(2) for v in parts[1:3]])
    except (KeyError, ValueError, TypeError, IndexError):
        return None


class BuocChuanKieu(BuocLamSach):
    """Trích các trường Crossref, giữ thiếu là thiếu."""
    def ap_dung(self, df):
        if 'doi' in df.columns:
            return df.copy(deep=True)
        if 'DOI' not in df.columns:
            raise ThieuCotError('Thiếu DOI')
        rows = []
        for row in df.to_dict('records'):
            d = next((v for v in (date(row.get(k)) for k in
                      ['published-print', 'published-online', 'issued']) if v), None)
            author = row.get('author') if isinstance(row.get('author'), list) else []
            codes, aff = countries(author)
            issns = row.get('ISSN') if isinstance(row.get('ISSN'), list) else []
            all_issn = sorted(set(v for v in map(issn_chuan, issns) if v))
            rows.append({'doi': doi_chuan(row.get('DOI')), 'title': first(row.get('title')),
                         'publication_date': d, 'publication_year': int(d[:4]) if d else None,
                         'journal_title': first(row.get('container-title')),
                         'issn': '|'.join(all_issn), 'publisher': row.get('publisher'),
                         'citation_count': pd.to_numeric(row.get('is-referenced-by-count'), errors='coerce'),
                         'reference_count': pd.to_numeric(row.get('reference-count', row.get('references-count')), errors='coerce'),
                         'author_count': len(author) if author else None,
                         'license': json.dumps(row.get('license', []), ensure_ascii=False),
                         'subject': json.dumps(row.get('subject', []), ensure_ascii=False),
                         'abstract': row.get('abstract') if isinstance(row.get('abstract'), str) else '',
                         'country_codes': '|'.join(codes), 'has_affiliation': aff,
                         'num_countries': len(codes) if codes else None,
                         'is_international': len(codes) > 1 if codes else None})
        return pd.DataFrame(rows)


class BuocBoTrung(BuocLamSach):
    """Loại DOI không hợp lệ và DOI lặp; giữ bản đầu."""
    def ap_dung(self, df):
        return df.loc[df['doi'].notna()].drop_duplicates('doi').copy()


class BuocXuLyThieu(BuocLamSach):
    """Không điền không vào các giá trị chưa cung cấp."""
    def ap_dung(self, df):
        result = df.copy()
        for col in ['citation_count', 'reference_count', 'author_count']:
            result[col] = pd.to_numeric(result[col], errors='coerce').where(lambda x: x >= 0)
        return result


class BuocChuanDanhMuc(BuocLamSach):
    """Đảm bảo mỗi chuỗi quốc gia chứa ISO-3 không lặp."""
    def ap_dung(self, df):
        result = df.copy()
        result['country_codes'] = result['country_codes'].fillna('').map(
            lambda x: '|'.join(sorted(set(str(x).split('|')) - {''})))
        return result


class QuyTrinhLamSach:
    """Áp dụng danh sách bước theo thứ tự, không thay đổi đầu vào."""
    def __init__(self, buoc):
        self.buoc = list(buoc)

    def __len__(self):
        return len(self.buoc)

    def __repr__(self):
        return 'QuyTrinhLamSach(' + ', '.join(type(b).__name__ for b in self.buoc) + ')'

    def ap_dung(self, df):
        if df.empty:
            raise DuLieuRongError('DataFrame rỗng')
        result = df.copy(deep=True)
        for step in self.buoc:
            result = step.ap_dung(result)
        return result.reset_index(drop=True)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    return QuyTrinhLamSach([BuocChuanKieu(), BuocBoTrung(), BuocXuLyThieu(),
                            BuocChuanDanhMuc()]).ap_dung(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Bốn tổng: ô thiếu sau chuẩn hóa; dòng trùng DOI hợp lệ; ô số thiếu do ép kiểu;
    số mã ISO-3 riêng biệt thu được. Mỗi định nghĩa tính được từ hai bảng đầu vào."""
    missing = sum(int(sau[c].isna().sum()) for c in
                  ['publication_date', 'citation_count', 'reference_count', 'num_countries'] if c in sau)
    raw_doi = truoc['DOI'].map(doi_chuan) if 'DOI' in truoc else truoc['doi'].map(doi_chuan)
    duplicated = int(raw_doi.dropna().duplicated().sum())
    wrong = 0
    for raw, clean in [('is-referenced-by-count', 'citation_count'), ('references-count', 'reference_count')]:
        if raw in truoc:
            v = truoc[raw]
            wrong += int((v.notna() & pd.to_numeric(v, errors='coerce').isna()).sum())
    categories = set()
    if 'country_codes' in sau:
        for s in sau['country_codes'].fillna(''):
            categories.update(set(s.split('|')) - {''})
    return {'gia_tri_thieu': missing, 'ban_ghi_trung': duplicated,
            'kieu_sai': wrong, 'danh_muc_chuan_hoa': len(categories)}


class BoGhepNguon:
    """Ghép ISSN không mơ hồ; giữ một dòng trên DOI."""
    def __init__(self, doaj):
        self.doaj = doaj

    def ghep(self, works):
        lookup = {}
        journals = []
        for ix, row in self.doaj.iterrows():
            val = str(row.get('APC', '')).strip().lower()
            status = 'DOAJ_APC_YES' if val == 'yes' else ('DOAJ_APC_NO' if val == 'no' else 'DOAJ_APC_UNKNOWN')
            record = {'doaj_title': row.get('Journal title', ''), 'apc_status': status,
                      'doaj_print_issn': issn_chuan(row.get('Journal ISSN (print version)', '')),
                      'doaj_eissn': issn_chuan(row.get('Journal EISSN (online version)', '')),
                      'apc_amount_raw': row.get('APC amount', ''),
                      'publisher_country': row.get('Country of publisher', ''),
                      'oa_start': row.get('When did the journal start to publish all content using an open license?', ''),
                      'doaj_added': row.get('Added on Date', ''),
                      'doaj_updated': row.get('Last updated Date', ''),
                      'doaj_subjects': row.get('Subjects', ''), 'doaj_row': ix}
            journals.append(record)
            for col in ['Journal ISSN (print version)', 'Journal EISSN (online version)']:
                issn = issn_chuan(row.get(col, ''))
                if issn:
                    lookup.setdefault(issn, set()).add(ix)
        result = works.copy()
        records = []
        for s in works['issn']:
            indices = set().union(*(lookup.get(i, set()) for i in str(s).split('|')))
            if len(indices) == 1:
                record = dict(journals[next(iter(indices))])
                record['match_status'] = 'unique_issn'
            else:
                record = {'doaj_title': '', 'apc_status': 'NOT_MATCHED_DOAJ',
                          'doaj_print_issn': None, 'doaj_eissn': None,
                          'apc_amount_raw': '', 'publisher_country': '', 'oa_start': '', 'doaj_added': '',
                          'doaj_updated': '', 'doaj_subjects': '', 'doaj_row': None,
                          'match_status': 'ambiguous_issn' if indices else 'no_match'}
            records.append(record)
        for k in records[0] if records else []:
            result[k] = [r[k] for r in records]
        assert result['doi'].is_unique
        return result, pd.DataFrame(journals)
