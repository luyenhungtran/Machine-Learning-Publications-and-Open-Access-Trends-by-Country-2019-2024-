# MTH10605 — Nhóm 08, lớp 24TTH

## Cau hoi phan tich

Trong mẫu kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024,
quốc gia, hợp tác và trích dẫn phân bố thế nào theo nhóm DOAJ/APC?

## Nguon du lieu

Crossref query `machine learning`, journal-article, 1.000/trang, tải hết mọi trang mỗi năm
(bản đầy đủ, bắt đầu 2026-12-12T13:43:41 UTC, không có lỗi tải). Kết quả là toàn bộ những gì
Crossref trả về cho truy vấn, không phải mẫu ngẫu nhiên hay toàn bộ ngành học máy. DOAJ là
snapshot tải 2026-11-28T13:46:57 UTC, 23,672 dòng; ROR snapshot v2.16-2026-11-19,
DOI 10.5281/zenodo.24378467, nguồn Zenodo chính thức, kiểm MD5 và SHA-256.

| Năm | total-results | Đã tải | Chưa tải |
|---|---:|---:|---:|
| 2019 | 69,516 | 69,516 | 0 |
| 2020 | 89,984 | 89,984 | 0 |
| 2021 | 115,767 | 115,767 | 0 |
| 2022 | 138,848 | 138,848 | 0 |
| 2023 | 159,177 | 159,177 | 0 |
| 2024 | 191,889 | 191,889 | 0 |

Tổng kết quả API tính trước khi chuẩn hóa năm xuất bản, lọc chủ đề và loại bản ghi theo
tiêu đề rút bài. Metadata, checksum và tham số nằm trong
`data/toan_bo_crossref/data/external/crossref_metadata.json` và `data/external`.

## Cach chay

