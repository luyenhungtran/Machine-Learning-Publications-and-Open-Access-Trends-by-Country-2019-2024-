import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
import pytest
from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.lop_co_so import LoiDuAn
from cong_bo_ml.pipeline import Pipeline
from conftest import ROOT

PROJECT_ROOT = Path(__file__).resolve().parents[1]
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

    cfg = yaml.safe_load((PROJECT_ROOT / 'cau_hinh.yaml').read_text(encoding='utf-8'))
    cfg['loc_chu_de'] = False
    cfg_path = tmp_path / 'cau_hinh.yaml'
    cfg_path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding='utf-8')
    return cfg_path, raw_file


def test_pipeline_tat_ca_tai_lap_va_dung_khuon_tom_tat(tmp_path):
    """Chạy tat-ca hai lần trên dữ liệu mẫu: khớp khuôn 5.4, giống hệt nhau, raw bất biến."""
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
    res = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / 'chay.py'), '--giai-doan', 'khong-hop-le'],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode != 0


def test_duong_dan_mac_dinh_va_ghi_de(tmp_path):
    assert CauHinh({}, tmp_path).duong_dan('processed') == tmp_path / 'data/processed'
    cfg = CauHinh({'duong_dan': {'bang': 'ra/bang'}}, tmp_path)
    assert cfg.duong_dan('bang') == tmp_path / 'ra/bang'


def test_thieu_dau_vao_khong_de_lai_gi(tmp_path):
    # phan-tich khi chưa có works_enriched.csv: báo lỗi, không tạo tom_tat, xóa thư mục tạm.
    with pytest.raises(LoiDuAn):
        Pipeline(CauHinh({}, tmp_path)).run('phan-tich')
    assert not (tmp_path / 'ket_qua/tom_tat.json').exists()
    assert not list(tmp_path.glob('.pipeline-*'))


def test_duong_dan_ngoai_kho_bi_tu_choi(tmp_path):
    cfg = CauHinh({'duong_dan': {'bang': str(tmp_path.parent / 'ngoai')}}, tmp_path)
    with pytest.raises(LoiDuAn):
        Pipeline(cfg)


def test_giai_doan_sai_thoat_ma_2():
    sys.path.insert(0, str(PROJECT_ROOT))
    from chay import doc_tham_so
    with pytest.raises(SystemExit) as loi:
        doc_tham_so(['--giai-doan', 'sai'])
    assert loi.value.code == 2
    assert doc_tham_so(['--giai-doan', 'tat-ca']).cau_hinh == PROJECT_ROOT / 'cau_hinh.yaml'


def test_nam_chua_tai_du_lay_tu_metadata():
    from cong_bo_ml.chuan_bi import BoChuanBi
    meta = {'crossref_metadata': {'years': {'2023': {'not_downloaded': 0},
                                            '2024': {'not_downloaded': 5}}}}
    assert BoChuanBi.nam_chua_tai_du(meta, [2019]) == [2024]
    assert BoChuanBi.nam_chua_tai_du({}, [2024]) == [2024]
