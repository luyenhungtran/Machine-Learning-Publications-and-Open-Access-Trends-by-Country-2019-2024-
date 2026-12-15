# Từ điển dữ liệu và mẫu số

Mọi bảng DOAJ/APC dùng snapshot tải tại thời điểm ghi trong metadata (`data/external/`), không phải trạng thái lịch sử tại năm xuất bản.

## 1. Bảng `works.csv` và `works_enriched.csv` (`data/processed/`)

Mỗi dòng tương ứng đúng một `doi` hợp lệ duy nhất sau khi làm sạch.

| Cột | Kiểu dữ liệu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | `string` | Định danh | Chuỗi thường khớp `^10\.\d{4,9}/\S+$` | Crossref DOI đã chuẩn hoá, duy nhất mỗi dòng. |
| `title` | `string` | Văn bản | Chuỗi không xuống dòng hoặc `NA` | Tiêu đề bài báo đã gộp khoảng trắng. |
| `publication_date` | `string` | Thời gian | `YYYY`, `YYYY-MM`, `YYYY-MM-DD` hoặc `NA` | Ngày xuất bản theo thứ tự ưu tiên `issued → published-online → published-print`. |
| `publication_year` | `int` | Năm | `[2019, 2024]` | Năm xuất bản trích từ `publication_date`. |
| `journal_title` | `string` | Văn bản | Chuỗi đã bỏ `™®©` hoặc `NA` | Tên tạp chí chuẩn hoá từ `container-title`. |
| `issn` | `string` | Định danh | Chuỗi mã 8 ký tự phân cách `\|` hoặc rỗng | Danh sách ISSN hợp lệ sau kiểm tra chữ số kiểm tra mod-11. |
| `publisher` | `string` | Văn bản | Chuỗi tự do hoặc `NA` | Tên nhà xuất bản từ Crossref. |
| `citation_count` | `float` / `Int64` | Lượt trích dẫn | `≥ 0` hoặc `NA` | Số trích dẫn (`is-referenced-by-count`), thiếu giữ `NA`, không điền 0. |
| `reference_count` | `float` / `Int64` | Tài liệu | `≥ 0` hoặc `NA` | Số tài liệu tham khảo, thiếu giữ `NA`, không điền 0. |
| `author_count` | `float` / `Int64` | Tác giả | `≥ 1` hoặc `NA` | Số tác giả khai báo trong Crossref. |
| `license` | `string` (JSON) | — | Chuỗi JSON mảng đối tượng | Thông tin giấy phép từ Crossref. |
| `subject` | `string` (JSON) | — | Chuỗi JSON mảng chuỗi | Danh mục chủ đề từ Crossref. |
| `abstract` | `string` | Văn bản | Chuỗi đã bỏ thẻ XML JATS (có thể rỗng) | Tóm tắt bài báo đã giải mã HTML và bỏ thẻ JATS. |
| `country_codes` | `string` | Mã ISO-3 | Các mã 3 chữ in hoa phân cách `\|` hoặc rỗng | Hợp quốc gia từ affiliation, ROR chính xác và trường `place`. |
| `country_before` | `string` | Mã ISO-3 | Các mã phân cách `\|` hoặc rỗng | Quốc gia suy từ thành phần cuối tên affiliation trước bước ROR. |
| `country_after_ror` | `string` | Mã ISO-3 | Các mã phân cách `\|` hoặc rỗng | Quốc gia sau khi bổ sung ROR ID / tên hiển thị đơn nghĩa dài ≥ 15 ký tự. |
| `num_countries` | `float` / `Int64` | Quốc gia | `≥ 1` hoặc `NA` | Số quốc gia xác định được trên bài; `NA` nếu chưa xác định. |
| `is_international` | `boolean` | — | `True`, `False`, `NA` | `True` khi `num_countries > 1`, `False` khi `= 1`, `NA` khi chưa rõ. |
| `has_affiliation` | `bool` | — | `True`, `False` | Bài có ít nhất một chuỗi affiliation không rỗng. |
| `affiliation_tat_ca_tac_gia` | `bool` | — | `True`, `False` | Bài có tác giả và mọi tác giả đều có ít nhất một affiliation khai báo. |
| `ror_id_match`, `ror_name_match`, `place_match` | `bool` | — | `True`, `False` | Cờ ghi nhận nguồn bổ sung quốc gia cho bài. |
| `has_country_before`, `has_country_after_ror`, `has_country_final` | `bool` | — | `True`, `False` | Cờ có ít nhất một quốc gia tại từng mốc xử lý. |
| `nam_chua_du` | `bool` | — | `True`, `False` | Đánh dấu bài thuộc năm cấu hình tải chưa đủ (`nam_chua_du_lieu`). |
| `apc_status` | `string` | Danh mục | `DOAJ_APC_YES`, `DOAJ_APC_NO`, `DOAJ_APC_UNKNOWN`, `NOT_MATCHED_DOAJ` | Trạng thái APC theo snapshot DOAJ hiện tại. |
| `match_status` | `string` | Danh mục | `unique_issn`, `ambiguous_issn`, `no_match` | Trạng thái khớp khoá ISSN với bảng DOAJ. |
| `doaj_title`, `apc_amount_raw`, `publisher_country`, `oa_start`, `doaj_added`, `doaj_updated`, `doaj_subjects`, `doaj_row` | `string` / `int` | — | Giá trị từ DOAJ hoặc `NA` | Siêu dữ liệu tạp chí tương ứng dòng khớp duy nhất trong DOAJ. |
| `country_group` | `string` | Danh mục | `top10_any`, `rest`, `unknown` | Có ít nhất một nước thuộc top 10 toàn kỳ (`top10_any`), chỉ nước ngoài top 10 (`rest`), hoặc chưa rõ (`unknown`). |

