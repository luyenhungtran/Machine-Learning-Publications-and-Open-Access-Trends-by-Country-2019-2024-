"""Kiểm tra giao diện nộp bài bằng dữ liệu thật thu nhỏ, không gọi mạng."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pandas as pd
import pytest
import yaml

from cong_bo_ml.cau_hinh import mac_dinh
from conftest import ROOT

# Các kiểm thử lấy từ review_1 (Luyện), sửa cho tom_tat 13 khóa và không còn mô hình.

CHAY = Path(__file__).resolve().parents[1] / 'chay.py'


def goi_cli(tmp_path, *args):
    """Chạy trong thư mục không có kết quả cũ và thu riêng stdout/stderr."""
    return subprocess.run(
        [sys.executable, '-X', 'utf8', str(CHAY), *args], cwd=tmp_path,
        capture_output=True, encoding='utf-8', timeout=180, check=False,
    )


@pytest.fixture
def du_an(tmp_path):
    """Dựng thư mục riêng với DOI lặp, DOI lỗi và bản ghi Crossref thật."""
    raw = tmp_path / 'data/raw/crossref_works'
    raw.mkdir(parents=True)
    external = tmp_path / 'data/external'
    external.mkdir()
    shutil.copy(ROOT / 'doaj.csv', external / 'doaj_journals.csv')
    page = json.loads((ROOT / 'crossref.json').read_text(encoding='utf-8'))
    items = page['message']['items']
    items.extend([items[0], {**items[0], 'DOI': 'khong-hop-le'}])
    (raw / '2019_0000.json').write_text(json.dumps(page), encoding='utf-8')
    cfg = mac_dinh().values
    cfg['loc_chu_de'] = False
    path = tmp_path / 'kiem_thu.yaml'
    path.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding='utf-8')
    return path


def test_tat_ca_tu_thu_muc_trong(du_an):
    root = du_an.parent
    proc = goi_cli(root, '--giai-doan', 'tat-ca', '--cau-hinh', du_an.name)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == ['[xong] lam-sach', '[xong] phan-tich', '[xong] bieu-do']
    out = root / 'ket_qua'
    log = (out / 'nhat_ky.log').read_text(encoding='utf-8')
    for step in ('lam-sach', 'phan-tich', 'bieu-do'):
        assert f'{step}: bắt đầu' in log
    assert 'trùng DOI 1' in log and 'DOI thiếu hoặc sai dạng 1' in log
    assert 'thiếu quốc gia' in log and 'thiếu số trích dẫn' in log
    assert 'bieu-do: ra 5 hình' in log
    summary = json.loads((out / 'tom_tat.json').read_text(encoding='utf-8'))
    detail = json.loads((out / 'chi_tiet_chay.json').read_text(encoding='utf-8'))
    assert sum(detail['ly_do_loc'].values()) == summary['so_dong_tho'] == 24
    assert len(summary['hinh']) == 5
    assert all((root / f).is_file() for f in summary['hinh'])
    assert 'mo_hinh' not in summary and 'mo_hinh' not in detail
    assert not (out / 'bang/b_ket_qua_mo_hinh.csv').exists()
    for name in ('b_loai_tieu_de_rut_bai', 'b_quoc_gia_thieu_theo_journal_title',
                 'b_nhay_cam_affiliation_tap_chi_nam', 'b_nhay_cam_affiliation_panel',
                 'b_nhay_cam_top10_tung_nam'):
        assert len(pd.read_csv(out / 'bang' / f'{name}.csv').columns) > 0


@pytest.mark.parametrize('phase', ['nap-toan-bo', 'nap-crossref-toan-bo', 'mo-hinh'])
def test_tu_choi_giai_doan_ngoai_de(tmp_path, phase):
    proc = goi_cli(tmp_path, '--giai-doan', phase, '--cau-hinh', 'khong_co.yaml')
    assert proc.returncode == 2
    assert not proc.stdout and 'Traceback' not in proc.stderr


def test_thieu_tep_khong_in_truy_vet(tmp_path):
    proc = goi_cli(tmp_path, '--giai-doan', 'tat-ca', '--cau-hinh', 'khong_co.yaml')
    assert proc.returncode != 0 and not proc.stdout
    assert '[loi]' in proc.stderr and 'Traceback' not in proc.stderr


def test_nap_tu_cache_khong_in_tien_do(du_an):
    root = du_an.parent
    cfg = yaml.safe_load(du_an.read_text(encoding='utf-8'))
    cfg['nam'] = [2019]
    cfg['crossref'].update(chi_crossref=True, tai_toan_bo=False, endpoint='mock://crossref')
    du_an.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    meta = {'query': cfg['crossref']['query'], 'rows': cfg['crossref']['rows'],
            'endpoint': 'mock://crossref', 'tran_nam': None,
            'years': {'2019': {'pages': 1, 'downloaded': 24}}}
    path = root / 'data/external/crossref_metadata.json'
    path.write_text(json.dumps(meta), encoding='utf-8')
    proc = goi_cli(root, '--giai-doan', 'nap', '--cau-hinh', du_an.name)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.splitlines() == ['[xong] nap']
    assert 'vào 24 bản ghi' in (root / 'ket_qua/nhat_ky.log').read_text(encoding='utf-8')


def test_mo_hinh_tuy_chon_khong_them_giai_doan(du_an):
    """Bật model.bat thì ghi 2 CSV mô hình; tắt lại thì không còn trong danh mục."""
    root = du_an.parent
    cfg = yaml.safe_load(du_an.read_text(encoding='utf-8'))
    cfg['model'].update(bat=True, train_years=[2019], test_years=[2021], random_forest_trees=2)
    cfg['xuat_bang_chi_tiet'] = False
    du_an.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    out = root / 'ket_qua'
    for step in ['lam-sach', 'phan-tich']:
        proc = goi_cli(root, '--giai-doan', step, '--cau-hinh', du_an.name)
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.splitlines() == [f'[xong] {step}']
    assert not (out / 'bang/b_nhay_cam_affiliation_panel.csv').exists()
    scores = pd.read_csv(out / 'bang/b_ket_qua_mo_hinh.csv')
    assert len(scores) == 6
    assert (scores.train_n == 21).all() and (scores.test_n == 1).all()
    assert (out / 'bang/b_tam_quan_trong.csv').is_file()
    summary = json.loads((out / 'tom_tat.json').read_text(encoding='utf-8'))
    detail_file = out / 'chi_tiet_chay.json'
    assert 'mo_hinh' not in summary and len(summary) == 13
    assert 'mo_hinh' in json.loads(detail_file.read_text(encoding='utf-8'))
    cfg['model']['bat'] = False
    du_an.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    proc = goi_cli(root, '--giai-doan', 'phan-tich', '--cau-hinh', du_an.name)
    assert proc.returncode == 0, proc.stderr
    detail = json.loads(detail_file.read_text(encoding='utf-8'))
    assert 'mo_hinh' not in detail
    assert 'ket_qua/bang/b_ket_qua_mo_hinh.csv' not in detail['csv_theo_buoc']['phan-tich']
