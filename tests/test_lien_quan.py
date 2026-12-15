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


def test_khop_tu_khoa_giu_nguyen_quy_tac_unicode(raw):
    """Cách tìm nhanh cho ASCII phải ra đúng như str.contains(case=False) (review_1)."""
    import re
    import pandas as pd

    df = lam_sach(raw)
    cfg = mac_dinh().values['crossref']
    for words in (cfg['tu_khoa'] + cfg['tu_khoa_bosung_tu_mau'], ['học máy', 'AI', 'C++']):
        pattern = '|'.join(re.escape(w) for w in words)
        found = pd.Series(False, index=df.index)
        for col in ['title', 'abstract', 'subject']:
            found |= df[col].fillna('').astype(str).str.contains(pattern, case=False)
        assert danh_gia_lien_quan(df, words).lien_quan.equals(found)


def test_phu_pham_vi_12_tieu_de_that():
    import pandas as pd
    from conftest import ROOT
    from cong_bo_ml.cau_hinh import mac_dinh
    sample = pd.read_csv(ROOT / 'mau_12_tieu_de.csv', dtype=str, keep_default_na=False)
    config = mac_dinh().values['crossref']
    before = danh_gia_lien_quan(sample, config['tu_khoa'])
    after = danh_gia_lien_quan(sample, config['tu_khoa'] + config['tu_khoa_bosung_tu_mau'])
    assert len(sample) == 12 and not before.lien_quan.any() and after.lien_quan.all()
    assert all(any(term.casefold() in title.casefold() for title in sample.title)
               for term in config['tu_khoa_bosung_tu_mau'])
