from cong_bo_ml.lam_sach import lam_sach
from cong_bo_ml.lien_quan import danh_gia_lien_quan
from cong_bo_ml.cau_hinh import mac_dinh


def test_bo_loc_co_ly_do_va_bat_bien(raw):
    clean = lam_sach(raw)
    result = danh_gia_lien_quan(clean, mac_dinh().values['crossref']['tu_khoa'])
    assert len(result) == len(clean)
    assert result.ly_do.str.startswith('giu_').equals(result.lien_quan)


def test_danh_gia_lap_lai(raw):
    clean = lam_sach(raw)
    cfg = mac_dinh().values['crossref']['tu_khoa']
    assert danh_gia_lien_quan(clean, cfg).equals(danh_gia_lien_quan(clean, cfg))


def test_phu_pham_vi_12_tieu_de_that():
    import pandas as pd
    from conftest import ROOT
    from cong_bo_ml.cau_hinh import mac_dinh
    sample = pd.read_csv(ROOT / 'mau_12_tieu_de.csv', dtype=str).fillna('')
    config = mac_dinh().values['crossref']
    before = danh_gia_lien_quan(sample, config['tu_khoa'])
    after = danh_gia_lien_quan(sample, config['tu_khoa'] + config['tu_khoa_bosung_tu_mau'])
    assert len(sample) == 12 and not before.lien_quan.any() and after.lien_quan.all()
    assert all(any(term.casefold() in title.casefold() for title in sample.title)
               for term in config['tu_khoa_bosung_tu_mau'])
