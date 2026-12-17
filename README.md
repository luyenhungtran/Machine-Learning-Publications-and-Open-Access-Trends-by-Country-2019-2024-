# Phân tích công bố Học máy và xu hướng Truy cập mở theo quốc gia giai đoạn 2019–2024 (MTH10605 — Nhóm 08, lớp 24TTH)

## Cau hoi phan tich

Trong toàn bộ tập kết quả truy vấn `machine learning` trên Crossref giai đoạn 2019–2024 sau lọc chủ đề, sản lượng theo quốc gia, tỷ lệ hợp tác quốc tế, cơ cấu truy cập mở theo DOAJ/APC và phân bố trích dẫn khác nhau ra sao giữa các nhóm?

## Nguon du lieu

Dự án hợp nhất **3 nguồn dữ liệu mở độc lập**:

1. **Crossref Works REST API** (`https://api.crossref.org/works`, giấy phép CC0 / dữ liệu thư mục mở): truy vấn `machine learning`, lọc `type:journal-article`, giai đoạn 2019–2024, phân trang bằng cursor (`rows=1000`, `tai_toan_bo: true` — tải đầy đủ **765.181** bản ghi thô trên **767** trang JSON, 3.090.289.097 byte, tải ngày 12/12/2026). Bản bàn giao lưu nguyên trạng trong `data/raw/crossref_works/`.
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

Dùng **Python 3.12.10 x64** và mở PowerShell tại thư mục chứa `chay.py`. Đặt [gói dữ liệu ngày 12/12/2026](../nhom08_data_2026-12-12.zip) cạnh thư mục dự án. Gói này đi cùng bản bàn giao ngoại tuyến. Xem [kích thước, SHA-256 và cách lấy dữ liệu](data/raw/CACH_LAY_DU_LIEU.md). Cần khoảng 6 GB trống để giải nén và chạy.

### Chuẩn bị một lần trên Windows

Dùng bản sao sạch. Trước khi giải nén, `data/` chỉ có hướng dẫn trong `raw/`. Khối lệnh dưới đây dừng nếu phát hiện dữ liệu có sẵn hoặc gói sai mã băm. Bước cài thư viện cần Internet hoặc bộ nhớ đệm của pip.

```powershell
$goi = '..\nhom08_data_2026-12-12.zip'
if ((Test-Path data\raw\crossref_works) -or (Test-Path data\external) -or (Test-Path data\toan_bo_crossref)) { throw 'Hay dung ban sao sach' }
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $goi).Hash -ne 'af2393aca0cc614619ff02eeebdb0b3a87e4a89a0fe6bb7cf6511f1ab76944c8') { throw 'Sai goi du lieu' }
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt -c tai_lieu/phu_thuoc_windows.txt
if ($LASTEXITCODE) { throw 'Loi cai thu vien' }
.\venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE) { throw 'Thieu phu thuoc' }
.\venv\Scripts\python.exe -m zipfile -e $goi .
if ($LASTEXITCODE) { throw 'Loi giai nen' }
.\venv\Scripts\python.exe tai_lieu/kiem_tra_du_lieu.py
if ($LASTEXITCODE) { throw 'Sai du lieu dau vao' }
```

### Chạy toàn bộ ngoại tuyến bằng một lệnh

Khi đã có `venv` và dữ liệu đúng, bắt đầu tại đây. Không cần chạy `nap`, mở notebook hay dùng bảng có sẵn.

