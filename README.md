# MTH10605 — Nhóm 08, lớp 24TTH

## Câu hỏi nghiên cứu

Trong các bài báo về học máy thu được từ Crossref giai đoạn 2019–2024, sản lượng
theo quốc gia, hợp tác quốc tế và trích dẫn phân bố thế nào giữa các nhóm DOAJ/APC?

## Cài đặt

Dùng Python 3.12. Chạy lệnh từ thư mục gốc của kho mã.

```bash
python -m venv .venv
```

Trên Windows PowerShell, chạy `.\.venv\Scripts\Activate.ps1`. Trên Linux hoặc macOS,
chạy `source .venv/bin/activate`. Sau đó cài thư viện và kiểm thử.

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## Chạy chương trình

**`chay.py` là điểm chạy duy nhất.** Với dữ liệu có sẵn, chạy lệnh sau để làm sạch,
phân tích và vẽ biểu đồ theo thứ tự, hoàn toàn ngoại tuyến.

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

`--giai-doan` là bắt buộc. Nếu bỏ `--cau-hinh`, chương trình dùng `cau_hinh.yaml` cạnh
`chay.py`. Nếu chỉ định YAML khác, các thư mục `data` và `ket_qua` nằm cạnh YAML đó.

| Giai đoạn | Đầu vào | Kết quả |
|---|---|---|
| `nap` | API Crossref, DOAJ và ROR hoặc bộ nhớ đệm | Dữ liệu thô và metadata |
| `lam-sach` | Crossref, DOAJ và ROR nếu có | 4 bảng trong `data/processed`, bảng lọc và độ phủ |
| `phan-tich` | `works_enriched.csv`, `work_country.csv` | B1–B4, cỡ mẫu, độ nhạy, APC và phần mở rộng nếu bật |
| `bieu-do` | B1–B4 và bảng độ nhạy quốc gia | 5 hình PNG trong `ket_qua/hinh` |
| `tat-ca` | Dữ liệu thô đã lưu | `lam-sach`, `phan-tich`, `bieu-do` |

Mỗi bước hoàn thành in đúng một dòng `[xong] <giai-doan>`. Lỗi trả mã khác 0 và thông báo
trên stderr. Xem thời điểm, đầu vào, đầu ra và lý do loại trong `ket_qua/nhat_ky.log`.
Xem `csv_theo_buoc` và `hinh` trong `ket_qua/tom_tat.json` để biết tệp của lần chạy này.
Các tệp từ lần chạy trước có thể vẫn nằm trên đĩa.

### Tải dữ liệu khi cần

```bash
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
```

- Cần Internet khi tải mới. Có thể đặt biến môi trường `CROSSREF_MAILTO`. DOAJ được
  tải lại, còn ROR được lưu theo phiên bản. Giữ nguyên bộ dữ liệu gốc nếu cần tái lập
  số liệu của một lần chạy cụ thể.
- Mặc định Crossref dùng `tran_nam: 10000` khi tải mới. Nếu đã có bản đầy đủ tương
  thích, chương trình giữ nguyên bản đó. Khi đặt `crossref.tai_toan_bo` thành `true`,
  chương trình tải riêng vào `data/toan_bo_crossref/data` và bỏ trần mỗi năm.
  `crossref.chi_crossref` cho phép bỏ qua tải DOAJ và ROR.
- Khi làm sạch, chương trình ưu tiên bản tải toàn bộ đủ năm và trang, sau đó dùng
  `data/raw/crossref_works`. Xem `thu_muc_crossref` trong tệp tóm tắt.
  Giữ nguyên truy vấn và kích thước trang khi tiếp tục một lần tải dở.

### Bảng chi tiết và mô hình

`xuat_bang_chi_tiet: true` tạo danh sách bài rút, độ phủ theo tạp chí, bảng tạp chí–năm,
nhóm tạp chí cố định và xếp hạng quốc gia từng năm. Bảng rỗng vẫn có tiêu đề cột.

Phần mô hình hồi cứu mặc định tắt. Đặt `bat: true` trong mục `model` của YAML và chạy
lại `phan-tich` hoặc `tat-ca` để so sánh hai biến thể có và không có nhãn APC.
Khi bật, chương trình huấn luyện trên các năm 2019–2022, kiểm thử trên 2023–2024,
ghi `b_ket_qua_mo_hinh.csv` và `b_tam_quan_trong.csv`. Mô hình dùng nhóm quốc gia
tính trên toàn kỳ nên chỉ phù hợp cho phân tích hồi cứu.

### Notebook

