#!/usr/bin/env python3
"""Điểm chạy duy nhất của đồ án MTH10605."""
import argparse
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from cong_bo_ml.cau_hinh import CauHinh  # noqa: E402
from cong_bo_ml.lop_co_so import LoiDuAn  # noqa: E402


GIAI_DOAN = ('nap', 'lam-sach', 'phan-tich', 'bieu-do', 'tat-ca')


def doc_tham_so(argv=None):
    """Chỉ chấp nhận các giai đoạn quy định trong mục 5.3."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--giai-doan', required=True, choices=GIAI_DOAN)
    parser.add_argument('--cau-hinh', type=Path, default=ROOT / 'cau_hinh.yaml',
                        help='Đường dẫn YAML. Dữ liệu và kết quả nằm cạnh tệp này.')
    return parser.parse_args(argv)


def nap(config):
    """Tải các nguồn được chọn. Nhật ký phân biệt bài, tạp chí và bản ROR."""
    from cong_bo_ml.nap import KhachApiCrossref

    logging.info('nap: bắt đầu')
    api = KhachApiCrossref(config)
    cfg = config.values['crossref']
    if not cfg.get('chi_crossref', False):
        doaj = api.tai_doaj()
        logging.info('nap DOAJ: vào %d dòng, ra %d dòng, loại 0 (giữ nguyên CSV)',
                     doaj['rows'], doaj['rows'])
        ror = api.tai_ror()
        logging.info('nap ROR: vào 1 tệp, ra 1 tệp, loại 0 (giữ bản %s)', ror['version'])
    meta = api.tai(toan_bo=cfg.get('tai_toan_bo', False))
    years = meta['years']
    total = sum(v['downloaded'] for v in years.values())
    logging.info('nap Crossref: vào %d bản ghi, ra %d bản ghi, loại 0 (lưu dữ liệu thô). '
                 'Thống kê theo năm %s', total, total, years)
    print('[xong] nap', flush=True)


def main(argv=None):
    """Chạy giai đoạn được chọn và trả mã thoát. Chi tiết lỗi nằm trong nhật ký."""
    args = doc_tham_so(argv)
    try:
        path = args.cau_hinh.resolve()
        if not path.is_file():
            raise LoiDuAn(f'Không tìm thấy tệp cấu hình: {path}')
        out = path.parent / 'ket_qua'
        out.mkdir(exist_ok=True)
        logging.basicConfig(filename=out / 'nhat_ky.log', level=logging.INFO, force=True,
                            format='%(asctime)s %(levelname)s %(name)s %(message)s',
                            encoding='utf-8')
        logging.getLogger('matplotlib').setLevel(logging.WARNING)
        config = CauHinh.tu_tep(path)
        if args.giai_doan == 'nap':
            nap(config)
        else:
            from cong_bo_ml.pipeline import run
            run(config, args.giai_doan)
    except Exception as exc:
        if any(isinstance(h, logging.FileHandler) for h in logging.getLogger().handlers):
            logging.exception('Lỗi giai đoạn %s', args.giai_doan)
        print(f'[loi] {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
