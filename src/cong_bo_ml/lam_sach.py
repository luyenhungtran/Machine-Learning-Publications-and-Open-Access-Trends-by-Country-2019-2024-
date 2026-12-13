"""Làm sạch bản ghi Crossref (mỗi DOI một dòng) và ghép snapshot DOAJ theo ISSN.

Các khuyết tật xử lý ở đây lấy từ notebook 1_1-khao-sat-crossref:
DOI viết hoa/có tiền tố, ISSN nhiều dạng, tên tạp chí có xuống dòng hoặc ký hiệu ™,
abstract chứa thẻ JATS, chuỗi affiliation kết thúc bằng dấu phẩy, tên nước nhiều cách viết,
DOI trùng, số trích dẫn sai kiểu. Lọc chủ đề và lọc năm nằm ở pipeline vì cần cấu hình.
"""
from __future__ import annotations

import html
import json
import re
from typing import Any

import pandas as pd
import pycountry

from .lop_co_so import BuocLamSach, DuLieuRongError, ThieuCotError

# Thứ tự ưu tiên ngày: notebook mục 1 chốt dùng `issued` (không thiếu ô nào, khớp ngày
# sớm nhất ở 99,98% bài); `published-print` lệch năm với `issued` ở 11,36% bài.
THU_TU_NGAY = ['issued', 'published-online', 'published-print']
KY_HIEU_TEN = re.compile(r'[™®©]')   # ™ ® ©
THE_XML = re.compile(r'<[^>]+>')                       # <jats:p>, </jats:italic>, ...
DAU_TACH = re.compile(r'[,;]')

# Bí danh tên nước gặp trong affiliation Crossref mà pycountry không tra được, hoặc tra
# ra sai. Khoá viết thường, đã bỏ dấu chấm cuối.
BI_DANH_NUOC = {
    'usa': 'USA', 'u.s.a.': 'USA', 'u.s.a': 'USA', 'united states': 'USA',
    'united states of america': 'USA', 'us': 'USA',
    'uk': 'GBR', 'u.k.': 'GBR', 'u.k': 'GBR', 'england': 'GBR', 'scotland': 'GBR',
    'wales': 'GBR', 'northern ireland': 'GBR', 'great britain': 'GBR',
    'p.r. china': 'CHN', 'p. r. china': 'CHN', 'pr china': 'CHN', 'p.r.china': 'CHN',
    'china': 'CHN', "people's republic of china": 'CHN', 'peoples r china': 'CHN',
    'vietnam': 'VNM', 'viet nam': 'VNM',
    'south korea': 'KOR', 'korea': 'KOR', 'republic of korea': 'KOR', 'korea (south)': 'KOR',
    'taiwan': 'TWN', 'iran': 'IRN', 'russia': 'RUS', 'turkey': 'TUR', 'türkiye': 'TUR',
    'czech republic': 'CZE', 'the netherlands': 'NLD', 'netherlands': 'NLD',
    'hong kong': 'HKG', 'macau': 'MAC', 'macao': 'MAC',
    'uae': 'ARE', 'u.a.e.': 'ARE', 'saudi arabia': 'SAU', 'ksa': 'SAU',
}


# Hàm chuẩn hoá một giá trị

def doi_chuan(x: Any) -> str | None:
    """Bo tien to doi.org/doi:, viet thuong va kiem tra dang DOI.

    Tham so:
        x: DOI tho.

    Tra ve:
        DOI chu thuong dang '10.xxxx/...', hoac None khi thieu hay sai dang.
    """
    if not isinstance(x, str):
        return None
    x = re.sub(r'^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', x, flags=re.I).strip().lower()
    return x if re.match(r'^10\.\d{4,9}/\S+$', x) else None


