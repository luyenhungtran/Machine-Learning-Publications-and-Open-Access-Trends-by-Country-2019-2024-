from pathlib import Path
import sys
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from cong_bo_ml.nap import NguonCrossrefJson, NguonDoajCsv
from cong_bo_ml.lam_sach import lam_sach, BoGhepNguon

ROOT = Path(__file__).parent / 'du_lieu_mau'

@pytest.fixture
def raw():
    return NguonCrossrefJson(ROOT / 'crossref.json').doc()

@pytest.fixture
def clean(raw):
    return lam_sach(raw)

@pytest.fixture
def merged(clean):
    return BoGhepNguon(NguonDoajCsv(ROOT / 'doaj.csv').doc()).ghep(clean)[0]
