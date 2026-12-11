# Kết quả kiểm tra bộ lọc 100 bản

Mẫu 100 DOI seed 42, chọn từ Crossref trước lọc năm và rút bài. Trợ lý AI xem title và
abstract nếu có, một lượt, không mù, không độc lập; 10 bản không chắc không được tính
vào đúng/sai. Chi tiết và nhãn gốc không đổi tại `mau_100_kiem_tra.csv`: `giu` là trước,
`giu_moi` là sau khi bổ sung các từ khóa được rút trực tiếp từ 12 bản loại nhầm.

| Bộ lọc | Giữ–liên quan | Loại–liên quan | Giữ–không liên quan | Loại–không liên quan | Chưa chắc |
|---|---:|---:|---:|---:|---:|
| Cũ | 46 | 12 | 1 | 31 | 10 |
| Mới | 58 | 0 | 1 | 31 | 10 |

Tỷ lệ loại nhầm trong số 58 bản được nhận định liên quan: cũ 12/58 = 20.7%;
mới 0/58 = 0.0%. Đây là kết quả trên cùng
mẫu đã dùng để chọn từ khóa, bị lạc quan do điều chỉnh theo mẫu; không phải đánh giá độc lập
hay tỷ lệ sai tổng quát. Từ khóa và DOI nguồn tương ứng ở `nguon_tu_khoa_bo_sung.csv`.
Bản RETRACTED vẫn được xét liên quan trong kiểm tra bộ lọc; bị loại ở bước riêng sau đó.
