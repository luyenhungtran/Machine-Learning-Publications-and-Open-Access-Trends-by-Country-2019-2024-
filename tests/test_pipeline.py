import json
import logging
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd
import yaml
import pytest
from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.chuan_bi import BoChuanBi
from cong_bo_ml.lam_sach import BuocChuanKieu, QuyTrinhLamSach, tao_quy_trinh
from cong_bo_ml.lop_co_so import LoiApiError, LoiDuAn
from cong_bo_ml.nap import NguonCrossrefJson
from cong_bo_ml.pipeline import Pipeline
from cong_bo_ml.ror import ChiMucRor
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
    meta = {'crossref_metadata': {'years': {'2023': {'not_downloaded': 0},
                                            '2024': {'not_downloaded': 5}}}}
    assert BoChuanBi.nam_chua_tai_du(meta, [2019]) == [2024]
    assert BoChuanBi.nam_chua_tai_du({}, [2024]) == [2024]


def _ghi_trang(folder, i, rows, total=10):
    page = {'message': {'items': rows, 'total-results': total}}
    (folder / f'2019_{i:04}.json').write_text(json.dumps(page), encoding='utf-8')


def test_lam_sach_ghi_quy_trinh_va_chi_muc_mot_lan(tmp_path, caplog):
    cfg_path, _ = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    with caplog.at_level(logging.INFO, logger='cong_bo_ml.chuan_bi'):
        Pipeline(config).run('lam-sach')
    qt = tao_quy_trinh()
    index = ChiMucRor(config.duong_dan('ror_zip'), config.values['ror']['do_dai_ten_toi_thieu'])
    assert caplog.text.count(f'{len(qt)} bước theo thứ tự {qt!r}') == 1
    assert caplog.text.count(repr(index)) == 1


def test_lam_sach_chi_muc_rong_van_dung_place(tmp_path, caplog):
    cfg_path, first = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    with zipfile.ZipFile(config.duong_dan('ror_zip'), 'w') as archive:
        archive.writestr('ror.csv', 'id,locations.geonames_details.country_code\n')
    row = {'DOI': '10.1234/place', 'title': ['Test'], 'issued': {'date-parts': [[2019]]},
           'container-title': ['Test'], 'author': [{'affiliation': [{'place': 'Vietnam'}]}]}
    _ghi_trang(first.parent, 0, [row], total=1)
    with caplog.at_level(logging.WARNING, logger='cong_bo_ml.chuan_bi'):
        Pipeline(config).run('lam-sach')
    assert 'không có ID hợp lệ' in caplog.text
    assert 'ChiMucRor(0 ID, 0 tên đơn nghĩa)' in caplog.text
    works = pd.read_csv(config.duong_dan('processed') / 'works.csv')
    assert works.country_codes.tolist() == ['VNM']


def test_lam_sach_tien_trinh_con_dung_quy_trinh_duoc_truyen(tmp_path):
    cfg_path, first = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    config.values['crossref']['so_tien_trinh'] = 2
    for i in range(9):
        row = {'DOI': f'10.1234/{i}', 'title': ['Hai  dấu cách'],
               'issued': {'date-parts': [[2019]]}, 'author': []}
        _ghi_trang(first.parent, i, [row], total=9)
    # Không có bước gộp khoảng trắng trong quy trình riêng của phép thử này.
    qt = QuyTrinhLamSach([BuocChuanKieu()])
    bo = BoChuanBi(config, qt)
    works, _ = bo._loc_cac_lo(NguonCrossrefJson(first.parent), None, tmp_path)
    assert works.title.tolist() == ['Hai  dấu cách'] * 9


def test_lam_sach_song_song_giu_doi_dau_va_dung_thu_tu(tmp_path):
    """DOI bị loại ở lô đầu vẫn chặn bản trùng khớp từ khóa ở lô sau."""
    cfg_path, first = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    config.values['loc_chu_de'] = True

    def bai(doi, title='Machine learning', year=2019):
        return {'DOI': doi, 'title': [title], 'issued': {'date-parts': [[year]]},
                'author': [], 'container-title': ['Test journal'], 'ISSN': []}

    rows = {
        0: [bai('10.1234/A', 'Other'), bai('10.1234/b'), bai('10.1234/b')],
        8: [bai('10.1234/a'), bai('10.1234/c'), bai('bad'), bai('10.1234/d', year=2017)],
        16: [bai('10.1234/e', 'Retraction notice: Machine learning'), bai('10.1234/f')],
        24: [bai('10.1234/d')],
    }
    for i in range(25):
        _ghi_trang(first.parent, i, rows.get(i, []))
    source = NguonCrossrefJson(first.parent)

    def run(n):
        config.values['crossref']['so_tien_trinh'] = n
        out = tmp_path / str(n)
        out.mkdir()
        state = BoChuanBi(config)
        state.nam_thieu = [2019]
        table, counts = state._loc_cac_lo(source, None, out)
        files = {p.name: p.read_bytes() for p in out.glob('*.csv')}
        return table, counts, state.thong_ke, files

    serial, *expected = run(1)
    parallel, *actual = run(3)
    pd.testing.assert_frame_equal(serial, parallel, check_exact=True)
    assert expected == actual
    assert parallel.doi.tolist() == ['10.1234/b', '10.1234/c', '10.1234/f']
    assert parallel.nam_chua_du.all()
    assert actual[0] == {'loai_doi_khong_hop_le': 1, 'loai_doi_trung': 3,
                         'loai_nam_ngoai_pham_vi': 1, 'loai_ngoai_chu_de': 1,
                         'loai_tieu_de_rut_bai': 1, 'giu': 3}


def test_lam_sach_song_song_chan_tron_trang_giua_hai_lo(tmp_path):
    cfg_path, first = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    config.values['crossref']['so_tien_trinh'] = 3
    for i in range(9):
        _ghi_trang(first.parent, i, [], total=100 if i < 8 else 101)
    with pytest.raises(LoiApiError, match='2019_0008'):
        Pipeline(config).run('lam-sach')
    assert not list(tmp_path.glob('.pipeline-*'))
    assert not (tmp_path / 'ket_qua/tom_tat.json').exists()


@pytest.mark.parametrize('n', [0, -1, True, '3', 4])
def test_lam_sach_tu_choi_so_tien_trinh_sai(tmp_path, n):
    cfg_path, first = _tao_kho_tam(tmp_path)
    config = CauHinh.tu_tep(cfg_path)
    config.values['crossref']['so_tien_trinh'] = n
    with pytest.raises(LoiDuAn, match='so_tien_trinh'):
        BoChuanBi(config)._loc_cac_lo(NguonCrossrefJson(first.parent), None, tmp_path)
