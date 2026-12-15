"""Tải nguồn và đọc cache gốc; chỉ lớp khách API được truy cập mạng."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import csv
import hashlib
import json
import logging
import os

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .lop_co_so import DuLieuRongError, LoiApiError, NguonDuLieu


def now() -> str:
    """Trả về dấu thời gian UTC hiện tại theo chuẩn ISO-8601.

    Tra ve:
        Chuỗi thời gian UTC ISO-8601.
    """
    return datetime.now(timezone.utc).isoformat()


class NguonCrossrefJson(NguonDuLieu):
    """Đọc các trang JSON Crossref đã lưu."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def cac_lo(self, so_trang: int = 8) -> Iterator[pd.DataFrame]:
        """Đọc lần lượt từng lô trang JSON để tiết kiệm bộ nhớ.

        Tham so:
            so_trang: số tệp JSON gộp vào mỗi lô.

        Tra ve:
            Trình lặp sinh từng DataFrame tương ứng một lô trang.

        Ngoai le:
            DuLieuRongError: khi không tìm thấy tệp JSON nào trong đường dẫn.
        """
        paths = sorted(self.path.glob('*.json')) if self.path.is_dir() else [self.path]
        if not paths:
            raise DuLieuRongError(f'Không có trang Crossref: {self.path}')
        for i in range(0, len(paths), so_trang):
            rows = []
            for path in paths[i:i + so_trang]:
                with path.open(encoding='utf-8') as f:
                    rows.extend(json.load(f)['message']['items'])
            if rows:
                yield pd.DataFrame(rows)

    def doc(self) -> pd.DataFrame:
        """Đọc toàn bộ bản ghi Crossref từ tệp hoặc thư mục JSON thành một DataFrame.

        Tra ve:
            DataFrame chứa các bản ghi thô từ Crossref.

        Ngoai le:
            DuLieuRongError: khi không có tệp hoặc không có bản ghi nào.
        """
        frames = list(self.cac_lo())
        if not frames:
            raise DuLieuRongError(f'Không có bản ghi Crossref: {self.path}')
        return pd.concat(frames, ignore_index=True)


def du_trang(raw: Path, info: dict[str, Any]) -> bool:
    """Kiểm tra metadata các năm có còn đủ tệp trang JSON tương ứng trên đĩa hay không.

    Tham so:
        raw: thư mục chứa các tệp ``<nam>_<trang>.json``.
        info: từ điển metadata theo năm từ ``crossref_metadata.json``.

    Tra ve:
        ``True`` nếu mọi năm trong ``info`` đều có đủ tệp trang; ngược lại ``False``.
    """
    return bool(info) and all(
        values['pages'] > 0 and all((raw / f'{year}_{i:04}.json').is_file()
                                    for i in range(values['pages']))
        for year, values in info.items())


def nguon_crossref(config: Any) -> Path:
    """Chọn thư mục dữ liệu Crossref: ưu tiên bản toàn bộ đủ năm, nếu không dùng snapshot chính.

    Tham so:
        config: đối tượng ``CauHinh``.

    Tra ve:
        Đường dẫn thư mục chứa ``raw/crossref_works`` và ``external/crossref_metadata.json``.
    """
    data = config.root / 'data'
    full = data / 'toan_bo_crossref/data'
    metadata = full / 'external/crossref_metadata.json'
    if metadata.exists():
        meta = json.loads(metadata.read_text(encoding='utf-8'))
        years = meta.get('years', {})
        raw = full / 'raw/crossref_works'
        if (set(years) == set(map(str, config.values['nam']))
                and meta.get('query') == config.values['crossref']['query']
                and meta.get('tran_nam') is None and du_trang(raw, years)):
            return full
    return data


