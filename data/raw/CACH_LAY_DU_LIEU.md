# Dữ liệu công bố học máy 2019–2024

## Chạy lại đúng bộ dữ liệu của báo cáo

Gói `nhom08_du_lieu_2026-12-12.zip` do nhóm lưu riêng có 772 tệp, dung lượng 559.449.629 byte. SHA-256 của gói là `1a687eb3831f510ebd4995f73c4c17dd55801514cd90b1558543d3788674ed93`.

Giải nén vào thư mục gốc của một bản sao dự án sạch. Gói đã chứa thư mục `data/`. Nếu đang có dữ liệu riêng, dùng một bản sao dự án khác để tránh trộn trang. Chạy từ thư mục chứa `chay.py` với Python 3.12 và các thư viện trong `requirements.txt`.

```bash
python -m zipfile -e nhom08_du_lieu_2026-12-12.zip .
python tai_lieu/kiem_tra_du_lieu.py
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Lệnh kiểm tra so sánh từng tệp với [danh sách SHA-256](../../tai_lieu/du_lieu_2026-12-12.sha256). Khi có tệp khác, hãy kiểm tra nguồn trước khi đối chiếu kết quả với báo cáo. Với bản mới tải từ API, các mã băm có thể thay đổi.

## Nguồn và vị trí tệp

- [Crossref Works](https://api.crossref.org/works) cung cấp bài báo tạp chí qua truy vấn `machine learning`. Chương trình dùng `from-pub-date`, `until-pub-date` theo từng năm, `type:journal-article`, 1.000 dòng/trang, cursor và danh sách trường `crossref.select` trong YAML. Dữ liệu ngày 12/12/2026 nằm ở `data/toan_bo_crossref/data/raw/crossref_works/`. Metadata nằm ở `data/toan_bo_crossref/data/external/crossref_metadata.json`.
- [DOAJ CSV](https://doaj.org/csv) cung cấp 23.672 tạp chí ngày 28/11/2026. Tệp `data/external/doaj_journals.csv` có 26.044.241 byte.
- [ROR v2.16](https://doi.org/10.5281/zenodo.24378467) cung cấp 152.297 tổ chức. Tệp `data/external/ror-v2.16.zip` có 40.861.154 byte. DOAJ và ROR có tệp metadata tương ứng trong `data/external/`.

| Năm | Trang JSON | Bản ghi | Byte |
|---|---:|---:|---:|
| 2019 | 70 | 69.516 | 234.979.289 |
| 2020 | 90 | 89.984 | 327.291.593 |
| 2021 | 116 | 115.767 | 458.808.269 |
| 2022 | 139 | 138.848 | 577.437.590 |
| 2023 | 160 | 159.177 | 669.259.799 |
| 2024 | 192 | 191.889 | 822.512.557 |
| **Tổng** | **767** | **765.181** | **3.090.289.097** |

## Tải dữ liệu mới qua Internet

Nếu chưa có gói dữ liệu, có thể tải từ các nguồn công khai trong một thư mục dự án sạch.

```bash
python chay.py --giai-doan nap
python chay.py --giai-doan tat-ca
```

Theo mặc định `crossref.tai_toan_bo: true` tải hết các trang vào thư mục riêng. Khi tắt tùy chọn này, `tran_nam: 10000` giới hạn mẫu tải ở `data/raw/crossref_works/`. Bước làm sạch ưu tiên bản đầy đủ khi có đủ metadata và trang. `crossref.chi_crossref: true` bỏ qua tải DOAJ và ROR. Có thể khai báo `CROSSREF_MAILTO` trước khi tải.

Số bài, thứ tự DOI, số trích dẫn và danh mục DOAJ có thể thay đổi. Chương trình kiểm tra tổng kết quả theo năm khi đọc từng lô. Nếu cùng năm có hai tổng khác nhau, chương trình dừng để tránh gộp hai đợt tải. Sau khi đổi dữ liệu, hãy chạy lại các notebook theo thứ tự từ 1.0 đến 2.0 và đối chiếu phần diễn giải với bảng mới.