```powershell
.\venv\Scripts\python.exe chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

`tat-ca` lần lượt chạy `lam-sach`, `phan-tich`, `bieu-do`. Theo dõi [nhật ký](ket_qua/nhat_ky.log), [tóm tắt](ket_qua/tom_tat.json) và [chi tiết](ket_qua/chi_tiet_chay.json) sau khi chạy. Mỗi lần chạy đầy đủ bắt đầu nhật ký mới. Các bước chạy lẻ ghi nối tiếp. Nhật ký cho biết số lô từng tiến trình xử lý.

### Kiểm chứng sau khi chạy

```powershell
.\venv\Scripts\python.exe -m pytest -q
.\venv\Scripts\python.exe tai_lieu/kiem_tra_du_lieu.py --ket-qua
```

Kiểm tra số dòng thô **765.181**, số dòng sạch **334.231** và seed **42**. Lệnh cuối đối chiếu SHA-256 của 4 CSV sạch, 16 CSV kết quả, 5 PNG và nội dung hai JSON với [mốc tham chiếu](tai_lieu/ket_qua_tham_chieu.sha256). Hai JSON được sắp khóa trước khi băm, bỏ trường thời gian chạy và quy đổi đường dẫn Crossref cũ về bố cục bàn giao. Tất cả số liệu đều tham gia đối chiếu. Kiểm tra từng byte của PNG áp dụng cho môi trường Windows đã ghim, vì phông chữ và hệ điều hành khác có thể làm thay đổi ảnh.

### Khi thử cấu hình khác

`crossref.so_tien_trinh: 3` chia 96 lô, mỗi lô tối đa 8 trang. Tiến trình chính ghép theo thứ tự trang, xử lý lại lô có DOI trùng với lô trước để giữ DOI đầu tiên trước khi lọc. Đặt `1` khi cần kiểm tra tuần tự. Chỉ dùng bộ đối chiếu tham chiếu với cấu hình và dữ liệu gốc.

- `phan_tich.so_nuoc_dan_dau` là số nguyên dương chọn nhóm dẫn đầu cho B1, B3, H1 và H3. Các tên cột cũ như `is_top10` và mã nhóm `top10_any` vẫn được giữ để đọc được các bảng đã công bố. CR5 và CR10 giữ nguyên định nghĩa.
- H5 mặc định lấy `plot.so_nuoc_h5` nước đầu theo thứ tự B1, tối đa bằng số nước trong bảng độ nhạy. Đặt `plot.quoc_gia_h5: [VNM, JPN]` để chỉ định nước và thứ tự, kể cả nước ngoài nhóm dẫn đầu. Dùng `[]` để trở lại chế độ tự động. Nước không có dữ liệu được ghi chú trên hình.
- Sau khi đổi nhóm dẫn đầu, chạy lại `tat-ca` để cập nhật cả các bảng xử lý. Nếu chỉ thay danh sách H5, chạy lại `phan-tich`, sau đó `bieu-do`. Xem tên hình của lần chạy mới trong `ket_qua/tom_tat.json`.

### Notebook

Các bảng khảo sát của notebook 1.1–1.3 và mẫu đánh giá thủ công không phải đầu vào của lệnh `tat-ca`. Thư mục `data/interim/` chỉ cần khi chạy khảo sát bổ sung.

- Mở 1.0 để xem lý do lọc và cỡ mẫu. Chạy 1.1 để tạo `data/interim/crossref_flags.csv.gz`, sau đó mới chạy 1.2 và 1.3.
- Mở 2.0 để xem kết quả và giới hạn. Sau khi đổi nguồn dữ liệu, chạy lại các notebook và đối chiếu các nhận xét định lượng với bảng mới.

## Cau truc thu muc

```text
nhom08_cong_bo_hoc_may/
|-- README.md
|-- PHAN_CONG.md
|-- DUONG_DAN_KHO.txt
|-- pytest.ini
|-- requirements.txt
|-- cau_hinh.yaml
|-- chay.py                        # Điểm vào duy nhất (argparse + logging)
|-- .gitignore
|-- data/
|   |-- raw/                       # Hướng dẫn và 767 trang trong crossref_works/
|   |-- external/                  # DOAJ CSV, ROR ZIP và metadata của ba nguồn
|   |-- interim/                   # Dữ liệu trung gian sinh từ notebook khảo sát
|   `-- processed/                 # Bảng sạch: works, works_enriched, work_country, journal_lookup
|-- src/
|   `-- cong_bo_ml/
|       |-- __init__.py            # Xuất 6 hàm công khai qua __all__ (mục 5.2)
|       |-- cau_hinh.py            # CauHinh: đọc & kiểm tra cau_hinh.yaml
|       |-- lop_co_so.py           # Lớp trừu tượng (ABC) và hệ thống ngoại lệ riêng
|       |-- nap.py                 # Lớp nạp Crossref JSON, DOAJ CSV, khách API có cache
|       |-- lam_sach.py            # QuyTrinhLamSach, 5 bước và ThongKeLamSach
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
|   |-- test_ban_giao.py
|   |-- test_chat_luong_du_lieu.py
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
    |-- BAO_CAO.pdf
    |-- Slide.pdf
    |-- phu_thuoc_windows.txt
    |-- tep_dau_vao.tsv
    |-- ket_qua_tham_chieu.sha256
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
| `QuyTrinhLamSach` | `src/cong_bo_ml/lam_sach.py` | Chứa và thực thi danh sách `BuocLamSach` theo thứ tự, ghi rõ vị trí bước gặp lỗi. |
| `ThongKeLamSach` | `src/cong_bo_ml/lam_sach.py` | Đối chiếu hai bảng trước và sau theo DOI để đếm ô thiếu, dòng trùng, sai kiểu và ô chuẩn hóa. |
| `ChiMucRor` | `src/cong_bo_ml/ror.py` | Nạp chỉ mục ROR từ tệp ZIP để bổ sung mã quốc gia qua ROR ID hoặc tên tổ chức chính xác, đơn nghĩa. |
| `BoGhepNguon` | `src/cong_bo_ml/ghep_doaj.py` | Ghép bảng bài báo với snapshot DOAJ theo ISSN hợp lệ, gắn nhãn rõ trường hợp không khớp hoặc mơ hồ. |
| `BoChuanBi` | `src/cong_bo_ml/chuan_bi.py` | Điều phối giai đoạn `lam-sach` theo lô: làm sạch, lọc năm/chủ đề/rút bài, ROR, ghép DOAJ và ghi log. |
| `BoTongHop` | `src/cong_bo_ml/phan_tich.py` | Tổng hợp đếm số bài báo theo danh sách cột chỉ định kèm kiểm tra cột và dữ liệu rỗng. |
| `BoTraLoiCauHoi` | `src/cong_bo_ml/phan_tich.py` | Tính các bảng kết quả `b1–b4`, chỉ số tập trung `CR5/CR10`, nhóm quốc gia và tóm tắt trả lời câu hỏi. |
| `NguoiVeBieuDo` | `src/cong_bo_ml/bieu_do.py` | Vẽ và lưu bốn biểu đồ PNG chính (`H1–H4`) ở độ phân giải cấu hình từ các bảng kết quả. |
| `BoKetQua` | `src/cong_bo_ml/ket_qua.py` | Điều phối giai đoạn `phan-tich` và `bieu-do`, kiểm tra bất biến số liệu và cập nhật bản tóm tắt. |
| `Pipeline` | `src/cong_bo_ml/pipeline.py` | Điều phối chạy từng giai đoạn hoặc `tat-ca` qua thư mục tạm, phục hồi khi ghi lỗi và ghi `ket_qua/tom_tat.json`. |
| `MoHinhDuBao` | `src/cong_bo_ml/mo_hinh.py` | Phần mở rộng tham khảo ngoài phạm vi chấm điểm (mục 2.2), chỉ chạy khi gọi riêng từ Python. |

