# Từ điển dữ liệu phân tích

Tài liệu mô tả 20 bảng CSV của lệnh `tat-ca` khi dùng cấu hình bàn giao. Bốn bảng đầu ở `data/processed/`, 16 bảng sau ở `ket_qua/bang/`. Mỗi dòng từ điển tương ứng một cột theo đúng thứ tự trong tệp. Các bảng khảo sát riêng của notebook nằm ngoài danh sách này.

## Quy ước đọc

- NA biểu thị chưa có giá trị. CSV có thể ghi ô trống, số nguyên thiếu có thể làm các số nguyên khác trong cột được ghi kèm phần thập phân .0. Tỷ lệ dùng thang 0 đến 1. Khi mẫu số bằng 0, tỷ lệ để thiếu.
- `issn`, `country_before`, `country_after_ror` và `country_codes` dùng dấu `|` để tách các mã. Các mã ISSN là chuỗi để giữ số 0 đầu. Mỗi mã nước là ISO-3.
- Bốn trạng thái APC gồm `DOAJ_APC_YES` (thu phí), `DOAJ_APC_NO` (không thu), `DOAJ_APC_UNKNOWN` (khớp nhưng chưa rõ) và `NOT_MATCHED_DOAJ` (không có kết quả ghép duy nhất). Các trường riêng của DOAJ ngoài nhãn này để trống nếu không ghép được. Không khớp chưa đủ để kết luận bài báo đóng. Số tiền là chính sách tạp chí lúc lấy dữ liệu.
- Các tên cột có “10” và “30” được giữ để tương thích. Nhóm dẫn đầu lấy theo `phan_tich.so_nuoc_dan_dau`, các cờ ít mẫu theo `phan_tich.nguong_it_mau`. CR5 và CR10 luôn giữ đúng định nghĩa. Các cột năm phản ánh mẫu 2019–2024.

## `works.csv`

