"""Tải nguồn và đọc cache gốc"""
from pathlib import Path
import csv
import hashlib
import json
import logging
import os
from datetime import datetime, timezone
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from .lop_co_so import NguonDuLieu, LoiApiError, DuLieuRongError

def now():
    return datetime.now(timezone.utc).isoformat()

def ghi_json(path, data):
    """ghi file tạm thời rồi đổi tên, tránh file hỏng giữa chừng"""
    tmp = path.with_suffix('.tmp')                                     # Chuyển đuôi file qua .tmp
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent = 2), encoding = 'utf-8')   # Ghi các data đã được dumps sang json
    tmp.replace(path)

class NguonCrossrefJson(NguonDuLieu):
    """Đọc các trang JSON Crossref đã lưu."""
    def __init__(self, path):
        self.path = Path(path)

    def doc(self):
        paths = sorted(self.path.glob('*.json')) if self.path.is_dir() else [self.path]
        rows = []
        for path in paths:
            with path.open(encoding='utf-8') as f:
                rows.extend(json.load(f)['message']['items'])
        if not rows:
            raise DuLieuRongError(f'Không có trang Crossref: {self.path}')
        return pd.DataFrame(rows)


class NguonDoajCsv(NguonDuLieu):
    """Đọc CSV DOAJ theo tên cột."""
    def __init__(self, path):
        self.path = Path(path)

    def doc(self):
        return pd.read_csv(self.path, dtype=str, keep_default_na=False)

