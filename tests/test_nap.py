from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import requests

from src.cong_bo_ml.cau_hinh import mac_dinh
from src.cong_bo_ml.nap import KhachApiCrossref
from src.cong_bo_ml.lop_co_so import LoiApiError


class NapTests(unittest.TestCase):
    def test_tran_nam_khong_tai_thua(self):
        client = KhachApiCrossref(mac_dinh())
        client.get = Mock(side_effect=[
            Mock(json=lambda: {'message': {'total-results': 10}}),
            Mock(json=lambda: {'message': {'items': [{'DOI': '10.test/a'}]}}),
        ])
        with TemporaryDirectory() as tmp:
            result = client._tai_nam(2020, 1, Path(tmp), None)
            self.assertEqual(result['downloaded'], 1)
            self.assertEqual(len(list(Path(tmp).glob('*.json'))), 1)
        self.assertEqual(client.get.call_args.kwargs['params']['rows'], 1)

    def test_loi_stream_khong_ghi_de_cache(self):
        client = KhachApiCrossref(mac_dinh())
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.iter_content.side_effect = requests.ConnectionError('disconnected')
        client.get = Mock(return_value=response)
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / 'cache.csv'
            target.write_bytes(b'original')
            with self.assertRaises(LoiApiError):
                client._luu_file('https://example.test', target, 'sha256')
            self.assertEqual(target.read_bytes(), b'original')
            self.assertFalse(target.with_suffix('.tmp').exists())