class NguonDoajCsv(NguonDuLieu):
    """Đọc CSV DOAJ theo tên cột."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def doc(self) -> pd.DataFrame:
        """Đọc bảng tạp chí DOAJ từ tệp CSV với kiểu chuỗi.

        Tra ve:
            DataFrame toàn bộ dòng tạp chí DOAJ.
        """
        return pd.read_csv(self.path, dtype=str, keep_default_na=False)


class KhachApiCrossref:
    """Tải theo cursor, lưu từng trang nguyên trạng và có thể tiếp tục."""

    def __init__(self, config: Any) -> None:
        self.config = config
        self.session = requests.Session()
        retry = Retry(total=config.values['crossref']['retry'], backoff_factor=2,
                      status_forcelist=[429, 500, 502, 503, 504],
                      respect_retry_after_header=True)
        self.session.mount('https://', HTTPAdapter(max_retries=retry))
        self.session.headers['User-Agent'] = 'MTH10605-research/1.0'
        self.errors: list[str] = []

    def get(self, url: str, **kwargs: Any) -> requests.Response:
        """Gửi yêu cầu HTTP GET với timeout và retry cấu hình sẵn.

        Tham so:
            url: địa chỉ cần tải.
            kwargs: tham số truyền thêm cho ``requests.Session.get``.

        Tra ve:
            Đối tượng ``requests.Response`` hợp lệ.

        Ngoai le:
            LoiApiError: khi yêu cầu mạng thất bại hoặc trả mã lỗi HTTP.
        """
        try:
            r = self.session.get(
                url, timeout=self.config.values['crossref']['timeout'], **kwargs,
            )
            r.raise_for_status()
            return r
        except requests.RequestException as exc:
            self.errors.append(str(exc))
            raise LoiApiError(f'Không tải được {url}: {exc}') from exc

    def tai(self, *, toan_bo: bool = False) -> dict[str, Any]:
        """Tải dữ liệu Crossref theo cursor cho từng năm cấu hình và lưu cache JSON.

        Tham so:
            toan_bo: ``True`` để tải toàn bộ không giới hạn ``tran_nam``.

        Tra ve:
            Từ điển metadata quá trình tải theo từng năm.

        Ngoai le:
            LoiApiError: khi cấu hình lệch cache, thứ tự DOI thay đổi hoặc thiếu cursor.
        """
        c = self.config.values['crossref']
        root = self.config.root
        raw = root / 'data/raw/crossref_works'
        raw.mkdir(parents=True, exist_ok=True)
        meta_path = root / 'data/external/crossref_metadata.json'
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        mailto = os.getenv('CROSSREF_MAILTO') or c.get('mailto')
        if not mailto:
            logging.warning('Không có mailto: dùng public pool, không phải polite pool.')
        cap = None if toan_bo else c['tran_nam']
        meta = {'endpoint': c['endpoint'], 'query': c['query'], 'utc': now(),
                'tran_nam': cap, 'rows': c['rows'], 'years': {}, 'errors': self.errors}
        if meta_path.exists():
            previous = json.loads(meta_path.read_text(encoding='utf-8'))
            if any(previous.get(key) != meta[key] for key in ('endpoint', 'query', 'rows')):
                raise LoiApiError('Cấu hình Crossref đã đổi. Hãy dùng thư mục tải mới.')
            years = previous['years']
            if previous.get('tran_nam') != cap:
                # Không ghi metadata 60k lên snapshot đầy đủ mà notebook đang dùng.
                if (cap is not None and previous.get('tran_nam') is None
                        and all(str(y) in years for y in self.config.values['nam'])
                        and du_trang(raw, years)):
                    logging.info('Đã có bản Crossref toàn bộ. Giữ nguyên dữ liệu và metadata.')
                    return previous
                raise LoiApiError('Trần tải khác cache hiện tại. Hãy dùng thư mục tải mới.')
            if toan_bo:
                meta['years'] = {y: years[y] for y in map(str, self.config.values['nam'])
                                 if y in years and du_trang(raw, {y: years[y]})}
                if len(meta['years']) == len(self.config.values['nam']):
                    return previous
        for year in self.config.values['nam']:
            if toan_bo and str(year) in meta['years']:
                continue
            base = {'query': c['query'], 'filter': f'from-pub-date:{year}-01-01,'
                    f'until-pub-date:{year}-12-31,type:journal-article'}
            if mailto:
                base['mailto'] = mailto
            total = self.get(
                c['endpoint'], params={**base, 'rows': 0},
            ).json()['message']['total-results']
            cursor, count, page = '*', 0, 0
            cached = list(raw.glob(f'{year}_*.json'))
            # Cursor hết hạn: đi lại các trang đã lưu để nhận cursor mới,
            # chỉ tiếp tục nếu thứ tự DOI còn giống hệt snapshot cũ.
            replay = bool(cached) and (cap is None or len(cached) * c['rows'] < cap)
            seen = set()
            while cap is None or count < cap:
                path = raw / f'{year}_{page:04}.json'
                if path.exists():
                    with path.open(encoding='utf-8') as f:
                        payload = json.load(f)
                    if replay:
                        params = {
                            **base, 'rows': c['rows'],
                            'cursor': cursor, 'select': c['select'],
                        }
                        fresh = self.get(c['endpoint'], params=params).json()
                        old_dois = [x.get('DOI') for x in payload['message']['items']]
                        new_dois = [x.get('DOI') for x in fresh['message']['items']]
                        if old_dois != new_dois:
                            raise LoiApiError(f'Thứ tự Crossref năm {year} đã đổi; lưu cache cũ '
                                              'và bắt đầu snapshot mới để tránh trộn các trang.')
                        payload['message']['next-cursor'] = fresh['message'].get('next-cursor')
                else:
                    requested = c['rows'] if cap is None else min(c['rows'], cap - count)
                    params = {**base, 'rows': requested,
                              'cursor': cursor, 'select': c['select']}
                    payload = self.get(c['endpoint'], params=params).json()
                    tmp = path.with_suffix('.tmp')
                    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
                    tmp.replace(path)
                message = payload['message']
                items = message.get('items', [])
                if not items:
                    break
                count += len(items)
                seen.update(str(item.get('DOI', '')).lower() for item in items if item.get('DOI'))
                cursor = message.get('next-cursor')
                page += 1
                logging.info('Crossref năm %s trang %s: %s', year, page, count)
                if toan_bo and page % 10 == 0:
                    logging.info('Crossref %s: %d bản ghi, %d trang', year, count, page)
                if toan_bo and len(items) < c['rows']:
                    break
                if not cursor and (cap is None or count < cap):
                    raise LoiApiError(f'Crossref thiếu cursor năm {year}, trang {page}.')
            meta['years'][str(year)] = {'total_results': total, 'downloaded': count,
                                        'unique_doi': len(seen), 'pages': page,
                                        'not_downloaded': max(total - count, 0)}
            tmp_meta = meta_path.with_suffix('.tmp')
            tmp_meta.write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
            tmp_meta.replace(meta_path)
            if toan_bo:
                logging.info('Crossref %s xong: %d bản ghi, %d DOI', year, count, len(seen))
        return meta

    def tai_ror(self) -> dict[str, Any]:
        """Tải snapshot ROR Zenodo chính thức nếu cache chưa tồn tại và kiểm tra checksum.

        Tra ve:
            Từ điển metadata snapshot ROR (url, doi, version, size, md5, sha256).

        Ngoai le:
            LoiApiError: khi tải thất bại hoặc checksum MD5 không khớp.
        """
        path = self.config.root / 'data/external/ror-v2.16.zip'
        meta_path = self.config.root / 'data/external/ror_metadata.json'
        if path.exists() and meta_path.exists():
            return json.loads(meta_path.read_text(encoding='utf-8'))
        api = 'https://zenodo.org/api/records/24378467'
        record = self.get(api).json()
        source = next(f for f in record['files'] if f['key'] == 'v2.16-2026-11-19-ror-data.zip')
        response = self.get(source['links']['self'], stream=True)
        md5, sha256 = hashlib.md5(), hashlib.sha256()
        tmp = path.with_suffix('.tmp')
        with tmp.open('wb') as f:
            for chunk in response.iter_content(1024 * 1024):
                if chunk:
                    f.write(chunk)
                    md5.update(chunk)
                    sha256.update(chunk)
        if 'md5:' + md5.hexdigest() != source['checksum']:
            tmp.unlink(missing_ok=True)
            raise LoiApiError('Checksum ROR không khớp metadata Zenodo')
        tmp.replace(path)
        meta = {'url': source['links']['self'], 'doi': record['doi'],
                'version': 'v2.16-2026-11-19', 'utc': now(),
                'size': path.stat().st_size, 'md5': md5.hexdigest(), 'sha256': sha256.hexdigest()}
        meta_path.write_text(json.dumps(meta, indent=2), encoding='utf-8')
        return meta

    def tai_doaj(self) -> dict[str, Any]:
        """Tải snapshot CSV tạp chí DOAJ và ghi metadata kèm mã băm SHA-256.

        Tra ve:
            Từ điển metadata DOAJ (url, utc, sha256, bytes, rows, header).

        Ngoai le:
            LoiApiError: khi không tải được tệp CSV DOAJ.
        """
        url = self.config.values['doaj']['url']
        path = self.config.root / 'data/external/doaj_journals.csv'
        r = self.get(url, stream=True)
        sha = hashlib.sha256()
        tmp = path.with_suffix('.tmp')
        with tmp.open('wb') as f:
            for chunk in r.iter_content(1024 * 1024):
                if chunk:
                    f.write(chunk)
                    sha.update(chunk)
        tmp.replace(path)
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            header = next(reader)
            n = sum(1 for _ in reader)
        meta = {'url': url, 'utc': now(), 'sha256': sha.hexdigest(),
                'bytes': path.stat().st_size, 'rows': n, 'header': header}
        (path.parent / 'doaj_metadata.json').write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
        return meta


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Nạp dữ liệu thô từ đường dẫn tệp/thư mục JSON Crossref hoặc CSV DOAJ.

    Tham so:
        duong_dan: đường dẫn tới thư mục/tệp JSON Crossref hoặc tệp CSV DOAJ.

    Tra ve:
        DataFrame chứa toàn bộ bản ghi đã đọc (không ghi tệp ra đĩa).

    Ngoai le:
        DuLieuRongError: khi đường dẫn không có tệp hoặc không có bản ghi nào.
    """
    path = Path(duong_dan)
    if path.is_file() and path.suffix.lower() == '.csv':
        return NguonDoajCsv(path).doc()
    return NguonCrossrefJson(path).doc()
