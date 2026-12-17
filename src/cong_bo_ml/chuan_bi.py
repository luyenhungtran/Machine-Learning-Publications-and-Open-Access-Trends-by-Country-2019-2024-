"""Giai đoạn lam-sach: đọc Crossref theo lô, làm sạch, lọc, gán quốc gia, ghép DOAJ.

Đọc theo lô 8 trang JSON để không giữ toàn bộ Crossref trong bộ nhớ. DOI gặp ở lô trước
được bỏ ở lô sau (giữ DOI đầu tiên trên toàn bộ các trang).
"""
from collections import Counter, deque
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
import json
import logging
from multiprocessing import get_context
import os
from pathlib import Path
from typing import Any

import pandas as pd

from .cau_hinh import CauHinh
from .ghep_doaj import BoGhepNguon
from .lam_sach import (QuyTrinhLamSach, doi_chuan, gan_so_quoc_gia, tao_quy_trinh,
                       thong_ke_lam_sach)
from .lien_quan import danh_gia_lien_quan
from .lop_co_so import DuLieuRongError, LoiDuAn
from .nap import NguonCrossrefJson, NguonDoajCsv, nguon_crossref
from .nhay_cam import affiliation_day_du
from .phan_tich import BoTraLoiCauHoi
from .ror import ChiMucRor

logger = logging.getLogger(__name__)

# Mỗi tiến trình con nhận một bản chỉ mục chỉ đọc khi khởi động, không gửi lại mỗi lô.
_ror_lo: ChiMucRor | None = None


def _nhan_chi_muc(ror: ChiMucRor | None) -> None:
    """Khởi tạo chỉ mục một lần trong từng tiến trình con."""
    global _ror_lo
    _ror_lo = ror


