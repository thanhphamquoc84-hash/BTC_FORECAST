# -*- coding: utf-8 -*-
"""Trang chu: gia tu ban tin 30 phut chi duoc dung khi moi hon lan du bao (loi 30/12/2026: ban tin Telegram tat, gia dung lai ca dem)."""
import json, os, sqlite3, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import trang_nhanh as T  # noqa: E402


class TestGiaTrangChu(unittest.TestCase):
    def _gia(self, luot):
        now = int(time.time() * 1000)
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, 'data'))
            c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
            c.execute('CREATE TABLE forecasts(symbol, horizon, price_now, q05, q15, q50, q85, q95, created_ts)')
            c.execute('CREATE TABLE klines(symbol, interval, open_time, close)')
            c.execute("INSERT INTO forecasts VALUES('BTCUSDT','1d',200,180,190,200,210,220,?)", (now,))
            c.commit()
            c.close()
            with open(os.path.join(g, 'data', 'ban_tin_30.json'), 'w', encoding='utf-8') as f:
                json.dump(dict(luot=luot(now), coin=dict(BTCUSDT=dict(gia=100))), f)
            return T.api_tong_quan({}, g)['btc']['gia']

    def test_ban_tin_cu_hay_hong_thi_dung_gia_du_bao(self):
        moc = lambda gio: lambda now: time.strftime('%Y%m%d%H%M', time.localtime(now / 1000 + gio * 3600))
        self.assertEqual(self._gia(moc(-12)), 200)
        self.assertEqual(self._gia(lambda now: None), 200)
        self.assertEqual(self._gia(moc(1)), 100)


if __name__ == '__main__':
    unittest.main()
