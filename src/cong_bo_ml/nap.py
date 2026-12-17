"""Tải nguồn và đọc cache gốc; chỉ lớp khách API được truy cập mạng."""
from collections.abc import Iterator
from pathlib import Path
from typing import Any
import csv
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .lop_co_so import NguonDuLieu, LoiApiError, DuLieuRongError


def now() -> str:
    """Thời điểm hiện tại theo UTC, dạng ISO 8601 (ghi vào metadata lúc tải)."""
    return datetime.now(timezone.utc).isoformat()


class NguonCrossrefJson(NguonDuLieu):
    """Đọc các trang JSON Crossref đã lưu."""

    def __init__(self, path: str | Path) -> None:
        """Ghi nhớ tệp .json hoặc thư mục chứa các trang .json."""
        self.path = Path(path)

    def chia_lo(self, so_trang: int = 8) -> list[list[Path]]:
        """Chia các đường dẫn Crossref theo thứ tự trang, chưa đọc nội dung.

        Tham so:
            so_trang: số trang tối đa trong một lô.
        Tra ve:
            Danh sách các lô dùng chung cho cả hai chế độ đọc.
        Ngoai le:
            DuLieuRongError: không có trang JSON.
        """
        paths = sorted(self.path.glob('*.json')) if self.path.is_dir() else [self.path]
        if not paths:
            raise DuLieuRongError(f'Không có trang Crossref: {self.path}')
        return [paths[i:i + so_trang] for i in range(0, len(paths), so_trang)]

    @staticmethod
    def doc_lo(paths: list[Path]) -> tuple[pd.DataFrame, list[tuple[Path, int]]]:
        """Đọc một lô và giữ thông tin kiểm tra giữa các trang.

        Tham so:
            paths: đường dẫn các trang theo thứ tự nguồn.
        Tra ve:
            Bảng thô và các cặp (đường dẫn, tổng kết quả Crossref).
        """
        rows, totals = [], []
        for path in paths:
            with path.open(encoding='utf-8') as f:
                message = json.load(f)['message']
            if message.get('total-results') is not None:
                totals.append((path, message['total-results']))
            rows.extend(message['items'])
        return pd.DataFrame(rows), totals

    @staticmethod
    def kiem_tra_tong(totals: dict[str, int], pages: list[tuple[Path, int]]) -> None:
        """Kiểm tra tổng kết quả theo năm, kể cả khi hai trang ở hai lô khác nhau.

        Tham so:
            totals: tổng từng năm đã gặp, được cập nhật theo thứ tự nguồn.
            pages: thông tin từng trang do doc_lo trả về.
        Tra ve:
            None.
        Ngoai le:
            LoiApiError: các trang cùng năm báo tổng kết quả khác nhau.
        """
        for path, total in pages:
            year, sep, page = path.stem.partition('_')
            if sep and len(year) == 4 and year.isdigit() and page.isdigit():
                if totals.setdefault(year, total) != total:
                    raise LoiApiError(
                        f'Crossref {year} có total-results khác nhau tại {path.name}. '
                        'Kiểm tra các trang hoặc tải lại vào một thư mục riêng.')

    def cac_lo(self, so_trang: int = 8) -> Iterator[pd.DataFrame]:
        """Đọc lần lượt từng lô so_trang trang, theo thứ tự tên trang.

        Chỉ giữ một lô trong bộ nhớ.

        Tham so:
            so_trang: số trang JSON mỗi lô.

        Tra ve:
            Bộ sinh các bảng thô, mỗi lô một bảng.

        Ngoai le:
            DuLieuRongError: khi thư mục không có trang JSON nào.
            LoiApiError: khi các trang cùng năm báo tổng kết quả khác nhau.
        """
        totals = {}
        for paths in self.chia_lo(so_trang):
            raw, pages = self.doc_lo(paths)
            self.kiem_tra_tong(totals, pages)
            if len(raw):
                yield raw

    def doc(self) -> pd.DataFrame:
        """Đọc toàn bộ các trang thành một bảng thô.

        Tra ve:
            Bảng mỗi dòng một bản ghi Crossref.

        Ngoai le:
            DuLieuRongError: khi không có trang hoặc không có bản ghi.
        """
        frames = list(self.cac_lo())
        if not frames:
            raise DuLieuRongError(f'Không có bản ghi Crossref: {self.path}')
        return pd.concat(frames, ignore_index=True)