def issn_chuan(x: Any) -> str | None:
    """Dua ISSN ve 8 ky tu (bo gach noi, X viet hoa) va kiem tra chu so kiem tra.

    Tham so:
        x: ISSN tho, vd '1234-567x'.

    Tra ve:
        Chuoi 8 ky tu, hoac None khi sai dang hay sai chu so kiem tra.
    """
    if not isinstance(x, str):
        return None
    value = re.sub(r'[^0-9Xx]', '', x).upper()
    if not re.fullmatch(r'\d{7}[\dX]', value):
        return None
    total = sum(int(v) * (8 - i) for i, v in enumerate(value[:7]))
    check = (11 - total % 11) % 11
    return value if value[-1] == ('X' if check == 10 else str(check)) else None


def gop_khoang_trang(x: Any) -> str | None:
    """Gop moi khoang trang (ca tab, xuong dong) thanh mot dau cach.

    Tham so:
        x: chuoi tho.

    Tra ve:
        Chuoi da gop, hoac None khi thieu hay chi con chuoi rong.
    """
    if not isinstance(x, str):
        return None
    return ' '.join(x.split()) or None


def chuan_ten_tap_chi(x: Any) -> str | None:
    """Bo ky hieu (TM) (R) (C) roi gop khoang trang trong ten tap chi.

    Vi du 'Journal of the American\\nChemical Society' -> 'Journal of the American Chemical
    Society'; 'The American Surgeon™' -> 'The American Surgeon'.

    Tham so:
        x: ten tap chi tho.

    Tra ve:
        Ten da chuan hoa, hoac None khi thieu.
    """
    if not isinstance(x, str):
        return None
    return gop_khoang_trang(KY_HIEU_TEN.sub('', x))


def lam_sach_abstract(x: Any) -> str:
    """Bo the XML (JATS), giai ma '&amp;' va gop khoang trang trong abstract.

    Tham so:
        x: abstract tho, vd '<jats:p>Deep &amp; wide</jats:p>'.

    Tra ve:
        Van ban thuan; chuoi rong khi thieu (giu quy uoc cot abstract cua nhom).
    """
    if not isinstance(x, str):
        return ''
    # Thay thẻ bằng dấu cách để "</jats:p><jats:p>" không dính hai câu vào nhau.
    return gop_khoang_trang(html.unescape(THE_XML.sub(' ', x))) or ''


def quoc_gia(name: Any) -> str | None:
    """Doi mot ten nuoc (mot doan cua chuoi affiliation) thanh ma ISO-3.

    Tham so:
        name: doan van ban, vd ' P. R. China.'.

    Tra ve:
        Ma ISO-3 (vd 'CHN'), hoac None khi khong nhan ra.
    """
    if not isinstance(name, str):
        return None
    part = ' '.join(name.split()).strip().strip('.').strip()
    if part.lower() in BI_DANH_NUOC:
        return BI_DANH_NUOC[part.lower()]
    # Mã hai/ba ký tự có thể là bang hoặc địa phương (GA, CA): chỉ nhận qua bí danh.
    if len(part) <= 3:
        return None
    try:
        return pycountry.countries.lookup(part).alpha_3
    except LookupError:
        return None


def _doan_cuoi(chuoi: str) -> str:
    """Đoạn cuối KHÁC RỖNG sau dấu phẩy/chấm phẩy.

    Notebook mục 4 thấy 2.055 chuỗi kết thúc bằng dấu phẩy ('..., China,'): lấy đoạn
    cuối thô sẽ ra chuỗi rỗng và mất quốc gia.
    """
    cac_doan = [d for d in DAU_TACH.split(chuoi) if d.strip()]
    return cac_doan[-1] if cac_doan else ''


def countries(authors: Any) -> tuple[list[str], bool]:
    """Ma quoc gia suy tu doan cuoi cua moi affiliation, khong lap.

    Tham so:
        authors: danh sach tac gia Crossref (moi tac gia co the co 'affiliation').

    Tra ve:
        (danh sach ma ISO-3 da sap xep, co it nhat mot affiliation co ten hay khong).
    """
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
                code = quoc_gia(_doan_cuoi(name))
                if code:
                    found.add(code)
    return sorted(found), has_aff


