# -*- coding: utf-8 -*-
"""Gioi han luong OpenMP khi huan luyen / du bao (btcf/models.py): mac dinh 1 luong, doi bang BTCF_SO_LUONG."""
import os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from btcf import models as M   # noqa: E402


class TestGioiHanLuong(unittest.TestCase):
    def test_so_luong(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop('BTCF_SO_LUONG', None)
            self.assertEqual(M.so_luong(), 1)
            for v, kq in (('3', 3), ('0', 1), ('-2', 1), ('abc', 1)):
                os.environ['BTCF_SO_LUONG'] = v
                self.assertEqual(M.so_luong(), kq)

    def test_ngu_canh_gioi_han_openmp(self):
        from threadpoolctl import threadpool_info
        import sklearn.ensemble  # noqa: F401  nap thu vien OpenMP cua sklearn
        if not [x for x in threadpool_info() if x.get('user_api') == 'openmp']:
            self.skipTest('khong thay thu vien OpenMP')
        with mock.patch.dict(os.environ, {'BTCF_SO_LUONG': '1'}):
            with M.gioi_han_luong():
                ds = [x['num_threads'] for x in threadpool_info() if x.get('user_api') == 'openmp']
        self.assertTrue(ds and all(n == 1 for n in ds))


if __name__ == '__main__':
    unittest.main()
