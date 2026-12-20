"""
Điều phối các giai đoạn độc lập. Chỉ thay kết quả khi tính xong từng giai đoạn.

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
# Khóa duong_dan (cau_hinh.yaml) của các thư mục ra; nội dung chuyển qua thư mục tạm.
THU_MUC_RA = ('processed', 'bang', 'hinh')
# List đúng các khóa cấp ngoài cùng của tom_tat.json theo đề mục 5.4; khóa khác vào chi_tiet.
KHOA_TOM_TAT = ('nhom', 'thanh_vien', 'cau_hoi', 'nguon_du_lieu', 'so_dong_tho',
                'so_dong_sach', 'thong_ke_lam_sach', 'ket_qua', 'hinh', 'bang', 'seed',
                'phien_ban_python', 'thoi_gian_chay_giay')


class Pipeline:
    """Chạy lam-sach, phan-tich, bieu-do (hoặc tat-ca) và giữ tom_tat.json cập nhật."""

    def __init__(self, config: Any) -> None:
        """Lấy đường dẫn ra từ cấu hình.

        Ngoai le:
            LoiDuAn: khi một thư mục ra nằm ngoài kho.
        """
        self.config = config
        self.root = config.root
        self.summary_file = config.duong_dan('tom_tat')
        self.chi_tiet_file = config.duong_dan('chi_tiet')
        self.summary: dict[str, Any] = {}
        # Đường dẫn tương đối gốc kho, để dựng cùng cấu trúc trong thư mục tạm.
        self.tuong_doi = {ten: self._trong_kho(ten)
                          for ten in THU_MUC_RA + ('tom_tat', 'chi_tiet')}

    def _trong_kho(self, ten: str) -> Path:
        """Đường dẫn của mục ten tương đối gốc kho.

        Ngoai le:
            LoiDuAn: đường dẫn trong cau_hinh.yaml nằm ngoài kho (không chuyển nguyên tử được).
        """
        try:
            return self.config.duong_dan(ten).resolve().relative_to(self.root.resolve())
        except ValueError as exc:
            raise LoiDuAn(f'duong_dan.{ten} trong cau_hinh.yaml phải nằm trong kho') from exc

    def _chay_buoc(self, step: str, stage: Path) -> None:
        """Chạy một giai đoạn, ghi kết quả vào thư mục tạm stage.

        Ngoai le:
            LoiDuAn: thiếu đầu vào của giai đoạn trước, hoặc tên giai đoạn sai.
        """
        from .chuan_bi import BoChuanBi
        from .ket_qua import BoKetQua
        pdir = self.config.duong_dan('processed')
        bdir = self.config.duong_dan('bang')
        out = stage / self.tuong_doi['bang']
        if step == 'phan-tich' and not (pdir / 'works_enriched.csv').is_file():
            thu_muc = self.tuong_doi['processed'].as_posix()
            raise LoiDuAn(f'Thiếu {thu_muc}/works_enriched.csv. '
                          'Hãy chạy --giai-doan lam-sach trước.')
        ket_qua = BoKetQua(self.config, self.summary)
        if step == 'lam-sach':
            self.summary.clear()
            thu_muc_tam = stage / self.tuong_doi['processed']
            self.summary.update(BoChuanBi(self.config).chay(thu_muc_tam, out))
            self.summary.update(
                nhom=self.config.values['nhom'],
                thanh_vien=[str(tv).split()[0] for tv in self.config.values['thanh_vien']],
                cau_hoi=CAU_HOI, phien_ban_python=platform.python_version(),
                seed=self.config.seed, bang=[], hinh=[])
        elif step == 'phan-tich':
            ket_qua.phan_tich(pdir, out)
            self.summary.get('thoi_gian_tung_buoc', {}).pop('bieu-do', None)
        elif step == 'bieu-do':
            times = self.summary.get('thoi_gian_tung_buoc')
            if times is not None and 'phan-tich' not in times:
                raise LoiDuAn('Chưa có bảng cho lần làm sạch này. '
                              'Hãy chạy --giai-doan phan-tich.')
            ket_qua.bieu_do(bdir, stage / self.tuong_doi['hinh'])
        else:
            raise LoiDuAn(f'Giai đoạn không hợp lệ: {step}')

    def _ghi_danh_muc(self, stage: Path, step: str) -> None:
        """Liệt kê đúng các CSV do lần chạy này tạo, phân biệt với các bảng EDA cũ."""
        files = self.summary.setdefault('csv_theo_buoc', {})
        files[step] = sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*.csv'))

    def _ghi_json(self, path: Path, data: dict[str, Any]) -> None:
        """Ghi từ điển ra JSON UTF-8, không cho NaN."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False),
                        encoding='utf-8')

    @staticmethod
    def _thay_tep(source: Path, dest: Path) -> None:
        """Đổi tên source thành dest; chờ rồi thử lại khi Windows còn khóa tệp tạm thời.

        Ngoai le:
            PermissionError: vẫn bị khóa sau bốn lần thử.
        """
        for delay in (0.2, 0.5, 1, 2):
            try:
                source.replace(dest)
                return
            except PermissionError:
                logger.warning('Tệp đang bận, thử lại sau %s giây: %s', delay, dest.name)
                time.sleep(delay)
        source.replace(dest)

    def _chuyen_ket_qua(self, stage: Path) -> None:
        """Ghi tom_tat.json (đúng khóa đề yêu cầu) và chi_tiet_chay.json (số liệu phụ),
        rồi chuyển các tệp có nội dung mới từ thư mục tạm vào chỗ thật; tom_tat sau cùng.

        Nếu một tệp không ghi được thì trả lại các tệp đã thay trong bước này.

        Ngoai le:
            LoiDuAn: không ghi được một tệp (sau khi đã hoàn tác).
        """
        report = stage / self.tuong_doi['tom_tat']
        self._ghi_json(report, {k: self.summary.get(k) for k in KHOA_TOM_TAT})
        self._ghi_json(stage / self.tuong_doi['chi_tiet'],
                       {k: v for k, v in self.summary.items() if k not in KHOA_TOM_TAT})
        backup_dir = stage / '.truoc_khi_ghi'  # bản sao tệp cũ, xóa cùng thư mục tạm
        files = sorted(p for p in stage.rglob('*') if p.is_file() and p != report)
        changed: list[tuple[Path, Path | None]] = []
        dest = report
        try:
            for path in [*files, report]:
                relative = path.relative_to(stage)
                dest = self.root / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                backup = None
                if dest.exists():
                    if filecmp.cmp(path, dest, shallow=False):
                        continue  # nội dung không đổi: giữ tệp cũ
                    backup = backup_dir / relative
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
            if self.chi_tiet_file.exists():
                self.summary.update(
                    json.loads(self.chi_tiet_file.read_text(encoding='utf-8')))
        phases = ('lam-sach', 'phan-tich', 'bieu-do') if phase == 'tat-ca' else (phase,)
        for step in phases:
            start = time.monotonic()
            logger.info('%s: bắt đầu', step)
            with TemporaryDirectory(dir=self.root, prefix='.pipeline-') as tmp:
                stage = Path(tmp)
                for folder in THU_MUC_RA:
                    (stage / self.tuong_doi[folder]).mkdir(parents=True)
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