def first(x: Any) -> str | None:
    """Phan tu dau cua danh sach Crossref (title, container-title), hoac chinh chuoi do.

    Tham so:
        x: danh sach hoac chuoi.

    Tra ve:
        Chuoi dau tien, hoac None.
    """
    return x[0] if isinstance(x, list) and x else (x if isinstance(x, str) else None)


def date(x: Any) -> str | None:
    """Ngay 'YYYY', 'YYYY-MM' hoac 'YYYY-MM-DD' tu truong ngay Crossref.

    Tham so:
        x: dict dang {'date-parts': [[2021, 3, 5]]}.

    Tra ve:
        Chuoi ngay theo do chi tiet co san, hoac None khi thieu hay sai cau truc.
    """
    if not isinstance(x, dict):
        return None
    try:
        parts = x['date-parts'][0]
        return '-'.join([str(int(parts[0])).zfill(4)] + [str(int(v)).zfill(2) for v in parts[1:3]])
    except (KeyError, ValueError, TypeError, IndexError):
        return None


# Các bước làm sạch

class BuocChuanKieu(BuocLamSach):
    """Trích các trường Crossref lồng nhau thành cột phẳng, đúng kiểu; thiếu để thiếu."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam phang ban ghi Crossref; bang da phang (co cot doi) thi tra ban sao.

        Tham so:
            df: bang tho tu NguonCrossrefJson, khong bi sua.

        Tra ve:
            Bang moi dong mot bai voi cac cot doi, title, publication_date, ...

        Ngoai le:
            ThieuCotError: khi khong co cot DOI.
        """
        if 'doi' in df.columns:
            return df.copy(deep=True)
        if 'DOI' not in df.columns:
            raise ThieuCotError('Thiếu DOI')
        rows = []
        for row in df.to_dict('records'):
            d = next((v for v in (date(row.get(k)) for k in THU_TU_NGAY) if v), None)
            author = row.get('author') if isinstance(row.get('author'), list) else []
            codes, aff = countries(author)
            issns = row.get('ISSN') if isinstance(row.get('ISSN'), list) else []
            all_issn = sorted(set(v for v in map(issn_chuan, issns) if v))
            rows.append({'doi': doi_chuan(row.get('DOI')), 'title': first(row.get('title')),
                         'publication_date': d, 'publication_year': int(d[:4]) if d else None,
                         'journal_title': first(row.get('container-title')),
                         'issn': '|'.join(all_issn), 'publisher': row.get('publisher'),
                         'citation_count': pd.to_numeric(row.get('is-referenced-by-count'),
                                                         errors='coerce'),
                         'reference_count': pd.to_numeric(
                             row.get('reference-count', row.get('references-count')),
                             errors='coerce'),
                         'author_count': len(author) if author else None,
                         'license': json.dumps(row.get('license', []), ensure_ascii=False),
                         'subject': json.dumps(row.get('subject', []), ensure_ascii=False),
                         'abstract': row.get('abstract') if isinstance(row.get('abstract'), str)
                         else '',
                         'country_codes': '|'.join(codes), 'has_affiliation': aff,
                         'num_countries': len(codes) if codes else None,
                         'is_international': len(codes) > 1 if codes else None})
        return pd.DataFrame(rows)


