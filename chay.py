#!/usr/bin/env python3
"""Điểm vào duy nhất của chương trình (đề mục 5.3).

Cách gọi:
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap [--toan-bo] [--chi-crossref]
    python chay.py --giai-doan lam-sach | phan-tich | bieu-do

Mỗi giai đoạn xong in đúng một dòng "[xong] <giai-doan>"; chi tiết ghi vào
ket_qua/nhat_ky.log bằng logging. Thành công thoát mã 0, lỗi thoát mã khác 0 và không
in truy vết ra màn hình (truy vết nằm trong nhật ký).
"""
import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Đưa src/ lên đầu sys.path để import được gói cong_bo_ml mà không cần cài đặt.
sys.path.insert(0, str(ROOT / 'src'))
from cong_bo_ml.cau_hinh import CauHinh  # noqa: E402
from cong_bo_ml.lop_co_so import LoiDuAn  # noqa: E402

GIAI_DOAN = ['nap', 'lam-sach', 'phan-tich', 'bieu-do', 'tat-ca']


def doc_tham_so(argv=None):
    """Đọc tham số dòng lệnh. Giá trị --giai-doan sai thì argparse thoát mã 2."""
    parser = argparse.ArgumentParser(
        description='Thu thập và phân tích công bố học máy 2019-2024 (Crossref, DOAJ, ROR).')
    parser.add_argument('--giai-doan', required=True, choices=GIAI_DOAN,
                        help='giai đoạn cần chạy')
    parser.add_argument('--cau-hinh', default='cau_hinh.yaml',
                        help='tệp cấu hình, tương đối gốc kho (mặc định cau_hinh.yaml)')
    parser.add_argument('--toan-bo', action='store_true',
                        help='chỉ dùng với nap: tải toàn bộ Crossref, không theo tran_nam')
    parser.add_argument('--chi-crossref', action='store_true',
                        help='chỉ dùng với nap: bỏ qua tải DOAJ và ROR')
    return parser.parse_args(argv)


def nap(config, toan_bo, chi_crossref):
    """Tải DOAJ, ROR (trừ khi chi_crossref) và Crossref; đều có bộ đệm trong data/."""
    from cong_bo_ml.nap import KhachApiCrossref
    api = KhachApiCrossref(config)
    if not chi_crossref:
        logging.info('nap: bắt đầu tải DOAJ')
        doaj = api.tai_doaj()
        logging.info('nap: DOAJ %s dòng', doaj['rows'])
        logging.info('nap: bắt đầu tải ROR')
        ror = api.tai_ror()
        logging.info('nap: ROR phiên bản %s', ror['version'])
    logging.info('nap: bắt đầu tải Crossref (toàn bộ: %s)', toan_bo)
    crossref = api.tai(toan_bo=toan_bo)
    logging.info('nap: Crossref theo năm %s', crossref['years'])
    print('[xong] nap', flush=True)


def main(argv=None):
    """Chạy giai đoạn được chọn và trả mã thoát."""
    args = doc_tham_so(argv)
    (ROOT / 'ket_qua').mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT / 'ket_qua/nhat_ky.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(name)s %(message)s',
                        encoding='utf-8')
    try:
        config = CauHinh.tu_tep(ROOT / args.cau_hinh)
        if args.giai_doan == 'nap':
            nap(config, args.toan_bo, args.chi_crossref)
        else:
            from cong_bo_ml.pipeline import run
            run(config, args.giai_doan)
    except LoiDuAn as exc:
        logging.exception('Lỗi dự án')
        print(f'[loi] {exc}', file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        logging.exception('Thiếu tệp')
        print(f'[loi] Không tìm thấy tệp: {exc.filename}', file=sys.stderr)
        return 1
    except Exception as exc:  # không để truy vết tràn ra màn hình (đề mục 5.3)
        logging.exception('Lỗi không lường trước')
        print(f'[loi] {type(exc).__name__}: {exc}. Chi tiết trong ket_qua/nhat_ky.log',
              file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
