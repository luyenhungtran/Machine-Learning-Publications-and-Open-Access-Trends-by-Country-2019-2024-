"""Tạo README và bảng cỡ mẫu từ kết quả thực đã chạy."""
from pathlib import Path
import json
import pandas as pd

R = Path(__file__).resolve().parent
D = R / 'ket_qua/bang'
s = json.loads((R/'ket_qua/tom_tat.json').read_text(encoding='utf-8'))
x = pd.read_csv(R/'data/processed/works_enriched.csv')
b1 = pd.read_csv(D/'b1_san_luong_quoc_gia.csv')
b2 = pd.read_csv(D/'b2_xu_huong_oa_theo_nam.csv')
b3 = pd.read_csv(D/'b3_co_cau_oa_theo_nhom_quoc_gia.csv')
b4 = pd.read_csv(D/'b4_trich_dan_theo_hinh_thuc.csv')
m = pd.read_csv(D/'b_ket_qua_mo_hinh.csv')
years = pd.read_csv(D/'b_quoc_gia_thieu_theo_publication_year.csv').set_index('publication_year')
journals = pd.read_csv(D/'b_quoc_gia_thieu_theo_journal_title.csv')
n = len(x)
counts = x.apc_status.value_counts().to_dict()
sensitivity = pd.read_csv(D/'b_nhay_cam_affiliation_mau_so.csv')
trends = pd.read_csv(D/'b_nhay_cam_affiliation_quoc_gia.csv')
panel_n = s['nhay_cam_affiliation']['so_tap_chi_panel_co_dinh']
missing_years = sensitivity.query("tap=='tap_chi_nam_day_du' and so_doi==0").nam.tolist()
china = trends[trends.country_code.eq('CHN')].set_index(['tap', 'nam'])
def trend_text(group):
    first, last = china.loc[(group, 2022)], china.loc[(group, 2024)]
    if pd.isna(first.fractional_share) or pd.isna(last.fractional_share):
        return 'không đủ mẫu'
    return (f'{first.fractional_share:.1%} → {last.fractional_share:.1%} '
            f'(DOI biết nước {int(first.so_doi_biet_quoc_gia):,} → '
            f'{int(last.so_doi_biet_quoc_gia):,})')