## 2. Bảng `work_country.csv` (`data/processed/`)

Mỗi dòng tương ứng một cặp `(doi, country_code)` duy nhất.

| Cột | Kiểu dữ liệu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | `string` | Định danh | Chuỗi DOI hợp lệ | Khoá liên kết tới bảng `works_enriched`. |
| `country_code` | `string` | Mã ISO-3 | 3 chữ in hoa (vd `CHN`, `USA`, `VNM`) | Mã quốc gia xác định được của bài. |
| `country_name` | `string` | Văn bản | Tên tiếng Anh chuẩn `pycountry` | Tên đầy đủ của quốc gia. |
| `country_confidence` | `string` | Danh mục | `name_country_tail`, `ror_exact`, `structured_place` | Nguồn xác định quốc gia theo thứ tự ưu tiên giảm dần. |
| `publication_year` | `int` | Năm | `[2019, 2024]` | Năm xuất bản của bài. |
| `fractional` | `float` | Trọng số bài | `(0, 1]` | Trọng số đếm phân số `1 / num_countries` (tổng theo mỗi DOI luôn bằng 1). |
| `is_top10` | `bool` | — | `True`, `False` | Quốc gia thuộc top 10 toàn kỳ theo `full counting`. |

## 3. Các bảng kết quả chính (`ket_qua/bang/`)

