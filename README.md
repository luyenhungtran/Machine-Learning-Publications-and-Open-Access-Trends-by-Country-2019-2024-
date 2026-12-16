# Phân tích công bố Học máy và xu hướng Truy cập mở theo quốc gia giai đoạn 2019–2024 (MTH10605 — Nhóm 08, lớp 24TTH)

## Cau hoi phan tich

Trong toàn bộ tập kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024 sau lọc chủ đề, sản lượng theo quốc gia, tỷ lệ hợp tác quốc tế, cơ cấu truy cập mở theo DOAJ/APC và phân bố trích dẫn khác nhau ra sao giữa các nhóm?

## Nguon du lieu

Dự án hợp nhất **3 nguồn dữ liệu mở độc lập** (không chứa thông tin định danh cá nhân nhạy cảm, cho phép sử dụng học thuật):

1. **Crossref Works REST API** (`https://api.crossref.org/works`, giấy phép CC0 / dữ liệu thư mục mở): truy vấn `machine learning`, lọc `type:journal-article`, giai đoạn 2019–2024, phân trang bằng cursor (`rows=1000`, `tai_toan_bo: true` — tải đầy đủ **765.181** bản ghi thô trên **767** trang JSON, 3.090.289.097 byte, tải ngày 12/12/2026). Lưu nguyên trạng trong `data/toan_bo_crossref/data/raw/crossref_works/`.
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

## Cach chay

Hai notebook [tổng quan](notebooks/1.0-khao-sat-ban-dau.ipynb) và [phân tích](notebooks/2.0-phan-tich-va-danh-gia.ipynb) đọc trực tiếp các bảng và hình đã lưu trong Git. Để chạy lại từ dữ liệu thô, xem [hướng dẫn lấy và kiểm tra dữ liệu](data/raw/CACH_LAY_DU_LIEU.md).

### Cài đặt

Tạo môi trường ảo bằng Python 3.12. Trên Windows PowerShell chạy `py -3.12 -m venv .venv` và `.venv\Scripts\Activate.ps1`. Trên Linux/macOS chạy `python3.12 -m venv .venv` và `source .venv/bin/activate`. Từ thư mục chứa `chay.py`, chạy

```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

### Tái lập số liệu của nhóm

Giải nén gói dữ liệu riêng vào thư mục gốc, sau đó chạy

```bash
python tai_lieu/kiem_tra_du_lieu.py
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Nếu chưa có bộ dữ liệu, dùng `python chay.py --giai-doan nap` trong một bản sao sạch để tải mới qua Internet. Kết quả có thể thay đổi theo thời điểm truy vấn. Mặc định `crossref.tai_toan_bo: true` tải hết các năm vào `data/toan_bo_crossref/data/`. Khi đặt `false`, trần `tran_nam` áp dụng cho mẫu nhỏ ở `data/raw/`.

Giai đoạn `tat-ca` chạy offline theo thứ tự `lam-sach`, `phan-tich`, `bieu-do`. Có thể chạy riêng từng giai đoạn bằng `--giai-doan`. Các bảng chi tiết được bật mặc định bằng `xuat_bang_chi_tiet`. Bốn bảng chính và năm hình được liệt kê trong [tóm tắt](ket_qua/tom_tat.json). Danh sách bảng của từng bước có trong [chi tiết lần chạy](ket_qua/chi_tiet_chay.json).

### Notebook

