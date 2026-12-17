"""Kiểm chứng TC3 trên mẫu nhỏ và bộ nguồn của lần chạy đầy đủ."""
import csv
import json
import re
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import pandas as pd
import pytest

from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.ghep_doaj import BoGhepNguon, issn_chuan
from cong_bo_ml.lam_sach import countries, doi_chuan, lam_sach, thong_ke_lam_sach
from cong_bo_ml.nap import nguon_crossref

ROOT = Path(__file__).resolve().parents[1]


def test_lam_sach_lap_issn_tren_cung_mot_doi() -> None:
    """Chỉ trích DOI và ISSN từ message.items[315] trong trang 2019_0000.json."""
    raw = pd.DataFrame([{'DOI': '10.1109/tevc.2018.2808689',
                         'ISSN': ['1089-778X', '1089-778X', '1941-0026']}])
    clean = lam_sach(raw)
    assert clean.issn.tolist() == ['1089778X|19410026']
    assert thong_ke_lam_sach(raw, clean)['ban_ghi_trung'] == 0
    assert raw.iloc[0]['ISSN'] == ['1089-778X', '1089-778X', '1941-0026']


def test_lam_sach_lap_co_quan_trong_mot_tac_gia() -> None:
    """Hai cơ quan trùng không tạo thêm nước, hai tác giả vẫn được tính riêng."""
    vn = {'name': 'University A, Viet Nam'}
    us = {'name': 'University B, USA'}
    authors = [{'affiliation': [vn, vn.copy(), us]}, {'affiliation': [vn]}]
    raw = pd.DataFrame([{'DOI': '10.1234/test', 'author': authors}])
    row = lam_sach(raw).iloc[0]
    assert (row.country_codes, row.num_countries, row.author_count) == ('USA|VNM', 2, 2)
    assert row.is_international


def test_ghep_phan_biet_trung_khoa_va_nhieu_ung_vien() -> None:
    """Một ISSN ở hai cột cùng hàng vẫn đơn nghĩa. Hai hàng khác nhau thì không."""
    doaj = pd.DataFrame([
        {'Journal ISSN (print version)': '1089-778X', 'Journal EISSN (online version)': '1089-778X',
         'APC': 'Yes'},
        {'Journal ISSN (print version)': '2252-6617', 'APC': 'No'},
        {'Journal EISSN (online version)': '2252-6617', 'APC': 'Yes'},
    ])
    works = pd.DataFrame({'doi': ['a', 'b', 'c', 'd'],
                          'issn': ['1089778X', '22526617', '', '1089778X|22526617']})
    result, _ = BoGhepNguon(doaj).ghep(works)
    assert result.doi.tolist() == works.doi.tolist()
    assert result.match_status.tolist() == [
        'unique_issn', 'ambiguous_issn', 'no_match', 'ambiguous_issn']
    assert result.apc_status.tolist() == ['DOAJ_APC_YES'] + ['NOT_MATCHED_DOAJ'] * 3
    assert result.doaj_row.iloc[1:].isna().all()


def _du_lieu_da_chay() -> CauHinh:
    cfg = CauHinh.tu_tep(ROOT / 'cau_hinh.yaml')
    if not (cfg.duong_dan('processed') / 'works_enriched.csv').is_file():
        pytest.skip('Cần chạy tat-ca để kiểm tra bộ dữ liệu đầy đủ')
    return cfg


def _dem_lap(items: list[dict]) -> int:
    """Đếm phần tử có nội dung trùng hẳn một phần tử trước đó trong cùng danh sách."""
    return sum(1 for i, item in enumerate(items) if i and item and item in items[:i])


def test_lam_sach_doi_chieu_tung_trang_crossref() -> None:
    """Đối chiếu ISSN, cơ quan lặp và các quốc gia của bài đã giữ với nguồn thật."""
    cfg = _du_lieu_da_chay()
    raw = nguon_crossref(cfg) / 'raw/crossref_works'
    summary = json.loads(cfg.duong_dan('tom_tat').read_text(encoding='utf-8'))
    table = pd.read_csv(cfg.duong_dan('processed') / 'works.csv', dtype=str,
                        keep_default_na=False, usecols=['doi', 'issn', 'country_before'])
    assert table.doi.is_unique and len(table) == summary['so_dong_sach']
    kept = dict(zip(table.doi, zip(table.issn, table.country_before)))
    seen = set()
    counts = Counter()
    normalize = lru_cache(maxsize=65536)(issn_chuan)
    for page in sorted(raw.glob('*.json')):
        for row in json.loads(page.read_bytes())['message']['items']:
            counts['so_dong_tho'] += 1
            key = doi_chuan(row.get('DOI'))
            if key is None:
                continue
            if key in seen:
                counts['doi_lap'] += 1
                continue
            seen.add(key)
            ids = [s for s in map(normalize, row.get('ISSN') or []) if s]
            unique = set(ids)
            extra = len(ids) - len(unique)
            records = _dem_lap(row.get('issn-type') or [])
            authors = row.get('author') or []
            # Không gộp hai tác giả cùng cơ quan. Chỉ so trong từng danh sách riêng.
            aff = sum(_dem_lap(person['affiliation']) for person in authors
                      if len(person.get('affiliation') or []) > 1)
            counts['issn_lap'] += extra
            counts['doi_co_issn_lap'] += int(extra > 0)
            counts['ban_ghi_issn_type_lap'] += records
            counts['co_quan_lap'] += aff
            counts['doi_co_co_quan_lap'] += int(aff > 0)
            if key not in kept:
                continue
            actual_ids, before = kept.pop(key)
            assert actual_ids == '|'.join(sorted(unique)), (page.name, key)
            if aff:
                assert before == '|'.join(countries(authors)[0]), (page.name, key)
            counts['issn_hop_le_truoc'] += len(ids)
            counts['cap_doi_issn_sau'] += len(unique)
            counts['issn_lap_trong_mau'] += extra
            counts['doi_co_issn_lap_trong_mau'] += int(extra > 0)
            counts['ban_ghi_issn_type_lap_trong_mau'] += records
            counts['co_quan_lap_trong_mau'] += aff
            counts['doi_co_co_quan_lap_trong_mau'] += int(aff > 0)
    assert not kept, f'Còn {len(kept)} DOI trong bảng sạch chưa thấy ở nguồn'
    assert counts['so_dong_tho'] == summary['so_dong_tho']
    assert counts['doi_lap'] == summary['thong_ke_lam_sach']['ban_ghi_trung']
    assert (counts['issn_hop_le_truoc'] - counts['cap_doi_issn_sau']
            == counts['issn_lap_trong_mau'])
    print('Crossref', dict(counts))


