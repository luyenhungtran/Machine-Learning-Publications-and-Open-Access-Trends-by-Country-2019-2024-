"""Tra cứu ROR offline từ snapshot chính thức; chỉ ghép chính xác và đơn nghĩa."""
from __future__ import annotations

import csv
import io
import re
import unicodedata
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd
import pycountry
from .lam_sach import quoc_gia, doi_chuan, _doan_cuoi

# Tên tổ chức ngắn hơn ngưỡng này dễ trùng từ thường ('Institute of Technology'...).
DO_DAI_TEN_TOI_THIEU = 15


def normalize(value: str) -> str:
    """Chuan hoa ten de so khop: NFKC, gop khoang trang, khong phan biet hoa thuong.

    Tham so:
        value: ten to chuc.

    Tra ve:
        Chuoi da chuan hoa.
    """
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', value).strip()).casefold()


class ChiMucRor:
    """Chỉ mục ID và tên chính thức ROR, bỏ tên không đơn nghĩa theo quốc gia."""
    def __init__(self, path: str | Path) -> None:
        """Đọc tệp ZIP ROR và lập chỉ mục tổ chức theo ID và tên."""
        self.by_id: dict[str, str] = {}
        names = defaultdict(set)
        with zipfile.ZipFile(path) as archive:
            fname = next(n for n in archive.namelist() if n.endswith('.csv'))
            with archive.open(fname) as stream:
                for row in csv.DictReader(io.TextIOWrapper(stream, encoding='utf-8')):
                    cc = row['locations.geonames_details.country_code'].strip()
                    if not re.fullmatch('[A-Z]{2}', cc):
                        continue
                    country = pycountry.countries.get(alpha_2=cc)
                    if not country:
                        continue
                    code = country.alpha_3
                    self.by_id[row['id'].lower()] = code
                    name = normalize(row['names.types.ror_display'])
                    if row['status'] == 'active' and len(name) >= DO_DAI_TEN_TOI_THIEU:
                        names[name].add(code)
        self.by_name = {k: next(iter(v)) for k, v in names.items() if len(v) == 1}

    def __len__(self) -> int:
        """Đếm số ID ROR gắn được với một quốc gia."""
        return len(self.by_id)

    def __repr__(self) -> str:
        """Tóm tắt độ lớn của hai chỉ mục ROR."""
        return f'ChiMucRor({len(self.by_id)} ID, {len(self.by_name)} ten don nghia)'

    def affiliation(self, aff: dict[str, Any]) -> tuple[set[str], set[str], bool, bool]:
        """Suy quoc gia cua mot affiliation Crossref.

        Thu tu: ma ROR -> ten to chuc don nghia -> truong place. Ten mau thuan voi place
        thi bo ket qua ghep ten.

        Tham so:
            aff: mot phan tu cua author['affiliation'].

        Tra ve:
            (ma tu ROR, ma tu place, co khop ROR ID, co khop ten).
        """
        code_id = set()
        for entry in aff.get('id', []):
            if isinstance(entry, dict) and str(entry.get('id-type', '')).lower() == 'ror':
                val = str(entry.get('id', '')).strip().lower()
                val = val if val.startswith('https://ror.org/') else 'https://ror.org/' + val
                if val in self.by_id:
                    code_id.add(self.by_id[val])
        places = aff.get('place', [])
        if isinstance(places, str):
            places = [places]
        place_codes = {quoc_gia(_doan_cuoi(p)) for p in places if isinstance(p, str)} - {None}
        raw_name = aff.get('name', '')
        name = raw_name if isinstance(raw_name, str) else ''
        name_codes = set()
        for part in (name, re.split(r'[,;]', name)[0]):
            match = self.by_name.get(normalize(part))
            if match:
                name_codes.add(match)
        # Lấy ID trước, sau đó tên; khi tên xung đột địa điểm khai báo, bỏ ghép tên.
        from_ror = code_id if code_id else name_codes
        if not code_id and place_codes and from_ror and not (from_ror & place_codes):
            from_ror = set()
        return from_ror, place_codes, bool(code_id), bool(name_codes and not code_id)

    def enrich(self, raw: pd.DataFrame, cleaned: pd.DataFrame) -> pd.DataFrame:
        """Bo sung quoc gia tu ROR cho moi bai trong bang sach.

        Tham so:
            raw: bang Crossref tho (can cot DOI, author).
            cleaned: bang da lam_sach (can cot doi, country_codes).

        Tra ve:
            Bang moi bai mot dong: country_before, country_after_ror, country_codes, co khop.
        """
        authors_by_doi = {}
        for doi, authors in zip(raw.DOI, raw.get('author', [None] * len(raw))):
            key = doi_chuan(doi)
            if key and key not in authors_by_doi:
                authors_by_doi[key] = authors
        values = []
        # country_codes của lam_sach đã là quốc gia tách từ tên nước trong affiliation,
        # nên dùng lại làm mốc "trước ROR" thay vì tách lại từ danh sách tác giả.
        for doi, codes in zip(cleaned.doi, cleaned.country_codes.fillna('')):
            authors = authors_by_doi.get(doi, [])
            old = [c for c in codes.split('|') if c]
            ror_codes, places = set(), set()
            id_hit = name_hit = False
            for author in authors if isinstance(authors, list) else []:
                if not isinstance(author, dict):
                    continue
                for aff in author.get('affiliation', []):
                    if isinstance(aff, dict):
                        r, p, i, n = self.affiliation(aff)
                        ror_codes.update(r); places.update(p)
                        id_hit |= i; name_hit |= n and bool(r)
            baseline = set(old)
            with_ror = baseline | ror_codes
            final = with_ror | places
            values.append({'doi': doi, 'country_before': '|'.join(sorted(baseline)),
                           'country_after_ror': '|'.join(sorted(with_ror)),
                           'country_codes': '|'.join(sorted(final)), 'ror_id_match': id_hit,
                           'ror_name_match': name_hit, 'place_match': bool(places)})
        return pd.DataFrame(values)