class BuocChuanVanBan(BuocLamSach):
    """Chuẩn hoá cột văn bản: gộp khoảng trắng tiêu đề, bỏ ™ trong tên tạp chí, bỏ thẻ
    JATS trong abstract. `so_o_doi` = số ô bị đổi của từng cột."""

    def __init__(self) -> None:
        self.so_o_doi: dict[str, int] = {}

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa title, journal_title, abstract neu co; dem so o da doi.

        Tham so:
            df: bang da lam phang, khong bi sua.

        Tra ve:
            Ban sao da chuan hoa, cung so dong.
        """
        result = df.copy()
        for cot, ham in [('title', gop_khoang_trang), ('journal_title', chuan_ten_tap_chi),
                         ('abstract', lam_sach_abstract)]:
            if cot not in result.columns:
                continue
            cu = result[cot]
            moi = cu.map(ham)
            # Thiếu -> thiếu không tính là đổi.
            doi = cu.notna() & (moi.astype(object) != cu.astype(object))
            self.so_o_doi[cot] = int(doi.sum())
            result[cot] = moi
        return result


class BuocBoTrung(BuocLamSach):
    """Loại DOI không hợp lệ và DOI lặp; giữ bản đầu."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Bo dong thieu DOI va dong trung DOI.

        Tham so:
            df: bang da lam phang, khong bi sua.

        Tra ve:
            Ban sao moi DOI mot dong.
        """
        return df.loc[df['doi'].notna()].drop_duplicates('doi').copy()


class BuocXuLyThieu(BuocLamSach):
    """Số đếm âm hoặc sai kiểu thành thiếu; không điền 0 vào giá trị chưa cung cấp."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ep kieu so cho cac cot dem; gia tri am thanh NaN.

        Tham so:
            df: bang da lam phang, khong bi sua.

        Tra ve:
            Ban sao, cung so dong.
        """
        result = df.copy()
        for col in ['citation_count', 'reference_count', 'author_count']:
            result[col] = pd.to_numeric(result[col], errors='coerce').where(lambda x: x >= 0)
        return result


class BuocChuanDanhMuc(BuocLamSach):
    """Đảm bảo mỗi chuỗi quốc gia chứa ISO-3 không lặp, đã sắp xếp."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa cot country_codes.

        Tham so:
            df: bang da lam phang, khong bi sua.

        Tra ve:
            Ban sao, cung so dong.
        """
        result = df.copy()
        result['country_codes'] = result['country_codes'].fillna('').map(
            lambda x: '|'.join(sorted(set(str(x).split('|')) - {''})))
        return result


class QuyTrinhLamSach:
    """Áp dụng danh sách bước theo thứ tự, không thay đổi đầu vào."""

    def __init__(self, buoc: list[BuocLamSach]) -> None:
        self.buoc = list(buoc)

    def __len__(self) -> int:
        return len(self.buoc)

    def __repr__(self) -> str:
        return 'QuyTrinhLamSach(' + ', '.join(type(b).__name__ for b in self.buoc) + ')'

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chay lan luot moi buoc.

        Tham so:
            df: bang tho, khong bi sua.

        Tra ve:
            Bang sach, chi so lien tuc tu 0.

        Ngoai le:
            DuLieuRongError: khi bang rong.
        """
        if df.empty:
            raise DuLieuRongError('DataFrame rỗng')
        result = df.copy(deep=True)
        for step in self.buoc:
            result = step.ap_dung(result)
        return result.reset_index(drop=True)


