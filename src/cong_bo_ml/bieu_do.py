"""Vẽ bốn hình H1-H4 ra tệp PNG, không mở cửa sổ."""
from pathlib import Path
import matplotlib
import pandas as pd
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
from .phan_tich import SO_NUOC_DAN_DAU, STATUSES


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

NHAN_NHOM = {'rest': 'Các nước còn lại', 'unknown': 'Không rõ quốc gia'}
NHAN_QT = {True: 'nhiều quốc gia', False: 'một quốc gia'}


DPI_MAC_DINH = 180  # dùng khi không truyền dpi (cau_hinh.yaml: plot.dpi)


class NguoiVeBieuDo:
    """Tạo hình từ các bảng đã tính (không tự tính lại)."""

    def __init__(self, dpi: int = DPI_MAC_DINH,
                 so_nuoc_dan_dau: int = SO_NUOC_DAN_DAU) -> None:
        """Ghi nhớ độ phân giải ảnh và ngưỡng xếp hạng dùng khi phân tích.

        Tham so:
            dpi: số điểm ảnh mỗi inch của tệp PNG.
            so_nuoc_dan_dau: số nước lấy từ đầu bảng B1 cho H1 và nhãn H3.
        """
        self.dpi = int(dpi)
        self.so_nuoc_dan_dau = so_nuoc_dan_dau

    def _luu(self, fig, duong_dan):
        """Lưu hình vào duong_dan với self.dpi rồi đóng hình để giải phóng bộ nhớ."""
        fig.tight_layout()
        fig.savefig(duong_dan, dpi=self.dpi, bbox_inches='tight')
        plt.close(fig)
        return duong_dan

    @staticmethod
    def _cot_chong(ax, nhan_x, ma_tran):
        """ma_tran: dict status -> mảng % theo từng cột."""
        day = np.zeros(len(nhan_x))
        for s in STATUSES:
            v = np.asarray(ma_tran.get(s, np.zeros(len(nhan_x))), dtype=float)
            ax.bar(nhan_x, v, bottom=day, label=NHAN_STATUS[s],
                   color=MAU[s], edgecolor='white', linewidth=.5)
            day += v
        ax.set_ylim(0, 100)
        ax.legend(fontsize=8, loc='upper left', bbox_to_anchor=(1, 1))

    def ve(self, b1: pd.DataFrame, b2: pd.DataFrame, b3: pd.DataFrame, b4: pd.DataFrame,
           thu_muc_ra: str | Path) -> list[Path]:
        """Vẽ H1 (nước dẫn đầu), H2 (OA theo năm), H3 (OA theo nhóm nước), H4 (trích dẫn).

        Tham so:
            b1, b2, b3, b4: bốn bảng kết quả từ BoTraLoiCauHoi.
            thu_muc_ra: thư mục ghi PNG; tự tạo nếu chưa có.

        Tra ve:
            Đường dẫn bốn tệp PNG theo thứ tự H1-H4.
        """
        out = Path(thu_muc_ra)
        out.mkdir(parents=True, exist_ok=True)
        paths = []

        # B1 đã xếp theo số bài giảm dần và mã quốc gia khi đồng hạng.
        n = self.so_nuoc_dan_dau
        x = b1.head(n).iloc[::-1]
        fig, ax = plt.subplots(figsize=(10, max(6, len(x) * .5)))
        y = np.arange(len(x))
        ax.barh(y + .18, x['full'], height=.36, label='Full')
        ax.barh(y - .18, x['fractional'], height=.36, label='Fractional')
        ax.set_yticks(y, x['country_name'].tolist())
        ax.set(xlabel='Số bài / trọng số bài',
               title=f'Top {len(x)} quốc gia (xếp theo full counting): full và fractional'
               if len(x) else 'Chưa xác định được quốc gia')
        for c in ax.containers:
            ax.bar_label(c, fmt='%.1f', padding=2, fontsize=7)
        ax.margins(x=.18)
        ax.legend()
        paths.append(self._luu(fig, out / f'h1_top{n}_quoc_gia.png'))

        # H2: cơ cấu theo năm
        fig, ax = plt.subplots(figsize=(10, 6))
        self._cot_chong(ax, b2['publication_year'].astype(str),
                        {s: b2[s + '_share'].fillna(0) * 100 for s in STATUSES})
        ax.set(ylabel='% bài', xlabel='Năm xuất bản',
               title='Cơ cấu DOAJ/APC theo năm (snapshot hiện tại)')
        years = b2['publication_year'].dropna()
        period = f'_{int(years.min())}_{int(years.max())}' if len(years) else ''
        paths.append(self._luu(fig, out / f'h2_xu_huong_oa{period}.png'))

        # H3: theo nhóm quốc gia và hợp tác quốc tế
        fig, ax = plt.subplots(figsize=(10, 6))
        b3 = b3.copy()
        # Giữ khóa top10_any trong CSV để tương thích với lược đồ đã công bố.
        labels = {**NHAN_NHOM, 'top10_any': f'Có quốc gia top {n}'}
        b3['group'] = (b3['country_group'].map(labels)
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
        paths.append(self._luu(fig, out / f'h3_co_cau_oa_top{n}_vs_con_lai.png'))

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
