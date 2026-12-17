"""Làm sạch bản ghi Crossref (mỗi DOI một dòng) và ghép snapshot DOAJ theo ISSN.

Các khuyết tật xử lý ở đây lấy từ notebook 1.1-khao-sat-crossref:
DOI viết hoa/có tiền tố, ISSN nhiều dạng, tên tạp chí có xuống dòng hoặc ký hiệu ™,
abstract chứa thẻ JATS, chuỗi affiliation kết thúc bằng dấu phẩy, tên nước nhiều cách viết,
DOI trùng, số trích dẫn sai kiểu. Lọc chủ đề và năm được thực hiện theo lô trong chuan_bi.
"""
from __future__ import annotations

from functools import lru_cache
import html
import json
import re
from typing import Any

import pandas as pd
import pycountry

from .ghep_doaj import BoGhepNguon, issn_chuan
from .lop_co_so import BuocLamSach, DuLieuRongError, LoiDuAn, ThieuCotError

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

# Tên vừa là nước vừa là bang Mỹ: "Atlanta, Georgia" không cho biết là Georgia (GEO) hay
# bang Georgia (USA). Không đoán từ tên nước cuối; để ROR ID hoặc tên tổ chức quyết định.
TEN_MO_HO = {'georgia'}


# Hàm chuẩn hoá một giá trị

def doi_chuan(x: Any) -> str | None:
    """Bỏ tiền tố doi.org/doi:, viết thường và kiểm tra dạng DOI.

    Tham so:
        x: DOI thô.

    Tra ve:
        DOI chữ thường dạng '10.xxxx/...', hoặc None khi thiếu hay sai dạng.
    """
    if not isinstance(x, str):
        return None
    x = re.sub(r'^\s*(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', x, flags=re.I).strip().lower()
    return x if re.match(r'^10\.\d{4,9}/\S+$', x) else None


def gop_khoang_trang(x: Any) -> str | None:
    """Gộp mọi khoảng trắng (cả tab, xuống dòng) thành một dấu cách.

    Tham so:
        x: chuỗi thô.

    Tra ve:
        Chuỗi đã gộp, hoặc None khi thiếu hay chỉ còn chuỗi rỗng.
    """
    if not isinstance(x, str):
        return None
    return ' '.join(x.split()) or None


def chuan_ten_tap_chi(x: Any) -> str | None:
    """Bỏ ký hiệu ™ ® © rồi gộp khoảng trắng trong tên tạp chí.

    Ví dụ 'Journal of the American\\nChemical Society' -> 'Journal of the American Chemical
    Society'; 'The American Surgeon™' -> 'The American Surgeon'.

    Tham so:
        x: tên tạp chí thô.

    Tra ve:
        Tên đã chuẩn hóa, hoặc None khi thiếu.
    """
    if not isinstance(x, str):
        return None
    return gop_khoang_trang(KY_HIEU_TEN.sub('', x))


def lam_sach_abstract(x: Any) -> str:
    """Bỏ thẻ XML (JATS), giải mã '&amp;' và gộp khoảng trắng trong abstract.

    Tham so:
        x: abstract thô, ví dụ '<jats:p>Deep &amp; wide</jats:p>'.

    Tra ve:
        Văn bản thuần; chuỗi rỗng khi thiếu (giữ quy ước cột abstract của nhóm).
    """
    if not isinstance(x, str):
        return ''
    # Thay thẻ bằng dấu cách để "</jats:p><jats:p>" không dính hai câu vào nhau.
    return gop_khoang_trang(html.unescape(THE_XML.sub(' ', x))) or ''


def quoc_gia(name: Any) -> str | None:
    """Đổi một tên nước (một đoạn của chuỗi affiliation) thành mã ISO-3.

    Tham so:
        name: đoạn văn bản, ví dụ ' P. R. China.'.

    Tra ve:
        Mã ISO-3 (ví dụ 'CHN'), hoặc None khi không nhận ra.
    """
    if not isinstance(name, str):
        return None
    part = ' '.join(name.split()).strip().strip('.').strip()
    return _tra_ten_nuoc(part)


