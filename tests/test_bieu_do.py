import pytest
from cong_bo_ml.bieu_do import NguoiVeBieuDo
from cong_bo_ml.phan_tich import BoTraLoiCauHoi
from cong_bo_ml import ve_bieu_do
from cong_bo_ml.lop_co_so import DuLieuRongError, ThieuCotError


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