Mỗi DOI hợp lệ được giữ có một dòng sau bước xác định quốc gia.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | Chuỗi | DOI | 10.xxxx/… với 4–9 chữ số trước dấu gạch, chữ thường | Định danh công trình sau khi bỏ tiền tố, giữ bản đầu hợp lệ |
| `title` | Chuỗi | văn bản | Unicode hoặc NA | Tiêu đề đầu tiên, gộp khoảng trắng |
| `publication_date` | Chuỗi | ngày công bố | YYYY, YYYY-MM hoặc YYYY-MM-DD | Ưu tiên issued, published-online rồi published-print, giữ độ chính xác nguồn |
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `journal_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên đầu tiên của Crossref đã gộp khoảng trắng và bỏ ™, ®, © |
| `issn` | Chuỗi | mã ISSN | 0 hoặc nhiều mã 8 ký tự, cuối có thể là X | ISSN hợp lệ theo mod-11, loại lặp trong DOI và xếp tăng dần |
| `publisher` | Chuỗi | tên nhà xuất bản | Unicode hoặc NA | Nhà xuất bản theo Crossref |
| `citation_count` | Nguyên | lượt trích dẫn | ≥ 0 hoặc NA | Số lượt bài được trích tại thời điểm thu thập |
| `reference_count` | Nguyên | tài liệu | ≥ 0 hoặc NA | Số tài liệu tham khảo do Crossref cung cấp |
| `author_count` | Nguyên | tác giả | ≥ 1 hoặc NA | Độ dài danh sách tác giả khi có, không suy từ số cơ quan |
| `license` | Chuỗi | danh sách | Mảng JSON, [] hoặc chuỗi NaN | Thông tin giấy phép theo Crossref, NaN là thiếu dữ liệu khi xuất CSV |
| `subject` | Chuỗi | danh sách | Mảng JSON, [] hoặc thiếu | Chủ đề Crossref dùng cho kiểm tra từ khóa |
| `abstract` | Chuỗi | văn bản | Unicode hoặc trống | Tóm tắt đã bỏ thẻ JATS, giải mã thực thể HTML và gộp khoảng trắng |
| `country_codes` | Chuỗi | mã nước | ISO-3 duy nhất, thứ tự tăng, hoặc trống | Hợp các mã từ tên cơ quan, ROR và địa điểm |
| `has_affiliation` | Cờ | logic | True, False | Có ít nhất một tên cơ quan khác rỗng trong bài |
| `num_countries` | Nguyên | nước | ≥ 1 hoặc NA | Số mã quốc gia khác nhau, để thiếu nếu không nhận diện được |
| `is_international` | Cờ | logic | True, False hoặc NA | Từ hai nước, một nước, hoặc chưa rõ quốc gia |
| `nam_chua_du` | Cờ | logic | True, False | Năm có trang chưa tải đủ theo metadata hoặc cấu hình |
| `country_before` | Chuỗi | mã nước | ISO-3 duy nhất hoặc trống | Mã lấy từ đoạn cuối có nội dung trong tên cơ quan |
| `country_after_ror` | Chuỗi | mã nước | ISO-3 duy nhất hoặc trống | Hợp mã ban đầu và mã suy từ chỉ mục ROR |
| `ror_id_match` | Cờ | logic | True, False | Có định danh tổ chức khớp chỉ mục ROR |
| `ror_name_match` | Cờ | logic | True, False | Có khớp tên ROR được chấp nhận khi thiếu khớp ID |
| `place_match` | Cờ | logic | True, False | Có mã từ địa điểm có cấu trúc của cơ quan |
| `has_country_before` | Cờ | logic | True, False | Tập country_before có ít nhất một mã |
| `has_country_after_ror` | Cờ | logic | True, False | Tập country_after_ror có ít nhất một mã |
| `has_country_final` | Cờ | logic | True, False | Tập country_codes có ít nhất một mã |
| `affiliation_tat_ca_tac_gia` | Cờ | logic | True, False | Có tác giả và mỗi tác giả có tên cơ quan, ID hoặc địa điểm |

## `journal_lookup.csv`

Mỗi dòng tương ứng một dòng trong bản DOAJ. Khóa là doaj_row, cùng một ISSN có thể thuộc nhiều dòng.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doaj_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên tạp chí ở dòng DOAJ đã ghép |
| `apc_status` | Chuỗi | nhóm APC | DOAJ_APC_YES, DOAJ_APC_NO, DOAJ_APC_UNKNOWN | Chính sách thu phí đăng bài của tạp chí |
| `doaj_print_issn` | Chuỗi | mã ISSN | 8 ký tự hợp lệ hoặc NA | ISSN bản in sau khi kiểm tra chữ số cuối |
| `doaj_eissn` | Chuỗi | mã ISSN | 8 ký tự hợp lệ hoặc NA | ISSN bản điện tử sau khi kiểm tra chữ số cuối |
| `apc_amount_raw` | Chuỗi | số tiền và mã tiền | Văn bản gốc hoặc NA | Các mức phí do tạp chí công bố, có thể có nhiều đơn vị tiền |
| `publisher_country` | Chuỗi | quốc gia | Tên theo DOAJ hoặc NA | Nơi đặt nhà xuất bản, độc lập với quốc gia của tác giả |
| `oa_start` | Chuỗi | năm | YYYY hoặc NA | Năm bắt đầu xuất bản toàn bộ nội dung theo giấy phép mở |
| `doaj_added` | Chuỗi | thời điểm | ISO 8601 UTC hoặc NA | Lần được đưa vào DOAJ |
| `doaj_updated` | Chuỗi | thời điểm | ISO 8601 UTC hoặc NA | Lần cập nhật gần nhất ghi trong bản tải DOAJ |
| `doaj_subjects` | Chuỗi | chủ đề | Văn bản DOAJ hoặc NA | Danh mục chủ đề của tạp chí |
| `doaj_row` | Nguyên | vị trí | Từ 0 đến số dòng DOAJ trừ 1 | Chỉ mục dòng trong bản DOAJ hiện tại, không phải mã bền vững |

## `works_enriched.csv`

Giữ nguyên các DOI và danh sách ISSN của works. Chỉ ghép thuộc tính DOAJ khi có đúng một dòng ứng viên.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | Chuỗi | DOI | 10.xxxx/… với 4–9 chữ số trước dấu gạch, chữ thường | Định danh công trình sau khi bỏ tiền tố, giữ bản đầu hợp lệ |
| `title` | Chuỗi | văn bản | Unicode hoặc NA | Tiêu đề đầu tiên, gộp khoảng trắng |
| `publication_date` | Chuỗi | ngày công bố | YYYY, YYYY-MM hoặc YYYY-MM-DD | Ưu tiên issued, published-online rồi published-print, giữ độ chính xác nguồn |
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `journal_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên đầu tiên của Crossref đã gộp khoảng trắng và bỏ ™, ®, © |
| `issn` | Chuỗi | mã ISSN | 0 hoặc nhiều mã 8 ký tự, cuối có thể là X | ISSN hợp lệ theo mod-11, loại lặp trong DOI và xếp tăng dần |
| `publisher` | Chuỗi | tên nhà xuất bản | Unicode hoặc NA | Nhà xuất bản theo Crossref |
| `citation_count` | Nguyên | lượt trích dẫn | ≥ 0 hoặc NA | Số lượt bài được trích tại thời điểm thu thập |
| `reference_count` | Nguyên | tài liệu | ≥ 0 hoặc NA | Số tài liệu tham khảo do Crossref cung cấp |
| `author_count` | Nguyên | tác giả | ≥ 1 hoặc NA | Độ dài danh sách tác giả khi có, không suy từ số cơ quan |
| `license` | Chuỗi | danh sách | Mảng JSON, [] hoặc chuỗi NaN | Thông tin giấy phép theo Crossref, NaN là thiếu dữ liệu khi xuất CSV |
| `subject` | Chuỗi | danh sách | Mảng JSON, [] hoặc thiếu | Chủ đề Crossref dùng cho kiểm tra từ khóa |
| `abstract` | Chuỗi | văn bản | Unicode hoặc trống | Tóm tắt đã bỏ thẻ JATS, giải mã thực thể HTML và gộp khoảng trắng |
| `country_codes` | Chuỗi | mã nước | ISO-3 duy nhất, thứ tự tăng, hoặc trống | Hợp các mã từ tên cơ quan, ROR và địa điểm |
| `has_affiliation` | Cờ | logic | True, False | Có ít nhất một tên cơ quan khác rỗng trong bài |
| `num_countries` | Nguyên | nước | ≥ 1 hoặc NA | Số mã quốc gia khác nhau, để thiếu nếu không nhận diện được |
| `is_international` | Cờ | logic | True, False hoặc NA | Từ hai nước, một nước, hoặc chưa rõ quốc gia |
| `nam_chua_du` | Cờ | logic | True, False | Năm có trang chưa tải đủ theo metadata hoặc cấu hình |
| `country_before` | Chuỗi | mã nước | ISO-3 duy nhất hoặc trống | Mã lấy từ đoạn cuối có nội dung trong tên cơ quan |
| `country_after_ror` | Chuỗi | mã nước | ISO-3 duy nhất hoặc trống | Hợp mã ban đầu và mã suy từ chỉ mục ROR |
| `ror_id_match` | Cờ | logic | True, False | Có định danh tổ chức khớp chỉ mục ROR |
| `ror_name_match` | Cờ | logic | True, False | Có khớp tên ROR được chấp nhận khi thiếu khớp ID |
| `place_match` | Cờ | logic | True, False | Có mã từ địa điểm có cấu trúc của cơ quan |
| `has_country_before` | Cờ | logic | True, False | Tập country_before có ít nhất một mã |
| `has_country_after_ror` | Cờ | logic | True, False | Tập country_after_ror có ít nhất một mã |
| `has_country_final` | Cờ | logic | True, False | Tập country_codes có ít nhất một mã |
| `affiliation_tat_ca_tac_gia` | Cờ | logic | True, False | Có tác giả và mỗi tác giả có tên cơ quan, ID hoặc địa điểm |
| `doaj_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên tạp chí ở dòng DOAJ đã ghép |
| `apc_status` | Chuỗi | nhóm APC | YES, NO, UNKNOWN theo quy ước APC, hoặc NOT_MATCHED_DOAJ | Phân loại theo chính sách tạp chí lúc chụp dữ liệu |
| `doaj_print_issn` | Chuỗi | mã ISSN | 8 ký tự hợp lệ hoặc NA | ISSN bản in sau khi kiểm tra chữ số cuối |
| `doaj_eissn` | Chuỗi | mã ISSN | 8 ký tự hợp lệ hoặc NA | ISSN bản điện tử sau khi kiểm tra chữ số cuối |
| `apc_amount_raw` | Chuỗi | số tiền và mã tiền | Văn bản gốc hoặc NA | Các mức phí do tạp chí công bố, có thể có nhiều đơn vị tiền |
| `publisher_country` | Chuỗi | quốc gia | Tên theo DOAJ hoặc NA | Nơi đặt nhà xuất bản, độc lập với quốc gia của tác giả |
| `oa_start` | Chuỗi | năm | YYYY hoặc NA | Năm bắt đầu xuất bản toàn bộ nội dung theo giấy phép mở |
| `doaj_added` | Chuỗi | thời điểm | ISO 8601 UTC hoặc NA | Lần được đưa vào DOAJ |
| `doaj_updated` | Chuỗi | thời điểm | ISO 8601 UTC hoặc NA | Lần cập nhật gần nhất ghi trong bản tải DOAJ |
| `doaj_subjects` | Chuỗi | chủ đề | Văn bản DOAJ hoặc NA | Danh mục chủ đề của tạp chí |
| `doaj_row` | Nguyên | vị trí | 0 đến số dòng DOAJ trừ 1 hoặc NA | Dòng duy nhất khớp, trống khi không xác định duy nhất |
| `match_status` | Chuỗi | nhóm ghép | unique_issn, no_match, ambiguous_issn | Lần lượt có một, không có, hoặc có nhiều dòng DOAJ ứng viên |
| `country_group` | Chuỗi | nhóm nước | top10_any, rest, unknown | Có nước dẫn đầu kỳ, chỉ có nước khác, hoặc chưa rõ nước |

## `work_country.csv`

Mỗi cặp DOI và mã nước xuất hiện một lần. Một bài biết k nước có k dòng và tổng trọng số bằng 1.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | Chuỗi | DOI | 10.xxxx/… với 4–9 chữ số trước dấu gạch, chữ thường | Định danh công trình sau khi bỏ tiền tố, giữ bản đầu hợp lệ |
| `country_code` | Chuỗi | mã nước | ISO-3 gồm 3 chữ hoa | Quốc gia đã nhận diện |
| `country_name` | Chuỗi | tên nước | Tên theo pycountry hoặc mã ISO-3 | Tên hiển thị của quốc gia |
| `country_confidence` | Chuỗi | nguồn gán | name_country_tail, ror_exact, structured_place | Nguồn đầu tiên phát hiện mã nước theo thứ tự ưu tiên, không phải xác suất |
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `fractional` | Thực | bài quy đổi | (0, 1] | Một chia số quốc gia đã xác định của DOI |
| `is_top10` | Cờ | logic | True, False | Nước thuộc nhóm dẫn đầu toàn kỳ theo số bài nguyên, mặc định 10 nước |

## `b1_san_luong_quoc_gia.csv`

Mỗi dòng là một nước. CR5 và CR10 dùng xếp hạng riêng cho đếm nguyên và đếm phân số.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `country_code` | Chuỗi | mã nước | ISO-3 gồm 3 chữ hoa | Quốc gia đã nhận diện |
| `country_name` | Chuỗi | tên nước | Tên theo pycountry hoặc mã ISO-3 | Tên hiển thị của quốc gia |
| `full` | Nguyên | bài | ≥ 0 | Số DOI khác nhau có quốc gia này, mỗi bài tính một lần cho từng nước |
| `fractional` | Thực | bài quy đổi | ≥ 0 | Tổng trọng số 1/k từ các DOI gán cho nước này |
| `rank` | Nguyên | thứ hạng | ≥ 1 | Xếp theo full giảm dần, hòa thì ưu tiên mã nước tăng dần |
| `duoi_30` | Cờ | logic | True, False | Cỡ nhóm dưới ngưỡng ít mẫu, mặc định 30 |
| `full_share` | Thực | tỷ lệ | [0, 1] | full chia tổng lượt DOI × nước của tập đang xét |
| `fractional_share` | Thực | tỷ lệ | [0, 1] | Tổng trọng số của nước chia tổng trọng số mọi nước |
| `paper_share` | Thực | tỷ lệ | [0, 1] | full chia tổng DOI biết nước, tổng các nước có thể lớn hơn 1 |
| `CR5_full` | Thực | tỷ lệ | [0, 1] | Tổng 5 full_share lớn nhất toàn kỳ |
| `CR10_full` | Thực | tỷ lệ | [0, 1] | Tổng 10 full_share lớn nhất toàn kỳ |
| `CR5_fractional` | Thực | tỷ lệ | [0, 1] | Tổng 5 fractional_share lớn nhất toàn kỳ |
| `CR10_fractional` | Thực | tỷ lệ | [0, 1] | Tổng 10 fractional_share lớn nhất toàn kỳ |
| `is_top10` | Cờ | logic | True, False | Nước thuộc nhóm dẫn đầu toàn kỳ theo số bài nguyên, mặc định 10 nước |
| `year_2019` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2019 theo cách đếm nguyên |
| `year_2020` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2020 theo cách đếm nguyên |
| `year_2021` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2021 theo cách đếm nguyên |
| `year_2022` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2022 theo cách đếm nguyên |
| `year_2023` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2023 theo cách đếm nguyên |
| `year_2024` | Nguyên | bài | ≥ 0 | Số DOI của nước trong năm 2024 theo cách đếm nguyên |

## `b2_xu_huong_oa_theo_nam.csv`

Một dòng mỗi năm. Bốn nhóm APC chia hết tổng DOI của năm, kể cả nhóm bằng 0.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `DOAJ_APC_YES` | Nguyên | bài | 0 đến total | Số DOI trong năm thuộc nhóm thu APC |
| `DOAJ_APC_NO` | Nguyên | bài | 0 đến total | Số DOI trong năm thuộc nhóm không thu APC |
| `DOAJ_APC_UNKNOWN` | Nguyên | bài | 0 đến total | Số DOI trong năm thuộc nhóm khớp DOAJ, chưa rõ APC |
| `NOT_MATCHED_DOAJ` | Nguyên | bài | 0 đến total | Số DOI trong năm thuộc nhóm không xác định được một dòng DOAJ duy nhất |
| `total` | Nguyên | bài | ≥ 1 | Số DOI của năm gồm cả bài chưa biết quốc gia |
| `DOAJ_APC_YES_share` | Thực | tỷ lệ | [0, 1] | DOAJ_APC_YES chia total |
| `DOAJ_APC_YES_duoi_30` | Cờ | logic | True, False | Số bài DOAJ_APC_YES dưới ngưỡng ít mẫu |
| `DOAJ_APC_NO_share` | Thực | tỷ lệ | [0, 1] | DOAJ_APC_NO chia total |
| `DOAJ_APC_NO_duoi_30` | Cờ | logic | True, False | Số bài DOAJ_APC_NO dưới ngưỡng ít mẫu |
| `DOAJ_APC_UNKNOWN_share` | Thực | tỷ lệ | [0, 1] | DOAJ_APC_UNKNOWN chia total |
| `DOAJ_APC_UNKNOWN_duoi_30` | Cờ | logic | True, False | Số bài DOAJ_APC_UNKNOWN dưới ngưỡng ít mẫu |
| `NOT_MATCHED_DOAJ_share` | Thực | tỷ lệ | [0, 1] | NOT_MATCHED_DOAJ chia total |
| `NOT_MATCHED_DOAJ_duoi_30` | Cờ | logic | True, False | Số bài NOT_MATCHED_DOAJ dưới ngưỡng ít mẫu |
| `international` | Nguyên | bài | 0 đến total | DOI có từ hai quốc gia |
| `domestic` | Nguyên | bài | 0 đến total | DOI chỉ có một nước nhận diện được, có thể còn thiếu cơ quan |
| `collaboration_unknown` | Nguyên | bài | 0 đến total | DOI không nhận diện được nước |
| `known_collaboration` | Nguyên | bài | 0 đến total | Tổng domestic và international |
| `international_rate_known` | Thực | tỷ lệ | [0, 1] hoặc NA | international chia known_collaboration |
| `unknown_collaboration_rate` | Thực | tỷ lệ | [0, 1] | collaboration_unknown chia total |
| `doaj_matched` | Nguyên | bài | 0 đến total | DOI khớp duy nhất với DOAJ, kể cả chưa rõ APC |
| `doaj_matched_share` | Thực | tỷ lệ | [0, 1] | doaj_matched chia total |

## `b3_co_cau_oa_theo_nhom_quoc_gia.csv`

Một dòng mỗi tổ hợp nhóm quốc gia, trạng thái hợp tác và APC có bài. Giữ cả nhóm chưa rõ nước.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `country_group` | Chuỗi | nhóm nước | top10_any, rest, unknown | Có nước dẫn đầu kỳ, chỉ có nước khác, hoặc chưa rõ nước |
| `is_international` | Cờ | logic | True, False hoặc NA | Từ hai nước, một nước, hoặc chưa rõ quốc gia |
| `apc_status` | Chuỗi | nhóm APC | YES, NO, UNKNOWN theo quy ước APC, hoặc NOT_MATCHED_DOAJ | Phân loại theo chính sách tạp chí lúc chụp dữ liệu |
| `n` | Nguyên | bài | ≥ 1 | Số DOI trong tổ hợp các cột nhóm |
| `duoi_30` | Cờ | logic | True, False | Cỡ nhóm dưới ngưỡng ít mẫu, mặc định 30 |
| `group_total` | Nguyên | bài | ≥ n | Tổng bài cùng country_group và is_international qua các loại APC |
| `share` | Thực | tỷ lệ | [0, 1] | n chia group_total |

## `b4_trich_dan_theo_hinh_thuc.csv`

Một dòng mỗi năm và trạng thái APC có trích dẫn được khai báo. Không thay số thiếu bằng 0.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `apc_status` | Chuỗi | nhóm APC | YES, NO, UNKNOWN theo quy ước APC, hoặc NOT_MATCHED_DOAJ | Phân loại theo chính sách tạp chí lúc chụp dữ liệu |
| `n` | Nguyên | bài | ≥ 1 | Số DOI trong tổ hợp các cột nhóm |
| `median` | Thực | lượt trích dẫn | ≥ 0 | Trung vị trích dẫn của nhóm |
| `q1` | Thực | lượt trích dẫn | ≥ 0 | Phân vị 25% của nhóm |
| `q3` | Thực | lượt trích dẫn | ≥ q1 | Phân vị 75% của nhóm |
| `top20_rate` | Thực | tỷ lệ | [0, 1] | Tỷ lệ trong nhóm có trích dẫn từ phân vị 80% của cả năm, kể cả đồng hạng |
| `zero_count` | Nguyên | bài | 0 đến n | DOI có đúng 0 trích dẫn |
| `n_known_collaboration` | Nguyên | bài | 0 đến n | Số DOI có trạng thái hợp tác đã biết |
| `international_rate` | Thực | tỷ lệ | [0, 1] hoặc NA | Số DOI từ hai nước trở lên chia n_known_collaboration |
| `n_unknown_collaboration` | Nguyên | bài | 0 đến n | Số DOI chưa xác định hợp tác, bằng n trừ n_known_collaboration |
| `iqr` | Thực | lượt trích dẫn | ≥ 0 | Khoảng tứ phân vị q3 trừ q1 |
| `duoi_30` | Cờ | logic | True, False | Cỡ nhóm dưới ngưỡng ít mẫu, mặc định 30 |

## `b_apc_theo_don_vi.csv`

Một dòng mỗi nhóm quốc gia và mã tiền. Một DOI có thể đóng góp nhiều khoản, cùng một tạp chí có thể xuất hiện ở nhiều DOI.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `country_group` | Chuỗi | nhóm nước | top10_any, rest, unknown | Có nước dẫn đầu kỳ, chỉ có nước khác, hoặc chưa rõ nước |
| `currency` | Chuỗi | mã tiền | 3 chữ hoa A–Z | Mã đi sau số tiền trong trường phí gốc, không quy đổi |
| `count` | Nguyên | lượt ghi phí | ≥ 1 | Số lần tách được số tiền và mã tiền trên các bài trong nhóm |
| `median` | Thực | đơn vị currency | ≥ 0 | Trung vị mức phí theo lượt trích xuất trong từng nhóm nước và mã tiền |

## `b_co_mau.csv`

Mỗi dòng cho biết mẫu số của một bảng hoặc một tập dùng trong kiểm tra độ nhạy.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `bang` | Chuỗi | tên bảng | Mã bảng hoặc tập phân tích | Mẫu số dùng cho bảng tương ứng |
| `so_doi` | Nguyên | bài | ≥ 0 | Số DOI khác nhau trong tập đang xét |
| `so_dong_nhom` | Nguyên | dòng | ≥ 0 hoặc NA | Số dòng tổng hợp, trống khi chỉ báo cỡ mẫu phân tích độ nhạy |
| `ghi_chu` | Chuỗi | văn bản | Unicode | Điều kiện chọn mẫu hoặc nơi xem cỡ mẫu chi tiết |

## `b_ly_do_loc.csv`

Mỗi dòng là một trạng thái cuối cùng. Tổng so_bai bằng số bản ghi thô.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `ly_do` | Chuỗi | mã lọc | loai_doi_khong_hop_le, loai_doi_trung, loai_nam_ngoai_pham_vi, loai_ngoai_chu_de, loai_tieu_de_rut_bai, giu | Mỗi bản ghi thô đóng góp một lần, kể cả khi số lượng một nhóm bằng 0 |
| `so_bai` | Nguyên | bài | ≥ 0 | Số bản ghi trong nhóm |

## `b_ly_do_loc_chu_de.csv`

Mỗi dòng là một kết quả lọc chủ đề trước khi xét tiêu đề rút bài. Không cộng bảng này với bảng lý do cuối.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `ly_do` | Chuỗi | mã chủ đề | giu_title, giu_abstract, giu_subject, loai_thieu_ca_ba_truong, loai_khong_khop_tu_khoa | Lý do đầu tiên theo thứ tự tiêu đề, tóm tắt, chủ đề rồi lý do loại |
| `so_bai` | Nguyên | bài | ≥ 0 | Số bản ghi trong nhóm |

## `b_loai_tieu_de_rut_bai.csv`

Mỗi dòng là một DOI bị loại theo quy tắc tiền tố tiêu đề. Quy tắc có thể bỏ sót bài đã rút.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `doi` | Chuỗi | DOI | 10.xxxx/… với 4–9 chữ số trước dấu gạch, chữ thường | Định danh công trình sau khi bỏ tiền tố, giữ bản đầu hợp lệ |
| `title` | Chuỗi | văn bản | Unicode hoặc NA | Tiêu đề đầu tiên, gộp khoảng trắng |
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |

## `b_quoc_gia_thieu_theo_publication_year.csv`

Mỗi dòng là một năm công bố. Các bước bổ sung chỉ mở rộng tập bài biết nước.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `so_bai` | Nguyên | bài | ≥ 0 | Số bản ghi trong nhóm |
| `truoc` | Nguyên | bài | 0 đến so_bai | Số DOI biết nước từ tên cơ quan |
| `sau_ror` | Nguyên | bài | truoc đến so_bai | Số DOI biết nước sau ROR |
| `sau_cung` | Nguyên | bài | sau_ror đến so_bai | Số DOI biết nước sau bước xét địa điểm |
| `khong_ro` | Nguyên | bài | 0 đến so_bai | Số DOI còn thiếu nước, bằng so_bai trừ sau_cung |
| `ty_le_khong_ro` | Thực | tỷ lệ | [0, 1] | khong_ro chia so_bai |

## `b_quoc_gia_thieu_theo_journal_title.csv`

Mỗi dòng là một nhóm tên tạp chí, gồm cả nhóm trống.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `journal_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên đầu tiên của Crossref đã gộp khoảng trắng và bỏ ™, ®, © |
| `so_bai` | Nguyên | bài | ≥ 0 | Số bản ghi trong nhóm |
| `truoc` | Nguyên | bài | 0 đến so_bai | Số DOI biết nước từ tên cơ quan |
| `sau_ror` | Nguyên | bài | truoc đến so_bai | Số DOI biết nước sau ROR |
| `sau_cung` | Nguyên | bài | sau_ror đến so_bai | Số DOI biết nước sau bước xét địa điểm |
| `khong_ro` | Nguyên | bài | 0 đến so_bai | Số DOI còn thiếu nước, bằng so_bai trừ sau_cung |
| `ty_le_khong_ro` | Thực | tỷ lệ | [0, 1] | khong_ro chia so_bai |