### Cách kiểm tra quy trình khi chạy

`BoChuanBi` dùng cùng một `QuyTrinhLamSach` cho chế độ tuần tự và song song. Mỗi bước kế thừa `BuocLamSach` và cài đặt `ap_dung`. Có thể thay thứ tự hoặc thêm bước bằng cách truyền danh sách bước khác cho quy trình.

- Trong `ket_qua/nhat_ky.log`, `len(quy_trinh)` cho biết số bước và `repr(quy_trinh)` hiển thị tên các bước theo thứ tự thực hiện. Nếu một bước phát sinh ngoại lệ của dự án, nhật ký ghi thêm vị trí và tên bước để truy tìm lỗi.
- `len(chi_muc)` đếm ID tổ chức. `repr(chi_muc)` tóm tắt số ID và tên đơn nghĩa của chỉ mục ROR. Khi chỉ mục rỗng, chương trình cảnh báo và vẫn xét trường `place`.

## Quyet dinh lam sach du lieu

### Ba loại khuyết tật quan sát được

Đơn vị chính là bài báo có DOI. Một bài còn có các bản ghi con về ISSN và cơ quan công tác. Khi đếm dữ liệu lặp, nhóm xét đúng khóa của từng loại bản ghi. Tất cả số liệu dưới đây dùng bản nguồn ngày 12/12/2026.

