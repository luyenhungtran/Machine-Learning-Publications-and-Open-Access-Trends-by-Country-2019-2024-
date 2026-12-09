import logging
from src.thu_muc_cong_bo.cau_hinh import mac_dinh
from src.thu_muc_cong_bo.nap import KhachApiCrossref

# Bật hiển thị log ra màn hình để theo dõi tiến trình tải từng trang/từng năm
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def main():
    # 1. Đọc cấu hình mặc định từ configs.yaml
    config = mac_dinh()

    # 2. Khởi tạo đối tượng tải dữ liệu
    khach_api = KhachApiCrossref(config)

    # 3. Bắt đầu tải dữ liệu từ 3 nguồn:
    print("--- 1. Đang tải danh sách tạp chí DOAJ ---")
    meta_doaj = khach_api.tai_doaj()
    print(f"Xong DOAJ! Tổng số dòng: {meta_doaj['rows']}")

    print("\n--- 2. Đang tải dữ liệu tổ chức ROR ---")
    meta_ror = khach_api.tai_ror()
    print(f"Xong ROR! Phiên bản: {meta_ror['version']}")

    print("\n--- 3. Đang tải dữ liệu bài báo Crossref ---")
    # toan_bo=False: tải giới hạn theo 'tran_nam' trong configs.yaml (chạy nhanh để test)
    # toan_bo=True: tải toàn bộ dữ liệu thật
    meta_crossref = khach_api.tai(toan_bo=False)
    print("Xong Crossref! Thống kê:", meta_crossref['years'])

if __name__ == '__main__':
    main()