#!/usr/bin/env python3
"""Điểm vào duy nhất của chương trình (đề mục 5.3).

Cách gọi (đúng hai tham số của đề):
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap | lam-sach | phan-tich | bieu-do

Tải toàn bộ Crossref hay chỉ tải Crossref đặt trong cau_hinh.yaml (crossref.tai_toan_bo,
crossref.chi_crossref), không thêm tham số dòng lệnh. Mỗi giai đoạn xong in đúng một dòng
"[xong] <giai-doan>"; chi tiết ghi vào ket_qua/nhat_ky.log bằng logging. Thành công thoát
mã 0, lỗi thoát mã khác 0 và không in truy vết ra màn hình (truy vết nằm trong nhật ký).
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

GIAI_DOAN = ('nap', 'lam-sach', 'phan-tich', 'bieu-do', 'tat-ca')


def doc_tham_so(argv: list[str] | None = None) -> argparse.Namespace:
    """Đọc tham số dòng lệnh. Giá trị --giai-doan sai thì argparse thoát mã 2.

    Tham so:
        argv: danh sách tham số; None thì đọc từ dòng lệnh thật.

    Tra ve:
        Namespace có giai_doan và cau_hinh (Path).
    """
    parser = argparse.ArgumentParser(
        description='Thu thập và phân tích công bố học máy 2019-2024 (Crossref, DOAJ, ROR).',
        allow_abbrev=False)
    parser.add_argument('--giai-doan', required=True, choices=GIAI_DOAN,
                        help='giai đoạn cần chạy')
    parser.add_argument('--cau-hinh', type=Path, default=ROOT / 'cau_hinh.yaml',
                        help='tệp YAML; dữ liệu và kết quả tính từ thư mục chứa tệp này')
    return parser.parse_args(argv)


def nap(config: CauHinh) -> None:
    """Tải DOAJ, ROR (trừ khi crossref.chi_crossref) và Crossref; đều có bộ đệm trong data/.

    Tham so:
        config: cấu hình đã đọc.
    """
    from cong_bo_ml.nap import KhachApiCrossref
    api = KhachApiCrossref(config)
    cfg = config.values['crossref']
    if not cfg.get('chi_crossref', False):
        doaj = api.tai_doaj()
        logging.info('nap DOAJ: vào %d dòng, ra %d dòng, loại 0 (giữ nguyên CSV)',
                     doaj['rows'], doaj['rows'])
        ror = api.tai_ror()
        logging.info('nap ROR: vào 1 tệp, ra 1 tệp, loại 0 (bản %s)', ror['version'])
    meta = api.tai(toan_bo=cfg.get('tai_toan_bo', False))
    total = sum(v['downloaded'] for v in meta['years'].values())
    logging.info('nap Crossref: vào %d bản ghi, ra %d bản ghi, loại 0 (lưu dữ liệu thô). '
                 'Theo năm: %s', total, total, meta['years'])
    print('[xong] nap', flush=True)


def bat_nhat_ky(path: Path, *, chay_day_du: bool = False) -> None:
    """Ghi logging mức INFO vào tệp path (UTF-8), thay cấu hình cũ (force).

    Tham so:
        path: Tệp nhật ký, tự tạo thư mục cha nếu thiếu.
        chay_day_du: Ghi nhật ký mới cho tat-ca, ghi nối cho từng bước chạy lẻ.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=path, filemode='w' if chay_day_du else 'a',
                        level=logging.INFO, encoding='utf-8', force=True,
                        format='%(asctime)s %(levelname)s %(name)s %(message)s')
    logging.getLogger('matplotlib').setLevel(logging.WARNING)


def main(argv: list[str] | None = None) -> int:
    """Chạy giai đoạn được chọn và trả mã thoát.

    Tham so:
        argv: như doc_tham_so.

    Tra ve:
        0 khi thành công, 1 khi lỗi (argparse tự thoát mã 2 khi tham số sai).
    """
    args = doc_tham_so(argv)
    try:
        path = args.cau_hinh.resolve()
        if not path.is_file():
            raise LoiDuAn(f'Không tìm thấy tệp cấu hình: {args.cau_hinh}')
        config = CauHinh.tu_tep(path)
        bat_nhat_ky(config.duong_dan('nhat_ky'), chay_day_du=args.giai_doan == 'tat-ca')
        if args.giai_doan == 'nap':
            logging.info('nap: bắt đầu')
            nap(config)
        else:
            from cong_bo_ml.pipeline import run
            run(config, args.giai_doan)
    except Exception as exc:  # không để truy vết tràn ra màn hình (đề mục 5.3)
        # Chỉ ghi truy vết khi nhật ký đã mở (lỗi đọc cấu hình thì chưa có nơi ghi).
        if any(isinstance(h, logging.FileHandler) for h in logging.getLogger().handlers):
            logging.exception('Lỗi giai đoạn %s', args.giai_doan)
        loai = '' if isinstance(exc, LoiDuAn) else f'{type(exc).__name__}: '
        print(f'[loi] {loai}{exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
