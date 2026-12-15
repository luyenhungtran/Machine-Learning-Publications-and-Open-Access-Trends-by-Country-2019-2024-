# Công bố khoa học về học máy 2019–2024: quốc gia, hợp tác và trích dẫn theo nhóm DOAJ/APC

Họ và tên && MSSV 
Trần Hùng Luyện 24110201 
Nguyễn Vương Hữu Lộc 24110198
Cam Vĩ Phong 24110218

---

## 1. Tóm tắt

Dự án xây dựng một quy trình tái lập được (tải -> làm sạch -> ghép nguồn -> tổng hợp -> vẽ -> mô hình hồi cứu) trên ba nguồn dữ liệu mở: **Crossref** (bài báo), **DOAJ** (chính sách APC của tạp chí) và **ROR** (tổ chức và quốc gia). Kết quả chỉ mô tả **mẫu đã tải**, không đại diện cho toàn ngành học máy (xem mục 9).

## 2. Câu hỏi phân tích

Trong mẫu kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024, **quốc gia, hợp tác và trích dẫn phân bố thế nào theo nhóm DOAJ/APC?**

Câu hỏi được chia thành bảy câu trả lời ở notebook `2_0` (xem mục 8):

1. Quốc gia nào dẫn đầu sản lượng trong mẫu?
2. Mức độ tập trung (CR5, CR10) ra sao?
3. Hợp tác quốc tế quan sát được đến đâu?
4. Cơ cấu DOAJ/APC của mẫu như thế nào?
5. Trích dẫn khác nhau thế nào theo năm và theo nhóm?
6. Thông tin DOAJ/APC có giúp mô hình dự đoán bài trích dẫn cao hay không (kiểm thử hồi cứu)?
7. Những gì **không** thể kết luận từ dữ liệu này?

## 3. Nguồn dữ liệu

| Nguồn | Nội dung | Phiên bản / thời điểm tải |
| Crossref REST API (`https://api.crossref.org/works`) | `journal-article`, query `machine learning`, 2019–2024, trần 10.000 bản/năm, 1.000 bản/trang | bắt đầu 2026-11-28T13:46:57.981950+00:00 UTC; 60.000 dòng thô, không có lỗi tải |
| DOAJ (`https://doaj.org/csv`) | CSV danh mục tạp chí (APC, giấy phép, nhà xuất bản, ISSN), 52 cột | tải 2026-11-28T13:46:57.978071+00:00 UTC; **23,672 dòng**; 26,044,241 byte; SHA-256 `ad2ab675…7eba3` |
| ROR (Zenodo) | Dump tổ chức (tên, quốc gia, trạng thái, quan hệ) | v2.16-2026-11-19, DOI 10.5281/zenodo.24378467, tải 2026-11-28T13:47:23.800805+00:00 UTC; 40,861,154 byte; MD5 `0769f596…a7722`; SHA-256 `40bdfe53…8136b` (đã kiểm) |

Giá trị băm đầy đủ nằm trong `ket_qua/tom_tat.json`, mục `nguon_du_lieu`.

Cursor Crossref chạy trên **thứ tự ưu tiên theo query** (relevance), vì vậy đây **không phải mẫu ngẫu nhiên hay đại diện**. DOAJ là snapshot hiện tại, không phản ánh trạng thái tại thời điểm xuất bản.

| Năm | total-results | Đã tải | Chưa tải |
| 2019 | 69,528 | 10,000 | 59,528 |
| 2020 | 89,981 | 10,000 | 79,981 |
| 2021 | 115,727 | 10,000 | 105,727 |
| 2022 | 138,761 | 10,000 | 128,761 |
| 2023 | 159,080 | 10,000 | 149,080 |
| 2024 | 191,754 | 10,000 | 181,754 |

