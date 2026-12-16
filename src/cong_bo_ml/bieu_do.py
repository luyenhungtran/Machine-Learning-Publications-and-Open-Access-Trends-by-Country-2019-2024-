"""Vẽ bốn hình H1-H4 ra tệp PNG, không mở cửa sổ."""
from pathlib import Path
import matplotlib
import pandas as pd
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
from .phan_tich import STATUSES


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


DPI_MAC_DINH = 180  # dùng khi không truyền dpi (cau_hinh.yaml: plot.dpi)


class NguoiVeBieuDo:
    """Tạo hình từ các bảng đã tính (không tự tính lại)."""

    def __init__(self, dpi: int = DPI_MAC_DINH) -> None:
        """Ghi nhớ độ phân giải ảnh (đề yêu cầu từ 150 dpi).

        Tham so:
            dpi: số điểm ảnh mỗi inch của tệp PNG.
        """
        self.dpi = int(dpi)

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
        """Vẽ H1 (top 10 nước), H2 (OA theo năm), H3 (OA theo nhóm nước), H4 (trích dẫn).

        Tham so:
            b1, b2, b3, b4: bốn bảng kết quả từ BoTraLoiCauHoi.
            thu_muc_ra: thư mục ghi PNG; tự tạo nếu chưa có.

        Tra ve:
            Đường dẫn bốn tệp PNG theo thứ tự H1-H4.
        """
        out = Path(thu_muc_ra)
        out.mkdir(parents=True, exist_ok=True)
        paths = []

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

        # H3: tỷ lệ bài thuộc tạp chí DOAJ có APC theo nhóm quốc gia và hợp tác quốc tế.
        # Chỉ vẽ một tỷ lệ để so sánh trực tiếp; cột màu theo nhóm, nhóm cột theo hợp tác.
        fig, ax = plt.subplots(figsize=(10, 6))
        co_apc = b3[b3['apc_status'] == 'DOAJ_APC_YES']
        cum = [('Một quốc gia', 'False'), ('Hợp tác quốc tế', 'True'), ('Chưa rõ quốc gia', 'nan')]
        nhom_ve = [('top10_any', '#373737', 'Có ít nhất một nước top 10'),
                   ('rest', MAU['DOAJ_APC_YES'], 'Chỉ có nước ngoài top 10'),
                   ('unknown', MAU['DOAJ_APC_UNKNOWN'], 'Chưa xác định quốc gia')]
        rong = .36
        da_ghi_nhan = set()
        for i, (_, qt) in enumerate(cum):
            qt_dong = co_apc['is_international'].map(lambda v: 'nan' if pd.isna(v) else str(v))
            o = co_apc[qt_dong == qt]
            nhom_co = [g for g in nhom_ve if g[0] in set(o['country_group'])]
            for j, (nhom, mau, nhan) in enumerate(nhom_co):
                r = o[o['country_group'] == nhom].iloc[0]
                v = r['n'] / r['group_total'] * 100
                x = i + (j - (len(nhom_co) - 1) / 2) * rong
                ax.bar(x, v, rong * .92, color=mau, zorder=3,
                       label=None if nhan in da_ghi_nhan else nhan)
                da_ghi_nhan.add(nhan)
                ax.text(x, v + 1, f'{v:.1f}%'.replace('.', ','), ha='center', va='bottom',
                        fontsize=11, fontweight='bold', color=mau)
                ax.text(x, 1, f'n = {int(r["group_total"]):,}'.replace(',', '.'),
                        ha='center', va='bottom', fontsize=7, color='white', zorder=4)
        ax.set_xticks(range(len(cum)), [c[0] for c in cum])
        ax.set_ylim(0, 70)
        ax.yaxis.set_major_formatter(lambda y, _: f'{y:.0f}%')
        ax.grid(axis='y', color='#d9d9d9', zorder=0)
        ax.spines[['top', 'right']].set_visible(False)
        ax.set(ylabel='% bài thuộc tạp chí DOAJ có thu APC',
               xlabel='Số quốc gia của bài (theo affiliation)',
               title='Tỷ lệ bài ở tạp chí DOAJ có APC theo nhóm quốc gia và hợp tác quốc tế')
        ax.legend(fontsize=9, loc='upper left', frameon=False)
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