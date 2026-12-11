20 bản ghi đầu của `data/raw/crossref_works/2019_0000.json`, trang Crossref tải ngày
2026-11-28 UTC. Thêm một bản ghi thật có địa chỉ GA, USA từ trang Crossref 2021; các item được giữ nguyên, chỉ cắt danh sách và bỏ cursor trong vỏ JSON.
CSV gồm các dòng DOAJ có ISSN trùng những bản ghi này, lấy từ snapshot tải cùng ngày;
cột và giá trị được giữ nguyên. Không truy cập Internet khi chạy pytest.
Ca chưa có mẫu thích hợp: giá trị citation sai kiểu, ngày sai cấu trúc, APC sai định dạng,
ISSN không hợp lệ, cột toàn NaN, và affiliation nhiều tác giả cùng quốc gia; không tạo
bản ghi giả để khẳng định các ca này đã được kiểm thử.
Thêm một bản ghi thật chứa ROR ID từ Crossref 2019_0000 lần tải 10.000/năm.
ror_mau.zip chứa header và đúng dòng tương ứng trong CSV snapshot ROR v2.16 Zenodo
10.5281/zenodo.24378467, không sửa giá trị.
`mau_12_tieu_de.csv` trích DOI, title, abstract, subject từ 12 bản Crossref thật bị
nhận định là liên quan nhưng bị lọc cũ loại trong mẫu 100 DOI, seed 42; không sửa giá trị.
