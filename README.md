# MTH10605 — Nhóm 08, lớp 24TTH

## Cau hoi phan tich

Trong mẫu kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024,
quốc gia, hợp tác và trích dẫn phân bố thế nào theo nhóm DOAJ/APC?

## Nguon du lieu

Crossref query `machine learning`, journal-article, trần 10.000/năm, 1.000/trang.
Cursor chạy trên thứ tự ưu tiên theo query: không phải mẫu ngẫu nhiên hay đại diện. DOAJ
là snapshot hiện tại; ROR snapshot v2.16-2026-11-19,
DOI 10.5281/zenodo.24378467, nguồn Zenodo chính thức, kiểm MD5 và SHA-256.
Crossref bắt đầu 2026-11-28T13:46:57.981950+00:00; DOAJ tải
2026-11-28T13:46:57.978071+00:00 UTC, 23,672 dòng.

| Năm | total-results | Đã tải | Chưa tải |
|---|---:|---:|---:|
| 2019 | 69,528 | 10,000 | 59,528 |
| 2020 | 89,981 | 10,000 | 79,981 |
| 2021 | 115,727 | 10,000 | 105,727 |
| 2022 | 138,761 | 10,000 | 128,761 |
| 2023 | 159,080 | 10,000 | 149,080 |
| 2024 | 191,754 | 10,000 | 181,754 |

Mức bao phủ thay đổi theo năm do áp dụng cùng một trần tải. Tổng kết quả API tính trước
khi chuẩn hóa năm xuất bản và loại bản ghi theo tiêu đề rút bài. Metadata, checksum,
tham số và trang nguồn gốc nằm trong `data`.

## Cach chay

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python main.py --giai-doan tat-ca
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
jupyter lab notebooks
```

Windows PowerShell: `py -m venv .venv`, `.venv\Scripts\Activate.ps1`, sau đó chạy
các lệnh từ `pip install` ở trên; thay wildcard notebook nếu shell không mở rộng.
Các lệnh trên dùng dữ liệu có sẵn. Khi cần tải qua Internet, chọn một trong các lệnh sau.

- `python main.py --giai-doan nap` tải DOAJ, ROR và Crossref theo cấu hình.
- `python main.py --giai-doan nap-toan-bo` tải DOAJ, ROR và toàn bộ Crossref như lệnh `python main.py` cũ.
- `python main.py --giai-doan nap-crossref-toan-bo` chỉ tải toàn bộ Crossref.

Hai chế độ tải toàn bộ lưu riêng dữ liệu Crossref trong `data/toan_bo_crossref/`.
Dùng `python main.py --help` để xem các giai đoạn. Đặt biến môi trường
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

Sau truy vấn Crossref, đã bỏ bước lọc từ khóa lần hai. Trong 60,000 bản đã tải,
loại 17 bản ngoài giai đoạn theo năm chuẩn hóa và
136 bản khớp quy tắc nhận diện rút bài theo tiêu đề.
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

- Tập cuối **59,847** DOI. Xác định nước: trước **15,993**
  (26.7%), sau ROR **17,022**
  (28.4%), cộng `place` **17,100**
  (28.6%). Thiếu năm 2019 86.4%,
  năm 2024 48.9%; so sánh nước theo năm bị thiên lệch.
- Snapshot DOAJ: có APC **5,412**, không APC
  **1,319**, chưa rõ **0**,
  không ghép **53,116**. b3 có 2
  nhóm quan sát n<30; b4 có 0 nhóm quan sát n<30; nhóm bằng 0 không so sánh.
- Độ nhạy chọn cặp tạp chí–năm có ≥30 DOI và ≥80% DOI có affiliation cho tất cả tác giả;
  panel 2022–2024 cố định có 6 tạp chí. Fractional share của Trung Quốc 2022→2024:
  toàn tập 41.4% → 54.0% (DOI biết nước 3,403 → 5,114); tạp chí–năm đạt ngưỡng 54.3% → 60.8% (DOI biết nước 1,084 → 3,597);
  panel cố định 56.0% → 68.0% (DOI biết nước 979 → 1,664). Năm không có nhóm đạt ngưỡng: không có.
  Tỷ lệ biết quốc gia và thành phần tạp chí thay đổi giữa các tập. Xem bảng mẫu số, bảng
  xu hướng và notebook 2; affiliation đầy đủ không đảm bảo đã biết hết quốc gia.
- ML train **39,812**, test **20,035** DOI
  (test dương 4,072, âm 15,963); logistic A/B F1
  0.393/0.393. Mô hình hồi cứu do ngưỡng citation và top10 tính toàn kỳ.

**Giới hạn còn lại:** mẫu được tải theo thứ tự ưu tiên của Crossref và có thể lẫn bản ghi
ngoài chủ đề. Địa điểm ROR chưa được thẩm định bằng tay, không có dữ liệu lịch sử
APC hay thanh toán thực, không thể kết luận nhân quả. Phân tích nước đang phát triển và
một số ca kiểm thử biên vẫn chưa đầy đủ. Tất cả kết luận chỉ thuộc snapshot này.

## Moi truong

Python 3.12.14; thư viện tại requirements.txt; 2 notebook đã thực thi;
kiểm thử chạy offline với mẫu Crossref/DOAJ/ROR thật. `ket_qua/nhat_ky.log` ghi quá trình;
`tom_tat.json` có các số từ lần chạy. Chi tiết định nghĩa xem `tai_lieu/tu_dien_du_lieu.md`.