- Mở 1.0 để xem lý do lọc và cỡ mẫu. Chạy 1.1 để tạo `data/interim/crossref_flags.csv.gz`, sau đó mới chạy 1.2 và 1.3.
- Mở 2.0 để xem kết quả và giới hạn. Sau khi đổi nguồn dữ liệu, chạy lại các notebook và đối chiếu các nhận xét định lượng với bảng mới.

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
|   |-- raw/                       # Hướng dẫn lấy dữ liệu, mẫu giới hạn nếu có
|   |-- toan_bo_crossref/data/     # 767 trang JSON và metadata của bản đầy đủ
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
|   |-- test_chay.py
|   |-- test_ghi_ket_qua.py
|   |-- test_giao_dien.py
|   |-- test_ket_qua_cong_bo.py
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
    |-- du_lieu_2026-12-12.sha256
    |-- kiem_tra_du_lieu.py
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
| `Pipeline` | `src/cong_bo_ml/pipeline.py` | Điều phối chạy từng giai đoạn hoặc `tat-ca` qua thư mục tạm, phục hồi khi ghi lỗi và ghi `ket_qua/tom_tat.json`. |
| `MoHinhDuBao` | `src/cong_bo_ml/mo_hinh.py` | Phần mở rộng tham khảo ngoài phạm vi chấm điểm (mục 2.2); giai đoạn phan-tich chỉ chạy khi bật `model.bat` trong `cau_hinh.yaml` (mặc định tắt), kết quả ghi `b_ket_qua_mo_hinh.csv`, `b_tam_quan_trong.csv`. |

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó (và hệ quả của cách khác) |
|---|---|---|
| **Giá trị thiếu (`gia_tri_thieu`: 615.049 ô)** ở các trường ngày, trích dẫn, tài liệu tham khảo và quốc gia | Giữ `NA` cho cột số (`citation_count`, `reference_count`, `num_countries`); chọn năm theo thứ tự ưu tiên `issued → published-online → published-print`; bổ sung quốc gia qua ROR ID/tên đơn nghĩa và trường `place`; giữ nhóm `unknown`. | Nếu điền `0` cho trích dẫn thiếu sẽ kéo giảm trung vị/Q1–Q3; nếu xoá bài thiếu quốc gia sẽ mất 69,9% mẫu và làm sai lệch cơ cấu DOAJ/trích dẫn. |
| **Kiểm tra trùng lặp (`ban_ghi_trung`: 0 dòng)** và DOI không chuẩn hoá | Chuẩn hoá DOI về chữ thường dạng `10.xxxx/...`, loại dòng thiếu/sai định dạng DOI và loại trùng, giữ bản xuất hiện đầu tiên cả trong lô lẫn xuyên 96 lô. | Đảm bảo mỗi DOI duy nhất một dòng; nếu giữ bản trùng sẽ đếm lặp sản lượng quốc gia và làm sai trọng số `fractional = 1/k`. |
| **Kiểu dữ liệu sai (`kieu_sai`: 0 ô)** ở cột số đếm và ISSN sai định dạng/checksum | Ép kiểu bằng `pd.to_numeric(..., errors='coerce')`, chuyển số âm thành `NA`; chuẩn hoá ISSN về 8 ký tự và kiểm tra chữ số kiểm tra mod-11 trước khi ghép DOAJ. | Ngăn lỗi kiểu dữ liệu khi tổng hợp thống kê; nếu không kiểm checksum ISSN sẽ gây ghép nhầm tạp chí DOAJ. |
| **Danh mục & văn bản chưa chuẩn hoá (`danh_muc_chuan_hoa`: 424.676 ô)**: tên tạp chí có xuống dòng/`™®©`, abstract chứa thẻ JATS, tên nước đa dạng (`USA`, `P.R. China`, `GA, USA`) | Gộp khoảng trắng, bỏ ký hiệu `™®©`, giải mã HTML và bỏ thẻ `<jats:...>`; ánh xạ bí danh nước về mã ISO-3 chuẩn (tránh nhầm bang `GA` thành Gabon). | Nếu giữ nguyên văn bản thô sẽ tách một tạp chí/quốc gia thành nhiều nhóm rời rạc và làm giảm khả năng khớp từ khoá chủ đề hoặc tên ROR. |
| **Nhiễu ngoài chủ đề, bài rút & khoá không khớp DOAJ**: 428.618 bản ngoài chủ đề ML, 2.332 bài rút, 237.629 bài không khớp/mơ hồ ISSN | Lọc bài khớp từ khoá ML trên tiêu đề/tóm tắt/chủ đề (`loc_chu_de: true`), loại bài khớp tiền tố tiêu đề rút bài; gắn nhãn tường minh `NOT_MATCHED_DOAJ` và `ambiguous_issn` (không gán DOAJ). | Khoảng 56% bản ghi không khớp bộ từ khóa. Nếu loại các bài không khớp, mẫu sẽ mất 71,1% số bài và tỷ lệ OA sẽ bị sai lệch. |