@lru_cache(maxsize=16384)
def _tra_ten_nuoc(part: str) -> str | None:
    """Tra mã ISO-3 của một tên nước đã gọn khoảng trắng; có cache vì tên lặp rất nhiều.

    Thứ tự: bí danh -> tên mơ hồ (None) -> chuỗi ngắn (None) -> pycountry.
    """
    if part.lower() in BI_DANH_NUOC:
        return BI_DANH_NUOC[part.lower()]
    if part.lower() in TEN_MO_HO:
        return None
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
    """Mã quốc gia suy từ đoạn cuối của mỗi affiliation, không lặp.

    Tham so:
        authors: danh sách tác giả Crossref (mỗi tác giả có thể có 'affiliation').

    Tra ve:
        (danh sách mã ISO-3 đã sắp xếp, có ít nhất một affiliation có tên hay không).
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
    """Phần tử đầu của danh sách Crossref (title, container-title), hoặc chính chuỗi đó.

    Tham so:
        x: danh sách hoặc chuỗi.

    Tra ve:
        Chuỗi đầu tiên, hoặc None.
    """
    return x[0] if isinstance(x, list) and x else (x if isinstance(x, str) else None)


def date(x: Any) -> str | None:
    """Ngày 'YYYY', 'YYYY-MM' hoặc 'YYYY-MM-DD' từ trường ngày Crossref.

    Tham so:
        x: dict dạng {'date-parts': [[2021, 3, 5]]}.

    Tra ve:
        Chuỗi ngày theo độ chi tiết có sẵn, hoặc None khi thiếu hay sai cấu trúc.
    """
    if not isinstance(x, dict):
        return None
    try:
        parts = x['date-parts'][0]
        return '-'.join([str(int(parts[0])).zfill(4)] + [str(int(v)).zfill(2) for v in parts[1:3]])
    except (KeyError, ValueError, TypeError, IndexError):
        return None


# Các bước làm sạch

def gan_so_quoc_gia(df: pd.DataFrame) -> pd.DataFrame:
    """Gán num_countries và is_international từ cột country_codes (mã ISO-3 nối '|').

    Đây là nơi duy nhất tính hai cột này: lam_sach gọi sau khi tách quốc gia từ
    affiliation, chuan_bi gọi lại sau khi ROR bổ sung quốc gia.

    Tham so:
        df: bảng có cột country_codes; chuỗi rỗng nghĩa là chưa rõ quốc gia.

    Tra ve:
        Chính df (đã sửa tại chỗ). Bài chưa rõ quốc gia nhận NA ở cả hai cột,
        không bị coi là "một nước" hay "trong nước".
    """
    if 'country_codes' not in df:
        return df
    co_quoc_gia = df.country_codes.fillna('').ne('')
    df['num_countries'] = (df.country_codes.str.count(r'\|') + 1).where(co_quoc_gia)
    df['is_international'] = df.num_countries.gt(1).astype('boolean').where(co_quoc_gia)
    return df


class BuocChuanKieu(BuocLamSach):
    """Trích các trường Crossref lồng nhau thành cột phẳng, đúng kiểu; thiếu để thiếu."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Làm phẳng bản ghi Crossref; bảng đã phẳng (có cột doi) thì trả bản sao.

        Tham so:
            df: bảng thô từ NguonCrossrefJson, không bị sửa.

        Tra ve:
            Bảng mỗi dòng một bài với các cột doi, title, publication_date, ...

        Ngoai le:
            ThieuCotError: khi không có cột DOI.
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
                         'country_codes': '|'.join(codes), 'has_affiliation': aff})
        return gan_so_quoc_gia(pd.DataFrame(rows))


