# Phân công

| MSSV | Họ tên | Các mô-đun và lớp phụ trách | Số commit |
|---|---|---|---:|
| 24110201 | Trần Hùng Luyện | `chay.py`, `cau_hinh.py` (`CauHinh`), `nap.py` (`NguonCrossrefJson`, `NguonDoajCsv`, `KhachApiCrossref`), `lop_co_so.py` (`LoiDuAn`, `ThieuCotError`, `DuLieuRongError`, `LoiApiError`, `NguonDuLieu`, `BuocLamSach`), `tests/test_nap.py` | 20 |
| 24110198 | Nguyễn Vương Hữu Lộc | `lam_sach.py` (`BuocChuanKieu`, `BuocChuanVanBan`, `BuocBoTrung`, `BuocXuLyThieu`, `BuocChuanDanhMuc`, `QuyTrinhLamSach`), `ghep_doaj.py` (`BoGhepNguon`), `ror.py` (`ChiMucRor`), `chuan_bi.py` (`BoChuanBi`), `phan_tich.py` (`BoTongHop`, `BoTraLoiCauHoi`), `ket_qua.py` (`BoKetQua`), `pipeline.py` (`Pipeline`), `lien_quan.py`, `nhay_cam.py`, kiểm thử dữ liệu & pipeline | 26 |
| 24110218 | Cam Vĩ Phong | `bieu_do.py` (`NguoiVeBieuDo`), `tests/test_bieu_do.py`, `notebooks/` (`1.1`, `1.2`, `1.3`, `2.0`), tài liệu phân tích và đối chiếu `README.md` | 14 |

Mốc đếm là `390d089` trên `main`, gồm cả các lần gộp nhánh. Kiểm tra bằng `git shortlog -sn 390d089`.

- Trần Hùng Luyện có 12 commit dưới tên `luyenhungtran` và 8 dưới tên `Luyen Tran Hung`.
- Nguyễn Vương Hữu Lộc có 18 commit dưới tên `loc-nvh` và 8 dưới tên `locnguyenvuonghuu`.
- Cam Vĩ Phong có 11 commit dưới tên `vphong` và 3 dưới tên `viphongc06`.

Khi bỏ các lần gộp nhánh bằng `git shortlog -sn --no-merges 390d089`, số commit của Luyện, Lộc và Phong lần lượt là 17, 19 và 13.
