from conftest import ROOT
from cong_bo_ml.ror import ChiMucRor
from cong_bo_ml.lam_sach import lam_sach


def test_ror_id_thuc_te(raw):
    index = ChiMucRor(ROOT / 'ror_mau.zip')
    for authors in raw.author.dropna():
        for author in authors:
            for aff in author.get('affiliation', []):
                if aff.get('id'):
                    result, _, id_hit, _ = index.affiliation(aff)
                    if id_hit:
                        assert result and result <= set(index.by_id.values())
                        return
    raise AssertionError('Mẫu Crossref không có ROR ID khớp snapshot thật')


def test_ror_tang_hoac_giu_nguyen(raw):
    result = ChiMucRor(ROOT / 'ror_mau.zip').enrich(raw, lam_sach(raw))
    assert all(set(a.split('|')) - {''} <= set(b.split('|')) - {''}
               for a, b in zip(result.country_before, result.country_after_ror))
