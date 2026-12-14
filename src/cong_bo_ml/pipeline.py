"""Điều phối các giai đoạn độc lập. Chỉ thay kết quả khi tính xong từng giai đoạn.

Mỗi giai đoạn ghi vào một thư mục tạm; chạy xong mới chuyển tệp sang data/processed,
ket_qua/bang, ket_qua/hinh. Lỗi giữa chừng thì kết quả cũ vẫn nguyên.
"""
import filecmp
import json
import logging
import platform
import shutil
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from .lop_co_so import LoiDuAn

# Nhật ký ghi vào ket_qua/nhat_ky.log (chay.py cấu hình logging.basicConfig); mỗi dòng có
# sẵn thời điểm, nên dòng "bắt đầu" của từng giai đoạn là thời điểm bắt đầu.
logger = logging.getLogger(__name__)

CAU_HOI = 'Quốc gia, hợp tác và trích dẫn theo DOAJ/APC trong mẫu truy vấn machine learning'
THU_MUC_RA = ('data/processed', 'ket_qua/bang', 'ket_qua/hinh')


class Pipeline:
    """Chạy lam-sach, phan-tich, bieu-do (hoặc tat-ca) và giữ tom_tat.json cập nhật."""

    def __init__(self, config: Any) -> None:
        """Xác định thư mục dự án theo YAML và chuẩn bị bản tóm tắt của lần chạy."""
        self.config = config
        self.root = config.root
        self.summary_file = self.root / 'ket_qua/tom_tat.json'
        self.summary: dict[str, Any] = {}

    def _chay_buoc(self, step: str, stage: Path) -> None:
        """Chạy một giai đoạn, ghi kết quả vào thư mục tạm stage.

        Ngoai le:
            LoiDuAn: thiếu đầu vào của giai đoạn trước, hoặc tên giai đoạn sai.
        """
        from .chuan_bi import BoChuanBi
        from .ket_qua import BoKetQua
        pdir = self.root / 'data/processed'
        bdir = self.root / 'ket_qua/bang'
        out = stage / 'ket_qua/bang'
        if step == 'phan-tich' and not (pdir / 'works_enriched.csv').is_file():
            raise LoiDuAn('Thiếu data/processed/works_enriched.csv. '
                          'Hãy chạy --giai-doan lam-sach trước.')
        ket_qua = BoKetQua(self.config, self.summary)
        if step == 'lam-sach':
            self.summary.clear()
            self.summary.update(BoChuanBi(self.config).chay(stage / 'data/processed', out))
            self.summary.update(
                nhom=self.config.values['nhom'], thanh_vien=self.config.values['thanh_vien'],
                cau_hoi=CAU_HOI, phien_ban_python=platform.python_version(),
                seed=self.config.seed, bang=[], hinh=[])
        elif step == 'phan-tich':
            ket_qua.phan_tich(pdir, out)
            self.summary.get('thoi_gian_tung_buoc', {}).pop('bieu-do', None)
            self.summary.get('thoi_gian_tung_buoc', {}).pop('mo-hinh', None)
            self.summary.get('csv_theo_buoc', {}).pop('mo-hinh', None)
        elif step == 'bieu-do':
            times = self.summary.get('thoi_gian_tung_buoc')
            if times is not None and 'phan-tich' not in times:
                raise LoiDuAn('Chưa có bảng cho lần làm sạch này. '
                              'Hãy chạy --giai-doan phan-tich.')
            ket_qua.bieu_do(bdir, stage / 'ket_qua/hinh')
        else:
            raise LoiDuAn(f'Giai đoạn không hợp lệ: {step}')

    def _ghi_danh_muc(self, stage: Path, step: str) -> None:
        """Liệt kê đúng các CSV do lần chạy này tạo, phân biệt với các bảng EDA cũ."""
        files = self.summary.setdefault('csv_theo_buoc', {})
        files[step] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*.csv'))

    @staticmethod
    def _thay_tep(source: Path, dest: Path) -> None:
        """Chờ trình đọc tệp trên Windows nhả khóa tạm thời trước khi báo lỗi."""
        for delay in (0.2, 0.5, 1, 2):
            try:
                source.replace(dest)
                return
            except PermissionError:
                logger.warning('Tệp đang bận, thử lại sau %s giây: %s', delay, dest.name)
                time.sleep(delay)
        source.replace(dest)

    def _chuyen_ket_qua(self, stage: Path) -> None:
        """Chỉ thay tệp khác nội dung. Hoàn tác cả bước nếu không ghi được tệp tiếp theo."""
        report = stage / 'ket_qua/tom_tat.json'
        report.write_text(json.dumps(self.summary, ensure_ascii=False, indent=2,
                                     allow_nan=False), encoding='utf-8')
        files = sorted(p for p in stage.rglob('*') if p.is_file() and p != report)
        changed = []
        try:
            for path in [*files, report]:
                relative = path.relative_to(stage)
                dest = self.root / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                backup = None
                if dest.exists():
                    if filecmp.cmp(path, dest, shallow=False):
                        continue
                    backup = stage / 'truoc_khi_ghi' / relative
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(dest, backup)
                self._thay_tep(path, dest)
                changed.append((dest, backup))
        except OSError as exc:
            logger.error('Không ghi được %s, hoàn tác %d tệp', dest, len(changed))
            for current, backup in reversed(changed):
                if backup is None:
                    current.unlink(missing_ok=True)
                else:
                    self._thay_tep(backup, current)
            raise LoiDuAn(f'Không thể cập nhật {dest.name}: {exc}') from exc

    def run(self, phase: str) -> None:
        """Chạy giai đoạn phase; tat-ca gồm lam-sach, phan-tich, bieu-do.

        Mỗi giai đoạn xong in đúng một dòng "[xong] <giai-doan>" (đề mục 5.3).
        """
        if phase not in ('lam-sach', 'tat-ca') and self.summary_file.exists():
            self.summary = json.loads(self.summary_file.read_text(encoding='utf-8'))
        # Mô hình tùy chọn nằm trong phan-tich, không có giai đoạn CLI riêng.
        phases = ('lam-sach', 'phan-tich', 'bieu-do') if phase == 'tat-ca' else (phase,)
        for step in phases:
            start = time.monotonic()
            logger.info('%s: bắt đầu', step)
            with TemporaryDirectory(dir=self.root, prefix='.pipeline-') as tmp:
                stage = Path(tmp)
                for folder in THU_MUC_RA:
                    (stage / folder).mkdir(parents=True)
                try:
                    self._chay_buoc(step, stage)
                except FileNotFoundError as exc:
                    raise LoiDuAn(f'Thiếu dữ liệu đầu vào cho {step}: {exc.filename}') from exc
                times = self.summary.setdefault('thoi_gian_tung_buoc', {})
                times[step] = round(time.monotonic() - start, 2)
                self.summary['thoi_gian_chay_giay'] = round(sum(times.values()), 2)
                self._ghi_danh_muc(stage, step)
                self._chuyen_ket_qua(stage)
            logger.info('%s: xong sau %.2f giây', step, times[step])
            print(f'[xong] {step}', flush=True)


def run(config: Any, phase: str) -> None:
    """Hàm gọi từ chay.py: chạy giai đoạn phase của Pipeline."""
    Pipeline(config).run(phase)
