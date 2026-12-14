"""Ghép tạp chí DOAJ qua ISSN đã chuẩn hóa."""
import re
from typing import Any

import pandas as pd
from .lop_co_so import DuLieuRongError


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


class BoGhepNguon:
    """Ghép DOAJ theo ISSN không mơ hồ; giữ một dòng trên DOI."""

    def __init__(self, doaj: pd.DataFrame) -> None:
        """Nhận danh mục tạp chí DOAJ của lần tải đang xét."""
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
        for ix, row in enumerate(self.doaj.to_dict('records')):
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
            for issn in (record['doaj_print_issn'], record['doaj_eissn']):
                if issn:
                    lookup.setdefault(issn, set()).add(ix)
        result = works.copy()
        # Mỗi tổ hợp ISSN chỉ cần tra một lần, kể cả tạp chí xuất hiện hàng nghìn lần.
        def resolve(value):
            """Trả chỉ số tạp chí nếu các ISSN khớp duy nhất, kèm trạng thái ghép."""
            ids = set().union(*(lookup.get(i, set()) for i in str(value).split('|')))
            if len(ids) == 1:
                return next(iter(ids)), 'unique_issn'
            return None, 'ambiguous_issn' if ids else 'no_match'

        matched = {s: resolve(s) for s in works.issn.unique()}
        indices = works.issn.map({s: v[0] for s, v in matched.items()})
        table = pd.DataFrame(journals)
        if table.empty:
            raise DuLieuRongError('Không có tạp chí DOAJ')
        for col in table:
            result[col] = indices.map(table[col])
        result['apc_status'] = result.apc_status.fillna('NOT_MATCHED_DOAJ')
        result['match_status'] = works.issn.map({s: v[1] for s, v in matched.items()})
        return result, table