## `b_nhay_cam_affiliation_mau_so.csv`

Mỗi dòng cho một tập và năm. Mẫu rỗng có số lượng bằng 0 và tỷ lệ để trống.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `tap` | Chuỗi | mã tập | toan_bo, tap_chi_nam_day_du, tap_chi_co_dinh | Ba tập so sánh độ nhạy theo quy tắc cuối tài liệu |
| `nam` | Nguyên | năm | 2019–2024 | Năm công bố đang xét |
| `so_doi` | Nguyên | bài | ≥ 0 | Số DOI khác nhau trong tập đang xét |
| `so_tap_chi` | Nguyên | tên tạp chí | 0 đến so_doi | Số tên tạp chí khác nhau có dữ liệu |
| `so_day_du_tat_ca_tac_gia` | Nguyên | bài | 0 đến so_doi | Bài có khai báo cơ quan cho mọi tác giả |
| `ty_le_day_du_tat_ca_tac_gia` | Thực | tỷ lệ | [0, 1] hoặc NA | so_day_du_tat_ca_tac_gia chia so_doi |
| `so_doi_biet_quoc_gia` | Nguyên | bài | ≥ 0 | Số DOI có ít nhất một nước trong tập và năm này |
| `ty_le_biet_quoc_gia` | Thực | tỷ lệ | [0, 1] hoặc NA | so_doi_biet_quoc_gia chia so_doi |