## Ket qua chinh

Từ **765.181 DOI duy nhất**, nhóm giữ **334.231 bài** sau khi loại 428.618 bản ghi không khớp từ khóa và 2.332 tiêu đề khớp quy tắc rút bài. Số bài tăng từ 20.807 năm 2019 lên 96.953 năm 2024. Kết quả mô tả tập bài tìm được qua truy vấn Crossref.

| Câu hỏi | Kết quả trong mẫu |
|---|---|
| Xác định được quốc gia cho bao nhiêu DOI? | Từ tên cơ quan có 90.563 DOI, sau đối chiếu ROR có 98.822 và sau khi bổ sung `place` có 100.470 DOI (30,1%). |
| Quốc gia nào dẫn đầu? | [Bảng B1](ket_qua/bang/b1_san_luong_quoc_gia.csv) ghi nhận Trung Quốc có 34.858 bài, Hoa Kỳ 18.352 và Ấn Độ 8.878. Năm nước đầu chiếm 52,74% số lượt gán quốc gia. |
| Hợp tác quốc tế phổ biến ra sao? | [Bảng B2](ket_qua/bang/b2_xu_huong_oa_theo_nam.csv) ghi nhận 27.581 trong 100.470 bài biết quốc gia có từ hai nước trở lên (27,45%). Tỷ lệ này đạt 29,2% năm 2022, sau đó giảm còn 26,7% năm 2024. |
| Cơ cấu DOAJ và APC khác nhau thế nào? | Có 87.173 bài khớp tạp chí DOAJ thu APC, 9.429 bài khớp tạp chí không thu APC và 237.629 bài không khớp. Trong [B3](ket_qua/bang/b3_co_cau_oa_theo_nhom_quoc_gia.csv), tỷ lệ thuộc tạp chí thu APC ở nhóm hợp tác quốc tế ngoài top 10 là 55,4%, so với 39,8% khi có ít nhất một nước top 10. |
| Trích dẫn thay đổi ra sao? | Trong từng năm, nhóm DOAJ có APC có trung vị cao nhất, kế đến là nhóm không khớp và nhóm DOAJ không có APC. [Bảng B4](ket_qua/bang/b4_trich_dan_theo_hinh_thuc.csv) dùng phân vị 80 của cùng năm. Đồng hạng có thể khiến tỷ lệ đạt ngưỡng vượt 20%. |

### Độ nhạy và giới hạn

- 69,9% DOI còn thiếu quốc gia, với tỷ lệ thiếu khác nhau theo năm và tạp chí. Quy tắc nhận diện giữ tên mơ hồ như Georgia ở trạng thái chưa xác định khi chưa có bằng chứng khác.
- Trong [97 tạp chí cố định](ket_qua/bang/b_nhay_cam_affiliation_panel.csv) có 36.974 DOI giai đoạn 2022–2024, tỷ trọng phân số của Trung Quốc tăng từ 30,0% lên 36,0%. Toàn mẫu và tập tạp chí đạt ngưỡng theo năm cũng có cùng chiều tăng.
- Độ phủ tóm tắt thay đổi theo năm. [Đánh giá sơ bộ trên 100 DOI](ket_qua/bang/danh_gia_mau_loc.md) dùng cùng mẫu để điều chỉnh từ khóa nên cần một mẫu độc lập để đánh giá khả năng khái quát.
- DOAJ và ROR phản ánh thời điểm lấy dữ liệu. Không khớp DOAJ chưa đủ để kết luận bài báo đóng. APC là chính sách của tạp chí. Dữ liệu chưa xác nhận khoản thực trả hay tác động nhân quả của APC lên trích dẫn.

## Moi truong

Python 3.12.10, các phiên bản thư viện trong [requirements.txt](requirements.txt). Kiểm thử offline dùng dữ liệu mẫu trong `tests/du_lieu_mau/` và đối chiếu bảng đã xuất khi có kết quả đầy đủ. Xem [từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md) để tra định nghĩa và mẫu số.
