# Từ điển dữ liệu và mẫu số

Mọi bảng DOAJ/APC dùng snapshot tải tại thời điểm ghi trong metadata, không phải trạng thái lịch sử.

## Bảng works và works_enriched
- `doi` (string): Crossref DOI chuẩn hóa, một dòng mỗi DOI hợp lệ.
- `title`, `abstract`, `subject`, `journal_title`, `publisher` (string): từ Crossref.
- `publication_date`, `publication_year`: ưu tiên `issued`, sau đó ngày trực tuyến rồi ngày in
  (`THU_TU_NGAY` trong lam_sach.py). Để trống nếu cả ba đều thiếu.
- `issn`: danh sách ISSN hợp lệ sau checksum, phân cách `|`; chuỗi rỗng nếu thiếu/không hợp lệ.
- `citation_count`, `reference_count`, `author_count`: số Crossref, không biết là NA, không thay bằng 0.
- `country_codes`: danh sách ISO-3 tổng hợp từ tên affiliation, tra cứu ROR chính xác và
  địa điểm có cấu trúc như mục dưới; vẫn có thể sai hoặc bỏ sót. Không dùng tên tác giả.
- `num_countries`, `is_international`: số quốc gia xác định được và >1; NA nếu không xác định được.
  Một quốc gia đã xác định không chứng minh không có quốc gia nào khác bị thiếu.
- `has_affiliation`: có ít nhất một chuỗi affiliation không rỗng.
- `apc_status`, `doaj_title`, `doaj_row`, `match_status`, `apc_amount_raw`,
  `publisher_country`, `oa_start`, `doaj_added`, `doaj_updated`, `doaj_subjects`: từ snapshot DOAJ,
  ghép ISSN duy nhất; nhiều ứng viên được đánh dấu ambiguous và không gán DOAJ.
- `country_group`: top10_any nếu có ít nhất một nước trong top 10 toàn kỳ theo full;
  rest nếu chỉ có nước ngoài top10; unknown nếu không xác định. Nhóm không phải thuộc tính đơn quốc gia.

## work_country
Mỗi DOI × ISO-3 một dòng, `fractional=1/số quốc gia xác định`; `is_top10` cố định toàn kỳ.

## Bảng kết quả
- b1: `full` số DOI có nước đó; `fractional` tổng trọng số; `full_share`/`fractional_share` lấy
  tổng full hoặc tổng fractional làm mẫu số; `paper_share` = full / số DOI có ít nhất một nước;
  CR5/CR10 chọn 5/10 quốc gia cao nhất của từng phương pháp. Các cột year là full counting.
- b2: số và tỷ lệ mỗi nhãn trên tổng DOI từng năm; domestic/international chỉ là dựa trên quốc gia đã nhận diện;
  collaboration_unknown không tính vào hai nhóm đó.
- b3: số và tỷ lệ mỗi nhãn trong từng tổ hợp country_group × international; NA là chưa xác định.
- b4: tính trên DOI có citation; Q1, median, Q3, IQR theo năm × nhóm; top20 là citation >=
  phân vị 80% của toàn bộ bài có citation cùng năm. Các giá trị bằng ngưỡng có thể khiến tỷ lệ >20%.
- Mẫu số: B2 dùng `known_collaboration` cho `international_rate_known`. B3 lưu mẫu số từng
  nhóm trong `group_total`. B4 tính `international_rate` trên `n_known_collaboration`, ghi riêng
  số bài chưa rõ trong `n_unknown_collaboration`.
- `b_apc_theo_don_vi`: median mỗi currency riêng, không quy đổi; chính sách tạp chí, không phải khoản chi.
- Chỉ khi bật `model.bat` (mặc định tắt): `b_ket_qua_mo_hinh` so sánh biến thể A (không có APC)
  và B (thêm `apc_status`) với 3 mô hình dummy, logistic, random forest; nhãn là bài thuộc top
  20% trích dẫn cùng năm; train 2019–2022, test 2023–2024. TN, FP, FN, TP là các ô của ma trận
  nhầm lẫn. `b_tam_quan_trong` ghi mức giảm F1 khi xáo trộn từng đặc trưng (permutation).
- `thong_ke_lam_sach`: `gia_tri_thieu` là tổng số ô NA của 4 trường date/citation/reference/country
  trong bảng sau chuẩn hóa trước lọc; `ban_ghi_trung` là số dòng DOI hợp lệ lặp ngoài lần đầu;
  `kieu_sai` là số ô citation/reference có giá trị nhưng không ép được số trong raw;
  `danh_muc_chuan_hoa` là số ô bị đổi khi chuẩn hóa DOI (chữ hoa, tiền tố), tên tạp chí
  (khoảng trắng, ký hiệu) và abstract (thẻ JATS). Đây không phải số đầy đủ của mọi loại lỗi.
- `ket_qua/tom_tat.json` chỉ có đúng 13 khóa của đề mục 5.4; số liệu phụ (metadata nguồn, ROR,
  bộ lọc, thời gian từng giai đoạn) nằm ở `ket_qua/chi_tiet_chay.json`.

