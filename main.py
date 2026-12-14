#!/usr/bin/env python3
"""Điểm vào dòng lệnh."""
import argparse # Dùng để Python đọc, chạy khi run code trong terminal
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Đưa thư mục src/ lên đầu sys.path để Python nhận diện và ưu tiên import các module nội bộ (như cong_bo_ml)
sys.path.insert(0, str(ROOT / 'src'))
from cong_bo_ml.cau_hinh import mac_dinh
from cong_bo_ml.lop_co_so import LoiDuAn


def main():
    parser = argparse.ArgumentParser(description='Thu thập và phân tích công bố khoa học.')
    parser.add_argument('--giai-doan', required=True,
                        choices=['nap', 'nap-toan-bo', 'nap-crossref-toan-bo', 'lam-sach', 'phan-tich', 'bieu-do', 'mo-hinh', 'tat-ca'])
    args = parser.parse_args()
    (ROOT / 'ket_qua').mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT / 'ket_qua/nhat_ky.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s', encoding='utf-8')
    if args.giai_doan == 'nap-toan-bo':
        logging.getLogger().addHandler(logging.StreamHandler())
    config = mac_dinh()
    try:
        if args.giai_doan in ('nap', 'nap-toan-bo', 'nap-crossref-toan-bo'):
            from cong_bo_ml.nap import KhachApiCrossref
            api = KhachApiCrossref(config)
            if args.giai_doan != 'nap-crossref-toan-bo':
                logging.info('Đang tải DOAJ')
                doaj = api.tai_doaj()
                logging.info('DOAJ: %s dòng', doaj['rows'])
                logging.info('Đang tải ROR')
                ror = api.tai_ror()
                logging.info('ROR: phiên bản %s', ror['version'])
            logging.info('Đang tải Crossref')
            crossref = api.tai(toan_bo=args.giai_doan != 'nap')
            logging.info('Crossref: %s', crossref['years'])
            print('[xong]', args.giai_doan)
        else:
            from cong_bo_ml.pipeline import run
            run(config, args.giai_doan)
    except LoiDuAn as exc:
        logging.exception('Lỗi dự án')
        print(f'[loi] {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
