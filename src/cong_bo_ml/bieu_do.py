"""Vẽ bốn biểu đồ từ các bảng đã tính sẵn."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import yaml

from .phan_tich import STATUSES

# tên hiển thị và màu của từng nhóm
NHAN = {
    'DOAJ_APC_YES': 'Có APC',
    'DOAJ_APC_NO': 'Không APC',
    'DOAJ_APC_UNKNOWN': 'APC không rõ',
    'NOT_MATCHED_DOAJ': 'Không khớp DOAJ',
}
MAU = {
    'DOAJ_APC_YES': '#1f4e79',
    'DOAJ_APC_NO': '#6fa8dc',
    'DOAJ_APC_UNKNOWN': '#d9d9d9',
    'NOT_MATCHED_DOAJ': '#8c8c8c',
}
NHOM = {'top10_any': 'Top 10', 'rest': 'Nước khác', 'unknown': 'Không rõ'}
HOP_TAC = {True: 'có hợp tác QT', False: 'không hợp tác QT'}


class NguoiVeBieuDo:
    def __init__(self, cau_hinh):
        # nhận dict hoặc đường dẫn file YAML
        if not isinstance(cau_hinh, dict):
            with open(cau_hinh, encoding='utf-8') as f:
                cau_hinh = yaml.safe_load(f)
        self.dpi = cau_hinh['plot']['dpi']
        self.nam = cau_hinh['nam']

    def luu(self, duong_dan):
        plt.tight_layout()
        plt.savefig(duong_dan, dpi=self.dpi)
        plt.close()
        return duong_dan

    def ve_cot_chong(self, bang, tieu_de, duong_dan):
        # bang: mỗi dòng là một cột, mỗi cột là một status (tỉ lệ 0-1)
        mau = [MAU[s] for s in bang.columns]
        ax = (bang * 100).rename(columns=NHAN).plot(
            kind='bar', stacked=True, color=mau, figsize=(10, 6))
        ax.set_title(tieu_de)
        ax.set_xlabel('')
        ax.set_ylabel('% bài')
        ax.tick_params(axis='x', rotation=0)
        ax.legend(loc='upper left', bbox_to_anchor=(1, 1))
        return self.luu(duong_dan)

    def ve_top10(self, b1, duong_dan):
        bang = b1.head(10).set_index('country_name')[['full', 'fractional']]
        bang.columns = ['Full', 'Fractional']
        ax = bang.iloc[::-1].plot(
            kind='barh', color=['#1f4e79', '#8c8c8c'], figsize=(10, 6))
        ax.set_title('Top 10 quốc gia theo số bài')
        ax.set_xlabel('Số bài')
        ax.set_ylabel('')
        return self.luu(duong_dan)

    def ve_theo_nam(self, b2, duong_dan):
        bang = b2[b2['publication_year'].isin(self.nam)]
        bang = bang.set_index('publication_year').sort_index()
        bang = bang[[s + '_share' for s in STATUSES]].fillna(0)
        bang.columns = list(STATUSES)
        return self.ve_cot_chong(bang, 'Cơ cấu DOAJ/APC theo năm', duong_dan)

    def ve_theo_nhom(self, b3, duong_dan):
        b3 = b3.copy()
        nhom = b3['country_group'].map(NHOM).fillna(
            b3['country_group'].astype(str))
        hop_tac = b3['is_international'].map(HOP_TAC).fillna('chưa rõ hợp tác')
        b3['nhom'] = nhom + '\n' + hop_tac
        bang = b3.pivot_table(index='nhom', columns='apc_status',
                              values='share', aggfunc='sum', fill_value=0)
        bang = bang[[s for s in STATUSES if s in bang.columns]]
        return self.ve_cot_chong(
            bang, 'Cơ cấu DOAJ/APC theo nhóm quốc gia', duong_dan)

    def ve_trich_dan(self, b4, duong_dan):
        b4 = b4[b4['publication_year'].isin(self.nam)]
        bang = b4.pivot(index='publication_year', columns='apc_status',
                        values='median')
        mau = [MAU[s] for s in bang.columns]
        ax = bang.rename(columns=NHAN).plot(
            marker='o', color=mau, figsize=(10, 6))
        ax.set_title('Trung vị số trích dẫn theo năm')
        ax.set_xlabel('Năm xuất bản')
        ax.set_ylabel('Số trích dẫn')
        ax.set_xticks(self.nam)
        ax.legend(title='')
        return self.luu(duong_dan)

    def ve(self, b1, b2, b3, b4, thu_muc_ra):
        out = Path(thu_muc_ra)
        out.mkdir(parents=True, exist_ok=True)
        ten_h2 = f'h2_xu_huong_oa_{min(self.nam)}_{max(self.nam)}.png'
        return [
            self.ve_top10(b1, out / 'h1_top10_quoc_gia.png'),
            self.ve_theo_nam(b2, out / ten_h2),
            self.ve_theo_nhom(b3, out / 'h3_co_cau_oa_top10_vs_con_lai.png'),
            self.ve_trich_dan(b4, out / 'h4_trich_dan_theo_hinh_thuc.png'),
        ]