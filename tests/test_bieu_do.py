import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pandas as pd

from src.cong_bo_ml import pipeline
from src.cong_bo_ml.cau_hinh import CauHinh, mac_dinh
from src.cong_bo_ml.lop_co_so import LoiDuAn


class PipelineTests(unittest.TestCase):
    def test_pipeline_khong_co_quoc_gia_van_xuat_du_bang_hinh(self):
        raw = pd.DataFrame([{'DOI': '10.test/a', 'title': ['Example'],
                             'issued': {'date-parts': [[2019]]}}])
        with TemporaryDirectory() as tmp:
            config = CauHinh(mac_dinh().values, tmp)
            with patch.object(pipeline.NguonCrossrefJson, 'doc', return_value=raw), \
                    patch.object(pipeline.NguonDoajCsv, 'doc', return_value=pd.DataFrame()):
                pipeline.run(config, 'bieu-do')
            summary = json.loads((Path(tmp) / 'ket_qua/tom_tat.json').read_text(encoding='utf-8'))
            self.assertEqual(summary['so_dong_sach'], 1)
            self.assertEqual(len(summary['hinh']), 5)
            for path in summary['hinh'] + summary['bang']:
                self.assertGreater((Path(tmp) / path).stat().st_size, 0)

    def test_giai_doan_khong_hop_le(self):
        with self.assertRaises(LoiDuAn):
            pipeline.run(mac_dinh(), 'sai')