## Cập nhật ROR và chất lượng (snapshot 2026-11-19)

`country_before` là quốc gia suy từ thành phần cuối tên affiliation sau chuẩn hóa. Tên “Georgia” cần bằng chứng bổ sung vì có thể chỉ quốc gia hoặc bang của Hoa Kỳ.
`country_after_ror` là hợp của `country_before` với nước tra ROR ID hoặc tên hiển thị chính xác;
chỉ nhận một mã quốc gia duy nhất trong record ROR và tên dài >=15 ký tự, không đa nghĩa theo
quốc gia. Nếu tên ROR và trường place trực tiếp xung đột thì bỏ ghép tên; ID được ưu tiên.
`country_codes` là hợp với nước được nhận diện từ trường `place` có cấu trúc của Crossref.
`ror_id_match`, `ror_name_match`, `place_match` là các cờ theo DOI; `has_country_before`,
`has_country_after_ror`, `has_country_final` dùng cùng mẫu số DOI sau lọc. `country_confidence`
trong work_country ghi `name_country_tail`, `ror_exact`, hoặc `structured_place` theo thứ tự ưu tiên.

`b_quoc_gia_thieu_theo_publication_year.csv` và `...journal_title.csv`: tổng DOI, số đã xác
định trước/sau ROR/cuối cùng, số và tỷ lệ chưa rõ; các tỷ lệ là mô tả độ bao phủ, không phải
so sánh bản chất quốc gia của từng tạp chí hay năm. `b_ly_do_loc.csv` đếm mỗi bản ghi thô
đúng một lần: DOI thiếu hoặc sai dạng, DOI trùng, năm ngoài 2019–2024, ngoài chủ đề, tiêu
đề rút bài, và số giữ lại. Tổng các dòng bằng `so_dong_tho`; lệch thì lam-sach dừng với lỗi. `b_loai_tieu_de_rut_bai.csv` liệt kê DOI bị loại theo tiền tố tiêu đề, không
xác định được toàn bộ retraction. `mau_100_kiem_tra.csv` ghi nhãn sơ bộ của trợ lý AI trên mẫu cũ, `b_co_mau.csv`
định nghĩa mẫu số. B1, B2, B3, B4 có cờ dưới 30; nhóm 0 không có trong các bảng dài.

## Độ nhạy affiliation và đối chiếu bộ lọc

- `affiliation_tat_ca_tac_gia`: bài có danh sách tác giả không rỗng và mỗi tác giả có ít
  nhất một affiliation ghi tên, định danh hoặc nơi chốn. Không có tác giả/affiliation thì
  là không đầy đủ. Đây là độ đầy đủ của metadata khai báo, không xác minh đúng địa chỉ.
- `b_nhay_cam_affiliation_tap_chi_nam.csv`: từng cặp tên tạp chí Crossref × năm, số DOI,
  số và tỷ lệ DOI có affiliation cho tất cả tác giả, tỷ lệ DOI biết ít nhất một quốc gia,
  cờ đủ điều kiện. Ngưỡng cấu hình: ít nhất 30 DOI và tỷ lệ đầy đủ ≥80%. Nhóm theo tên
  tạp chí có thể chịu ảnh hưởng thay đổi tên, cách viết và nhập nhằng.
- `b_nhay_cam_affiliation_mau_so.csv`: mẫu số mỗi năm của toàn bộ, các cặp tạp chí–năm
  đạt ngưỡng, và panel tên tạp chí cố định đạt ngưỡng trong cả 2022, 2023, 2024. Năm
  không có mẫu có `so_doi=0` và tỷ lệ NA, không phải tỷ lệ 0. Panel được chọn thăm dò.
- `b_nhay_cam_affiliation_quoc_gia.csv`: top 10 nước xác định cố định trên toàn giai đoạn;
  full là số DOI của nước, fractional là tổng 1/n nước đã nhận diện trên mỗi DOI;
  `fractional_share` = fractional / số DOI biết nước trong tập–năm; `full_share` = full /
  tổng lượt DOI×nước, không phải chia tổng DOI. Khi không có DOI biết nước cả hai là NA.
  Tập đạt ngưỡng gồm mọi DOI thuộc cặp đạt ngưỡng, kể cả DOI riêng lẻ không đầy đủ.
- `b_nhay_cam_affiliation_panel.csv`: tên các tạp chí cố định. Kết quả nhóm đạt ngưỡng
  không chứng minh độ phủ quốc gia đầy đủ hoặc sự khác biệt theo thời gian là nhân quả.
- `mau_100_kiem_tra.csv` lưu lần đánh giá bộ lọc từ khóa trước đây.
  `giu` là quyết định ban đầu, `giu_moi` là quyết định sau mở rộng từ khóa;
  nhãn giữ nguyên. `nguon_tu_khoa_bo_sung.csv` liên kết từng cụm mới với DOI mẫu.
  Tỷ lệ sai trên chính tập được dùng để chọn từ khóa là đánh giá trong mẫu, không độc lập.
