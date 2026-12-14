"""Điều phối các giai đoạn độc lập. Chỉ thay kết quả khi tính xong từng giai đoạn."""
import json
import platform
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from .lop_co_so import LoiDuAn


def _chay_buoc(config, phase, stage, summary):
    pdir = config.root / 'data/processed'
    bdir = config.root / 'ket_qua/bang'
    out = stage / 'ket_qua/bang'
    if phase in ('phan-tich', 'mo-hinh') and not (pdir / 'works_enriched.csv').is_file():
        raise LoiDuAn('Thiếu works_enriched.csv. Hãy chạy --giai-doan lam-sach trước.')
    if phase == 'lam-sach':
        from .chuan_bi import chuan_bi
        summary.clear()
        summary.update(chuan_bi(config, stage / 'data/processed', out))
        summary.update(nhom=config.values['nhom'], thanh_vien=config.values['thanh_vien'],
                       cau_hoi='Quốc gia, hợp tác và trích dẫn theo DOAJ/APC trong mẫu truy vấn machine learning',
                       phien_ban_python=platform.python_version(), seed=config.seed, bang=[], hinh=[])
    elif phase == 'phan-tich':
        from .ket_qua import phan_tich
        phan_tich(config, pdir, out, summary)
        summary.get('thoi_gian_tung_buoc', {}).pop('bieu-do', None)
    elif phase == 'bieu-do':
        from .ket_qua import bieu_do
        if 'thoi_gian_tung_buoc' in summary and 'phan-tich' not in summary['thoi_gian_tung_buoc']:
            raise LoiDuAn('Chưa có bảng cho lần làm sạch này. Hãy chạy --giai-doan phan-tich.')
        bieu_do(config, bdir, stage / 'ket_qua/hinh', summary)
    elif phase == 'mo-hinh':
        from .ket_qua import mo_hinh
        mo_hinh(config, pdir, out, summary)
    else:
        raise LoiDuAn(f'Giai đoạn không hợp lệ: {phase}')


def _ghi_danh_muc(stage, step, summary):
    """Liệt kê đúng các CSV do lần chạy này tạo, phân biệt với các bảng EDA cũ."""
    files = summary.setdefault('csv_theo_buoc', {})
    files[step] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*.csv'))


def run(config, phase):
    root = config.root
    summary_file = root / 'ket_qua/tom_tat.json'
    summary = {}
    if phase not in ('lam-sach', 'tat-ca') and summary_file.exists():
        summary = json.loads(summary_file.read_text(encoding='utf-8'))
    # Mô hình là phần mở rộng, chỉ chạy khi gọi riêng.
    phases = ('lam-sach', 'phan-tich', 'bieu-do') if phase == 'tat-ca' else (phase,)
    for step in phases:
        start = time.monotonic()
        with TemporaryDirectory(dir=root, prefix='.pipeline-') as tmp:
            stage = Path(tmp)
            for folder in ('data/processed', 'ket_qua/bang', 'ket_qua/hinh'):
                (stage / folder).mkdir(parents=True)
            try:
                _chay_buoc(config, step, stage, summary)
            except FileNotFoundError as exc:
                raise LoiDuAn(f'Thiếu dữ liệu đầu vào cho {step}: {exc.filename}') from exc
            times = summary.setdefault('thoi_gian_tung_buoc', {})
            times[step] = round(time.monotonic() - start, 2)
            summary['thoi_gian_chay_giay'] = round(sum(times.values()), 2)
            _ghi_danh_muc(stage, step, summary)
            report = stage / 'ket_qua/tom_tat.json'
            report.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False),
                              encoding='utf-8')
            for path in sorted(stage.rglob('*')):
                if path.is_file() and path != report:
                    dest = root / path.relative_to(stage)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    path.replace(dest)
            summary_file.parent.mkdir(parents=True, exist_ok=True)
            report.replace(summary_file)
        print(f'[xong] {step} ({times[step]} s)', flush=True)
