# Cách lấy dữ liệu thô và dữ liệu ngoài (Mục 7)

Do thư mục `data/raw/crossref_works/` chứa 767 tệp JSON (~2,85 GB, vượt ngưỡng 200 MB khi đóng gói nộp bài), tệp này ghi đường dẫn tải, lệnh tái tạo cache, kích thước và mã băm SHA-256 cho toàn bộ nguồn dữ liệu.

## 1. Lệnh tải tự động bằng chương trình

Sau khi kích hoạt môi trường ảo `.venv` và cài `requirements.txt`, chạy lệnh sau (nên đặt `CROSSREF_MAILTO` để dùng polite pool của Crossref):

```bash
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
```

Lệnh sẽ tải đồng thời:
1. **DOAJ CSV** → `data/external/doaj_journals.csv` và `data/external/doaj_metadata.json`
2. **ROR Dump ZIP** → `data/external/ror-v2.16.zip` và `data/external/ror_metadata.json`
3. **Crossref Works JSON (767 trang, 2019–2024)** → `data/raw/crossref_works/<nam>_<trang>.json` và `data/external/crossref_metadata.json`

## 2. Đường dẫn tải trực tiếp, kích thước và mã băm SHA-256

| Nguồn | Đường dẫn đích | URL tải chính thức | Kích thước | Mã băm SHA-256 |
|---|---|---|---:|---|
| **DOAJ Public Data Dump** | `data/external/doaj_journals.csv` | `https://doaj.org/csv` | 26.044.241 byte (24,84 MB; 23.672 dòng) | `ad2ab675f5a9df9938c16645d1a0b5b8491c8dd20f3feb3e5a8815892e07eba3` |
| **ROR Dump v2.16-2026-11-19** | `data/external/ror-v2.16.zip` | `https://zenodo.org/api/records/24378467/files/v2.16-2026-11-19-ror-data.zip/content` (DOI `10.5281/zenodo.24378467`) | 40.861.154 byte (38,97 MB) | `40bdfe53bcf8c5216ce9f1af35ab07b4851aa6083738654ac6c570834f98136b` |
| **Crossref Works REST API (2019–2024)** | `data/raw/crossref_works/*.json` | `https://api.crossref.org/works?query=machine+learning&filter=from-pub-date:<YEAR>-01-01,until-pub-date:<YEAR>-12-31,type:journal-article&rows=1000&cursor=*` | 3.062.226.452 byte (~2,85 GB; 767 tệp, 765.181 bản ghi) | Tải theo cursor bằng `python chay.py --giai-doan nap`; chi tiết số trang/bản ghi từng năm lưu trong `data/external/crossref_metadata.json`. |

## 3. Phân bố 767 tệp JSON Crossref theo năm (snapshot ngày 2026-12-12)

| Năm | Tên tệp | Số trang | Số bản ghi (`items`) | Dung lượng |
|---|---|---:|---:|---:|
| 2019 | `2019_0000.json` – `2019_0069.json` | 70 | 69.516 | 215,97 MB |
| 2020 | `2020_0000.json` – `2020_0089.json` | 90 | 89.984 | 305,04 MB |
| 2021 | `2021_0000.json` – `2021_0115.json` | 116 | 115.767 | 432,99 MB |
| 2022 | `2022_0000.json` – `2022_0138.json` | 139 | 138.848 | 545,82 MB |
| 2023 | `2023_0000.json` – `2023_0159.json` | 160 | 159.177 | 635,38 MB |
| 2024 | `2024_0000.json` – `2024_0191.json` | 192 | 191.889 | 785,17 MB |
| **Tổng** | **767 tệp JSON** | **767** | **765.181** | **2.920,37 MB** |
