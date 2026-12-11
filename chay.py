#!/usr/bin/env python3
"""Điểm vào dòng lệnh."""
import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from cong_bo_ml.cau_hinh import mac_dinh
from cong_bo_ml.lop_co_so import LoiDuAn


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--giai-doan', required=True,
                        choices=['nap', 'nap-crossref-toan-bo', 'lam-sach', 'phan-tich', 'bieu-do', 'mo-hinh', 'tat-ca'])
    args = parser.parse_args()
    (ROOT / 'ket_qua').mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT / 'ket_qua/nhat_ky.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s', encoding='utf-8')
    config = mac_dinh()
    try:
        if args.giai_doan in ('nap', 'nap-crossref-toan-bo'):
            from cong_bo_ml.nap import KhachApiCrossref
            api = KhachApiCrossref(config)
            if args.giai_doan == 'nap':
                api.tai_doaj()
                api.tai_ror()
            api.tai(toan_bo=args.giai_doan == 'nap-crossref-toan-bo')
            print('[xong] nap')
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