| Khuyết tật và bằng chứng | Cách xử lý | Lý do và hệ quả của cách khác |
|---|---|---|
| Thiếu dữ liệu. Có 615.049 ô thiếu ở bốn trường ngày, trích dẫn, tài liệu tham khảo và số nước trước lọc và trước ROR. | Ưu tiên `issued`, sau đó ngày trực tuyến rồi ngày in. Giữ độ chi tiết thực có. Số đếm thiếu giữ NA. Bổ sung quốc gia từ ROR rồi địa điểm, giữ nhóm chưa rõ. | Gán 0 cho số thiếu làm sai phân bố. Xóa 233.761 DOI chưa rõ nước sau lọc sẽ làm mất 69,9% mẫu và có thể lệch cơ cấu APC. |
| Bản ghi con trùng. Có 18.272 lượt ISSN thừa khi xét đúng cặp DOI và ISSN, cùng 1.400 bản ghi cơ quan lặp nguyên nội dung trong danh sách của cùng một tác giả. | `BuocChuanKieu` dùng tập hợp ISSN hợp lệ đã qua mod-11 trong từng DOI. `countries` và `ChiMucRor.enrich` dùng tập hợp mã nước. Không gộp tác giả và không xóa bài vì một trường con lặp. | Trải thẳng các danh sách sẽ làm lặp quan hệ bài–tạp chí hoặc bài–nước. Xóa theo ISSN trên toàn bộ dữ liệu sẽ làm mất bài khác của cùng tạp chí. |
| Danh mục và văn bản chưa chuẩn hóa. Có 424.676 ô thay đổi khi so DOI, tên tạp chí và tóm tắt. | Chuẩn hóa DOI, gộp khoảng trắng, bỏ ký hiệu ™, ®, © ở tên tạp chí, giải mã HTML và bỏ thẻ JATS. Quy đổi bí danh nước sang ISO-3. | Biến thể cùng tên làm phân mảnh nhóm. Không suy Georgia từ một tên mơ hồ để tránh gán nhầm quốc gia. |

### Đối chiếu trước và sau

- Trên **334.231 DOI giữ lại**, dữ liệu thô chứa **476.313 lượt ISSN hợp lệ**. Sau loại lặp còn **469.522 cặp DOI–ISSN**, giảm đúng **6.791** lượt. Kiểm thử đối chiếu tập ISSN của từng DOI với `works.csv`, gồm cả bài thiếu ISSN. Không mất mã hợp lệ khác biệt.
- Ví dụ từ `2019_0000.json`, phần tử `message.items[315]` theo chỉ số từ 0. DOI `10.1109/tevc.2018.2808689` có `1089-778X` hai lần và `1941-0026` một lần. Trong `issn-type` có hai đối tượng giống hệt nhau, đều chỉ bản in và có giá trị `1089-778X`. Bảng sạch giữ `1089778X|19410026`.
- Khi yêu cầu **trùng toàn bộ đối tượng**, `issn-type` có **1.382** bản ghi lặp ở đầu vào, trong đó 182 thuộc mẫu giữ lại. Đây là phép đối chiếu bổ sung trên trường mô tả, không cộng vào số ISSN lặp. Thuật toán lấy mã từ `ISSN` và chỉ giữ quan hệ duy nhất.
- Với cơ quan công tác, chỉ so các đối tượng trong một danh sách `affiliation` của từng tác giả. Có 1.400 bản ghi lặp trên 559 DOI, trong đó 912 bản ghi lặp trên 362 DOI thuộc mẫu giữ lại. Hai tác giả cùng cơ quan vẫn được tính riêng. Đầu ra `work_country` có **141.160** cặp DOI–quốc gia duy nhất của 100.470 bài, mỗi bài có tổng trọng số bằng 1.
- Chỉ số `ban_ghi_trung = 0` trong `tom_tat.json` đếm dòng bài trùng DOI. `kieu_sai = 0` đếm ô có nội dung không thể chuyển sang số trong hai trường trích dẫn và tài liệu tham khảo. Không dùng mẫu thử lỗi làm bằng chứng cho dữ liệu gốc. Các số đếm bản ghi con được kiểm tra riêng, không thay đổi bốn chỉ số của hàm `thong_ke_lam_sach`.

### Những quyết định khác

