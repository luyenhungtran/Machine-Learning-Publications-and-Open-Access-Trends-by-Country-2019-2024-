from cong_bo_ml.cau_hinh import mac_dinh
from cong_bo_ml.nhay_cam import affiliation_day_du, nhay_cam
from cong_bo_ml.phan_tich import BoTraLoiCauHoi


def test_nhay_cam_mau_that_khong_du_dieu_kien(raw, merged, tmp_path):
    merged['affiliation_tat_ca_tac_gia'] = affiliation_day_du(raw, merged)
    enriched, wc, _ = BoTraLoiCauHoi().tao_bang(merged)
    summary, trends, panel = nhay_cam(enriched, wc, mac_dinh(), tmp_path)
    selected = summary[summary.tap == 'tap_chi_nam_day_du']
    assert selected.so_doi.sum() == 0 and not panel
    missing = trends[trends.tap == 'tap_chi_nam_day_du']
    assert missing.fractional_share.isna().all()