def test_ghep_doi_chieu_tung_khoa_doaj() -> None:
    """Kiểm tra độc lập số ứng viên, chỉ mục và trạng thái APC của mọi DOI."""
    cfg = _du_lieu_da_chay()
    work = cfg.duong_dan('processed')
    candidates = defaultdict(set)
    apc = {}
    with cfg.duong_dan('doaj_csv').open(encoding='utf-8-sig', newline='') as stream:
        for ix, row in enumerate(csv.DictReader(stream)):
            for field in ('Journal ISSN (print version)', 'Journal EISSN (online version)'):
                code = issn_chuan(row[field])
                if code:
                    candidates[code].add(ix)
            statuses = {'yes': 'DOAJ_APC_YES', 'no': 'DOAJ_APC_NO'}
            apc[ix] = statuses.get(row['APC'].strip().lower(), 'DOAJ_APC_UNKNOWN')
    cols = ['doi', 'issn', 'match_status', 'apc_status', 'doaj_row']
    df = pd.read_csv(work / 'works_enriched.csv', usecols=cols, keep_default_na=False)
    original = pd.read_csv(work / 'works.csv', usecols=['doi', 'issn'], keep_default_na=False)
    assert df.doi.is_unique and df[['doi', 'issn']].equals(original[['doi', 'issn']])
    for row in df.itertuples(index=False):
        ids = {i for code in row.issn.split('|') for i in candidates.get(code, ())}
        if len(ids) == 1:
            ix = next(iter(ids))
            assert row.match_status == 'unique_issn' and float(row.doaj_row) == ix
            assert row.apc_status == apc[ix]
        else:
            assert row.match_status == ('ambiguous_issn' if ids else 'no_match')
            assert row.apc_status == 'NOT_MATCHED_DOAJ' and row.doaj_row == ''
    print('DOAJ', df.match_status.value_counts().to_dict())


def test_country_table_bao_toan_trong_so() -> None:
    """Mỗi cặp xuất hiện một lần, tổng trọng số theo DOI biết nước bằng một."""
    cfg = _du_lieu_da_chay()
    work = cfg.duong_dan('processed')
    df = pd.read_csv(work / 'works.csv',
                     usecols=['doi', 'country_codes', 'num_countries', 'is_international'])
    wc = pd.read_csv(work / 'work_country.csv')
    assert not wc.duplicated(['doi', 'country_code']).any()
    unknown = df.country_codes.isna()
    assert df.num_countries.isna().equals(unknown)
    assert df.is_international.isna().equals(unknown)
    known = df.loc[~unknown].set_index('doi')
    pairs = wc.groupby('doi', sort=False)
    assert pairs.fractional.sum().sub(1).abs().lt(1e-12).all()
    assert set(wc.doi) == set(known.index)
    assert pairs.size().reindex(known.index).eq(known.num_countries).all()
    assert known.is_international.eq(known.num_countries.gt(1)).all()
    assert pairs.country_code.agg('|'.join).reindex(known.index).eq(known.country_codes).all()


def test_tu_dien_khop_tat_ca_cot_csv() -> None:
    """Mỗi bảng đã xuất có mô tả đúng thứ tự cột, kiểu, đơn vị, miền và ý nghĩa."""
    cfg = _du_lieu_da_chay()
    detail = json.loads(cfg.duong_dan('chi_tiet').read_text(encoding='utf-8'))
    doc = (ROOT / 'tai_lieu/tu_dien_du_lieu.md').read_text(encoding='utf-8')
    tables = {}
    current = None
    for line in doc.splitlines():
        if line.startswith('## '):
            current = None
            match = re.fullmatch(r'## `([^.]+\.csv)`', line)
            if match:
                current = match[1]
                assert current not in tables
                tables[current] = []
        if current and line.startswith('| `'):
            cells = [entry.strip() for entry in line.strip('|').split('|')]
            assert len(cells) == 5 and all(cells), (current, cells)
            tables[current].append(cells[0].strip('`'))
    assert tables
    for group in detail['csv_theo_buoc'].values():
        for rel in group:
            path = ROOT / rel
            with path.open(encoding='utf-8-sig', newline='') as f:
                header = next(csv.reader(f))
            assert tables[path.name] == header, rel
    print('Từ điển', len(tables), 'bảng,', sum(map(len, tables.values())), 'cột')