class BoChuanBi:
    """Biến dữ liệu thô (Crossref, DOAJ, ROR) thành bốn bảng trong data/processed.

    Các thuộc tính đếm (so_dong_tho, loai_ngoai_nam, ...) được cộng dồn qua các lô để
    ghi bảng lý do lọc, nhật ký và tom_tat.json.
    """

    def __init__(self, config: CauHinh, quy_trinh: QuyTrinhLamSach | None = None) -> None:
        """Nhận quy trình dùng cho các lô, đọc từ khóa và đặt mọi bộ đếm về 0.

        Tham so:
            config: cấu hình của lần chạy.
            quy_trinh: các bước theo đúng thứ tự thực hiện, mặc định do tao_quy_trinh tạo.
        """
        self.config = config
        self.quy_trinh = tao_quy_trinh() if quy_trinh is None else quy_trinh
        cfg = config.values
        self.tu_khoa = cfg['crossref']['tu_khoa'] + cfg['crossref'].get(
            'tu_khoa_bosung_tu_mau', [])
        self.chi_tiet = cfg.get('xuat_bang_chi_tiet', False)
        self.da_gap: set[str] = set()
        self.thong_ke: Counter = Counter()
        self.ly_do_chu_de: Counter = Counter()
        self.so_dong_tho = self.loai_ngoai_nam = self.loai_ngoai_chu_de = 0
        self.loai_rut_bai = 0
        self.doi_khong_hop_le = 0
        self.nam_thieu: list[int] = list(cfg.get('nam_chua_du_lieu') or [])
        self.bai_rut: list[pd.DataFrame] = []

    # ---- Một lô ----

    def _bo_trung_lo_truoc(self, raw: pd.DataFrame) -> pd.DataFrame:
        """Bỏ bản ghi có DOI đã xử lý ở lô trước (trùng trong lô do lam_sach xử lý).

        Đồng thời đếm DOI thiếu hoặc sai dạng; các dòng này bị lam_sach bỏ.
        """
        keys = raw.DOI.map(doi_chuan)
        self.doi_khong_hop_le += int(keys.isna().sum())
        lap = keys.map(self.da_gap.__contains__)
        self.thong_ke['ban_ghi_trung'] += int(lap.sum())
        return raw.loc[~lap]

    def _loc(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lọc năm, lọc chủ đề (nếu bật loc_chu_de), lọc tiêu đề rút bài; đếm số bị loại."""
        cfg = self.config.values
        trong_ky = df.publication_year.isin(cfg['nam'])
        self.loai_ngoai_nam += int((~trong_ky).sum())
        df = df.loc[trong_ky].copy()
        if cfg.get('loc_chu_de', True) and not df.empty:
            lien_quan = danh_gia_lien_quan(df, self.tu_khoa)
            self.ly_do_chu_de.update(lien_quan.ly_do)
            self.loai_ngoai_chu_de += int((~lien_quan.lien_quan).sum())
            df = df.loc[lien_quan.lien_quan].copy()
        if df.empty:
            return df
        rut = df.title.fillna('').str.contains(cfg['retraction_title_pattern'], case=False)
        self.loai_rut_bai += int(rut.sum())
        if self.chi_tiet and rut.any():
            self.bai_rut.append(df.loc[rut, ['doi', 'title', 'publication_year']])
        return df.loc[~rut].copy()

    @staticmethod
    def _gan_quoc_gia(raw: pd.DataFrame, df: pd.DataFrame, ror: ChiMucRor | None) -> None:
        """Bổ sung quốc gia bằng ROR (nếu có), gán ba cờ có quốc gia và cờ affiliation.

        Không có bản ROR thì giữ quốc gia tách từ tên nước trong affiliation.
        """
        if ror is not None:
            mapped = ror.enrich(raw, df).set_index('doi')
            for col in mapped:
                df[col] = df.doi.map(mapped[col])
        else:
            df['country_before'] = df['country_after_ror'] = df.country_codes
            df['ror_id_match'] = df['ror_name_match'] = df['place_match'] = False
        df['has_country_before'] = df.country_before.ne('')
        df['has_country_after_ror'] = df.country_after_ror.ne('')
        df['has_country_final'] = df.country_codes.ne('')
        # ROR hoặc place có thể thêm nước: chỉ tính lại số nước và cờ hợp tác ở các dòng đổi.
        changed = df.country_codes.ne(df.country_before)
        if changed.any():
            updated = gan_so_quoc_gia(df.loc[changed, ['country_codes']].copy())
            for col in ('num_countries', 'is_international'):
                df.loc[changed, col] = updated[col]
        df['affiliation_tat_ca_tac_gia'] = affiliation_day_du(raw, df)

    def _xu_ly_lo(self, raw: pd.DataFrame, ror: ChiMucRor | None) -> pd.DataFrame | None:
        """Làm sạch, lọc và gán quốc gia cho một lô. Trả None nếu lô không còn bài."""
        raw = self._bo_trung_lo_truoc(raw)
        if raw.empty:
            return None
        try:
            df = self.quy_trinh.ap_dung(raw)
        except DuLieuRongError:  # cả lô không có DOI hợp lệ: tính vào "DOI sai dạng"
            return None
        self.thong_ke.update(thong_ke_lam_sach(raw, df))
        self.da_gap.update(df.doi)
        df = self._loc(df)
        if df.empty:
            return None
        df['publication_year'] = df.publication_year.astype(int)
        df['nam_chua_du'] = df.publication_year.isin(self.nam_thieu)
        self._gan_quoc_gia(raw, df, ror)
        return df

    # ---- Toàn bộ ----

    def _cong_thong_ke(self, lo: 'BoChuanBi') -> None:
        """Gộp trạng thái của một lô độc lập sau khi kiểm tra DOI liên lô."""
        self.da_gap.update(lo.da_gap)
        self.thong_ke.update(lo.thong_ke)
        self.ly_do_chu_de.update(lo.ly_do_chu_de)
        self.doi_khong_hop_le += lo.doi_khong_hop_le
        self.loai_ngoai_nam += lo.loai_ngoai_nam
        self.loai_ngoai_chu_de += lo.loai_ngoai_chu_de
        self.loai_rut_bai += lo.loai_rut_bai
        self.bai_rut.extend(lo.bai_rut)

    def _cac_lo_da_xu_ly(self, source: NguonCrossrefJson,
                         ror: ChiMucRor | None) -> Iterator[pd.DataFrame | None]:
        """Trả kết quả theo thứ tự nguồn, dù tiến trình con hoàn thành không theo thứ tự."""
        n = self.config.values['crossref'].get('so_tien_trinh', 1)
        if type(n) is not int or not 1 <= n <= 3:
            raise LoiDuAn('crossref.so_tien_trinh phải là số nguyên từ 1 đến 3')
        batches = source.chia_lo()
        n = min(n, len(batches))
        logger.info('lam-sach: %d lô, %d tiến trình', len(batches), n)
        if n == 1:
            for raw in source.cac_lo():
                self.so_dong_tho += len(raw)
                yield self._xu_ly_lo(raw, ror)
            return

        totals, workers = {}, Counter()
        with ProcessPoolExecutor(max_workers=n, mp_context=get_context('spawn'),
                                 initializer=_nhan_chi_muc, initargs=(ror,)) as pool:
            # Giới hạn số lô đang xử lý hoặc đợi ghép, kể cả khi lô đầu chạy chậm.
            def gui(paths):
                return pool.submit(_xu_ly_doc_lap, paths, self.config, self.nam_thieu,
                                   self.quy_trinh)

            limit = 2 * n
            pending = deque(gui(paths) for paths in batches[:limit])
            for i, paths in enumerate(batches):
                pid, pages, lo, df = pending.popleft().result()
                if i + limit < len(batches):
                    pending.append(gui(batches[i + limit]))
                workers[pid] += 1
                source.kiem_tra_tong(totals, pages)
                self.so_dong_tho += lo.so_dong_tho
                # da_gap bao gồm cả bài đã bị loại theo năm, chủ đề hoặc tiêu đề.
                if self.da_gap.isdisjoint(lo.da_gap):
                    self._cong_thong_ke(lo)
                else:
                    # Bỏ cả kết quả lẫn bộ đếm cục bộ. Lọc trùng trước mọi bộ lọc khác.
                    logger.info('lam-sach: xử lý lại lô %d do DOI trùng lô trước', i + 1)
                    raw, pages = source.doc_lo(paths)
                    source.kiem_tra_tong(totals, pages)
                    df = self._xu_ly_lo(raw, ror)
                yield df
        logger.info('lam-sach: số lô theo PID %s', dict(workers))

    def _loc_cac_lo(self, source: NguonCrossrefJson, ror: ChiMucRor | None,
                    out: Path) -> tuple[pd.DataFrame, dict[str, int]]:
        """Chạy _xu_ly_lo trên mọi lô, ghép kết quả, ghi bảng lý do lọc.

        Ngoai le:
            DuLieuRongError: không còn bài. LoiDuAn: tổng giữ + loại khác số dòng thô.
        """
        parts = []
        for i, df in enumerate(self._cac_lo_da_xu_ly(source, ror), start=1):
            if i % 10 == 0:
                logger.info('lam-sach: đã đọc %d bản ghi Crossref', self.so_dong_tho)
            if df is not None:
                parts.append(df)
        if not parts:
            raise DuLieuRongError('Không còn bài sau khi lọc Crossref')
        cleaned = pd.concat(parts, ignore_index=True)
        counts = {'loai_doi_khong_hop_le': self.doi_khong_hop_le,
                  'loai_doi_trung': self.thong_ke['ban_ghi_trung'],
                  'loai_nam_ngoai_pham_vi': self.loai_ngoai_nam,
                  'loai_ngoai_chu_de': self.loai_ngoai_chu_de,
                  'loai_tieu_de_rut_bai': self.loai_rut_bai, 'giu': len(cleaned)}
        # Bất biến: mỗi bản ghi thô hoặc được giữ, hoặc bị loại vì đúng một lý do.
        if sum(counts.values()) != self.so_dong_tho:
            raise LoiDuAn('Tổng số bài giữ lại và bị loại không khớp dữ liệu đầu vào')
        self._ghi_bang_loc(out, counts)
        return cleaned, counts

    def _ghi_bang_loc(self, out: Path, counts: dict[str, int]) -> None:
        """Ghi b_ly_do_loc, b_ly_do_loc_chu_de và (nếu bật chi tiết) danh sách bài rút.

        Danh sách bài rút vẫn có dòng tiêu đề cột khi không có bài nào bị rút.
        """
        if self.chi_tiet:
            columns = ['doi', 'title', 'publication_year']
            removed = pd.concat(self.bai_rut) if self.bai_rut else pd.DataFrame(columns=columns)
            removed.to_csv(out / 'b_loai_tieu_de_rut_bai.csv', index=False)
        reasons = self.ly_do_chu_de
        if not self.config.values.get('loc_chu_de', True):
            reasons['khong_loc_chu_de'] = self.loai_rut_bai + counts['giu']
        for values, name in [(counts, 'b_ly_do_loc'),
                             (dict(reasons.most_common()), 'b_ly_do_loc_chu_de')]:
            pd.Series(values, name='so_bai').rename_axis('ly_do').to_csv(out / f'{name}.csv')

    @staticmethod
    def _kiem_tra_quoc_gia(df: pd.DataFrame, col: str, out: Path) -> None:
        """Ghi tỷ lệ bài chưa rõ quốc gia theo col, để thấy thiếu có dồn vào đâu không."""
        BoTraLoiCauHoi.bang_quoc_gia_thieu(df, col).to_csv(
            out / f'b_quoc_gia_thieu_theo_{col}.csv')

    @staticmethod
    def nam_chua_tai_du(metadata: dict[str, Any], mac_dinh: list[int]) -> list[int]:
        """Các năm Crossref chưa tải hết (not_downloaded > 0) theo metadata lúc tải.

        Tham so:
            metadata: kết quả _doc_metadata.
            mac_dinh: danh sách nam_chua_du_lieu trong cấu hình, dùng khi không có metadata.

        Tra ve:
            Danh sách năm, tăng dần.
        """
        years = metadata.get('crossref_metadata', {}).get('years', {})
        if not years:
            return sorted(mac_dinh)
        return sorted(int(y) for y, v in years.items() if v.get('not_downloaded', 0) > 0)

    @staticmethod
    def _doc_metadata(crossref: Path, external: Path) -> dict[str, Any]:
        """Đọc metadata lúc tải của Crossref, DOAJ, ROR (nếu có tệp)."""
        metadata = {}
        for name in ('crossref_metadata', 'doaj_metadata', 'ror_metadata'):
            folder = crossref / 'external' if name == 'crossref_metadata' else external
            path = folder / f'{name}.json'
            if path.exists():
                metadata[name] = json.loads(path.read_text(encoding='utf-8'))
        return metadata

    def _ghi_nhat_ky(self, cleaned: pd.DataFrame, counts: dict[str, int],
                     stats: dict[str, int]) -> None:
        """Ghi số dòng vào, ra, bị loại và lý do của khâu làm sạch, lọc, ROR."""
        logger.info('lam-sach: vào %d bản ghi Crossref, ra %d bài, loại %d',
                    self.so_dong_tho, len(cleaned), self.so_dong_tho - len(cleaned))
        logger.info('lam-sach: lý do loại: trùng DOI %d, ngoài năm %d, ngoài chủ đề %d, '
                    'tiêu đề rút bài %d, DOI thiếu hoặc sai dạng %d',
                    counts['loai_doi_trung'], counts['loai_nam_ngoai_pham_vi'],
                    counts['loai_ngoai_chu_de'], counts['loai_tieu_de_rut_bai'],
                    counts['loai_doi_khong_hop_le'])
        logger.info('lam-sach: thống kê khuyết tật %s', stats)
        logger.info('lam-sach: %d bài thuộc năm chưa đủ dữ liệu (giữ, đánh cờ nam_chua_du)',
                    int(cleaned.nam_chua_du.sum()))
        logger.info('ror: có quốc gia trước ROR %d, sau ROR %d, sau cùng %d trên %d bài',
                    int(cleaned.has_country_before.sum()),
                    int(cleaned.has_country_after_ror.sum()),
                    int(cleaned.has_country_final.sum()), len(cleaned))

    def chay(self, pdir: Path, bdir: Path) -> dict[str, Any]:
        """Chạy cả giai đoạn lam-sach.

        Tham so:
            pdir: thư mục ghi works, works_enriched, work_country, journal_lookup.
            bdir: thư mục ghi các bảng lý do lọc và kiểm tra quốc gia.
        Tra ve:
            Từ điển số liệu cho tom_tat.json.
        Ngoai le:
            DuLieuRongError: không còn bài; LoiDuAn: số bản ghi lệch metadata hoặc
            ghép DOAJ làm đổi số bài.
        """
        root = self.config.root
        external = self.config.duong_dan('external')
        crossref = nguon_crossref(self.config)
        source = NguonCrossrefJson(crossref / 'raw/crossref_works')
        metadata = self._doc_metadata(crossref, external)
        self.nam_thieu = self.nam_chua_tai_du(metadata, self.nam_thieu)
        logger.info('lam-sach: năm chưa tải đủ theo metadata: %s', self.nam_thieu or 'không có')
        logger.info('lam-sach: %d bước theo thứ tự %s', len(self.quy_trinh),
                    repr(self.quy_trinh))
        ror_path = self.config.duong_dan('ror_zip')
        do_dai = (self.config.values.get('ror') or {}).get('do_dai_ten_toi_thieu')
        ror = ChiMucRor(ror_path, do_dai) if ror_path.exists() else None
        if ror is None:
            logger.warning('lam-sach: không có %s, bỏ qua bổ sung quốc gia bằng ROR',
                           ror_path.name)
        elif len(ror) == 0:
            # Không bỏ qua enrich vì trường place vẫn có thể cung cấp mã nước.
            logger.warning('ror: %s không có ID hợp lệ, vẫn xét place. %s',
                           ror_path.name, repr(ror))
        else:
            logger.info('ror: đã nạp %s từ %s', repr(ror), ror_path.name)
        logger.info('lam-sach: bắt đầu, đọc %s', source.path.relative_to(root).as_posix())

        cleaned, counts = self._loc_cac_lo(source, ror, bdir)
        years = metadata.get('crossref_metadata', {}).get('years', {})
        if years and self.so_dong_tho != sum(v['downloaded'] for v in years.values()):
            raise LoiDuAn('Số bản ghi Crossref không khớp metadata. '
                          'Kiểm tra lại các trang đã tải.')
        stats = dict(self.thong_ke)
        self._ghi_nhat_ky(cleaned, counts, stats)

        self._kiem_tra_quoc_gia(cleaned, 'publication_year', bdir)
        if self.chi_tiet:
            self._kiem_tra_quoc_gia(cleaned, 'journal_title', bdir)
        self._ghep_va_ghi(cleaned, pdir)
        return self._tom_tat(cleaned, counts, metadata, source.path, ror is not None)

    def _ghep_va_ghi(self, cleaned: pd.DataFrame, pdir: Path) -> None:
        """Ghép DOAJ theo ISSN, gắn nhóm quốc gia, kiểm tra một dòng mỗi DOI rồi ghi 4 CSV.

        Ngoai le:
            LoiDuAn: ghép DOAJ làm đổi số bài hoặc lặp DOI.
        """
        doaj = NguonDoajCsv(self.config.duong_dan('doaj_csv')).doc()
        enriched, journals = BoGhepNguon(doaj).ghep(cleaned)
        enriched, wc, _ = BoTraLoiCauHoi(self.config).gan_nhom(enriched)
        if not enriched.doi.is_unique or len(enriched) != len(cleaned):
            raise LoiDuAn('Ghép DOAJ làm thay đổi số bài hoặc lặp DOI')
        logger.info('doaj: vào %d bài, %d tạp chí DOAJ; ra %d bài, trạng thái %s',
                    len(cleaned), len(doaj), len(enriched),
                    enriched.apc_status.value_counts().to_dict())
        for frame, name in ((cleaned, 'works'), (enriched, 'works_enriched'),
                            (wc, 'work_country'), (journals, 'journal_lookup')):
            frame.to_csv(pdir / f'{name}.csv', index=False, chunksize=5000)
        logger.info('lam-sach: ghi works (%d), works_enriched (%d), work_country (%d), '
                    'journal_lookup (%d)', len(cleaned), len(enriched), len(wc), len(journals))

    def _tom_tat(self, cleaned: pd.DataFrame, counts: dict[str, int],
                 metadata: dict[str, Any], crossref_dir: Path,
                 co_ror: bool) -> dict[str, Any]:
        """Số liệu của giai đoạn lam-sach cho tom_tat.json và chi_tiet_chay.json.

        Tra ve:
            Từ điển: nguồn dữ liệu, số dòng thô/sạch, khuyết tật, lý do lọc, độ phủ quốc gia.
        """
        root = self.config.root

        def rel(path: Path) -> str:
            return path.relative_to(root).as_posix()

        nguon = [{'ten': 'Crossref works (truy vấn machine learning)', 'loai': 'json',
                  'duong_dan': rel(crossref_dir)},
                 {'ten': 'DOAJ journals', 'loai': 'csv',
                  'duong_dan': rel(self.config.duong_dan('doaj_csv'))}]
        if co_ror:
            nguon.append({'ten': 'ROR v2.16', 'loai': 'zip',
                          'duong_dan': rel(self.config.duong_dan('ror_zip'))})
        return {'nguon_du_lieu': nguon, 'metadata_nguon': metadata,
                'thu_muc_crossref': rel(crossref_dir),
                'so_dong_tho': self.so_dong_tho, 'so_dong_sach': len(cleaned),
                'thong_ke_lam_sach': dict(self.thong_ke),
                'loai_nam_ngoai_pham_vi': counts['loai_nam_ngoai_pham_vi'],
                'loai_tieu_de_rut_bai': counts['loai_tieu_de_rut_bai'],
                'so_bai_nam_chua_du': int(cleaned.nam_chua_du.sum()),
                'quoc_gia_truoc_ror': int(cleaned.has_country_before.sum()),
                'quoc_gia_sau_ror': int(cleaned.has_country_after_ror.sum()),
                'quoc_gia_sau_cung': int(cleaned.has_country_final.sum()), 'ly_do_loc': counts}


def _xu_ly_doc_lap(paths: list[Path], config: CauHinh, nam_thieu: list[int],
                  quy_trinh: QuyTrinhLamSach) -> tuple[
        int, list[tuple[Path, int]], BoChuanBi, pd.DataFrame | None]:
    """Đọc tại tiến trình con. Dùng đúng hàm làm sạch tuần tự với bộ đếm riêng từng lô."""
    raw, pages = NguonCrossrefJson.doc_lo(paths)
    lo = BoChuanBi(config, quy_trinh)
    lo.nam_thieu = nam_thieu
    lo.so_dong_tho = len(raw)
    df = lo._xu_ly_lo(raw, _ror_lo) if len(raw) else None
    return os.getpid(), pages, lo, df