def tao_quy_trinh() -> QuyTrinhLamSach:
    """Thứ tự có chủ đích: làm phẳng trước; chuẩn văn bản trước khi bỏ trùng; xử lý thiếu
    sau khi đã ép kiểu.

    Tra ve:
        QuyTrinhLamSach gom nam buoc.
    """
    return QuyTrinhLamSach([BuocChuanKieu(), BuocChuanVanBan(), BuocBoTrung(),
                            BuocXuLyThieu(), BuocChuanDanhMuc()])


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang Crossref tho thanh bang moi DOI mot dong.

    Tham so:
        df: bang tho (cot Crossref goc) hoac bang da sach (lam lai khong doi gi).

    Tra ve:
        Bang sach; dau vao khong bi sua.

    Ngoai le:
        DuLieuRongError: khi bang rong.
        ThieuCotError: khi thieu cot DOI.
    """
    return tao_quy_trinh().ap_dung(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem bon loai khuyet tat da xu ly, tinh tu hai bang.

    - gia_tri_thieu: so o thieu sau lam sach o cac cot ngay, trich dan, quoc gia.
    - ban_ghi_trung: so dong trung DOI hop le trong bang tho.
    - kieu_sai: so o dem trong bang tho khong ep duoc ve so.
    - danh_muc_chuan_hoa: so o bi doi khi chuan hoa DOI (hoa/tien to), ten tap chi
      (khoang trang, ky hieu) va abstract (the JATS).

    Tham so:
        truoc: bang tho dua vao lam_sach.
        sau: bang lam_sach(truoc) tra ve.

    Tra ve:
        Tu dien bon khoa tren, gia tri nguyen.
    """
    missing = sum(int(sau[c].isna().sum()) for c in
                  ['publication_date', 'citation_count', 'reference_count', 'num_countries']
                  if c in sau)
    cot_doi = 'DOI' if 'DOI' in truoc else 'doi'
    raw_doi = truoc[cot_doi].map(doi_chuan)
    duplicated = int(raw_doi.dropna().duplicated().sum())
    wrong = 0
    for raw in ['is-referenced-by-count', 'references-count']:
        if raw in truoc:
            v = truoc[raw]
            wrong += int((v.notna() & pd.to_numeric(v, errors='coerce').isna()).sum())

    # Danh mục: so ô gốc với ô sạch. DOI so trực tiếp trên bảng thô.
    doi_tho = truoc[cot_doi]
    danh_muc = int((doi_tho.notna() & raw_doi.notna()
                    & (doi_tho.astype(str).str.strip() != raw_doi)).sum())
    if 'DOI' in truoc:
        # Ghép ô thô vào ô sạch qua DOI (mỗi DOI giữ bản đầu, như BuocBoTrung).
        trong = pd.Series(None, index=truoc.index, dtype=object)
        tho = pd.DataFrame({'doi': raw_doi,
                            'journal_title': truoc.get('container-title', trong).map(first),
                            'abstract': truoc.get('abstract', trong)})
        tho = tho.dropna(subset=['doi']).drop_duplicates('doi').set_index('doi')
        sach = sau.set_index('doi')
        for cot in ['journal_title', 'abstract']:
            if cot in sach.columns:
                goc = tho[cot].reindex(sach.index)
                co_goc = goc.map(lambda v: isinstance(v, str))
                khac = goc.astype(object) != sach[cot].astype(object)
                danh_muc += int((co_goc & khac).sum())
    return {'gia_tri_thieu': missing, 'ban_ghi_trung': duplicated,
            'kieu_sai': wrong, 'danh_muc_chuan_hoa': danh_muc}


class BoGhepNguon:
    """Ghép DOAJ theo ISSN không mơ hồ; giữ một dòng trên DOI."""

    def __init__(self, doaj: pd.DataFrame) -> None:
        self.doaj = doaj

    def ghep(self, works: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Gan trang thai APC DOAJ cho moi bai qua ISSN.

        Tham so:
            works: bang bai da sach (cot issn noi bang '|').

        Tra ve:
            (bang bai them cot DOAJ, bang tap chi DOAJ).
        """
        lookup = {}
        journals = []
        for ix, row in self.doaj.iterrows():
            val = str(row.get('APC', '')).strip().lower()
            status = ('DOAJ_APC_YES' if val == 'yes'
                      else ('DOAJ_APC_NO' if val == 'no' else 'DOAJ_APC_UNKNOWN'))
            record = {'doaj_title': row.get('Journal title', ''), 'apc_status': status,
                      'doaj_print_issn': issn_chuan(row.get('Journal ISSN (print version)', '')),
                      'doaj_eissn': issn_chuan(row.get('Journal EISSN (online version)', '')),
                      'apc_amount_raw': row.get('APC amount', ''),
                      'publisher_country': row.get('Country of publisher', ''),
                      'oa_start': row.get('When did the journal start to publish all content '
                                          'using an open license?', ''),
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
                          'apc_amount_raw': '', 'publisher_country': '', 'oa_start': '',
                          'doaj_added': '', 'doaj_updated': '', 'doaj_subjects': '',
                          'doaj_row': None,
                          'match_status': 'ambiguous_issn' if indices else 'no_match'}
            records.append(record)
        for k in records[0] if records else []:
            result[k] = [r[k] for r in records]
        assert result['doi'].is_unique
        return result, pd.DataFrame(journals)