Mỗi năm tải 10 trang × 1.000 dòng, đủ 10.000 DOI duy nhất. Số DOI theo năm trong tập đã chuẩn hóa không đúng 10.000 (ví dụ 2019: 9,706; 2022: 10,146) vì năm xuất bản được chuẩn hóa lại sau khi tải. Mức bao phủ thay đổi theo năm do áp dụng cùng một trần tải. Tổng kết quả API được tính trước khi chuẩn hóa năm xuất bản và loại bản ghi theo tiêu đề rút bài. Metadata, checksum, tham số và trang nguồn gốc nằm trong `data`.

## 4. Cấu trúc thư mục

```
.
├── chay.py                  # chạy quy trình theo giai đoạn (--giai-doan nap | tat-ca)
├── tao_bao_cao.py           # sinh báo cáo
├── tao_notebook.py          # sinh notebook
├── requirements.txt
├── src/cong_bo_ml/          # mã nguồn (các lớp ở mục 10)
├── tests/                   # kiểm thử, chạy offline với mẫu thực
├── data/
│   ├── raw/
│   │   ├── crossref_works/        # snapshot mới
│   │   └── crossref_works_truoc/  # snapshot 1.000 bản/năm trước đó
│   ├── external/            # DOAJ, ROR, metadata nguồn
│   ├── interim/             # bảng trung gian của các notebook khảo sát
│   └── processed/           # bảng phân tích (works_enriched.csv)
├── notebooks/               # notebook đã chạy (bảng bên dưới)
├── ket_qua/
│   ├── bang/                # bảng kết quả (b1…b4, bảng mẫu số, bảng độ nhạy…)
│   ├── hinh/                # hình h1…h5
│   ├── tom_tat.json         # các con số chính của lần chạy
│   └── nhat_ky.log
└── tai_lieu/tu_dien_du_lieu.md
```

`b_co_mau.csv` nêu mẫu số của từng bảng; cột `duoi_30` đánh dấu các ô nhỏ (n < 30).

### Notebook

| Notebook | Vai trò |
|---|---|
| `1_0-khao-sat-ban-dau.ipynb` | Khảo sát chất lượng dữ liệu trên tập cuối: nguồn, lọc năm và tiêu đề rút bài, thiếu quốc gia, các quyết định làm sạch |
| `1_1-khao-sat-crossref.ipynb` | Khảo sát Crossref: biến năm, độ liên quan chủ đề, phân phối trích dẫn, tác giả/affiliation, ISSN, license |
| `1_2-khao-sat-doaj.ipynb` | Khảo sát DOAJ: chuẩn hóa ISSN, biến APC, quốc gia nhà xuất bản, license, độ phủ khi nối với Crossref |
| `1_3-khao-sat-ror.ipynb` | Khảo sát ROR: schema, trạng thái tổ chức, quốc gia, tên mơ hồ, quan hệ cha–con, kiểm thử chiến lược gán quốc gia |
| `2_0-phan-tich-va-danh-gia.ipynb` | Phân tích chính (ba "hồi"), độ nhạy affiliation, mô hình hồi cứu, bảy câu trả lời |

## 5. Cách chạy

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

Windows PowerShell: `py -m venv .venv`, `.venv\Scripts\Activate.ps1`, sau đó chạy các lệnh từ `pip install` ở trên; thay wildcard notebook nếu shell không mở rộng.

Lưu ý khi chạy:

- Có thể bỏ bước `nap` để dùng nguyên snapshot có trong gói. `nap` cần Internet; đặt biến môi trường `CROSSREF_MAILTO` để dùng polite pool, nếu không sẽ dùng public pool.
- ROR cache được giữ theo phiên bản; DOAJ được tải lại mỗi lần `nap`.
- Resume Crossref khi có trang chưa đủ trần sẽ đi lại các trang cũ để lấy cursor mới và đối chiếu thứ tự DOI. Nếu nguồn đổi thứ tự, chương trình dừng; khi đó cần giữ cache cũ và bắt đầu snapshot mới. **Không đổi `rows` hoặc query trên cache hiện có.**
- `tat-ca` chạy hoàn toàn offline.
- Sau khi có dữ liệu mới, cần kiểm tra và cập nhật lại mẫu đánh giá thủ công: script không tự gán nhãn mẫu mới.
- Các notebook dùng `pycountry` (xem `requirements.txt`) và đọc đường dẫn tương đối từ thư mục gốc dự án.