class KhachApiCrossref:
    """Tải crossref theo cursor (mỗi trang lưu một file), cùng ROR và DOAJ"""
    def __init__(self, config):
        self.config = config
        self.session = requests.Session()
        retry = Retry(
            total=config.values['crossref']['retry'],
            backoff_factor=2, #Thời gian chờ giữa mỗi làn Retry để tránh spam
            status_forcelist=[429, 500, 502, 503, 504],
            # 429: Too many requests
            # 500: Lỗi sever
            # 502: Phản hồi không hợp lệ
            # 503: Server không phục vụ được
            # 504: Gateway đợi quá lâu
            respect_retry_after_header= True # Làm theo lời server
        )

        self.session.mount('https://', HTTPAdapter(max_retries=retry)) # Gan81 một HTTPAdapter vào các request HTTPS của session để sử dụng retry đã được định nghĩa
        self.session.headers['User-Agent'] = 'Tran Hung Luyen' # Gửi thông tin người tải tới server
        self.errors = []

    def get(self, url, **kwargs):
        """Get có timeout, mọi lỗi mạng đều quy thành LoiApiError"""
        try:
            r = self.session.get(url, timeout = self.config.values['crossref']['timeout'], **kwargs)
            r.raise_for_status() # Tự động ném Exception nếu request lỗi
            return r
        except requests.RequestException as exc:
            self.errors.append(str(exc))
            raise LoiApiError(f'Không tải được {url}: {exc}') from exc
        
    def _luu_file(self, url, path, *hash_names):
        """Tải file lớn theo từng khối, trả về dict các mã băm đã tính."""
        path.parent.mkdir(parents=True, exist_ok=True)
        hashes = {name: hashlib.new(name) for name in hash_names}
        tmp = path.with_suffix('.tmp')
        with tmp.open('wb') as f:
            for chunk in self.get(url, stream=True).iter_content(1024 * 1024): #đọc dữ liệu theo chunk thay vì tải toàn bộ vào ram
                f.write(chunk)
                for h in hashes.values():
                    h.update(chunk)
        return tmp, {name: h.hexdigest() for name, h in hashes.items()}

    def tai(self, *, toan_bo=False):
        """Tải từng năm. Năm nào đã xong (ghi trong metadata) thì bỏ qua."""
        c = self.config.values['crossref']
        root = self.config.root / 'data/toan_bo_crossref' if toan_bo else self.config.root
        raw = root / 'data/raw/crossref_works'
        meta_path = root / 'data/external/crossref_metadata.json'
        raw.mkdir(parents=True, exist_ok=True)
        meta_path.parent.mkdir(parents=True, exist_ok=True)

        mailto = os.getenv('CROSSREF_MAILTO') or c.get('mailto') #tìm mail trong biến môi trường, nếu không có tìm trong config
        if not mailto:
            logging.warning('Không có mailto: dùng public pool, không phải polite pool.')
            #Không dùng raise vì nếu không có mailto thì vẫn chạy được, chỉ giảm chất lượng dịch vụ
            #Còn dùng raise thì dừng hẳn luôn

        cap = None if toan_bo else c['tran_nam']  # trần số bản ghi mỗi năm
        meta = {'endpoint': c['endpoint'], 'query': c['query'], 'utc': now(),
                'tran_nam': cap, 'rows': c['rows'], 'years': {}, 'errors': self.errors}

        # Đổi cấu hình giữa hai lần chạy sẽ trộn dữ liệu khác nhau -> dừng.
        if meta_path.exists():
            old = json.loads(meta_path.read_text(encoding='utf-8'))
            if any(old[k] != meta[k] for k in ('endpoint', 'query', 'rows', 'tran_nam')):
                raise LoiApiError('Cấu hình tải đã thay đổi. Hãy dùng thư mục tải mới.')
            meta['years'] = old['years']

        for year in self.config.values['nam']:
            if str(year) in meta['years']:
                continue  # năm này đã tải xong
            meta['years'][str(year)] = self._tai_nam(year, cap, raw, mailto)
            ghi_json(meta_path, meta)  # lưu sau mỗi năm để chạy lại được
        return meta

    def _tai_nam(self, year, cap, raw, mailto):
        """Tải một năm. Cursor Crossref hết hạn nhanh nên không nối tiếp giữa chừng:
        nếu năm này còn trang dở từ lần trước, xóa đi và tải lại cả năm."""
        c = self.config.values['crossref']
        for old in raw.glob(f'{year}_*.json'):
            old.unlink()

        params = {'query': c['query'],
                  'filter': f'from-pub-date:{year}-01-01,until-pub-date:{year}-12-31,'
                            'type:journal-article'}
        if mailto:
            params['mailto'] = mailto
        total = self.get(c['endpoint'], params={**params, 'rows': 0}).json()['message']['total-results']

        cursor, count, page, dois = '*', 0, 0, set()
        while cap is None or count < cap:
            rows = c['rows'] if cap is None else min(c['rows'], cap - count)
            payload = self.get(c['endpoint'], params={
                **params, 'rows': rows, 'cursor': cursor, 'select': c['select']}).json()
            message = payload['message']
            items = message.get('items', [])
            if not items:
                break

            ghi_json(raw / f'{year}_{page:04}.json', payload)  # lưu nguyên trạng
            page += 1
            count += len(items)
            dois.update(str(i['DOI']).lower() for i in items if i.get('DOI'))
            logging.info('Crossref năm %s trang %s: %s', year, page, count)

            if len(items) < rows:  # trang cuối
                break
            cursor = message.get('next-cursor')
            if not cursor and (cap is None or count < cap):
                raise LoiApiError(f'Crossref thiếu cursor năm {year}, trang {page}.')

        return {'total_results': total, 'downloaded': count, 'unique_doi': len(dois),
                'pages': page, 'not_downloaded': max(total - count, 0)}

    # ---- ROR
    def _tai_nam(self, year, cap, raw, mailto):
        """Tải một năm. Cursor Crossref hết hạn nhanh nên không nối tiếp giữa chừng:
        nếu năm này còn trang dở từ lần trước, xóa đi và tải lại cả năm."""
        c = self.config.values['crossref']
        for old in raw.glob(f'{year}_*.json'):
            old.unlink()

        params = {'query': c['query'],
                  'filter': f'from-pub-date:{year}-01-01,until-pub-date:{year}-12-31,'
                            'type:journal-article'}
        if mailto:
            params['mailto'] = mailto
        total = self.get(c['endpoint'], params={**params, 'rows': 0}).json()['message']['total-results']

        cursor, count, page, dois = '*', 0, 0, set()
        while cap is None or count < cap:
            rows = c['rows'] if cap is None else min(c['rows'], cap - count)
            payload = self.get(c['endpoint'], params={
                **params, 'rows': rows, 'cursor': cursor, 'select': c['select']}).json()
            message = payload['message']
            items = message.get('items', [])
            if not items:
                break

            ghi_json(raw / f'{year}_{page:04}.json', payload)  # lưu nguyên trạng
            page += 1
            count += len(items)
            dois.update(str(i['DOI']).lower() for i in items if i.get('DOI'))
            logging.info('Crossref năm %s trang %s: %s', year, page, count)

            if len(items) < rows:  # trang cuối
                break
            cursor = message.get('next-cursor')
            if not cursor and (cap is None or count < cap):
                raise LoiApiError(f'Crossref thiếu cursor năm {year}, trang {page}.')

        return {'total_results': total, 'downloaded': count, 'unique_doi': len(dois),
                'pages': page, 'not_downloaded': max(total - count, 0)}

    # ---- ROR
    def tai_ror(self):
        """Tải snapshot ROR từ Zenodo nếu chưa có cache; kiểm tra checksum MD5."""
        path = self.config.root / 'data/external/ror-v2.16.zip'
        meta_path = self.config.root / 'data/external/ror_metadata.json'
        if path.exists() and meta_path.exists():
            return json.loads(meta_path.read_text(encoding='utf-8'))

        record = self.get('https://zenodo.org/api/records/24378467').json()
        source = next(f for f in record['files'] if f['key'] == 'v2.16-2026-11-19-ror-data.zip')
        tmp, hashes = self._luu_file(source['links']['self'], path, 'md5', 'sha256')

        if 'md5:' + hashes['md5'] != source['checksum']:
            tmp.unlink(missing_ok=True)
            raise LoiApiError('Checksum ROR không khớp metadata Zenodo')
        tmp.replace(path)

        meta = {'url': source['links']['self'], 'doi': record['doi'],
                'version': 'v2.16-2026-11-19', 'utc': now(),
                'size': path.stat().st_size, **hashes}
        ghi_json(meta_path, meta)
        return meta

    # ---- DOAJ
    def tai_doaj(self):
        """Tải CSV DOAJ và ghi metadata (băm, số dòng, tiêu đề cột)."""
        url = self.config.values['doaj']['url']
        path = self.config.root / 'data/external/doaj_journals.csv'
        tmp, hashes = self._luu_file(url, path, 'sha256')
        tmp.replace(path)

        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.reader(f)
            header = next(reader)
            n_rows = sum(1 for _ in reader)

        meta = {'url': url, 'utc': now(), **hashes,
                'bytes': path.stat().st_size, 'rows': n_rows, 'header': header}
        ghi_json(path.parent / 'doaj_metadata.json', meta)
        return meta  
