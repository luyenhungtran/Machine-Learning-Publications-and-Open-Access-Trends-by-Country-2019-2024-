from cong_bo_ml.bieu_do import NguoiVeBieuDo
from cong_bo_ml.phan_tich import BoTraLoiCauHoi


def test_tao_bon_hinh(merged, tmp_path):
    _, _, tables = BoTraLoiCauHoi().tao_bang(merged)
    paths = NguoiVeBieuDo().ve(*tables, tmp_path)
    assert len(paths) == 4 and all(p.exists() and p.stat().st_size > 0 for p in paths)
