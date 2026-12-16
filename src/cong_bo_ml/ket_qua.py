"""Giai đoạn phan-tich và bieu-do: đọc bảng đã lưu trong data/processed, không đọc lại JSON."""
import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .bieu_do import NguoiVeBieuDo
from .lop_co_so import LoiDuAn
from .nhay_cam import nhay_cam, ve_nhay_cam
from .phan_tich import BoTraLoiCauHoi

logger = logging.getLogger(__name__)

BANG = ('b1_san_luong_quoc_gia', 'b2_xu_huong_oa_theo_nam',
        'b3_co_cau_oa_theo_nhom_quoc_gia', 'b4_trich_dan_theo_hinh_thuc')
COT_CHUNG = ['doi', 'publication_year', 'citation_count', 'country_group', 'num_countries',
             'is_international', 'apc_status']
GHI_CHU_CO_MAU = ['Mỗi DOI có quốc gia tính một lần trong cỡ mẫu.',
                  'Tất cả DOI theo năm.', 'Bao gồm nhóm chưa rõ quốc gia.',
                  'Chỉ tính DOI có số trích dẫn.']


class BoKetQua:
    """Tính bảng trả lời câu hỏi, kiểm tra bất biến và vẽ hình từ dữ liệu đã chuẩn bị."""

    def __init__(self, config: Any, summary: dict[str, Any]) -> None:
        """Nhận cấu hình và từ điển tóm tắt dùng chung với Pipeline (ghi kết quả vào đó)."""
        self.config = config
        self.summary = summary
        self.bo = BoTraLoiCauHoi(config)

    def doc_bai(self, pdir: Path, columns: list[str]) -> pd.DataFrame:
        """Đọc works_enriched.csv với các cột cần, kiểm tra DOI và số bài.

        Tham so:
            pdir: thư mục data/processed.
            columns: các cột cần thêm ngoài COT_CHUNG.

        Tra ve:
            Bảng bài, mỗi DOI một dòng.

        Ngoai le:
            LoiDuAn: bảng rỗng, thiếu hoặc trùng DOI, số bài khác tom_tat.json.
        """
        df = pd.read_csv(pdir / 'works_enriched.csv', usecols=COT_CHUNG + columns,
                         keep_default_na=False, na_values=[''],
                         dtype={'is_international': 'boolean'})
        if df.empty or df.doi.isna().any() or not df.doi.is_unique:
            raise LoiDuAn('works_enriched.csv rỗng, thiếu DOI hoặc có DOI trùng (cột doi)')
        if len(df) != self.summary.get('so_dong_sach', len(df)):
            raise LoiDuAn('Số bài trong works_enriched.csv khác tom_tat.json. '
                          'Hãy chạy lại lam-sach.')
        return df

    @staticmethod
    def kiem_tra(df: pd.DataFrame, wc: pd.DataFrame, tables: list[pd.DataFrame]) -> None:
        """Kiểm tra bất biến: cặp (DOI, nước) không trùng, trọng số mỗi DOI cộng bằng 1,
        cỡ mẫu các bảng khớp dữ liệu.

        Ngoai le:
            LoiDuAn: bất biến nào sai thì báo kèm tên bảng.
        """
        b1, b2, b3, b4 = tables
        known = df.num_countries.notna()
        if wc.duplicated(['doi', 'country_code']).any():
            raise LoiDuAn('work_country.csv: trùng cặp (doi, country_code)')
        weights = wc.groupby('doi').fractional.sum()
        by_doi = df.set_index('doi')
        if not wc.publication_year.eq(wc.doi.map(by_doi.publication_year)).all():
            raise LoiDuAn('Cột publication_year trong work_country không khớp works_enriched')
        if not wc.groupby('doi').size().eq(by_doi.num_countries.dropna()).all():
            raise LoiDuAn('Số quốc gia theo DOI không khớp cột num_countries')
        if (len(weights) != known.sum() or not df.doi[known].isin(weights.index).all()
                or not np.allclose(weights, 1) or b1.full.sum() != len(wc)):
            raise LoiDuAn('Bảng quốc gia không khớp DOI hoặc tổng trọng số khác 1')
        if (b2.total.sum() != len(df) or b3.n.sum() != len(df)
                or b4.n.sum() != df.citation_count.notna().sum()
                or (b2.known_collaboration + b2.collaboration_unknown).ne(b2.total).any()):
            raise LoiDuAn('Cỡ mẫu các bảng b2, b3, b4 không khớp dữ liệu đã xử lý')

    def bang_co_mau(self, df: pd.DataFrame, wc: pd.DataFrame, tables: list[pd.DataFrame],
                    sensitivity: pd.DataFrame) -> pd.DataFrame:
        """Bảng cỡ mẫu của từng bảng kết quả và của hai tập trong phân tích độ nhạy.

        Tra ve:
            Bảng (bang, so_doi, so_dong_nhom, ghi_chu).
        """
        counts = [wc.doi.nunique(), len(df), len(df), df.citation_count.notna().sum()]
        rows = [(name, count, len(table), note)
                for name, table, count, note in zip(BANG, tables, counts, GHI_CHU_CO_MAU)]
        for label in ('tap_chi_nam_day_du', 'tap_chi_co_dinh'):
            name = 'panel_co_dinh' if label == 'tap_chi_co_dinh' else label
            n = sensitivity.loc[sensitivity.tap.eq(label), 'so_doi'].sum()
            rows.append((f'nhay_cam_{name}', n, None, 'Xem mẫu số theo từng năm.'))
        model = self.config.values.get('model') or {}
        for split in (('train', 'test') if model.get('bat') else ()):
            years = model[split + '_years']
            n = (df.publication_year.isin(years) & df.citation_count.notna()).sum()
            note = 'Có số trích dẫn, năm ' + ', '.join(map(str, years))
            rows.append(('ML_' + split, n, None, note))
        table = pd.DataFrame(rows, columns=['bang', 'so_doi', 'so_dong_nhom', 'ghi_chu'])
        table['so_dong_nhom'] = table.so_dong_nhom.astype('Int64')
        return table

    def phan_tich(self, pdir: Path, out: Path) -> None:
        """Giai đoạn phan-tich: ghi b1-b4, bảng độ nhạy, cỡ mẫu, APC; cập nhật summary."""
        cfg = self.config.values
        columns = ['country_codes', 'journal_title', 'affiliation_tat_ca_tac_gia',
                   'apc_amount_raw']
        model_enabled = bool((cfg.get('model') or {}).get('bat', False))
        if model_enabled:
            columns += ['author_count', 'reference_count']
        df = self.doc_bai(pdir, columns)
        wc = pd.read_csv(pdir / 'work_country.csv')
        logger.info('phan-tich: bắt đầu, vào %d bài, %d dòng (bài × quốc gia)', len(df), len(wc))
        b1, top = self.bo.bang_quoc_gia(wc)
        tables = self.bo.tong_hop_bang(df, b1)
        self.kiem_tra(df, wc, tables)
        sensitivity, _, panel = nhay_cam(df, wc, self.config, out, top=top)
        self._ghi_nhat_ky_bang(df, tables)
        for name, table in zip(BANG, tables):
            table.to_csv(out / f'{name}.csv', index=False)
        self.bang_co_mau(df, wc, tables, sensitivity).to_csv(out / 'b_co_mau.csv', index=False)
        self.bo.bang_apc_theo_don_vi(df).to_csv(out / 'b_apc_theo_don_vi.csv', index=False)
        if cfg.get('xuat_bang_chi_tiet', False):
            self.bo.bang_hang_theo_nam(wc).to_csv(
                out / 'b_nhay_cam_top10_tung_nam.csv', index=False)
        self.summary['ket_qua'] = self.bo.tra_loi(df, b1)
        rel = self.config.duong_dan('bang').relative_to(self.config.root).as_posix()
        self.summary['bang'] = [f'{rel}/{name}.csv' for name in BANG]
        self.summary['nhay_cam_affiliation'] = {
            'cau_hinh': cfg['phan_tich_nhay_cam'],
            'so_tap_chi_panel_co_dinh': len(panel), 'tap_chi_panel_co_dinh': panel,
            'mau_so_theo_nam': json.loads(
                sensitivity.to_json(orient='records', double_precision=15))}
        self.summary['hinh'] = []
        self.summary.pop('mo_hinh', None)
        if model_enabled:
            self.mo_hinh(df, out)
        logger.info('phan-tich: ra %d bảng chính (%s) và bảng phụ',
                    len(BANG), ', '.join(f'{n} {len(t)} dòng' for n, t in zip(BANG, tables)))

    def mo_hinh(self, df: pd.DataFrame, out: Path) -> None:
        """Phần mở rộng tùy chọn (model.bat: true): chạy MoHinhDuBao, ghi tóm tắt vào
        summary['mo_hinh'] (nằm trong chi_tiet_chay.json, không vào tom_tat.json)."""
        from .mo_hinh import MoHinhDuBao
        logger.info('mo-hinh: bắt đầu, vào %d bài', len(df))
        scores = MoHinhDuBao(self.config).chay(df, out)
        train_n, test_n = int(scores.train_n.iloc[0]), int(scores.test_n.iloc[0])
        logger.info('mo-hinh: ra %d kết quả, loại %d bài thiếu trích dẫn hoặc ngoài kỳ',
                    len(scores), len(df) - train_n - test_n)
        self.summary['mo_hinh'] = {'cau_hinh': self.config.values['model'],
                                   'train_n': train_n, 'test_n': test_n}

    @staticmethod
    def _ghi_nhat_ky_bang(df: pd.DataFrame, tables: list[pd.DataFrame]) -> None:
        """Ghi vào nhật ký số DOI vào, dùng, bị loại (kèm lý do) và số dòng ra của b1-b4."""
        counts = (int(df.num_countries.notna().sum()), len(df), len(df),
                  int(df.citation_count.notna().sum()))
        reasons = ('thiếu quốc gia', 'giữ mọi nhóm DOAJ', 'giữ cả nhóm chưa rõ',
                   'thiếu số trích dẫn')
        for name, table, n, reason in zip(BANG, tables, counts, reasons):
            logger.info('phan-tich %s: vào %d DOI, dùng %d, ra %d dòng, loại %d (%s)',
                        name, len(df), n, len(table), len(df) - n, reason)

    def bieu_do(self, bdir: Path, out: Path) -> None:
        """Giai đoạn bieu-do: vẽ H1-H4 từ b1-b4 và H5 độ nhạy; ghi tên hình vào summary."""
        tables = [pd.read_csv(bdir / f'{name}.csv') for name in BANG]
        trends = pd.read_csv(bdir / 'b_nhay_cam_affiliation_quoc_gia.csv')
        for name, table in zip((*BANG, 'b_nhay_cam_affiliation_quoc_gia'), [*tables, trends]):
            logger.info('bieu-do: vào %s (%d dòng)', name, len(table))
        dpi = self.config.values['plot']['dpi']
        paths = NguoiVeBieuDo(dpi).ve(*tables, out)
        extra = out / 'h5_nhay_cam_affiliation.png'
        ve_nhay_cam(trends, extra, dpi)
        rel = self.config.duong_dan('hinh').relative_to(self.config.root).as_posix()
        self.summary['hinh'] = [f'{rel}/{p.name}' for p in [*paths, extra]]
        logger.info('bieu-do: ra %d hình: %s', len(self.summary['hinh']),
                    ', '.join(self.summary['hinh']))