def du_trang(raw: Path, info: dict[str, Any]) -> bool:
    """Metadata của năm chỉ có giá trị khi còn đủ các trang đã ghi.

    Tham so:
        raw: thư mục trang JSON.
        info: phần years của crossref_metadata.json.

    Tra ve:
        True khi mọi năm có đủ tệp từ trang 0 tới pages - 1.
    """
    return bool(info) and all(
        values['pages'] > 0 and all((raw / f'{year}_{i:04}.json').is_file()
                                    for i in range(values['pages']))
        for year, values in info.items())


def nguon_crossref(config: Any) -> Path:
    """Chọn thư mục Crossref: ưu tiên bản toàn bộ đủ năm, nếu không thì dùng snapshot chính.

    Tham so:
        config: CauHinh (duong_dan.data, duong_dan.toan_bo_crossref, nam, crossref.query).

    Tra ve:
        Thư mục chứa raw/crossref_works và external/crossref_metadata.json.
    """
    data = config.duong_dan('data')
    full = config.duong_dan('toan_bo_crossref')
    metadata = full / 'external/crossref_metadata.json'
    if metadata.exists():
        meta = json.loads(metadata.read_text(encoding='utf-8'))
        years = meta.get('years', {})
        raw = full / 'raw/crossref_works'
        if (set(years) == set(map(str, config.values['nam']))
                and meta.get('query') == config.values['crossref']['query']
                and meta.get('tran_nam') is None and du_trang(raw, years)
                and all(not v.get('not_downloaded') for v in years.values())):
            return full
        if config.values['crossref'].get('tai_toan_bo'):
            raise LoiApiError('Bản Crossref đầy đủ thiếu trang hoặc khác cấu hình. '
                              'Hãy kiểm tra metadata và chạy lại giai đoạn nap.')
    # Các dự án cũ có thể đặt toàn bộ dữ liệu ở data/raw. Chỉ từ chối khi
    # metadata xác nhận đây là mẫu giới hạn nhưng người dùng yêu cầu bản đầy đủ.
    legacy = data / 'external/crossref_metadata.json'
    if config.values['crossref'].get('tai_toan_bo') and legacy.exists():
        years = json.loads(legacy.read_text(encoding='utf-8')).get('years', {})
        if any(v.get('not_downloaded', 0) > 0 for v in years.values()):
            raise LoiApiError('Chỉ có mẫu Crossref giới hạn. Chạy nap để tải đủ '
                              'hoặc đặt crossref.tai_toan_bo thành false để dùng mẫu.')
    return data


class NguonDoajCsv(NguonDuLieu):
    """Đọc CSV DOAJ theo tên cột."""

    def __init__(self, path: str | Path) -> None:
        """Ghi nhớ đường dẫn tệp CSV DOAJ."""
        self.path = Path(path)

    def doc(self) -> pd.DataFrame:
        """Đọc CSV, mọi cột là chuỗi, ô trống giữ là chuỗi rỗng.

        Tra ve:
            Bảng mỗi dòng một tạp chí DOAJ.
        """
        return pd.read_csv(self.path, dtype=str, keep_default_na=False)