## 6. Quy trình xử lý

1. **Nạp** Crossref (JSON theo năm/trang), DOAJ (CSV), ROR (JSON dump); ghi metadata và checksum.
2. **Làm sạch Crossref:** khử trùng DOI, chuẩn hóa năm từ `issued`, loại bản ngoài giai đoạn và bản có tiêu đề rút bài, chuẩn hóa kiểu dữ liệu, xử lý thiếu, chuẩn hóa danh mục.
3. **Gán quốc gia** (theo thứ tự ưu tiên):
   1. thành phần cuối của chuỗi affiliation;
   2. ROR ID có sẵn hoặc tên chính thức khớp chính xác, đơn nghĩa theo nước;
   3. trường `place` nếu có.
   Không suy quốc gia từ tên tác giả.
4. **Ghép DOAJ** qua ISSN đã chuẩn hóa `NNNN-NNNX` (kiểm checksum), khớp bất kỳ ISSN print hoặc online; ghép mơ hồ thì không gán.
5. **Tổng hợp:** đếm *full* (mỗi nước một lần trên mỗi bài) và *fractional* (chia 1/n cho n nước xác định); độ tập trung CR5, CR10; hợp tác quốc tế; trích dẫn theo năm và nhóm.
6. **Độ nhạy:** chỉ xét cặp tạp chí–năm có ≥30 DOI và ≥80% DOI có affiliation đầy đủ cho mọi tác giả; panel cố định 2022–2024.
7. **Mô hình hồi cứu:** logistic regression dự đoán bài thuộc nhóm trích dẫn cao (ngưỡng ≥ phân vị 80% theo năm), phiên bản A (không DOAJ/APC) so với B (thêm DOAJ/APC).

## 7. Khảo sát dữ liệu: những gì từng nguồn cho phép

Các notebook `1_x` ghi lại lý do của từng quyết định ở mục 8. Phần này tóm tắt số liệu khảo sát.

> **Lưu ý về phạm vi số liệu.** Notebook `1_1` khảo sát bộ cache ban đầu gồm **604,195** bản ghi (năm 2024 chỉ có 30,936 bản). Các con số ở mục 9 (59,847 DOI) thuộc **tập phân tích cuối**. Không so trực tiếp hai nhóm số này.

### 7.1 Crossref (notebook `1_1`, cache khảo sát 604,195 bản)

- **Biến năm:** chọn `issued` vì đầy đủ 100% (`published-online` 68.12%, `published-print` 59.21%); `issued` trùng `min(online, print)` ở 99.98% bản; 89.66% bản có tháng.
- **Phạm vi 2024:** chỉ 30,936 bản (5.12%), giảm mạnh từ tháng 3 do tải chưa đủ; không dùng để so sánh sản lượng theo năm.
- **Độ liên quan chủ đề:** bộ lọc *chặt* (cụm từ đặc trưng học máy) khớp 236,311 bản (39.11%); bộ lọc *rộng* 241,560 (39.98%); 160,151 bản không khớp và không có abstract nên không kết luận được. Abstract thiếu rất không đồng đều theo nhà xuất bản (Elsevier, IEEE gần như 0%; MDPI 100%).
- **Trích dẫn (`is-referenced-by-count`):** lệch phải rất mạnh (skew 76.28; trung vị 4; 27.01% bằng 0; top 1% bài chiếm 23.0% tổng trích dẫn, top 10% chiếm 62.4%). Chuẩn hóa bằng phân vị theo năm và `log1p`; so sánh nhóm bằng trung vị và kiểm định phi tham số.
- **Affiliation:** 30.71% bài có ít nhất một tác giả có affiliation; chỉ 0.28% lượt tác giả có ROR ID; token cuối của chuỗi affiliation là tên quốc gia ở 64.4% chuỗi. Top 5 nhà xuất bản chiếm 59.9% số bài có affiliation, nên độ phủ quốc gia chịu ảnh hưởng mạnh của nhà xuất bản.
- **ISSN:** 0.97% bản không có ISSN hợp lệ; 2,294/65,380 ISSN (3.51%) gắn với nhiều tên tạp chí (đổi tên, hoa/thường, mã hóa HTML).
- **License:** 65.93% bản có license, 37.27% có Creative Commons.

