"""Vẽ bốn hình chính, không mở cửa sổ tương tác."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .phan_tich import BoTraLoiCauHoi, STATUSES

MAU = {
    'DOAJ_APC_YES': '#D55E00',  # cam đỏ: có phí
    'DOAJ_APC_NO': '#0072B2',  # xanh dương: không phí
    'DOAJ_APC_UNKNOWN': '#A6A6A6',  # xám sáng: không rõ
    'NOT_MATCHED_DOAJ': '#555555',  # xám đậm: không khớp DOAJ
}
NHAN_STATUS = {
    'DOAJ_APC_YES': 'DOAJ: có APC',
    'DOAJ_APC_NO': 'DOAJ: không APC',
    'DOAJ_APC_UNKNOWN': 'DOAJ: APC không rõ',
    'NOT_MATCHED_DOAJ': 'Không khớp DOAJ',
}
NHAN_NHOM = {'top10_any': 'Có quốc gia top 10',
             'rest': 'Các nước còn lại',
             'unknown': 'Không rõ quốc gia'}
NHAN_QT = {True: 'nhiều quốc gia', False: 'một quốc gia'}


def _tai_pyplot() -> tuple[Any, Any]:
    """Nạp matplotlib với backend Agg khi cần vẽ, tránh tác dụng phụ lúc import."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator
    return plt, MaxNLocator


class NguoiVeBieuDo:
    """Tạo bốn hình PNG từ các bảng kết quả đã tính (không tự tính lại)."""

    def __init__(self, dpi: int = 180) -> None:
        self.dpi = dpi

    def _luu(self, fig: Any, duong_dan: Path) -> Path:
        """Lưu hình ra tệp PNG với độ phân giải cấu hình và đóng figure."""
        plt, _ = _tai_pyplot()
        fig.tight_layout()
        fig.savefig(duong_dan, dpi=self.dpi, bbox_inches='tight')
        plt.close(fig)
        return duong_dan

    @staticmethod
    def _cot_chong(ax: Any, nhan_x: Any, ma_tran: dict[str, Any]) -> None:
        """Vẽ biểu đồ cột chồng 100% theo các trạng thái DOAJ/APC."""
        day = np.zeros(len(nhan_x))
        for s in STATUSES:
            v = np.asarray(ma_tran.get(s, np.zeros(len(nhan_x))), dtype=float)
            ax.bar(nhan_x, v, bottom=day, label=NHAN_STATUS[s],
                   color=MAU[s], edgecolor='white', linewidth=.5)
            day += v
        ax.set_ylim(0, 100)
        ax.legend(fontsize=8, loc='upper left', bbox_to_anchor=(1, 1))

    def ve(self, b1: pd.DataFrame, b2: pd.DataFrame, b3: pd.DataFrame,
           b4: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Vẽ và lưu bốn biểu đồ chính (H1–H4) vào thư mục đích.

        Tham so:
            b1: bảng sản lượng theo quốc gia.
            b2: bảng xu hướng DOAJ/APC theo năm.
            b3: bảng cơ cấu DOAJ/APC theo nhóm quốc gia và hợp tác quốc tế.
            b4: bảng phân bố trích dẫn theo năm và trạng thái DOAJ/APC.
            thu_muc_ra: đường dẫn thư mục lưu các tệp PNG.

        Tra ve:
            Danh sách đường dẫn bốn tệp PNG đã xuất.
        """
        plt, MaxNLocator = _tai_pyplot()
        out = Path(thu_muc_ra)
        out.mkdir(parents=True, exist_ok=True)
        paths: list[Path] = []

        # H1: top 10 quốc gia
        fig, ax = plt.subplots(figsize=(10, 6))
        x = b1.head(10).iloc[::-1]
        y = np.arange(len(x))
        ax.barh(y + .18, x['full'], height=.36, label='Full')
        ax.barh(y - .18, x['fractional'], height=.36, label='Fractional')
        ax.set_yticks(y, x['country_name'].tolist())
        ax.set(xlabel='Số bài / trọng số bài',
               title='Top 10 quốc gia (xếp theo full counting): full và fractional')
        for c in ax.containers:
            ax.bar_label(c, fmt='%.1f', padding=2, fontsize=7)
        ax.margins(x=.18)
        ax.legend()
        paths.append(self._luu(fig, out / 'h1_top10_quoc_gia.png'))

        # H2: cơ cấu theo năm
        fig, ax = plt.subplots(figsize=(10, 6))
        self._cot_chong(ax, b2['publication_year'].astype(str),
                        {s: b2[s + '_share'].fillna(0) * 100 for s in STATUSES})
        ax.set(ylabel='% bài', xlabel='Năm xuất bản',
               title='Cơ cấu DOAJ/APC theo năm (snapshot hiện tại)')
        paths.append(self._luu(fig, out / 'h2_xu_huong_oa_2019_2024.png'))

        # H3: theo nhóm quốc gia và hợp tác quốc tế
        fig, ax = plt.subplots(figsize=(10, 6))
        b3 = b3.copy()
        b3['group'] = (b3['country_group'].map(NHAN_NHOM)
                           .fillna(b3['country_group'].astype(str))
                       + ' / '
                       + b3['is_international'].map(NHAN_QT)
                           .fillna('chưa rõ hợp tác'))
        pv = b3.pivot_table(index='group', columns='apc_status',
                            values='share', aggfunc='sum', fill_value=0)
        self._cot_chong(ax, pv.index.tolist(),
                        {s: pv[s] * 100 for s in STATUSES if s in pv})
        ax.tick_params(axis='x', rotation=25)
        ax.set(ylabel='% bài trong nhóm', xlabel='Nhóm quốc gia / hợp tác quốc tế',
               title='Cơ cấu DOAJ/APC theo nhóm quốc gia và hợp tác quốc tế')
        paths.append(self._luu(fig, out / 'h3_co_cau_oa_top10_vs_con_lai.png'))

        # H4: trích dẫn
        fig, ax = plt.subplots(figsize=(10, 6))
        for status, g in b4.groupby('apc_status'):
            g = g.sort_values('publication_year')
            c = MAU.get(status)
            ax.plot(g.publication_year, g['median'], marker='o',
                    label=NHAN_STATUS.get(status, str(status)), color=c)
            ax.fill_between(g.publication_year, g.q1, g.q3, alpha=.12, color=c)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set(xlabel='Năm xuất bản', ylabel='Số trích dẫn',
               title='Trung vị và khoảng Q1–Q3 theo snapshot DOAJ hiện tại')
        ax.legend(fontsize=8, loc='upper left', bbox_to_anchor=(1, 1))
        paths.append(self._luu(fig, out / 'h4_trich_dan_theo_hinh_thuc.png'))

        return paths


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Tính các bảng phân tích từ ``df`` và vẽ bốn biểu đồ vào ``thu_muc_ra``.

    Tham so:
        df: bảng bài báo đã làm sạch và ghép DOAJ.
        thu_muc_ra: đường dẫn thư mục lưu các tệp biểu đồ PNG.

    Tra ve:
        Danh sách đường dẫn các tệp biểu đồ PNG đã tạo.

    Ngoai le:
        ThieuCotError: khi ``df`` thiếu cột bắt buộc.
        DuLieuRongError: khi ``df`` không có bản ghi nào.
    """
    _, _, tables = BoTraLoiCauHoi().tao_bang(df)
    return NguoiVeBieuDo().ve(*tables, thu_muc_ra)