Sau khi chạy `tat-ca`, mở `notebooks/2.0-phan-tich-va-danh-gia.ipynb` bằng Jupyter.
Notebook sử dụng các bảng hiện hành và bỏ qua mô hình nếu chưa bật hoặc thiếu tệp.
Các notebook khảo sát là tài liệu bổ sung. Nếu muốn tái tạo các bảng khảo sát, chạy
1.1 trước 1.2 và 1.3 để tạo `data/interim/crossref_flags.csv.gz`. Kiểm tra lại mẫu
gán nhãn thủ công khi thay dữ liệu. Các notebook khảo sát có thể cần nhiều RAM hơn
chương trình xử lý theo lô.

## Nguồn và cách xử lý

Crossref cung cấp bài loại `journal-article` qua truy vấn `machine learning`.
Kết quả truy vấn có thể lẫn chủ đề khác. Khi áp dụng trần, thứ tự ưu tiên của API
có thể làm lệch mẫu giữa các năm. Quy trình chuẩn hóa DOI, giữ lần xuất hiện đầu,
lọc năm, đối chiếu từ khóa trong tiêu đề, tóm tắt và chủ đề, rồi loại tiêu đề có
dấu hiệu rút bài. Quy tắc theo tiêu đề có thể bỏ sót bài đã rút.

Quốc gia được suy từ tên nước trong địa chỉ cơ quan, mã ROR, tên tổ chức đơn nghĩa và
trường `place`. Bản ROR v2.16 có DOI `10.5281/zenodo.24378467`. Mã nguồn kiểm tra MD5
khi tải và ghi SHA-256. ROR phản ánh dữ liệu tại thời điểm thu thập. Một bài chỉ có
một nước nhận diện được vẫn có thể thiếu địa chỉ của đồng tác giả.

DOAJ ghép bằng ISSN hợp lệ, chỉ nhận kết quả duy nhất. Bài không khớp DOAJ vẫn có thể
truy cập mở. APC là phí niêm yết của tạp chí. Dữ liệu không xác nhận số tiền tác giả
đã trả hoặc trạng thái truy cập mở ở thời điểm xuất bản.

## Kết quả tham chiếu trên bản Crossref đầy đủ ngày 12/12/2026

| Chỉ số | Số lượng |
|---|---:|
| Bản ghi truy vấn trước lọc | 765.181 |
| Loại do không khớp từ khóa | 428.618 |
| Loại do tiêu đề có dấu hiệu rút bài | 2.332 |
| DOI đưa vào phân tích | 334.231 |
| DOI xác định được ít nhất một quốc gia | 100.482 |
| DOI xác định được nhiều quốc gia | 27.602 |
| Khớp DOAJ có APC / không APC | 87.173 / 9.429 |
| Không khớp DOAJ | 237.629 |

Các số này áp dụng cho bản tải đủ 767 trang. Chạy với trần 10.000 bài mỗi năm
sẽ cho kết quả khác. Đối chiếu số liệu thực tế trong `b_co_mau.csv` và `tom_tat.json`.

Khoảng 70% DOI thiếu thông tin quốc gia. Tỷ lệ hợp tác dùng mẫu số các bài biết quốc
gia. Với cách đếm nguyên, 5 nước dẫn đầu chiếm 52,7% lượt gán quốc gia. Khi chia đều
mỗi DOI cho các nước tham gia, tỷ trọng 5 nước dẫn đầu là 58,8%. Phân tích độ nhạy
dùng ngưỡng ít nhất 30 DOI mỗi tạp chí–năm và ít nhất 80% bài có thông tin cơ quan
cho mọi tác giả. Nhóm cố định 2022–2024 gồm 97 tạp chí.

Ngưỡng trích dẫn là phân vị 80% theo từng năm. Khi đồng hạng, tỷ lệ trên hoặc bằng
ngưỡng có thể cao hơn 20%. Cần thận trọng với nhóm dưới 30 bài và khi suy rộng kết quả.
Xem thêm [từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md).

## Mã nguồn

Trong `src/cong_bo_ml`, `Pipeline` điều phối, `BoChuanBi` xử lý các lô Crossref,
`ChiMucRor` bổ sung quốc gia và `BoGhepNguon` ghép DOAJ. `BoKetQua` kiểm tra và
xuất bảng tổng hợp từ `BoTraLoiCauHoi`, sau đó `NguoiVeBieuDo` vẽ biểu đồ.
`MoHinhDuBao` phụ trách phần mở rộng. Các ngoại lệ của dự án nằm trong `lop_co_so.py`.