## `b_nhay_cam_affiliation_tap_chi_nam.csv`

Mỗi dòng là cặp tên tạp chí và năm. Loại tên trống trước khi xét ngưỡng.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `journal_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên đầu tiên của Crossref đã gộp khoảng trắng và bỏ ™, ®, © |
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `n_doi` | Nguyên | bài | ≥ 1 | Số bài có cùng tên tạp chí và năm |
| `n_day_du_tat_ca_tac_gia` | Nguyên | bài | 0 đến n_doi | Số DOI có thông tin cơ quan cho từng tác giả |
| `n_biet_quoc_gia` | Nguyên | bài | 0 đến n_doi | Số DOI biết ít nhất một nước |
| `ty_le_day_du` | Thực | tỷ lệ | [0, 1] | n_day_du_tat_ca_tac_gia chia n_doi |
| `ty_le_biet_quoc_gia` | Thực | tỷ lệ | [0, 1] | n_biet_quoc_gia chia n_doi |
| `du_dieu_kien` | Cờ | logic | True, False | Đạt đồng thời ngưỡng cỡ mẫu và độ đầy đủ cơ quan theo cấu hình |

## `b_nhay_cam_affiliation_panel.csv`

Mỗi dòng là tên một tạp chí đủ điều kiện ở tất cả các năm của giai đoạn cố định.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `journal_title` | Chuỗi | tên tạp chí | Unicode hoặc NA | Tên đầu tiên của Crossref đã gộp khoảng trắng và bỏ ™, ®, © |

## `b_nhay_cam_affiliation_quoc_gia.csv`

Một dòng mỗi tập, năm và nước được chọn. Mẫu số được tính cho toàn tập, không giới hạn ở các nước hiển thị.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `tap` | Chuỗi | mã tập | toan_bo, tap_chi_nam_day_du, tap_chi_co_dinh | Ba tập so sánh độ nhạy theo quy tắc cuối tài liệu |
| `nam` | Nguyên | năm | 2019–2024 | Năm công bố đang xét |
| `country_code` | Chuỗi | mã nước | ISO-3 gồm 3 chữ hoa | Quốc gia đã nhận diện |
| `country_name` | Chuỗi | tên nước | Tên theo pycountry hoặc mã ISO-3 | Tên hiển thị của quốc gia |
| `so_doi_trong_tap` | Nguyên | bài | ≥ 0 | Tất cả DOI trong tập và năm, kể cả thiếu nước |
| `so_doi_biet_quoc_gia` | Nguyên | bài | ≥ 0 | Số DOI có ít nhất một nước trong tập và năm này |
| `so_luot_gan_quoc_gia` | Nguyên | cặp DOI × nước | ≥ 0 | Tổng lượt phân bổ nguyên cho mọi nước, kể cả nước ngoài danh sách hiển thị |
| `full` | Nguyên | bài | ≥ 0 | Số DOI khác nhau có quốc gia này, mỗi bài tính một lần cho từng nước |
| `fractional` | Thực | bài quy đổi | ≥ 0 | Tổng trọng số 1/k từ các DOI gán cho nước này |
| `full_share` | Thực | tỷ lệ | [0, 1] hoặc NA | full chia so_luot_gan_quoc_gia trong tập và năm |
| `fractional_share` | Thực | tỷ lệ | [0, 1] hoặc NA | fractional chia so_doi_biet_quoc_gia trong tập và năm |

## `b_nhay_cam_top10_tung_nam.csv`

Mỗi dòng là một cặp năm và mã nước được xếp hạng theo sản lượng năm đó.

| Cột | Kiểu | Đơn vị | Miền giá trị | Ý nghĩa |
|---|---|---|---|---|
| `publication_year` | Nguyên | năm | 2019–2024 | Năm từ ngày ưu tiên, nằm trong danh sách cấu hình |
| `country_code` | Chuỗi | mã nước | ISO-3 gồm 3 chữ hoa | Quốc gia đã nhận diện |
| `full` | Nguyên | bài | ≥ 0 | Số DOI khác nhau có quốc gia này, mỗi bài tính một lần cho từng nước |
| `rank` | Nguyên | thứ hạng | ≥ 1 | Theo full giảm dần trong năm, đồng hạng lấy vị trí nhỏ nhất |

## Quy tắc và giới hạn

### Quốc gia

Đọc đoạn cuối khác rỗng của tên cơ quan. Với Georgia, cần thêm bằng chứng để phân biệt bang và quốc gia. Khi bổ sung từ ROR, chỉ xét bản ghi có mã nước hai ký tự hợp lệ. Ưu tiên ID rồi tới tên chính xác của tổ chức đang hoạt động, đã chuẩn hóa, dài ít nhất 15 ký tự và chỉ ứng với một nước. Nếu tên và địa điểm không có mã nước chung, bỏ kết quả suy từ tên. Hợp thêm nước từ địa điểm có cấu trúc ở bước cuối. Độ phủ phụ thuộc metadata và có thể chênh lệch theo năm, tạp chí.

### Kiểm tra độ nhạy

- `toan_bo` lấy mọi DOI được giữ.
- `tap_chi_nam_day_du` lấy mọi DOI trong các cặp tạp chí và năm có ít nhất 30 bài và tỷ lệ đủ cơ quan đạt ít nhất 80%, kể cả DOI riêng lẻ thiếu thông tin. Các ngưỡng lấy từ `phan_tich_nhay_cam`.
- `tap_chi_co_dinh` chỉ gồm bài của những tạp chí đạt ngưỡng trong từng năm 2022, 2023 và 2024, giới hạn trong ba năm đó. Tên tạp chí có thể thay đổi. Không suy diễn quan hệ nhân quả từ các tập này.

### Thống kê làm sạch

`ket_qua/tom_tat.json` có 13 khóa cấp ngoài cùng. Trong `thong_ke_lam_sach`, `gia_tri_thieu` đếm ô thiếu của ngày, lượt trích dẫn, số tài liệu tham khảo và số quốc gia sau làm sạch ban đầu, trước lọc và bổ sung ROR. `ban_ghi_trung` đếm dòng DOI hợp lệ lặp ngoài lần đầu. `kieu_sai` đếm ô có dữ liệu nhưng không chuyển được sang số ở hai trường đếm gốc. `danh_muc_chuan_hoa` đếm ô thay đổi ở DOI, tên tạp chí và tóm tắt. Mỗi số có phạm vi riêng, không cộng bốn số thành số bài bị loại.

Xem [minh chứng làm sạch](../README.md#quyet-dinh-lam-sach-du-lieu) để phân biệt bản ghi con lặp và bài trùng DOI. Metadata, số bài theo từng bước lọc và thời gian nằm trong `ket_qua/chi_tiet_chay.json`. Mẫu đánh giá 100 DOI và từ khóa bổ sung của lần khảo sát trước là phân tích thăm dò, chưa phải kiểm định độc lập.