model = m.query("variant=='A' and model=='logistic'").iloc[0]
modelb = m.query("variant=='B' and model=='logistic'").iloc[0]
size = pd.DataFrame([
 {'bang':'b1_san_luong_quoc_gia','so_doi':int(x.num_countries.notna().sum()),'so_dong_nhom':len(b1),'ghi_chu':'Full counting có thể cộng nhiều lượt trên một DOI; nhóm dưới 30 cờ duoi_30.'},
 {'bang':'b2_xu_huong_oa_theo_nam','so_doi':int(b2.total.sum()),'so_dong_nhom':len(b2),'ghi_chu':'6 năm, cờ dưới 30 cho từng nhãn.'},
 {'bang':'b3_co_cau_oa_theo_nhom_quoc_gia','so_doi':int(b3.n.sum()),'so_dong_nhom':len(b3),'ghi_chu':f'{int((b3.n<30).sum())} ô hiện diện dưới 30; ô không xuất hiện là 0.'},
 {'bang':'b4_trich_dan_theo_hinh_thuc','so_doi':int(b4.n.sum()),'so_dong_nhom':len(b4),'ghi_chu':f'{int((b4.n<30).sum())} ô hiện diện dưới 30; nhóm không xuất hiện là 0.'},
 {'bang':'nhay_cam_tap_chi_nam_day_du','so_doi':int(sensitivity.query("tap=='tap_chi_nam_day_du'").so_doi.sum()),'so_dong_nhom':None,'ghi_chu':'Các cặp tạp chí–năm đạt ngưỡng, xem mẫu số từng năm'},
 {'bang':'nhay_cam_panel_co_dinh','so_doi':int(sensitivity.query("tap=='tap_chi_co_dinh'").so_doi.sum()),'so_dong_nhom':None,'ghi_chu':'Các tạp chí cố định 2022–2024, xem mẫu số từng năm'},
 {'bang':'ML_train','so_doi':int(model.train_n),'so_dong_nhom':None,'ghi_chu':'2019–2022, mỗi DOI một quan sát'},
 {'bang':'ML_test','so_doi':int(model.test_n),'so_dong_nhom':None,'ghi_chu':f"2023–2024; dương {int(model.fn+model.tp)}, âm {int(model.tn+model.fp)}"},
])
size.to_csv(D/'b_co_mau.csv',index=False)
yearlines='\n'.join(f"| {y} | {v['total_results']:,} | {v['downloaded']:,} | {v['not_downloaded']:,} |" for y,v in s['nguon_du_lieu']['crossref_metadata']['years'].items())
readme = f'''# MTH10605 — Nhóm 08, lớp 24TTH

## Cau hoi phan tich

Trong mẫu kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024,
quốc gia, hợp tác và trích dẫn phân bố thế nào theo nhóm DOAJ/APC?

## Nguon du lieu

Crossref query `machine learning`, journal-article, trần 10.000/năm, 1.000/trang.
Cursor chạy trên thứ tự ưu tiên theo query: không phải mẫu ngẫu nhiên hay đại diện. DOAJ
là snapshot hiện tại; ROR snapshot {s['nguon_du_lieu']['ror_metadata']['version']},
DOI {s['nguon_du_lieu']['ror_metadata']['doi']}, nguồn Zenodo chính thức, kiểm MD5 và SHA-256.
Crossref bắt đầu {s['nguon_du_lieu']['crossref_metadata']['utc']}; DOAJ tải
{s['nguon_du_lieu']['doaj_metadata']['utc']} UTC, {s['nguon_du_lieu']['doaj_metadata']['rows']:,} dòng.

| Năm | total-results | Đã tải | Chưa tải |
|---|---:|---:|---:|
{yearlines}

Mức bao phủ thay đổi theo năm do áp dụng cùng một trần tải. Tổng kết quả API tính trước
khi chuẩn hóa năm xuất bản và loại bản ghi theo tiêu đề rút bài. Metadata, checksum,
tham số và trang nguồn gốc nằm trong `data`.

## Cach chay

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python chay.py --giai-doan nap
pytest -q
python chay.py --giai-doan tat-ca
python tao_bao_cao.py
python tao_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
jupyter lab notebooks
```

Windows PowerShell: `py -m venv .venv`, `.venv\\Scripts\\Activate.ps1`, sau đó chạy
các lệnh từ `pip install` ở trên; thay wildcard notebook nếu shell không mở rộng.
Có thể bỏ `nap` để dùng nguyên snapshot trong gói. `nap` cần Internet; đặt biến môi trường
`CROSSREF_MAILTO` để dùng polite pool, nếu không dùng public pool. ROR cache được giữ theo
phiên bản; DOAJ được tải lại. Resume Crossref khi có trang chưa đủ trần sẽ đi lại các trang
cũ để lấy cursor mới và đối chiếu thứ tự DOI; nếu nguồn đổi thứ tự, chương trình dừng và
cần giữ cache cũ, bắt đầu snapshot mới. Không đổi `rows` hoặc query trên cache hiện có.
`tat-ca` chạy offline. Sau dữ liệu mới, cần kiểm tra và cập nhật lại mẫu đánh giá thủ công:
script không tự gán nhãn mẫu mới.

## Cau truc thu muc

`data/raw/crossref_works` là snapshot mới; `crossref_works_truoc` là snapshot 1.000/năm
trước đó; `data/external` chứa DOAJ, ROR và metadata; `data/processed` là bảng phân tích;
`src`, `tests`, `notebooks`, `ket_qua`, `tai_lieu` chứa mã, mẫu thực, notebook đã chạy,
bảng/hình và từ điển. `b_co_mau.csv` nêu mẫu số từng bảng, cột `duoi_30` đánh dấu ô nhỏ.

## Danh sach lop

NguonDuLieu, NguonCrossrefJson, NguonDoajCsv, KhachApiCrossref, ChiMucRor;
BuocLamSach, BuocBoTrung, BuocChuanKieu, BuocXuLyThieu, BuocChuanDanhMuc,
QuyTrinhLamSach; CauHinh, BoGhepNguon, BoTongHop, BoTraLoiCauHoi, NguoiVeBieuDo,
MoHinhDuBao. Ngoại lệ trong `lop_co_so.py`.

## Quyet dinh lam sach du lieu

Sau truy vấn Crossref, đã bỏ bước lọc từ khóa lần hai. Trong {s['so_dong_tho']:,} bản đã tải,
loại {s['loai_nam_ngoai_pham_vi']:,} bản ngoài giai đoạn theo năm chuẩn hóa và
{s['loai_tieu_de_rut_bai']:,} bản khớp quy tắc nhận diện rút bài theo tiêu đề.
Quy tắc theo tiêu đề có thể bỏ sót các bài bị rút. Đánh giá bộ lọc từ khóa trước đây
được ghi trong [bảng kiểm tra 100 DOI](ket_qua/bang/danh_gia_mau_loc.md).

Quốc gia nhận từ thành phần cuối tên affiliation, sau đó ROR ID hoặc tên chính thức
khớp chính xác, đơn nghĩa theo nước, sau đó trường `place` nếu có; không suy từ tên tác giả.
ROR là snapshot hiện tại, không chứng minh địa điểm lịch sử; mã vùng thiếu hoặc nhầm vẫn
có thể xảy ra. DOI duy nhất; ISSN cần checksum, ghép mơ hồ không gán. Snapshot DOAJ không
xác lập trạng thái thời điểm xuất bản; không ghép không đồng nghĩa đóng, không APC không
chứng minh Diamond OA, APC không phải khoản thanh toán. Ngưỡng citation >= phân vị 80%
trong từng năm có thể cho nhiều hơn 20% khi đồng hạng. Cỡ mẫu <30 không đủ để so sánh.

## Ket qua chinh

- Tập cuối **{n:,}** DOI. Xác định nước: trước **{s['quoc_gia_truoc_ror']:,}**
  ({s['quoc_gia_truoc_ror']/n:.1%}), sau ROR **{s['quoc_gia_sau_ror']:,}**
  ({s['quoc_gia_sau_ror']/n:.1%}), cộng `place` **{s['quoc_gia_sau_cung']:,}**
  ({s['quoc_gia_sau_cung']/n:.1%}). Thiếu năm 2019 {years.loc[2019,'ty_le_khong_ro']:.1%},
  năm 2024 {years.loc[2024,'ty_le_khong_ro']:.1%}; so sánh nước theo năm bị thiên lệch.
- Snapshot DOAJ: có APC **{counts.get('DOAJ_APC_YES',0):,}**, không APC
  **{counts.get('DOAJ_APC_NO',0):,}**, chưa rõ **{counts.get('DOAJ_APC_UNKNOWN',0):,}**,
  không ghép **{counts.get('NOT_MATCHED_DOAJ',0):,}**. b3 có {int((b3.n<30).sum())}
  nhóm quan sát n<30; b4 có {int((b4.n<30).sum())} nhóm quan sát n<30; nhóm bằng 0 không so sánh.
- Độ nhạy chọn cặp tạp chí–năm có ≥30 DOI và ≥80% DOI có affiliation cho tất cả tác giả;
  panel 2022–2024 cố định có {panel_n} tạp chí. Fractional share của Trung Quốc 2022→2024:
  toàn tập {trend_text('toan_bo')}; tạp chí–năm đạt ngưỡng {trend_text('tap_chi_nam_day_du')};
  panel cố định {trend_text('tap_chi_co_dinh')}. Năm không có nhóm đạt ngưỡng: {missing_years or 'không có'}.
  Tỷ lệ biết quốc gia và thành phần tạp chí thay đổi giữa các tập. Xem bảng mẫu số, bảng
  xu hướng và notebook 2; affiliation đầy đủ không đảm bảo đã biết hết quốc gia.
- ML train **{int(model.train_n):,}**, test **{int(model.test_n):,}** DOI
  (test dương {int(model.fn+model.tp):,}, âm {int(model.tn+model.fp):,}); logistic A/B F1
  {model.f1:.3f}/{modelb.f1:.3f}. Mô hình hồi cứu do ngưỡng citation và top10 tính toàn kỳ.

**Giới hạn còn lại:** mẫu được tải theo thứ tự ưu tiên của Crossref và có thể lẫn bản ghi
ngoài chủ đề. Địa điểm ROR chưa được thẩm định bằng tay, không có dữ liệu lịch sử
APC hay thanh toán thực, không thể kết luận nhân quả. Phân tích nước đang phát triển và
một số ca kiểm thử biên vẫn chưa đầy đủ. Tất cả kết luận chỉ thuộc snapshot này.

## Moi truong

Python {s['phien_ban_python']}; thư viện tại requirements.txt; 2 notebook đã thực thi;
kiểm thử chạy offline với mẫu Crossref/DOAJ/ROR thật. `ket_qua/nhat_ky.log` ghi quá trình;
`tom_tat.json` có các số từ lần chạy. Chi tiết định nghĩa xem `tai_lieu/tu_dien_du_lieu.md`.
'''
(R/'README.md').write_text(readme,encoding='utf-8')
