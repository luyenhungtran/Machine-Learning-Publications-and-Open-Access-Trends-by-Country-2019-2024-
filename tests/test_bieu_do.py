from pathlib import Path

import pandas as pd
import pytest
import yaml
from matplotlib.figure import Figure
import cong_bo_ml
from cong_bo_ml.bieu_do import NguoiVeBieuDo
from cong_bo_ml.cau_hinh import CauHinh, mac_dinh
from cong_bo_ml.ket_qua import BANG, BoKetQua
from cong_bo_ml.nhay_cam import nhay_cam, ve_nhay_cam
from cong_bo_ml.phan_tich import BoTraLoiCauHoi
from cong_bo_ml import ve_bieu_do
from cong_bo_ml.lop_co_so import DuLieuRongError, LoiDuAn, ThieuCotError


def test_ve_bieu_do_tao_bon_hinh(merged, tmp_path):
    paths = ve_bieu_do(merged, tmp_path)
    assert len(paths) == 4 and all(p.exists() and p.stat().st_size > 0 for p in paths)


def test_ve_bieu_do_bang_rong(merged, tmp_path):
    with pytest.raises(DuLieuRongError):
        ve_bieu_do(merged.iloc[0:0], tmp_path)


def test_ve_bieu_do_thieu_cot(merged, tmp_path):
    with pytest.raises(ThieuCotError):
        ve_bieu_do(merged.drop(columns=['apc_status']), tmp_path)


def test_tao_bon_hinh(merged, tmp_path):
    _, _, tables = BoTraLoiCauHoi().tao_bang(merged)
    paths = NguoiVeBieuDo().ve(*tables, tmp_path)
    assert len(paths) == 4 and all(p.exists() and p.stat().st_size > 0 for p in paths)


@pytest.fixture
def du_lieu_khac():
    """Không dùng nước hoặc năm dẫn đầu của báo cáo."""
    codes = ['VNM', 'JPN', 'VNM', 'DEU', 'JPN', 'VNM']
    return pd.DataFrame({
        'doi': [f'10.1234/{i}' for i in range(len(codes))],
        'country_codes': codes, 'publication_year': [2017, 2018] * 3,
        'num_countries': 1, 'is_international': False, 'journal_title': 'Journal',
        'affiliation_tat_ca_tac_gia': True, 'citation_count': list(range(len(codes))),
        'apc_status': 'DOAJ_APC_NO',
    })


@pytest.fixture
def hinh_da_ve(monkeypatch):
    """Thu lại đối tượng hình để kiểm tra tiêu đề, trục và dữ liệu các đường."""
    figures = {}

    def luu(fig, path, **kwargs):
        figures[Path(path).name] = fig

    monkeypatch.setattr(Figure, 'savefig', luu)
    return figures


def test_ve_bieu_do_so_nuoc_va_nam_thay_doi(du_lieu_khac, hinh_da_ve, monkeypatch, tmp_path):
    config = mac_dinh()
    config.values['phan_tich']['so_nuoc_dan_dau'] = 2
    monkeypatch.setattr(cong_bo_ml, 'mac_dinh', lambda: config)
    paths = ve_bieu_do(du_lieu_khac, tmp_path)
    assert paths[0].name == 'h1_top2_quoc_gia.png'
    assert paths[1].name == 'h2_xu_huong_oa_2017_2018.png'
    h1 = hinh_da_ve[paths[0].name].axes[0]
    assert h1.get_title().startswith('Top 2 ')
    assert [bar.get_width() for bar in h1.containers[0]] == [2, 3]
    assert paths[2].name == 'h3_co_cau_oa_top2_vs_con_lai.png'
    ticks = hinh_da_ve[paths[2].name].axes[0].get_xticklabels()
    assert any('top 2 ' in t.get_text() for t in ticks)


@pytest.mark.parametrize('selection,expected', [
    ([], ['VNM']), (['DEU', 'JPN'], ['DEU', 'JPN']),
])
def test_bieu_do_dung_cau_hinh_rien(du_lieu_khac, hinh_da_ve, tmp_path, selection, expected):
    config = mac_dinh()
    config.values['nam'] = [2017, 2018]
    config.values['phan_tich']['so_nuoc_dan_dau'] = 1
    config.values['plot'].update(so_nuoc_h5=2, quoc_gia_h5=selection)
    output = BoKetQua(config, {})
    enriched, wc, tables = output.bo.tao_bang(du_lieu_khac)
    for table, name in zip(tables, BANG):
        table.to_csv(tmp_path / f'{name}.csv', index=False)
    top = tables[0].loc[tables[0].is_top10, 'country_code'].tolist()
    assert top == ['VNM']
    nhay_cam(enriched, wc, config, tmp_path, top=top)
    output.bieu_do(tmp_path, tmp_path)
    assert 'h1_top1_quoc_gia.png' in hinh_da_ve
    axes = hinh_da_ve['h5_nhay_cam_affiliation.png'].axes
    assert [ax.get_title() for ax in axes] == expected
    for ax in axes:
        line = next(line for line in ax.lines if line.get_label() == 'Toàn bộ mẫu')
        assert list(line.get_xdata()) == [2017, 2018]
        assert max(line.get_ydata()) > 0
    assert output.summary['hinh'][0].endswith('h1_top1_quoc_gia.png')


@pytest.mark.parametrize('codes,n,expected', [
    (['VNM', 'JPN', 'VNM', 'DEU'], 2, ['VNM', 'JPN']),
    (['DEU', 'JPN', 'VNM'], 1, ['DEU']),
    ([], 2, ['']),
])
def test_ve_nhay_cam_xep_hang_va_thieu_du_lieu(codes, n, expected, hinh_da_ve, tmp_path):
    trends = pd.DataFrame({'country_code': codes, 'nam': 2018, 'tap': 'toan_bo',
                           'fractional_share': .25})
    ve_nhay_cam(trends, tmp_path / 'h5.png', 150, plot={'so_nuoc_h5': n})
    axes = hinh_da_ve['h5.png'].axes
    assert [ax.get_title() for ax in axes] == expected
    if not codes:
        assert 'Không có dữ liệu' in axes[0].texts[0].get_text()


@pytest.mark.parametrize('group,key,value', [
    ('phan_tich', 'so_nuoc_dan_dau', 0), ('phan_tich', 'so_nuoc_dan_dau', True),
    ('plot', 'so_nuoc_h5', -1), ('plot', 'quoc_gia_h5', 'DEU'),
    ('plot', 'quoc_gia_h5', ['vnm', 'VNM']), ('plot', 'quoc_gia_h5', ['JP']),
])
def test_cau_hinh_bieu_do_khong_hop_le(tmp_path, group, key, value):
    cfg = mac_dinh().values
    cfg[group][key] = value
    path = tmp_path / 'cau_hinh.yaml'
    path.write_text(yaml.safe_dump(cfg), encoding='utf-8')
    with pytest.raises(LoiDuAn, match=key):
        CauHinh.tu_tep(path)
