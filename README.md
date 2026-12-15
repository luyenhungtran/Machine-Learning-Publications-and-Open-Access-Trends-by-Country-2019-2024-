# Phân tích công bố Học máy và xu hướng Truy cập mở theo quốc gia giai đoạn 2019–2024 (MTH10605 — Nhóm 08, lớp 24TTH)

## Cau hoi phan tich

Trong toàn bộ tập kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024 sau lọc chủ đề, sản lượng theo quốc gia, tỷ lệ hợp tác quốc tế, cơ cấu truy cập mở theo DOAJ/APC và phân bố trích dẫn khác nhau ra sao giữa các nhóm?

## Nguon du lieu

Dự án hợp nhất **3 nguồn dữ liệu mở độc lập** (không chứa thông tin định danh cá nhân nhạy cảm, cho phép sử dụng học thuật):

1. **Crossref Works REST API** (`https://api.crossref.org/works`, giấy phép CC0 / dữ liệu thư mục mở): truy vấn `machine learning`, lọc `type:journal-article`, giai đoạn 2019–2024, phân trang bằng cursor (`rows=1000`, `tran_nam: null` — tải đầy đủ **765.181** bản ghi thô trên **767** trang JSON, ~2,85 GB, tải ngày 12/12/2026). Lưu nguyên trạng trong `data/raw/crossref_works/`.
2. **DOAJ Public Data Dump** (`https://doaj.org/csv`, giấy phép CC BY-SA 4.0): snapshot **23.672** tạp chí (~26,0 MB, tải ngày 28/11/2026, SHA-256 `ad2ab675f5a9df9938c16645d1a0b5b8491c8dd20f3feb3e5a8815892e07eba3`), ghép với bài báo Crossref qua ISSN/EISSN đã kiểm tra chữ số kiểm tra. Lưu tại `data/external/doaj_journals.csv`.
3. **ROR Organization Dump v2.16-2026-11-19** (`https://doi.org/10.5281/zenodo.24378467`, giấy phép CC0): kho dữ liệu **152.297** tổ chức học thuật (~40,9 MB, MD5 `0769f596ca9e8ebf87224a1ad93a7722`, SHA-256 `40bdfe53bcf8c5216ce9f1af35ab07b4851aa6083738654ac6c570834f98136b`), dùng để bổ sung mã quốc gia ISO-3 cho các affiliation chưa ghi rõ tên nước. Lưu tại `data/external/ror-v2.16.zip`.

| Năm | `total-results` trên Crossref | Số trang JSON | Đã tải (full) | Chưa tải |
|---|---:|---:|---:|---:|
| 2019 | 69,516 | 70 | 69,516 | 0 |
| 2020 | 89,984 | 90 | 89,984 | 0 |
| 2021 | 115,767 | 116 | 115,767 | 0 |
| 2022 | 138,848 | 139 | 138,848 | 0 |
| 2023 | 159,177 | 160 | 159,177 | 0 |
| 2024 | 191,889 | 192 | 191,889 | 0 |
| **Tổng** | **765,181** | **767** | **765,181** | **0** |

*Lưu ý:* Hướng dẫn tải lại dữ liệu thô kèm dung lượng và mã băm SHA-256 được ghi tại `data/raw/CACH_LAY_DU_LIEU.md`.

## Cach chay

Đặt dữ liệu thô đã tải vào `data/raw/` và `data/external/` (xem `data/raw/CACH_LAY_DU_LIEU.md`, hoặc chạy `--giai-doan nap` để tải qua Internet).

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Các lệnh chạy từng giai đoạn độc lập:
- `python chay.py --giai-doan nap`: tải cache Crossref (theo `tran_nam`), DOAJ và ROR về `data/raw/` và `data/external/` (cần Internet; có thể đặt biến môi trường `CROSSREF_MAILTO` để dùng polite pool).
- `python chay.py --giai-doan lam-sach`: chạy khâu làm sạch theo lô, lọc chủ đề/rút bài, ROR và ghép DOAJ (offline).
- `python chay.py --giai-doan phan-tich`: tính các bảng tổng hợp `b1–b4`, cỡ mẫu, APC và phân tích độ nhạy từ `data/processed/` (offline).
- `python chay.py --giai-doan bieu-do`: vẽ các biểu đồ PNG (`h1–h5`) từ `ket_qua/bang/` (offline).

## Cau truc thu muc

