# Thử nghiệm trước đây trên 60.000 bản ghi

> Các số liệu dưới đây chỉ áp dụng cho mẫu thử giới hạn. Xem [báo cáo chính](../README.md) để biết kết quả trên 767 trang.

Hai lần phân tích sử dụng cùng snapshot Crossref, DOAJ và ROR. Lần chạy mới bỏ bước lọc từ khóa sau khi truy vấn Crossref, giữ bộ lọc theo năm 2019–2024 và quy tắc nhận diện rút bài theo tiêu đề.

| Bước xử lý | Có lọc từ khóa | Bỏ lọc từ khóa |
|---|---:|---:|
| Bản ghi tải từ Crossref | 60.000 | 60.000 |
| Loại do từ khóa | 30.283 | 0 |
| Loại theo năm chuẩn hóa | 13 | 17 |
| Loại theo tiêu đề rút bài trong giai đoạn | 107 | 136 |
| DOI dùng để phân tích | 29.597 | 59.847 |

## Quốc gia, hợp tác và DOAJ/APC

| Chỉ số | Có lọc từ khóa | Bỏ lọc từ khóa | Thay đổi tỷ lệ |
|---|---:|---:|---:|
| DOI có quốc gia | 8.640 (29,2%) | 17.100 (28,6%) | -0,6 đpt |
| DOI hợp tác quốc tế, trên toàn mẫu | 2.773 (9,4%) | 5.235 (8,7%) | -0,6 đpt |
| DOI hợp tác quốc tế, trên DOI có quốc gia | 2.773 (32,1%) | 5.235 (30,6%) | -1,5 đpt |
| DOAJ có APC | 3.475 (11,7%) | 5.412 (9,0%) | -2,7 đpt |
| DOAJ không APC | 469 (1,6%) | 1.319 (2,2%) | +0,6 đpt |
| DOAJ chưa rõ APC | 0 (0,0%) | 0 (0,0%) | +0,0 đpt |
| Không ghép DOAJ | 25.653 (86,7%) | 53.116 (88,8%) | +2,1 đpt |
| Tỷ trọng 5 nước dẫn đầu trên lượt gán quốc gia (CR5 full) | 64,7% | 64,2% | -0,5 đpt |

Chênh lệch điểm phần trăm được tính từ các tỷ lệ trước khi làm tròn.

### Thứ hạng theo lượt gán quốc gia

| Hạng | Có lọc từ khóa | Lượt full | Bỏ lọc từ khóa | Lượt full |
|---:|---|---:|---|---:|
| 1 | China | 4.605 | China | 8.975 |
| 2 | United States | 1.741 | United States | 3.540 |
| 3 | India | 615 | Australia | 1.103 |
| 4 | Canada | 511 | Canada | 906 |
| 5 | Australia | 508 | India | 848 |
| 6 | Singapore | 321 | United Kingdom | 645 |
| 7 | Germany | 302 | Singapore | 630 |
| 8 | Korea, Republic of | 297 | Germany | 575 |
| 9 | Japan | 281 | Hong Kong | 530 |
| 10 | United Kingdom | 246 | Korea, Republic of | 511 |

### Độ bao phủ quốc gia theo năm

| Năm | DOI có lọc từ khóa | DOI biết quốc gia | DOI bỏ lọc từ khóa | DOI biết quốc gia |
|---|---:|---:|---:|---:|
| 2019 | 3.098 | 483 (15,6%) | 9.706 | 1.324 (13,6%) |
| 2020 | 4.260 | 615 (14,4%) | 10.012 | 1.372 (13,7%) |
| 2021 | 5.080 | 779 (15,3%) | 9.948 | 1.389 (14,0%) |
| 2022 | 5.525 | 1.730 (31,3%) | 10.146 | 3.403 (33,5%) |
| 2023 | 5.814 | 2.348 (40,4%) | 10.033 | 4.498 (44,8%) |
| 2024 | 5.820 | 2.685 (46,1%) | 10.002 | 5.114 (51,1%) |

## Trích dẫn

Trung vị trích dẫn gộp các năm giảm từ 28 xuống 20. Trung vị cũng giảm trong cả sáu năm khi xét riêng từng năm, với mức giảm lớn nhất ở 2019 (41 xuống 19).

| Nhóm | Có lọc từ khóa | Bỏ lọc từ khóa |
|---|---:|---:|
| Toàn mẫu | 28,0 | 20,0 |
| DOAJ có APC | 27,0 | 20,0 |
| DOAJ không APC | 16,0 | 6,0 |
| Không ghép DOAJ | 28,0 | 20,0 |

| Năm | Có lọc từ khóa | Bỏ lọc từ khóa |
|---|---:|---:|
| 2019 | 41 | 19 |
| 2020 | 38 | 21 |
| 2021 | 36 | 24 |
| 2022 | 29 | 22 |
| 2023 | 24 | 19 |
| 2024 | 18 | 15 |

Trong 2019 và 2020, trung vị của nhóm DOAJ có APC thấp hơn nhóm không ghép DOAJ ở lần chạy cũ và cao hơn ở lần chạy mới.

## Mô hình hồi cứu

Các lần chạy dùng hai tập dữ liệu khác nhau. Ngưỡng trích dẫn theo năm cũng được tính lại trên từng tập.

| Logistic | F1 có lọc từ khóa | F1 bỏ lọc từ khóa |
|---|---:|---:|
| A | 0,378 | 0,393 |
| B | 0,382 | 0,393 |

Mẫu mở rộng có thể gồm các bản ghi ngoài chủ đề. Kết quả mô tả tập DOI truy vấn được trong giới hạn tải của Crossref. Nhóm DOAJ/APC phản ánh thời điểm tải danh mục.