### 7.2 DOAJ (notebook `1_2`)

- Notebook đọc 23,724 tạp chí, 52 cột, không có dòng trùng hoàn toàn. File DOAJ dùng cho phân tích cuối ghi 23,672 dòng (mục 3); phần chênh lệch cho thấy notebook khảo sát đã đọc một bản tải khác, nên số của `1_2` chỉ mang tính khảo sát.
- ISSN: 36,323 ISSN gốc đều hợp lệ sau chuẩn hóa; 36,319 ISSN duy nhất; **4 ISSN gắn với hơn một tạp chí** (2 tạp chí bị lặp), nên phải loại hoặc báo riêng khi ghép.
- Thiếu dữ liệu: ISSN in thiếu 43%, eISSN thiếu 4%, `APC amount` thiếu 62%; `APC`, `Country of publisher`, `Journal license` không thiếu.
- Biến APC: nhãn `Có APC` / `Không APC` / `Không rõ` theo cột `APC` (Yes/No); số tiền chỉ dùng khi có USD, tiền tệ khác để `NaN`; khi mâu thuẫn giữa `APC` và số tiền thì ưu tiên cột `APC`.
- Quốc gia nhà xuất bản chỉ là biến bối cảnh, không thay thế quốc gia của tác giả.

### 7.3 ROR (notebook `1_3`)

- 152,297 tổ chức, schema 2.1, ID hợp lệ và không trùng; 232 quốc gia; 97.52% `active`, 1.53% `inactive`, 0.95% `withdrawn`.
- 100% tổ chức có mã quốc gia; 145 tổ chức có nhiều vị trí (19 trong số đó khác quốc gia). Quy tắc: lấy `locations[0]`.
- Tên (label/alias): 4,592 tên trỏ tới hơn một tổ chức, trong đó **3,318 tên mơ hồ về quốc gia** (ví dụ `ministry of health`, `roche`, `siemens`), nên chỉ khớp tên khi đơn nghĩa theo nước.
- Quan hệ cha–con: 32,027 cặp, 13.97% khác quốc gia, nên luôn lấy quốc gia của chính tổ chức ghi trên bài, không suy từ tổ chức mẹ.
- Kiểm thử trên mẫu 50,000 chuỗi affiliation: khớp tên đạt 71.89%; nguồn gán gồm ROR ID 0.42%, tên ROR 71.54%, token cuối 16.56%, không xác định 11.48%; hai cách `ror_ten` và `token_cuoi` đồng ý ở 97.12% chuỗi có cả hai.
- Tất cả ROR ID có trong Crossref đều tìm thấy trong dump (100%).

## 8. Quyết định làm sạch dữ liệu

| Vấn đề | Quyết định | Căn cứ |
|---|---|---|
| Lọc chủ đề | Sau truy vấn Crossref **bỏ bước lọc từ khóa lần hai**; đánh giá bộ lọc cũ lưu ở [bảng kiểm tra 100 DOI](ket_qua/bang/danh_gia_mau_loc.md) | `1_0`, `1_1` |
| Năm | Dùng năm chuẩn hóa từ `issued`; loại 17 bản ngoài giai đoạn | `1_0`, `1_1` §1 |
| Bài rút | Loại 136 bản khớp quy tắc nhận diện rút bài theo **tiêu đề**; có thể bỏ sót | `1_0` |
| DOI | Một dòng cho mỗi DOI sau khử trùng | `1_0` |
| Quốc gia | Thành phần cuối affiliation → ROR ID/tên chính xác (≥15 ký tự, đơn nghĩa theo nước) → `place`; không suy từ tên tác giả | `1_1` §4, `1_3` §8 |
| ROR | Snapshot hiện tại, không chứng minh địa điểm lịch sử; giữ mọi `status`, kèm cột trạng thái | `1_3` §2 |
| Ghép DOAJ | ISSN `NNNN-NNNX` có checksum; khớp bất kỳ ISSN; ghép mơ hồ thì không gán | `1_1` §5, `1_2` §2 |
| Nhóm APC | `Có APC` / `Không APC` / `Không rõ`; không ghép **không** đồng nghĩa "đóng"; không APC **không** chứng minh Diamond OA; APC là chính sách tạp chí, không phải khoản đã thanh toán | `1_2` §3 |
| Trích dẫn | Ngưỡng ≥ phân vị 80% trong từng năm (đồng hạng có thể cho >20%); so sánh bằng trung vị, Q1–Q3 | `1_1` §3, `2_0` |
| Ô nhỏ | n < 30 không đủ để so sánh; luôn báo cùng mẫu số | `2_0` |