```text
nhom08_cong_bo_hoc_may/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py                        # Điểm vào duy nhất (argparse + logging)
|-- .gitignore
|-- data/
|   |-- raw/                       # Dữ liệu JSON Crossref gốc, CHỈ ĐỌC (+ CACH_LAY_DU_LIEU.md)
|   |-- external/                  # DOAJ CSV, ROR ZIP và metadata
|   |-- interim/                   # Dữ liệu trung gian sinh từ notebook khảo sát
|   `-- processed/                 # Bảng sạch: works, works_enriched, work_country, journal_lookup
|-- src/
|   `-- cong_bo_ml/
|       |-- __init__.py            # Xuất 6 hàm công khai qua __all__ (mục 5.2)
|       |-- cau_hinh.py            # CauHinh: đọc & kiểm tra cau_hinh.yaml
|       |-- lop_co_so.py           # Lớp trừu tượng (ABC) và hệ thống ngoại lệ riêng
|       |-- nap.py                 # Lớp nạp Crossref JSON, DOAJ CSV, khách API có cache
|       |-- lam_sach.py            # 5 bước làm sạch (BuocLamSach) và QuyTrinhLamSach
|       |-- ror.py                 # ChiMucRor: tra cứu ROR offline đơn nghĩa
|       |-- ghep_doaj.py           # BoGhepNguon: ghép DOAJ theo ISSN có checksum
|       |-- lien_quan.py           # Bộ lọc liên quan chủ đề theo từ khoá
|       |-- chuan_bi.py            # BoChuanBi: điều phối giai đoạn lam-sach theo lô
|       |-- phan_tich.py           # BoTongHop, BoTraLoiCauHoi: tính b1–b4, CR5/CR10
|       |-- nhay_cam.py            # Phân tích độ nhạy theo độ đầy đủ affiliation
|       |-- bieu_do.py             # NguoiVeBieuDo: xuất biểu đồ PNG (180 dpi)
|       |-- ket_qua.py             # BoKetQua: điều phối phan-tich, kiểm tra bất biến, bieu-do
|       |-- pipeline.py            # Pipeline: điều phối toàn quy trình và ghi tom_tat.json
|       `-- mo_hinh.py             # Phần mở rộng tham khảo ngoài phạm vi chấm điểm (mục 2.2)
|-- tests/
|   |-- du_lieu_mau/               # Tệp mẫu thực Crossref/DOAJ/ROR (< 100 KB mỗi tệp)
|   |-- conftest.py
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_bieu_do.py
|   |-- test_ror.py
|   |-- test_lien_quan.py
|   |-- test_nhay_cam.py
|   `-- test_pipeline.py
|-- notebooks/
|   |-- 1.0-khao-sat-ban-dau.ipynb
|   |-- 1.1-khao-sat-crossref.ipynb
|   |-- 1.2-khao-sat-doaj.ipynb
|   |-- 1.3-khao-sat-ror.ipynb
|   `-- 2.0-phan-tich-va-danh-gia.ipynb
|-- ket_qua/
|   |-- hinh/                      # 5 biểu đồ PNG (h1–h5, 180 dpi)
|   |-- bang/                      # Bảng kết quả CSV (b1–b4 và bảng phụ)
|   |-- tom_tat.json               # Tổng hợp kết quả đúng 13 khoá mục 5.4 (UTF-8)
|   |-- chi_tiet_chay.json         # Chi tiết metadata, thời gian từng bước và panel độ nhạy
|   `-- nhat_ky.log                # Nhật ký chi tiết lần chạy gần nhất
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Tên lớp | Tệp chứa | Trách nhiệm trong một câu |
|---|---|---|
| `LoiDuAn` | `src/cong_bo_ml/lop_co_so.py` | Lớp ngoại lệ gốc của dự án kế thừa `Exception` để thông báo lỗi có kiểm soát cho người dùng. |
| `ThieuCotError` | `src/cong_bo_ml/lop_co_so.py` | Ngoại lệ phát ra khi bảng dữ liệu thiếu một hoặc nhiều cột bắt buộc. |
| `DuLieuRongError` | `src/cong_bo_ml/lop_co_so.py` | Ngoại lệ phát ra khi nguồn dữ liệu rỗng hoặc không còn bản ghi hợp lệ sau lọc. |
| `LoiApiError` | `src/cong_bo_ml/lop_co_so.py` | Ngoại lệ phát ra khi tải nguồn API thất bại, sai checksum hoặc cấu hình lệch cache. |
| `NguonDuLieu` | `src/cong_bo_ml/lop_co_so.py` | Lớp trừu tượng (`ABC`) định nghĩa giao diện `doc()` chung cho mọi nguồn dữ liệu đầu vào. |
| `BuocLamSach` | `src/cong_bo_ml/lop_co_so.py` | Lớp trừu tượng (`ABC`) định nghĩa giao diện `ap_dung(df)` cho từng bước làm sạch độc lập. |
| `CauHinh` | `src/cong_bo_ml/cau_hinh.py` | Đọc, kiểm tra khoá bắt buộc trong `cau_hinh.yaml` và cung cấp đường dẫn cùng `seed` tái lập. |
| `NguonCrossrefJson` | `src/cong_bo_ml/nap.py` | Lớp con `NguonDuLieu` đọc các trang JSON Crossref từ cache theo lô hoặc toàn bộ thành DataFrame. |
| `NguonDoajCsv` | `src/cong_bo_ml/nap.py` | Lớp con `NguonDuLieu` đọc tệp CSV tạp chí DOAJ với kiểu chuỗi nguyên vẹn. |
| `KhachApiCrossref` | `src/cong_bo_ml/nap.py` | Tải dữ liệu Crossref theo cursor, tải DOAJ/ROR kèm kiểm tra checksum và cơ chế tiếp tục (resume). |
| `BuocChuanKieu` | `src/cong_bo_ml/lam_sach.py` | Lớp con `BuocLamSach` làm phẳng JSON Crossref, chuẩn hoá DOI/ISSN/ngày và trích xuất quốc gia ban đầu. |
| `BuocChuanVanBan` | `src/cong_bo_ml/lam_sach.py` | Lớp con `BuocLamSach` gộp khoảng trắng tiêu đề, bỏ ký hiệu `™®©` tên tạp chí và bỏ thẻ XML/JATS trong abstract. |
| `BuocBoTrung` | `src/cong_bo_ml/lam_sach.py` | Lớp con `BuocLamSach` loại bản ghi thiếu hoặc sai định dạng DOI và khử trùng theo DOI (giữ bản đầu). |
| `BuocXuLyThieu` | `src/cong_bo_ml/lam_sach.py` | Lớp con `BuocLamSach` ép kiểu số cho các cột đếm và chuyển giá trị âm/sai kiểu thành `NA` thay vì điền 0. |
| `BuocChuanDanhMuc` | `src/cong_bo_ml/lam_sach.py` | Lớp con `BuocLamSach` chuẩn hoá chuỗi mã quốc gia ISO-3 duy nhất và sắp xếp thứ tự. |
| `QuyTrinhLamSach` | `src/cong_bo_ml/lam_sach.py` | Chứa và thực thi tuần tự danh sách `BuocLamSach` mà không sửa đổi DataFrame đầu vào. |
| `ChiMucRor` | `src/cong_bo_ml/ror.py` | Nạp chỉ mục ROR từ tệp ZIP để bổ sung mã quốc gia qua ROR ID hoặc tên tổ chức chính xác, đơn nghĩa. |
| `BoGhepNguon` | `src/cong_bo_ml/ghep_doaj.py` | Ghép bảng bài báo với snapshot DOAJ theo ISSN hợp lệ, gắn nhãn rõ trường hợp không khớp hoặc mơ hồ. |
| `BoChuanBi` | `src/cong_bo_ml/chuan_bi.py` | Điều phối giai đoạn `lam-sach` theo lô: làm sạch, lọc năm/chủ đề/rút bài, ROR, ghép DOAJ và ghi log. |
| `BoTongHop` | `src/cong_bo_ml/phan_tich.py` | Tổng hợp đếm số bài báo theo danh sách cột chỉ định kèm kiểm tra cột và dữ liệu rỗng. |
| `BoTraLoiCauHoi` | `src/cong_bo_ml/phan_tich.py` | Tính các bảng kết quả `b1–b4`, chỉ số tập trung `CR5/CR10`, nhóm quốc gia và tóm tắt trả lời câu hỏi. |
| `NguoiVeBieuDo` | `src/cong_bo_ml/bieu_do.py` | Vẽ và lưu bốn biểu đồ PNG chính (`H1–H4`) ở độ phân giải cấu hình từ các bảng kết quả. |
| `BoKetQua` | `src/cong_bo_ml/ket_qua.py` | Điều phối giai đoạn `phan-tich` và `bieu-do`, kiểm tra bất biến số liệu và cập nhật bản tóm tắt. |
| `Pipeline` | `src/cong_bo_ml/pipeline.py` | Điều phối chạy từng giai đoạn hoặc `tat-ca` qua thư mục tạm nguyên tử và ghi `ket_qua/tom_tat.json`. |
| `MoHinhDuBao` | `src/cong_bo_ml/mo_hinh.py` | Phần mở rộng tham khảo ngoài phạm vi chấm điểm (mục 2.2), chỉ chạy khi gọi riêng từ Python. |

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó (và hệ quả của cách khác) |
|---|---|---|
| **Giá trị thiếu (`gia_tri_thieu`: 614.970 ô)** ở các trường ngày, trích dẫn, tài liệu tham khảo và quốc gia | Giữ `NA` cho cột số (`citation_count`, `reference_count`, `num_countries`); chọn năm theo thứ tự ưu tiên `issued → published-online → published-print`; bổ sung quốc gia qua ROR ID/tên đơn nghĩa và trường `place`; giữ nhóm `unknown`. | Nếu điền `0` cho trích dẫn thiếu sẽ kéo giảm trung vị/Q1–Q3; nếu xoá bài thiếu quốc gia sẽ mất 69,9% mẫu và làm sai lệch cơ cấu DOAJ/trích dẫn. |
| **Bản ghi trùng (`ban_ghi_trung`: 12 dòng)** và DOI không chuẩn hoá | Chuẩn hoá DOI về chữ thường dạng `10.xxxx/...`, loại dòng thiếu/sai định dạng DOI và khử trùng giữ bản xuất hiện đầu tiên cả trong lô lẫn xuyên 96 lô. | Đảm bảo mỗi DOI duy nhất một dòng; nếu giữ bản trùng sẽ đếm lặp sản lượng quốc gia và làm sai trọng số `fractional = 1/k`. |
| **Kiểu dữ liệu sai (`kieu_sai`: 0 ô)** ở cột số đếm và ISSN sai định dạng/checksum | Ép kiểu bằng `pd.to_numeric(..., errors='coerce')`, chuyển số âm thành `NA`; chuẩn hoá ISSN về 8 ký tự và kiểm tra chữ số kiểm tra mod-11 trước khi ghép DOAJ. | Ngăn lỗi kiểu dữ liệu khi tổng hợp thống kê; nếu không kiểm checksum ISSN sẽ gây ghép nhầm tạp chí DOAJ. |
| **Danh mục & văn bản chưa chuẩn hoá (`danh_muc_chuan_hoa`: 424.659 ô)**: tên tạp chí có xuống dòng/`™®©`, abstract chứa thẻ JATS, tên nước đa dạng (`USA`, `P.R. China`, `GA, USA`) | Gộp khoảng trắng, bỏ ký hiệu `™®©`, giải mã HTML và bỏ thẻ `<jats:...>`; ánh xạ bí danh nước về mã ISO-3 chuẩn (tránh nhầm bang `GA` thành Gabon). | Nếu giữ nguyên văn bản thô sẽ tách một tạp chí/quốc gia thành nhiều nhóm rời rạc và làm giảm khả năng khớp từ khoá chủ đề hoặc tên ROR. |
| **Nhiễu ngoài chủ đề, bài rút & khoá không khớp DOAJ**: 428.600 bản ngoài chủ đề ML, 2.334 bài rút, 237.633 bài không khớp/mơ hồ ISSN | Lọc bài khớp từ khoá ML trên tiêu đề/tóm tắt/chủ đề (`loc_chu_de: true`), loại bài khớp tiền tố tiêu đề rút bài; gắn nhãn tường minh `NOT_MATCHED_DOAJ` và `ambiguous_issn` (không gán DOAJ). | Nếu không lọc chủ đề sẽ giữ ~56% bài không liên quan học máy; nếu bỏ im lặng khoá không khớp sẽ làm sai tỷ lệ OA và mất 71,1% mẫu. |

## Ket qua chinh

Các con số dưới đây khớp 100% với `ket_qua/tom_tat.json` và `ket_qua/chi_tiet_chay.json` của lần chạy đầy đủ (`seed: 42`, thời gian chạy `tat-ca`: **245,72 giây** < 5 phút):

- **Quy mô sau làm sạch (`so_dong_tho` → `so_dong_sach`):** từ **765.181** bản ghi Crossref (đủ 767/767 trang, 2019–2024), loại **12** bản ghi trùng DOI, **0** bài ngoài giai đoạn, **428.600** bài ngoài chủ đề học máy và **2.334** bài khớp quy tắc tiêu đề rút bài → còn **334.235** DOI phân tích (tăng liên tục từ **20.812** bài năm 2019 lên **96.953** bài năm 2024).
- **Sản lượng quốc gia & mức độ tập trung (`b1`, Crossref + ROR):** xác định được quốc gia cho **100.475** DOI (**30,1%**; tăng từ 90.582 trước ROR lên 98.829 sau ROR và 100.475 sau `place`). Quốc gia dẫn đầu là **China** (**34.854** lượt full; **29.678,4** fractional), theo sau là **United States** (**18.350** full; **13.664,0** fractional), **India** (**8.878**), **Korea, Republic of** (**6.186**) và **United Kingdom** (**6.171**). Chỉ số tập trung **CR5 full = 52,71%** (`0.5271`), **CR10 full = 66,14%** (**CR5 fractional = 58,81%**).
- **Hợp tác quốc tế (`b2`, Crossref + ROR):** ghi nhận **27.602** DOI hợp tác quốc tế (**27,47%** trên 100.475 DOI biết quốc gia), biến động theo năm từ **24,5%** (2019) lên đỉnh **29,2%** (2022) rồi **26,7%** (2024).
- **Cơ cấu DOAJ/APC trên bài Crossref (`b2`, `b3`):** trong 334.235 DOI có **87.173** DOI thuộc DOAJ có APC (**26,1%**), **9.429** DOI thuộc DOAJ không APC (**2,8%**), **0** chưa rõ và **237.633** DOI không khớp DOAJ (**71,1%**; trong đó 52.036 DOI vẫn có URL Creative Commons). Toàn bộ 15/15 ô của `b3` đều có `n ≥ 30`; nhóm nước ngoài top 10 (`rest`) có tỷ lệ `DOAJ_APC_YES` cao hơn nhóm `top10_any` cả khi một quốc gia (**46,3%** vs **35,0%**) lẫn khi hợp tác quốc tế (**55,4%** vs **39,8%**).
- **Phân bố trích dẫn Crossref theo nhóm DOAJ/APC (`b4`):** trên 18 nhóm (6 năm × 3 trạng thái, 0 ô < 30), thứ tự trung vị và tỷ lệ Top 20% cùng năm nhất quán qua cả 6 năm: **`DOAJ_APC_YES`** cao nhất (trung vị 32,0 năm 2019 → 9,0 năm 2024; Top 20%: **22,8%–26,8%**), kế đến **`NOT_MATCHED_DOAJ`** (12,0 → 5,0; Top 20%: **19,1%–19,5%**) và thấp nhất là **`DOAJ_APC_NO`** (5,5 → 2,0; Top 20%: **5,3%–8,8%**).
- **Phân tích độ nhạy affiliation (`h5`):** tập tạp chí–năm đạt ngưỡng (≥ 30 DOI và ≥ 80% đủ affiliation cho mọi tác giả) gồm **61.256** DOI (từ 22 tạp chí năm 2019 lên 204 tạp chí năm 2024); **panel cố định 2022–2024 gồm 97 tạp chí** (**36.974** DOI). Tỷ trọng `fractional_share` của China giai đoạn 2022→2024 đều tăng trên cả ba tập: toàn mẫu **30,8% → 33,6%**, tập đạt ngưỡng **35,6% → 39,3%**, panel cố định **30,0% → 35,9%**.

**Giới hạn của kết quả:**
- Bộ lọc từ khoá chịu ảnh hưởng từ độ phủ tóm tắt tăng theo năm (42,0% năm 2019 → 58,1% năm 2024).
- Tỷ lệ chưa xác định được quốc gia còn cao (**69,9%**) và phân bố không đều theo nhà xuất bản và năm (78,2% năm 2019 → 69,4% năm 2024).
- DOAJ và ROR là snapshot tại thời điểm tải, không phản ánh chính sách APC hay địa điểm lịch sử; không khớp DOAJ không đồng nghĩa tạp chí đóng; khác biệt trích dẫn mang tính mô tả và không chứng minh quan hệ nhân quả.

## Moi truong

- **Hệ điều hành đã kiểm thử:** Windows 11 (PowerShell) và Linux.
- **Phiên bản Python:** Python 3.12.10 (môi trường ảo `.venv`, 8 thư viện phụ thuộc ghim chính xác bằng `==` trong `requirements.txt`).
- **Kiểm thử & tái lập:** `pytest -q` qua hết **42/42** kiểm thử hoàn toàn offline trên dữ liệu mẫu trong `tests/du_lieu_mau/` (< 100 KB/tệp); lệnh `python chay.py --giai-doan tat-ca` hoàn thành trong **245,72 giây** (< 5 phút) với `seed: 42`, xuất đầy đủ `ket_qua/tom_tat.json` và `ket_qua/nhat_ky.log`.
