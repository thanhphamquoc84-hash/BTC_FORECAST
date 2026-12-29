# -*- coding: utf-8 -*-
"""ETF Farside: khong luu phien chua du so (29/12/2026: luu nham 2,1 thay vi 147,8 trieu USD)."""
import os, tempfile, unittest
from unittest import mock

import pandas as pd

from btcf.db import DB
from btcf.sources import etf_onchain as E

U = lambda s: pd.Timestamp(s, tz='UTC')
MOC = lambda s: int((U(s) + pd.Timedelta(days=1)).timestamp() * 1000)
COT = ['Date', 'IBIT', 'FBTC', 'MOI', 'BTC', 'Total']
CU = [['01 Dec 2026', '1.0', '2.0', '-', '0.0', '3.0'],
      ['02 Dec 2026', '-', '-', '-', '-', '0.0'],                       # ngay le da qua
      ['24 Dec 2026', '135.7', '(140.8)', '-', '0.0', '(5.1)']]


def bang(*cuoi):
    return pd.DataFrame(CU + list(cuoi) + [['Total', '9', '9', '9', '9', '36']], columns=COT)


class TestETF(unittest.TestCase):
    def test_phien_do_dang_khong_luu(self):
        du, thieu = E.loc_phien(bang(['28 Dec 2026', '-', '-', '-', '2.1', '2.1'], ['29 Dec 2026', '-', '-', '-', '-', '0.0']), U('2026-12-29 12:00'))
        self.assertEqual(du, [(MOC('2026-12-01'), 3.0), (MOC('2026-12-02'), 0.0), (MOC('2026-12-24'), -5.1)])
        self.assertEqual(thieu, [MOC('2026-12-28'), MOC('2026-12-29')])

    def test_phien_du_so_quy_chua_ra_mat_van_nhan(self):
        du, thieu = E.loc_phien(bang(['28 Dec 2026', '78.1', '67.6', '-', '2.1', '147.8']), U('2026-12-29 12:00'))
        self.assertEqual((du[-1], thieu), ((MOC('2026-12-28'), 147.8), []))

    def test_quy_dong_cua_chi_cho_5_ngay(self):
        b = bang(['28 Dec 2026', '78.1', '-', '-', '2.1', '80.2'])
        self.assertEqual(E.loc_phien(b, U('2026-12-30'))[1], [MOC('2026-12-28')])
        self.assertEqual(E.loc_phien(b, U('2027-01-04'))[0][-1], (MOC('2026-12-28'), 80.2))

    def test_lay_xoa_so_do_dang_va_biet_khi_nao_cu(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            db = DB(os.path.join(d, 't.sqlite'))
            ten = 'BTCUSDT:etf_flow'
            self.assertTrue(E.etf_da_cu(db, 'BTCUSDT', U('2026-12-29 12:00')))
            db.upsert_series(ten, [(MOC('2026-12-28'), 2.1)])
            html = bang(['28 Dec 2026', '-', '-', '-', '2.1', '2.1']).to_html(index=False)
            with mock.patch.object(E, 'get_text', return_value=html), mock.patch.object(E, 'NGAY_CHO', 36500):
                # NGAY_CHO rat lon: moi phien deu bi kiem du so, khong phu thuoc dong ho may
                E.fetch_etf_flows(None, db, 'BTCUSDT')
            self.assertEqual(db.last_series_time(ten), MOC('2026-12-24'))
            self.assertTrue(E.etf_da_cu(db, 'BTCUSDT', U('2026-12-29 12:00')))
            db.upsert_series(ten, [(MOC('2026-12-28'), 147.8)])
            self.assertFalse(E.etf_da_cu(db, 'BTCUSDT', U('2026-12-29 23:00')))
            self.assertTrue(E.etf_da_cu(db, 'BTCUSDT', U('2026-12-30 00:30')))
            db.upsert_series(ten, [(MOC('2027-01-01'), 1.0)])
            self.assertFalse(E.etf_da_cu(db, 'BTCUSDT', U('2027-01-03 12:00')))        # chu nhat: phien thu 6 la moi nhat


if __name__ == '__main__':
    unittest.main()