## 9. Kết quả chính

- Tập cuối **59,847** DOI (từ 60,000 dòng thô: loại 17 bản ngoài giai đoạn và 136 bản rút bài theo tiêu đề). Thống kê làm sạch: 43,977 giá trị thiếu, 0 bản ghi trùng, 0 lỗi kiểu, 131 danh mục được chuẩn hóa.
- **Quốc gia:** xác định được trước khi dùng ROR **15,993** (26.7%); sau ROR **17,022** (28.4%); cộng `place` **17,100** (28.6%). Thiếu quốc gia năm 2019 là 86.4%, năm 2024 là 48.9%, nên so sánh nước theo năm bị thiên lệch.
- **Sản lượng và tập trung:** Trung Quốc dẫn đầu với 8,975 lượt full và 7,201.9 fractional; CR5 full 64.2%, CR10 full 76.3% (mẫu số là tổng lượt gán nước). 5,235/17,100 bài có ít nhất hai quốc gia xác định.
- **DOAJ/APC:** có APC **5,412**, không APC **1,319**, chưa rõ **0**, không ghép **53,116**. Bảng `b3` có 2 nhóm quan sát n < 30; bảng `b4` (18 nhóm, tổng 59,847 bài) không có ô n < 30; nhóm bằng 0 không so sánh.
- **Độ nhạy affiliation:** panel 2022–2024 cố định gồm 6 tạp chí. Tỷ trọng fractional của Trung Quốc 2022→2024:

  | Tập | 2022 → 2024 | DOI biết nước |
  |---|---|---|
  | Toàn mẫu | 41.4% → 54.0% | 3,403 → 5,114 |
  | Tạp chí–năm đạt ngưỡng | 54.3% → 60.8% | 1,084 → 3,597 |
  | Panel cố định | 56.0% → 68.0% | 979 → 1,664 |

  Tỷ lệ biết quốc gia và thành phần tạp chí thay đổi giữa các tập; affiliation đầy đủ không bảo đảm đã biết hết quốc gia. Xem bảng mẫu số, bảng xu hướng và notebook `2_0`.

  Cấu hình độ nhạy: ≥30 DOI mỗi cặp tạp chí–năm, ≥80% DOI có affiliation cho mọi tác giả, panel cố định 2022–2024. Panel gồm 6 tạp chí:
  *Academy of Management Learning & Education*; *IEEE Transactions on* Circuits and Systems for Video Technology, Cognitive and Developmental Systems, Cybernetics, Intelligent Transportation Systems, Neural Networks and Learning Systems.

  Mẫu số theo năm (DOI; tạp chí; % biết quốc gia). Ô "–" là không có mẫu, không phải 0%:

  | Năm | Toàn mẫu | Tạp chí–năm đạt ngưỡng | Panel cố định |
  |---|---|---|---|
  | 2019 | 9,706; 2,856; 13.6% | 34; 1; 67.6% | – |
  | 2020 | 10,012; 2,783; 13.7% | 71; 2; 85.9% | – |
  | 2021 | 9,948; 2,502; 14.0% | 102; 1; 93.1% | – |
  | 2022 | 10,146; 2,050; 33.5% | 1,254; 9; 86.4% | 1,129; 6; 86.7% |
  | 2023 | 10,033; 1,844; 44.8% | 2,968; 33; 98.0% | 1,153; 6; 98.4% |
  | 2024 | 10,002; 1,548; 51.1% | 3,675; 33; 97.9% | 1,703; 6; 97.7% |

  Tập đạt ngưỡng chỉ có 1 tạp chí ở 2019 và 2021 và 2 tạp chí ở 2020, nên các năm đầu không dùng để suy luận xu hướng.