class KhachApiCrossref:
    """Tải theo cursor, lưu từng trang nguyên trạng và có thể tiếp tục."""

    def __init__(self, config: Any) -> None:
        """Tạo phiên HTTP có thử lại (retry, timeout lấy từ khóa crossref của cấu hình)."""
        self.config = config
        # Tái sử dụng kết nối HTTP giữa các trang của cùng truy vấn.
        self.session = requests.Session()
        retry = Retry(total=config.values['crossref']['retry'], backoff_factor=2,
                      status_forcelist=[429, 500, 502, 503, 504],
                      respect_retry_after_header=True)
        self.session.mount('https://', HTTPAdapter(max_retries=retry))
        self.session.headers['User-Agent'] = 'MTH10605-research/1.0'
        self.errors = []

    def get(self, url: str, **kwargs: Any) -> requests.Response:
        """GET có timeout; lỗi mạng ghi vào self.errors rồi báo LoiApiError.

        Tham so:
            url: địa chỉ cần tải; kwargs chuyển thẳng cho requests (params, stream).

        Tra ve:
            Phản hồi HTTP đã kiểm tra mã trạng thái.

        Ngoai le:
            LoiApiError: khi không tải được.
        """
        try:
            r = self.session.get(url, timeout=self.config.values['crossref']['timeout'], **kwargs)
            r.raise_for_status()
            return r
        except requests.RequestException as exc:
            self.errors.append(str(exc))
            raise LoiApiError(f'Không tải được {url}: {exc}') from exc

    def tai(self, *, toan_bo: bool = False) -> dict[str, Any]:
        """Tải Crossref theo năm bằng cursor, có bộ đệm: trang đã có thì đọc lại từ đĩa.

        Tham so:
            toan_bo: True thì tải hết kết quả mỗi năm vào duong_dan.toan_bo_crossref;
                False thì dừng ở crossref.tran_nam bản ghi mỗi năm, lưu vào duong_dan.data.

        Tra ve:
            Metadata lần tải (số bản ghi, số trang mỗi năm).

        Ngoai le:
            LoiApiError: cấu hình khác cache, thứ tự trang đổi, hoặc lỗi mạng.
        """
        c = self.config.values['crossref']
        # Tách bản đầy đủ khỏi mẫu giới hạn để không trộn trang khi tải tiếp.
        root = self.config.duong_dan('toan_bo_crossref' if toan_bo else 'data')
        raw = root / 'raw/crossref_works'
        raw.mkdir(parents=True, exist_ok=True)
        meta_path = root / 'external/crossref_metadata.json'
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
                                 if y in years and not years[y].get('not_downloaded')
                                 and du_trang(raw, {y: years[y]})}
                if len(meta['years']) == len(self.config.values['nam']):
                    return previous
        for year in self.config.values['nam']:
            if toan_bo and str(year) in meta['years']:
                continue
            base = {'query': c['query'], 'filter': f'from-pub-date:{year}-01-01,'
                    f'until-pub-date:{year}-12-31,type:journal-article'}
            if mailto:
                base['mailto'] = mailto
            total = self.get(c['endpoint'],
                             params={**base, 'rows': 0}).json()['message']['total-results']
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
                        params = {**base, 'rows': c['rows'], 'cursor': cursor,
                                  'select': c['select']}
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
                    logging.info('Crossref %s: %s bản ghi, %s trang', year, count, page)
                if toan_bo and len(items) < c['rows']:
                    break
                if not cursor and (cap is None or count < cap):
                    raise LoiApiError(f'Crossref thiếu cursor năm {year}, trang {page}.')
            if toan_bo and count != total:
                raise LoiApiError(f'Crossref {year} tải được {count}/{total} bản ghi. '
                                  'Hãy kiểm tra nguồn trước khi tiếp tục.')
            meta['years'][str(year)] = {'total_results': total, 'downloaded': count,
                                        'unique_doi': len(seen), 'pages': page,
                                        'not_downloaded': max(total - count, 0)}
            tmp_meta = meta_path.with_suffix('.tmp')
            tmp_meta.write_text(
                json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
            tmp_meta.replace(meta_path)
            if toan_bo:
                logging.info('Crossref %s xong: %s bản ghi, %s DOI', year, count, len(seen))
        return meta


    def tai_ror(self) -> dict[str, Any]:
        """Tải snapshot ROR Zenodo chính thức nếu cache chưa tồn tại; kiểm tra checksum.

        Tra ve:
            Metadata (url, doi, phiên bản, md5, sha256).

        Ngoai le:
            LoiApiError: lỗi mạng hoặc checksum không khớp.
        """
        path = self.config.duong_dan('ror_zip')
        path.parent.mkdir(parents=True, exist_ok=True)
        meta_path = self.config.duong_dan('external') / 'ror_metadata.json'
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
        """Tải CSV DOAJ về duong_dan.doaj_csv và ghi doaj_metadata.json cạnh nó.

        Tra ve:
            Metadata (url, thời điểm, sha256, số dòng, tiêu đề cột).

        Ngoai le:
            LoiApiError: khi không tải được.
        """
        url = self.config.values['doaj']['url']
        path = self.config.duong_dan('doaj_csv')
        path.parent.mkdir(parents=True, exist_ok=True)
        # Tải theo luồng và chỉ thay CSV sau khi đã nhận đủ các khối.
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