| Tệp bảng | Cột chính | Đơn vị & Miền giá trị | Ý nghĩa & Mẫu số |
|---|---|---|---|
| `b1_san_luong_quoc_gia.csv` | `country_code`, `country_name`, `full`, `fractional`, `rank`, `duoi_30`, `full_share`, `fractional_share`, `CR5_full`, `CR10_full`, `CR5_fractional`, `CR10_fractional`, `is_top10`, `year_2019..2024` | `full` ≥ 1 (bài); `fractional` > 0 (trọng số); `*_share`, `CR5_*`, `CR10_*` ∈ `[0, 1]` (tỷ lệ); `rank` ≥ 1 | Sản lượng theo quốc gia; `CR5`/`CR10` là tổng thị phần 5/10 nước dẫn đầu của từng phương pháp. Các cột `year_*` dùng full counting. |
| `b2_xu_huong_oa_theo_nam.csv` | `publication_year`, `total`, `<STATUS>`, `<STATUS>_share`, `<STATUS>_duoi_30`, `domestic`, `international`, `known_collaboration`, `collaboration_unknown`, `international_rate_known`, `unknown_collaboration_rate`, `doaj_matched`, `doaj_matched_share` | Số bài ≥ 0; tỷ lệ ∈ `[0, 1]` | Số và tỷ lệ từng nhãn DOAJ/APC trên tổng DOI từng năm (`domestic + international = known_collaboration`, `known_collaboration + collaboration_unknown = total`). |
| `b3_co_cau_oa_theo_nhom_quoc_gia.csv` | `country_group`, `is_international`, `apc_status`, `n`, `duoi_30`, `group_total`, `share` | `n`, `group_total` ≥ 1 (bài); `share` ∈ `[0, 1]` | Cơ cấu nhãn DOAJ/APC trong từng tổ hợp `country_group × is_international`. Nhóm có `n < 30` được đánh cờ `duoi_30`. |
| `b4_trich_dan_theo_hinh_thuc.csv` | `publication_year`, `apc_status`, `n`, `median`, `q1`, `q3`, `top20_rate`, `zero_count`, `n_known_collaboration`, `international_rate`, `n_unknown_collaboration`, `iqr`, `duoi_30` | `n`, `zero_count` ≥ 0 (bài); `q1`, `median`, `q3`, `iqr` ≥ 0 (lượt trích dẫn); `top20_rate`, `international_rate` ∈ `[0, 1]` | Phân bố trích dẫn trên DOI có `citation_count`; `top20_rate` là tỷ lệ bài đạt ≥ phân vị 80% cùng năm (có thể > 0,2 khi đồng hạng). |
| `b_apc_theo_don_vi.csv` | `country_group`, `currency`, `count`, `median` | `count` ≥ 1 (lượt); `median` ≥ 0 (đơn vị tiền tệ gốc) | Số lượt và trung vị mức APC công bố theo nhóm quốc gia × từng đơn vị tiền tệ riêng (không quy đổi ngoại tệ). |
| `b_co_mau.csv` | `bang`, `so_doi`, `so_dong_nhom`, `ghi_chu` | `so_doi` ≥ 0 (DOI); `so_dong_nhom` ≥ 0 hoặc `NA` | Tổng hợp cỡ mẫu và mẫu số sử dụng cho từng bảng kết quả và tập độ nhạy. |
| `b_ly_do_loc.csv` & `b_ly_do_loc_chu_de.csv` | `ly_do`, `so_bai` | `so_bai` ≥ 0 (bài) | Thống kê số bài bị loại theo từng lý do (ngoài năm, ngoài chủ đề, tiêu đề rút bài) và số bài giữ lại. |
| `b_quoc_gia_thieu_theo_publication_year.csv` | `publication_year`, `so_bai`, `truoc`, `sau_ror`, `sau_cung`, `khong_ro`, `ty_le_khong_ro` | Số bài ≥ 0; `ty_le_khong_ro` ∈ `[0, 1]` | Theo dõi độ bao phủ xác định quốc gia qua các bước theo từng năm. |
| `b_nhay_cam_affiliation_mau_so.csv` & `b_nhay_cam_affiliation_quoc_gia.csv` | `tap`, `nam`, `so_doi`, `so_tap_chi`, `ty_le_day_du_tat_ca_tac_gia`, `so_doi_biet_quoc_gia`, `full_share`, `fractional_share` | Số lượng ≥ 0; tỷ lệ ∈ `[0, 1]` hoặc `NA` khi `so_doi = 0` | Đối chiếu toàn mẫu, các cặp tạp chí–năm đạt ngưỡng (≥ 30 DOI và ≥ 80% đủ affiliation) và panel cố định 2022–2024. |

## 4. Định nghĩa 4 khoá trong `thong_ke_lam_sach` (`ket_qua/tom_tat.json`)

- `gia_tri_thieu` (`int`, ≥ 0, đơn vị: ô): tổng số ô `NA` ở 4 cột `publication_date`, `citation_count`, `reference_count`, `num_countries` trong bảng sau làm sạch.
- `ban_ghi_trung` (`int`, ≥ 0, đơn vị: dòng): số dòng DOI hợp lệ lặp ngoài bản đầu tiên (gộp cả trùng trong lô và trùng xuyên lô).
- `kieu_sai` (`int`, ≥ 0, đơn vị: ô): số ô trong `is-referenced-by-count` và `references-count` có giá trị nhưng không ép được sang kiểu số.
- `danh_muc_chuan_hoa` (`int`, ≥ 0, đơn vị: ô): tổng số ô bị thay đổi khi chuẩn hoá DOI (chữ hoa/tiền tố), `journal_title` (khoảng trắng/ký hiệu `™®©`) và `abstract` (thẻ XML JATS).