- **Mô hình hồi cứu:** train 2019–2022 có **39,812** DOI, test 2023–2024 có **20,035** DOI (4,072 dương, 15,963 âm), không trùng DOI. Logistic A và B đều F1 = 0.393 và AUC = 0.668 (chênh lệch F1 +0.000). Nhãn trích dẫn và top 10 quốc gia dùng thông tin toàn kỳ nên đây là phân tích **hồi cứu**, chưa có khoảng tin cậy, không phải dự báo triển khai được.

## 10. Giới hạn và hướng phát triển

**Giới hạn còn lại**

- Mẫu tải theo thứ tự ưu tiên của Crossref và có thể lẫn bản ghi ngoài chủ đề; bộ lọc rút bài theo tiêu đề có thể bỏ sót.
- Quốc gia chỉ xác định được cho khoảng 28.6% DOI, thiếu theo cấu trúc (năm, nhà xuất bản, tạp chí); không diễn giải tăng trưởng thực tế theo năm từ cache sắp theo relevance.
- Địa điểm ROR chưa thẩm định bằng tay; tên ROR có thể không ứng với địa điểm tại thời điểm công bố.
- DOAJ và số trích dẫn là snapshot; không có dữ liệu lịch sử APC hay thanh toán thực.
- Tên tạp chí còn mã HTML (ví dụ `Learning &amp; Education`) ở một số bản ghi; cần giải mã HTML khi chuẩn hóa tên để tránh tách một tạp chí thành nhiều tên.
- Nhiễu từ tuổi bài, chủ đề, nhà xuất bản và missingness; **không thể kết luận nhân quả** (kể cả APC → trích dẫn).
- Phân tích nước đang phát triển và một số ca kiểm thử biên vẫn chưa đầy đủ.
- Mọi kết luận chỉ thuộc snapshot này.

**Hướng phát triển:** gán nhãn độc lập trên tập mù có abstract/full text; dùng tên ROR có ràng buộc địa chỉ và dữ liệu lịch sử; kiểm tra độ nhạy theo nhà xuất bản và ngày; đánh giá bất định và các nhóm dưới 30; bổ sung khoảng tin cậy cho mô hình.

## 11. Danh sách lớp

- **Nguồn:** `NguonDuLieu`, `NguonCrossrefJson`, `NguonDoajCsv`, `KhachApiCrossref`, `ChiMucRor`
- **Làm sạch:** `BuocLamSach`, `BuocBoTrung`, `BuocChuanKieu`, `BuocXuLyThieu`, `BuocChuanDanhMuc`, `QuyTrinhLamSach`
- **Phân tích:** `CauHinh`, `BoGhepNguon`, `BoTongHop`, `BoTraLoiCauHoi`, `NguoiVeBieuDo`, `MoHinhDuBao`

Các ngoại lệ tự định nghĩa nằm trong `lop_co_so.py`.

## 12. Môi trường

Python 3.12.14; thư viện trong `requirements.txt`; seed 42 (lần chạy gần nhất mất khoảng 210 giây, xuất 5 hình `h1`–`h5` và 4 bảng `b1`–`b4`); hình xuất ở 180 dpi. Kiểm thử chạy offline với mẫu Crossref/DOAJ/ROR thật. `ket_qua/nhat_ky.log` ghi lại quá trình chạy, `ket_qua/tom_tat.json` chứa các số của lần chạy gần nhất. Chi tiết định nghĩa cột xem `tai_lieu/tu_dien_du_lieu.md`.