class BuocChuanVanBan(BuocLamSach):
    """Chuẩn hoá cột văn bản: gộp khoảng trắng tiêu đề, bỏ ™ trong tên tạp chí, bỏ thẻ
    JATS trong abstract. `so_o_doi` = số ô bị đổi của từng cột."""

    def __init__(self) -> None:
        """Bắt đầu với bộ đếm số ô đổi rỗng; ap_dung ghi lại cho từng cột."""
        self.so_o_doi: dict[str, int] = {}

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuẩn hóa title, journal_title, abstract nếu có; đếm số ô đã đổi.

        Tham so:
            df: bảng đã làm phẳng, không bị sửa.

        Tra ve:
            Bản sao đã chuẩn hóa, cùng số dòng.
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
        """Bỏ dòng thiếu DOI và dòng trùng DOI.

        Tham so:
            df: bảng đã làm phẳng, không bị sửa.

        Tra ve:
            Bản sao mỗi DOI một dòng.
        """
        return df.loc[df['doi'].notna()].drop_duplicates('doi').copy()


class BuocXuLyThieu(BuocLamSach):
    """Số đếm âm hoặc sai kiểu thành thiếu; không điền 0 vào giá trị chưa cung cấp."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Ép kiểu số cho các cột đếm; giá trị âm thành NaN.

        Tham so:
            df: bảng đã làm phẳng, không bị sửa.

        Tra ve:
            Bản sao, cùng số dòng.
        """
        result = df.copy()
        for col in ['citation_count', 'reference_count', 'author_count']:
            result[col] = pd.to_numeric(result[col], errors='coerce').where(lambda x: x >= 0)
        return result


class BuocChuanDanhMuc(BuocLamSach):
    """Đảm bảo mỗi chuỗi quốc gia chứa ISO-3 không lặp, đã sắp xếp."""

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chuẩn hóa cột country_codes.

        Tham so:
            df: bảng đã làm phẳng, không bị sửa.

        Tra ve:
            Bản sao, cùng số dòng.
        """
        result = df.copy()
        result['country_codes'] = result['country_codes'].fillna('').map(
            lambda x: '|'.join(sorted(set(str(x).split('|')) - {''})))
        return result


class QuyTrinhLamSach:
    """Áp dụng danh sách bước theo thứ tự, không thay đổi đầu vào."""

    def __init__(self, buoc: list[BuocLamSach]) -> None:
        """Giữ bản sao danh sách bước, theo đúng thứ tự sẽ chạy."""
        self.buoc = list(buoc)

    def __len__(self) -> int:
        """Số bước trong quy trình."""
        return len(self.buoc)

    def __repr__(self) -> str:
        """Tên các bước theo thứ tự, ví dụ QuyTrinhLamSach(BuocChuanKieu, ...)."""
        return 'QuyTrinhLamSach(' + ', '.join(type(b).__name__ for b in self.buoc) + ')'

    def ap_dung(self, df: pd.DataFrame) -> pd.DataFrame:
        """Chạy lần lượt mọi bước.

        Tham so:
            df: bảng thô, không bị sửa.

        Tra ve:
            Bảng sạch, chỉ số liên tục từ 0.

        Ngoai le:
            DuLieuRongError: khi bảng rỗng, hoặc không dòng nào có DOI hợp lệ (ví dụ cột
                DOI toàn giá trị thiếu).
        """
        if df.empty:
            raise DuLieuRongError('DataFrame rỗng')
        result = df.copy(deep=True)
        for i, step in enumerate(self.buoc, start=1):
            try:
                result = step.ap_dung(result)
            except LoiDuAn as exc:
                # Ghi vị trí trong traceback của nhật ký, giữ nguyên loại lỗi và thông báo.
                exc.add_note(f'Bước {i}/{len(self)} ({type(step).__name__}) trong {self!r}')
                raise
        if result.empty:
            raise DuLieuRongError('Không còn dòng nào có DOI hợp lệ (cột DOI/doi)')
        return result.reset_index(drop=True)


def tao_quy_trinh() -> QuyTrinhLamSach:
    """Thứ tự có chủ đích: làm phẳng trước; chuẩn văn bản trước khi bỏ trùng; xử lý thiếu
    sau khi đã ép kiểu.

    Tra ve:
        QuyTrinhLamSach gồm năm bước.
    """
    return QuyTrinhLamSach([BuocChuanKieu(), BuocChuanVanBan(), BuocBoTrung(),
                            BuocXuLyThieu(), BuocChuanDanhMuc()])


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng Crossref thô thành bảng mỗi DOI một dòng.

    Tham so:
        df: bảng thô (cột Crossref gốc) hoặc bảng đã sạch (làm lại không đổi gì).

    Tra ve:
        Bảng sạch; đầu vào không bị sửa.

    Ngoai le:
        DuLieuRongError: khi bảng rỗng hoặc không dòng nào có DOI hợp lệ.
        ThieuCotError: khi thiếu cột DOI.
    """
    return tao_quy_trinh().ap_dung(df)


