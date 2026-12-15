import pytest
import cong_bo_ml
from cong_bo_ml import nap_du_lieu
from cong_bo_ml.cau_hinh import CauHinh
from cong_bo_ml.nap import NguonCrossrefJson, NguonDoajCsv
from cong_bo_ml.lop_co_so import DuLieuRongError, LoiDuAn
from conftest import ROOT


def test_giao_dien_cong_khai_du_sau_ham():
    expected = [
        'nap_du_lieu', 'lam_sach', 'thong_ke_lam_sach',
        'tong_hop', 'tra_loi_cau_hoi', 've_bieu_do',
    ]
    assert cong_bo_ml.__all__ == expected
    for name in expected:
        assert callable(getattr(cong_bo_ml, name))


def test_nap_du_lieu_crossref_hop_le():
    df = nap_du_lieu(ROOT / 'crossref.json')
    assert len(df) == 22 and 'DOI' in df


def test_nap_du_lieu_doaj_csv_hop_le():
    df = nap_du_lieu(ROOT / 'doaj.csv')
    assert not df.empty and 'APC' in df


def test_nap_du_lieu_thu_muc_rong(tmp_path):
    with pytest.raises(DuLieuRongError):
        nap_du_lieu(tmp_path)


def test_cau_hinh_thieu_khoa_bat_buoc(tmp_path):
    cfg_file = tmp_path / 'bad.yaml'
    cfg_file.write_text('seed: 42\n', encoding='utf-8')
    with pytest.raises(LoiDuAn):
        CauHinh.tu_tep(cfg_file)


def test_nguon_crossref_co_du_lieu(raw):
    assert len(raw) == 22 and 'DOI' in raw


def test_nguon_doaj_header():
    df = NguonDoajCsv(ROOT / 'doaj.csv').doc()
    assert 'APC' in df and 'Journal EISSN (online version)' in df


def test_thu_muc_rong(tmp_path):
    with pytest.raises(DuLieuRongError):
        NguonCrossrefJson(tmp_path).doc()


def test_resume_kiem_chung_cache_that(tmp_path, monkeypatch):
    """Giả lập HTTP bằng các bản ghi Crossref thật, kiểm tra tiếp tục không ghi đè."""
    import copy
    import json
    from cong_bo_ml.cau_hinh import CauHinh
    from cong_bo_ml.nap import KhachApiCrossref

    source = json.loads((ROOT / 'crossref.json').read_text(encoding='utf-8'))
    pages = []
    for i in range(3):
        page = copy.deepcopy(source)
        page['message']['items'] = source['message']['items'][i * 7:(i + 1) * 7]
        page['message']['next-cursor'] = f'mock-cursor-{i}'
        pages.append(page)
    folder = tmp_path / 'data/raw/crossref_works'
    folder.mkdir(parents=True)
    (tmp_path / 'data/external').mkdir()
    for i in range(2):
        (folder / f'2019_{i:04}.json').write_text(json.dumps(pages[i]), encoding='utf-8')
    original = (folder / '2019_0000.json').read_bytes()
    config = CauHinh({'nam': [2019], 'crossref': {
        'endpoint': 'https://api.crossref.org/works', 'query': 'machine learning',
        'rows': 7, 'tran_nam': 21, 'timeout': 5, 'retry': 0, 'mailto': None,
        'select': 'DOI,title,author'}}, tmp_path)
    api = KhachApiCrossref(config)
    remaining = iter(pages)

    class Response:
        def __init__(self, data):
            self.data = data

        def json(self):
            return self.data

    def fake_get(url, **kwargs):
        if kwargs['params']['rows'] == 0:
            return Response(source)
        return Response(next(remaining))

    monkeypatch.setattr(api, 'get', fake_get)
    metadata = api.tai()
    assert metadata['years']['2019']['downloaded'] == 21
    assert (folder / '2019_0000.json').read_bytes() == original
    assert json.loads((folder / '2019_0002.json').read_text(encoding= 'utf-8'))['message']['items'] == pages[2]['message']['items']