Dữ liệu không nằm trong kho git (`data/` có trong `.gitignore`). Trước khi chạy, giải nén
bộ dữ liệu nhóm chia sẻ vào `data/` để có `data/raw/crossref_works/`, `data/external/`
và, nếu dùng bản đầy đủ, `data/toan_bo_crossref/data/`. Không có dữ liệu thì chạy
`--giai-doan nap` để tải lại (cần mạng). `pytest` chỉ cần `tests/du_lieu_mau`.

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python chay.py --giai-doan tat-ca
jupyter nbconvert --to notebook --execute --inplace notebooks/2.0-phan-tich-va-danh-gia.ipynb
```

Windows PowerShell: `py -m venv .venv`, `.venv\Scripts\Activate.ps1`, sau đó chạy
các lệnh từ `pip install` ở trên.
Các lệnh trên dùng dữ liệu có sẵn. Khi cần tải qua Internet, chạy
`python chay.py --giai-doan nap`. Lệnh này tải DOAJ, ROR và Crossref theo cấu hình
(trần `tran_nam`). Hai khóa trong `cau_hinh.yaml` đổi cách tải, không cần thêm tham số:

- `crossref.tai_toan_bo: true` tải toàn bộ Crossref, lưu riêng trong `data/toan_bo_crossref/`.
- `crossref.chi_crossref: true` chỉ tải Crossref, bỏ qua DOAJ và ROR.
Dùng `python chay.py --help` để xem các giai đoạn. Đặt biến môi trường
`CROSSREF_MAILTO` để dùng polite pool, nếu không dùng public pool. ROR cache được giữ theo
phiên bản; DOAJ được tải lại. Resume Crossref khi có trang chưa đủ trần sẽ đi lại các trang
cũ để lấy cursor mới và đối chiếu thứ tự DOI; nếu nguồn đổi thứ tự, chương trình dừng và
cần giữ cache cũ, bắt đầu snapshot mới. Không đổi `rows` hoặc query trên cache hiện có.
`tat-ca` chạy offline. Sau dữ liệu mới, cần kiểm tra và cập nhật lại mẫu đánh giá thủ công:
script không tự gán nhãn mẫu mới.

## Cau truc thu muc

- `data/raw`: snapshot Crossref nhỏ; `data/toan_bo_crossref/data`: bản Crossref đầy đủ
  (765,181 bản ghi, 767 trang JSON), được ưu tiên khi đủ năm; `data/external`: DOAJ, ROR,
  metadata tải; `data/processed`: bảng sau làm sạch. Thư mục `data/` và `ket_qua/` nằm trong
  `.gitignore`.
- `src/cong_bo_ml`: gói mã; `tests`: kiểm thử với mẫu nhỏ trong `tests/du_lieu_mau`;
  `notebooks`: khảo sát (1.x) và phân tích (2.0); `ket_qua`: bảng, hình, nhật ký,
  `tom_tat.json`, `chi_tiet_chay.json`; `tai_lieu`: từ điển dữ liệu.
- `b_co_mau.csv` nêu mẫu số từng bảng; cột `duoi_30` đánh dấu ô nhỏ.

## Danh sach lop

- Lớp trừu tượng (`lop_co_so.py`): NguonDuLieu (con: NguonCrossrefJson, NguonDoajCsv),
  BuocLamSach (con: BuocChuanKieu, BuocChuanVanBan, BuocBoTrung, BuocXuLyThieu,
  BuocChuanDanhMuc).
- Nạp và cấu hình: KhachApiCrossref, CauHinh. Tra cứu: ChiMucRor.
- Làm sạch, ghép, phân tích, vẽ: QuyTrinhLamSach, BoGhepNguon, BoTongHop, BoTraLoiCauHoi,
  NguoiVeBieuDo.
- Điều phối: Pipeline gồm BoChuanBi (giai đoạn lam-sach) và BoKetQua (giai đoạn phan-tich).
- Ngoại lệ riêng (`lop_co_so.py`): LoiDuAn, ThieuCotError, DuLieuRongError, LoiApiError.

## Quyet dinh lam sach du lieu

- Đầu vào 765,181 bản ghi, không có DOI trùng, không có ô trích dẫn sai kiểu.
- Lọc chủ đề (`loc_chu_de: true`): giữ bài có từ khóa học máy trong title, abstract hoặc
  subject; loại 428,618 bản không khớp. Loại thêm 2,332 bản khớp quy tắc tiêu đề rút bài.
  Không bản nào ngoài 2019–2024. Còn 334,231 DOI. Lý do từng bản ở `b_ly_do_loc*.csv`.
- Quy tắc theo tiêu đề có thể bỏ sót bài bị rút. Đánh giá bộ lọc từ khóa trước đây ở
  [bảng kiểm tra 100 DOI](ket_qua/bang/danh_gia_mau_loc.md).
- Năm chưa tải đủ lấy từ `crossref_metadata.json` (`not_downloaded > 0`); bản đầy đủ không
  có năm nào thiếu.

Quốc gia nhận từ thành phần cuối tên affiliation, sau đó ROR ID hoặc tên chính thức
khớp chính xác, đơn nghĩa theo nước, sau đó trường `place` nếu có; không suy từ tên tác giả.
Tên mơ hồ như "Georgia" (bang Mỹ hoặc nước) không được gán. ROR là snapshot hiện tại, không
chứng minh địa điểm lịch sử. DOI duy nhất; ISSN cần checksum, ghép mơ hồ không gán. Snapshot
DOAJ không xác lập trạng thái thời điểm xuất bản; không ghép không đồng nghĩa đóng, không APC
không chứng minh Diamond OA, APC không phải khoản thanh toán. Ngưỡng citation >= phân vị 80%
trong từng năm có thể cho nhiều hơn 20% khi đồng hạng. Cỡ mẫu <30 không đủ để so sánh.

## Ket qua chinh

Số liệu từ lần chạy `tat-ca` trên bản Crossref đầy đủ (`ket_qua/tom_tat.json`).

- Tập cuối **334,231** DOI. Xác định nước: trước ROR **90,563** (27.1%), sau ROR
  **98,822** (29.6%), cộng `place` **100,470** (30.1%). Tỷ lệ không rõ nước: 78.2% năm
  2019, 69.4% năm 2024; so sánh nước theo năm bị thiên lệch.
- Dẫn đầu: **China**, 34,858 DOI (34.7% số DOI có nước); tiếp theo United States 18,352,
  India 8,878. CR5 full 52.7%, CR10 full 66.2% (mẫu số là tổng lượt gán nước).
  Hợp tác quốc tế quan sát được ở **27,581** DOI.
- Snapshot DOAJ: có APC **87,173** (26.1%), không APC **9,429** (2.8%), chưa rõ **0**,
  không ghép **237,629** (71.1%). b3 và b4 không có nhóm quan sát n<30.
- Độ nhạy: chọn cặp tạp chí–năm có ≥30 DOI và ≥80% DOI có affiliation cho mọi tác giả;
  panel 2022–2024 cố định có 97 tạp chí. Fractional share của Trung Quốc 2022→2024:
  toàn tập 30.8% → 33.6% (DOI biết nước 21,502 → 29,702); tạp chí–năm đạt ngưỡng
  35.6% → 39.3% (12,501 → 18,501); panel cố định 30.0% → 36.0% (9,822 → 12,818).
  Chiều tăng giữ nguyên trong cả ba tập; affiliation đầy đủ không đảm bảo biết hết nước.

**Giới hạn còn lại:** truy vấn Crossref theo từ khóa có thể lẫn bài ngoài chủ đề dù đã lọc.
Địa điểm ROR chưa được thẩm định bằng tay, không có dữ liệu lịch sử APC hay thanh toán thực,
không thể kết luận nhân quả. Tất cả kết luận chỉ thuộc snapshot này.

## Moi truong

Python 3.12.10; thư viện ghim tại requirements.txt;
kiểm thử chạy offline với mẫu Crossref/DOAJ/ROR thật. `ket_qua/nhat_ky.log` ghi quá trình;
`tom_tat.json` có các số từ lần chạy. Chi tiết định nghĩa xem `tai_lieu/tu_dien_du_lieu.md`.