class ThongKeLamSach:
    """Đối chiếu bảng trước và sau làm sạch bằng cùng một dãy DOI đã chuẩn hóa."""

    def __init__(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> None:
        """Giữ hai bảng để đọc, chuẩn hóa khóa một lần cho cả đếm trùng và so văn bản."""
        self.truoc = truoc
        self.sau = sau
        self.doi_tho = truoc['DOI' if 'DOI' in truoc else 'doi']
        self.doi = self.doi_tho.map(doi_chuan)

    def _dem_thieu(self) -> int:
        """Đếm ô thiếu ở các cột ngày, số đếm và quốc gia sau làm sạch."""
        cot = ['publication_date', 'citation_count', 'reference_count', 'num_countries']
        return sum(int(self.sau[c].isna().sum()) for c in cot if c in self.sau)

    def _dem_sai_kieu(self) -> int:
        """Chỉ tính ô có giá trị nhưng không ép được về số."""
        wrong = 0
        for raw in ['is-referenced-by-count', 'references-count']:
            if raw in self.truoc:
                v = self.truoc[raw]
                wrong += int((v.notna() & pd.to_numeric(v, errors='coerce').isna()).sum())
        return wrong

    def _dem_chuan_hoa(self) -> int:
        """So DOI trên bảng thô và so văn bản của bản đầu tiên của mỗi DOI hợp lệ."""
        count = int((self.doi_tho.notna() & self.doi.notna()
                     & (self.doi_tho.astype(str).str.strip() != self.doi)).sum())
        if 'DOI' not in self.truoc:
            return count
        trong = pd.Series(None, index=self.truoc.index, dtype=object)
        tho = pd.DataFrame({'doi': self.doi,
                            'journal_title': self.truoc.get('container-title', trong).map(first),
                            'abstract': self.truoc.get('abstract', trong)})
        tho = tho.dropna(subset=['doi']).drop_duplicates('doi').set_index('doi')
        sach = self.sau.set_index('doi')
        for cot in ['journal_title', 'abstract']:
            if cot in sach.columns:
                goc = tho[cot].reindex(sach.index)
                co_goc = goc.map(lambda v: isinstance(v, str))
                khac = goc.astype(object) != sach[cot].astype(object)
                count += int((co_goc & khac).sum())
        return count

    def tinh(self) -> dict[str, int]:
        """Tính thống kê khuyết tật cho cặp bảng đã nhận.

        Tra ve:
            Số ô thiếu, dòng trùng DOI, ô sai kiểu và ô chuẩn hóa theo mục 5.2.
        """
        return {'gia_tri_thieu': self._dem_thieu(),
                'ban_ghi_trung': int(self.doi.dropna().duplicated().sum()),
                'kieu_sai': self._dem_sai_kieu(),
                'danh_muc_chuan_hoa': self._dem_chuan_hoa()}


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Đếm bốn loại khuyết tật đã xử lý, tính từ hai bảng.

    - gia_tri_thieu: số ô thiếu sau làm sạch ở các cột ngày, trích dẫn, quốc gia.
    - ban_ghi_trung: số dòng trùng DOI hợp lệ trong bảng thô.
    - kieu_sai: số ô đếm trong bảng thô không ép được về số.
    - danh_muc_chuan_hoa: số ô bị đổi khi chuẩn hóa DOI (hoa/tiền tố), tên tạp chí
      (khoảng trắng, ký hiệu) và abstract (thẻ JATS).

    Tham so:
        truoc: bảng thô đưa vào lam_sach.
        sau: bảng lam_sach(truoc) trả về.

    Tra ve:
        Từ điển bốn khóa trên, giá trị nguyên.
    """
    return ThongKeLamSach(truoc, sau).tinh()