| Tình huống | Cách xử lý | Lý do và hệ quả của cách khác |
|---|---|---|
| DOI thiếu, sai định dạng hoặc trùng | Bỏ khóa sai, giữ dòng hợp lệ đầu tiên trong lô và xuyên 96 lô. | Giữ nhiều bản sẽ đếm lặp công bố. Trong bộ này, không có dòng bị loại do DOI. |
| Số âm hoặc sai kiểu | Chuyển sang số, đặt giá trị không hợp lệ thành NA. | Gộp số không biết với 0 làm thay đổi trung vị và tỷ lệ không có trích dẫn. |
| Nhiễu chủ đề và bài có tiêu đề rút | Lọc từ khóa theo tiêu đề, tóm tắt, chủ đề rồi xét tiền tố tiêu đề. Ghi một lý do cuối cho mỗi bản ghi. | Giữ tất cả kết quả truy vấn sẽ đưa cả bài ngoài chủ đề vào mẫu. Lọc từ khóa có thể bỏ sót bài và quy tắc tiêu đề không phát hiện mọi trường hợp rút bài. |
| Khóa ghép DOAJ không xác định duy nhất | Hợp các ứng viên từ ISSN bản in và điện tử theo chỉ mục dòng DOAJ. Chỉ nhận kết quả có đúng một ứng viên. | Chọn dòng đầu có thể gán nhầm APC, ghép mọi dòng làm tăng số bài. Không khớp chưa đủ để kết luận bài báo đóng. |
| Tên tổ chức trùng giữa nhiều nước hoặc xung đột địa điểm | Ưu tiên ID ROR, chỉ dùng tên khớp chính xác đơn nghĩa theo nước và đủ dài, xét địa điểm ở bước cuối. | Khớp gần đúng có thể tăng độ phủ nhưng gán nhầm quốc gia. Vì vậy nhóm công bố cả tỷ lệ chưa nhận diện. |

**Cân đối dòng.** 765.181 bản ghi đầu vào gồm 428.618 ngoài chủ đề, 2.332 bài có tiêu đề khớp quy tắc rút bài và 334.231 bài giữ lại. Bốn trạng thái DOAJ/APC được gán sau bước lọc. Trong 334.231 bài có 96.602 bài khớp duy nhất, 237.627 bài không tìm được ứng viên và 2 bài có nhiều ứng viên. Hai nhóm cuối tạo thành 237.629 bài `NOT_MATCHED_DOAJ`. Tất cả DOI giữ nguyên sau ghép.

### Tự kiểm tra phần làm sạch

Sau `tat-ca`, có thể chạy riêng các kiểm thử dưới đây từ thư mục dự án để xem số đếm. Bộ `pytest -q` cũng chạy các kiểm thử này. Việc đọc lại 767 trang phục vụ kiểm chứng và nằm ngoài thời gian chạy pipeline.

```powershell
.\venv\Scripts\python.exe -m pytest -q -s tests/test_chat_luong_du_lieu.py
```

Đối chiếu [từ điển 20 bảng](tai_lieu/tu_dien_du_lieu.md), [lý do lọc](ket_qua/bang/b_ly_do_loc.csv) và [nhật ký](ket_qua/nhat_ky.log). Công cụ chỉ đọc đầu vào, báo số tổng hợp và không xuất tên tác giả.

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
- Độ phủ tóm tắt thay đổi theo năm. Đánh giá sơ bộ trên 100 DOI dùng cùng mẫu để điều chỉnh từ khóa nên cần một mẫu độc lập để đánh giá khả năng khái quát.
- DOAJ và ROR phản ánh thời điểm lấy dữ liệu. Không khớp DOAJ chưa đủ để kết luận bài báo đóng. APC là chính sách của tạp chí. Dữ liệu chưa xác nhận khoản thực trả hay tác động nhân quả của APC lên trích dẫn.

## Moi truong

Windows 11 x64 (build 26300), Python 3.12.10 x64. [requirements.txt](requirements.txt) ghim các gói trực tiếp. [Danh sách từ pip freeze](tai_lieu/phu_thuoc_windows.txt) cố định cả phụ thuộc gián tiếp khi cài trên Windows. Kiểm thử offline dùng dữ liệu mẫu trong `tests/du_lieu_mau/` và đối chiếu bảng đã xuất khi có kết quả đầy đủ. Xem [từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md) để tra định nghĩa và mẫu số.
