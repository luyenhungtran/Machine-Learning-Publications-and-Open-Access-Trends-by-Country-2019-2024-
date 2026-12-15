import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from conftest import ROOT

KHOA_TOM_TAT_CHUAN = {
    'nhom', 'thanh_vien', 'cau_hoi', 'nguon_du_lieu',
    'so_dong_tho', 'so_dong_sach', 'thong_ke_lam_sach',
    'ket_qua', 'hinh', 'bang', 'seed', 'phien_ban_python',
    'thoi_gian_chay_giay',
}


def _tao_kho_tam(tmp_path: Path) -> tuple[Path, Path]:
    """Tạo kho tạm tối thiểu chỉ gồm data/raw, data/external và cau_hinh.yaml."""
    raw_dir = tmp_path / 'data/raw/crossref_works'
    ext_dir = tmp_path / 'data/external'
    raw_dir.mkdir(parents=True)
    ext_dir.mkdir(parents=True)
    raw_file = raw_dir / '2019_0000.json'
    shutil.copy2(ROOT / 'crossref.json', raw_file)
    shutil.copy2(ROOT / 'doaj.csv', ext_dir / 'doaj_journals.csv')
    shutil.copy2(ROOT / 'ror_mau.zip', ext_dir / 'ror-v2.16.zip')

    goc = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((goc / 'cau_hinh.yaml').read_text(encoding='utf-8'))
    cfg['loc_chu_de'] = False
    cfg_path = tmp_path / 'cau_hinh.yaml'
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding='utf-8')
    return cfg_path, raw_file


def test_pipeline_tat_ca_tai_lap_va_dung_khuon_tom_tat(tmp_path):
    """Chạy tat-ca hai lần trên dữ liệu mẫu: khớp khuôn 5.4, giống hệt nhau, raw bất biến."""
    from cong_bo_ml.cau_hinh import CauHinh
    from cong_bo_ml.pipeline import Pipeline

    cfg_path, raw_file = _tao_kho_tam(tmp_path)
    raw_bytes_truoc = raw_file.read_bytes()

    Pipeline(CauHinh.tu_tep(cfg_path)).run('tat-ca')
    tom_tat_1 = json.loads((tmp_path / 'ket_qua/tom_tat.json').read_text(encoding='utf-8'))

    assert set(tom_tat_1.keys()) == KHOA_TOM_TAT_CHUAN
    assert isinstance(tom_tat_1['nguon_du_lieu'], list)
    assert len(tom_tat_1['nguon_du_lieu']) == 3
    assert all(set(item) == {'ten', 'loai', 'duong_dan'} for item in tom_tat_1['nguon_du_lieu'])
    assert set(tom_tat_1['thong_ke_lam_sach']) == {
        'gia_tri_thieu', 'ban_ghi_trung', 'kieu_sai', 'danh_muc_chuan_hoa',
    }
    assert len(tom_tat_1['ket_qua']) >= 3
    assert all(isinstance(v, (int, float, str)) for v in tom_tat_1['ket_qua'].values())
    assert all('\\' not in p for p in tom_tat_1['hinh'] + tom_tat_1['bang'])
    assert raw_file.read_bytes() == raw_bytes_truoc

    # Xoá processed và ket_qua rồi chạy lần hai: kết quả phải giống hệt lần một.
    shutil.rmtree(tmp_path / 'data/processed')
    shutil.rmtree(tmp_path / 'ket_qua')
    Pipeline(CauHinh.tu_tep(cfg_path)).run('tat-ca')
    tom_tat_2 = json.loads((tmp_path / 'ket_qua/tom_tat.json').read_text(encoding='utf-8'))

    for key in KHOA_TOM_TAT_CHUAN - {'thoi_gian_chay_giay'}:
        assert tom_tat_1[key] == tom_tat_2[key]
    assert raw_file.read_bytes() == raw_bytes_truoc


def test_chay_py_giai_doan_sai_thoat_khac_0():
    goc = Path(__file__).resolve().parents[1]
    res = subprocess.run(
        [sys.executable, str(goc / 'chay.py'), '--giai-doan', 'khong-hop-le'],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode != 0
