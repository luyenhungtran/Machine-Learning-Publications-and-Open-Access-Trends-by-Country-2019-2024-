# Dữ liệu công bố học máy 2019–2024

## Chạy lại đúng bộ dữ liệu của báo cáo

Trong bộ bàn giao ngoại tuyến, lấy [nhom08_data_2026-12-12.zip](../../../nhom08_data_2026-12-12.zip) và đặt cạnh thư mục dự án. Liên kết này trỏ đến tệp cục bộ đi kèm. Khi chỉ có mã nguồn trên GitHub, cần lấy thêm gói này từ nơi nhóm phân phối dữ liệu. Các API trực tuyến có thể đã thay đổi từ ngày chốt số liệu.

| Thuộc tính | Giá trị |
|---|---|
| Kích thước ZIP | 517.273.675 byte |
| SHA-256 của ZIP | `af2393aca0cc614619ff02eeebdb0b3a87e4a89a0fe6bb7cf6511f1ab76944c8` |
| Sau giải nén | 772 tệp, 3.157.198.049 byte |
| Đối chiếu từng tệp | [Đường dẫn tương đối, số byte và SHA-256](../../tai_lieu/tep_dau_vao.tsv) |

Thực hiện các lệnh trong [Cach chay](../../README.md#cach-chay) từ thư mục có `chay.py`. Giải nén một lần vào bản sao sạch. Sau đó chỉ đọc dữ liệu. Không trộn các lần lấy dữ liệu và tránh mở rồi lưu lại tệp CSV bằng Excel. Metadata Crossref có thể chứa thông tin tác giả. Chỉ chuyển gói cho người được phép nhận và giữ riêng ngoài Git.

### Đối chiếu với gói cũ

Gói lưu trữ `nhom08_du_lieu_2026-12-12.zip` có 559.449.629 byte, SHA-256 `1a687eb3831f510ebd4995f73c4c17dd55801514cd90b1558543d3788674ed93`. [Danh sách gốc](../../tai_lieu/du_lieu_2026-12-12.sha256) lưu tên đường dẫn ban đầu. Gói bàn giao giữ nguyên từng byte của 772 tệp và đặt lại 767 trang Crossref cùng metadata từ `data/toan_bo_crossref/data/` về `data/`. Tệp ZIP đổi mã băm vì thay đường dẫn và nén lại.

Công cụ `python tai_lieu/kiem_tra_du_lieu.py` hỗ trợ cả hai bố cục. Nếu thấy metadata trong `data/toan_bo_crossref/data/external/`, công cụ sẽ kiểm tra bản đầy đủ ở đó theo thứ tự ưu tiên của pipeline. Khi gặp lỗi, đối chiếu tệp được nêu trong thông báo và giải nén lại ở thư mục sạch.

## Nguồn và vị trí tệp

- [Crossref Works](https://api.crossref.org/works) cung cấp bài báo tạp chí qua truy vấn `machine learning`. Chương trình dùng `from-pub-date`, `until-pub-date` theo từng năm, `type:journal-article`, 1.000 dòng/trang, cursor và danh sách trường `crossref.select` trong YAML. Dữ liệu ngày 12/12/2026 nằm ở `data/raw/crossref_works/`. Metadata nằm ở `data/external/crossref_metadata.json`.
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

Theo mặc định `crossref.tai_toan_bo: true` tải hết các trang vào thư mục riêng `data/toan_bo_crossref/data/`. Khi tắt tùy chọn này, `tran_nam: 10000` giới hạn mẫu tải ở `data/raw/crossref_works/`. Bước làm sạch ưu tiên bản đầy đủ khi có đủ metadata và trang. `crossref.chi_crossref: true` bỏ qua tải DOAJ và ROR. Có thể khai báo `CROSSREF_MAILTO` trước khi tải.

Số bài, thứ tự DOI, số trích dẫn và danh mục DOAJ có thể thay đổi. Chương trình kiểm tra tổng kết quả theo năm khi đọc từng lô. Nếu cùng năm có hai tổng khác nhau, chương trình dừng để tránh gộp hai đợt tải. Sau khi đổi dữ liệu, hãy chạy lại các notebook theo thứ tự từ 1.0 đến 2.0 và đối chiếu phần diễn giải với bảng mới.
