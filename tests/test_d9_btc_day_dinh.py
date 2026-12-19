# -*- coding: utf-8 -*-
"""D9 - canh bao BTC cham day / dinh cac khung: muc lon nhat, chong don dap, thong ke qua khu, cau canh bao, lenh bot."""
import os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import pandas as pd
import lavita_btc_day_dinh as DD

GIO = DD.GIO
T0 = 1790000000000 // GIO * GIO


def khung(gia, thap=None, cao=None):
    """gia: day gia dong; thap / cao: {vi tri: gia}. -> DataFrame nhu _doc_nen."""
    c = np.array(gia, dtype=float)
    h, l = c.copy(), c.copy()
    for i, g in (thap or {}).items():
        l[i] = g
    for i, g in (cao or {}).items():
        h[i] = g
    return pd.DataFrame(dict(open_time=T0 + np.arange(len(c)) * GIO, open=c, high=h, low=l, close=c))


def song(n, bien=1.0):
    return [100 + bien * np.sin(i / 5.0) for i in range(n)]


class MucCham(unittest.TestCase):
    def test_muc_lon_nhat(self):
        g = song(900)
        df = khung(g, thap={500: 98.5, 800: 90.0}, cao={600: 101.5})
        day, dinh = DD.muc_cham(df['high'].values, df['low'].values)
        self.assertEqual(day[800], 2)                      # thap hon ca 720 nen truoc -> muc 30 ngay (chua du 2160 nen cho muc 90 ngay)
        self.assertEqual(day[500], 1)                      # du 168 nen, chua du 720
        self.assertEqual(dinh[600], 1)
        self.assertEqual(day[10], -1)                      # thieu lich su -> khong tinh

    def test_khong_nhin_truoc(self):
        g = song(400)
        a = DD.muc_cham(*(khung(g)[k].values for k in ('high', 'low')))
        g2 = g[:300] + [50.0] * 100
        b = DD.muc_cham(*(khung(g2)[k].values for k in ('high', 'low')))
        self.assertTrue((a[0][:300] == b[0][:300]).all() and (a[1][:300] == b[1][:300]).all())

    def test_chong_don_dap_nhung_cho_bao_muc_lon_hon(self):
        muc = np.array([-1] * 20 + [0, 0, 0, 1, 1, 0] + [-1] * 20 + [0])
        self.assertEqual(list(DD.loc_su_kien(muc)), [20, 23, 46])      # 21, 22: cung muc trong 12 nen -> bo; 23: muc lon hon -> bao; 25: bo


class ThongKe(unittest.TestCase):
    def test_thong_ke_va_file_trong_git(self):
        r = np.random.default_rng(5)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.008, 12000)))
        df = pd.DataFrame(dict(open_time=T0 + np.arange(12000) * GIO, open=c, high=c * 1.003, low=c * 0.997, close=c))
        tk = DD.thong_ke(df)
        self.assertEqual([x['ten'] for x in tk['day']], [m[1] for m in DD.MUC])
        self.assertGreater(tk['day'][0]['n'], tk['day'][2]['n'])           # muc nho xay ra nhieu hon
        self.assertTrue(0 <= tk['day'][0]['tang'] <= 1)
        that = DD.doc_thong_ke(GOC)
        self.assertIsNotNone(that, 'thieu thong_ke/btc_day_dinh.json')
        self.assertEqual(len(that['day']), len(DD.MUC))
        self.assertGreater(that['day'][1]['n'], 50)


class HienTaiCanhBao(unittest.TestCase):
    def _db(self, df):
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'data'))
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
        for r in df.itertuples():
            c.execute('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', ('BTCUSDT', '1h', int(r.open_time), r.open, r.high, r.low, r.close, 1.0))
        c.commit()
        c.close()
        return g

    def test_cham_day_7_ngay_thi_bao_1_lan(self):
        n = 400
        df = khung(song(n), thap={n - 1: 95.0})
        g = self._db(df)
        bay_gio = T0 + n * GIO + 60000
        sk = DD.su_kien(g, bay_gio)
        self.assertEqual(len(sk), 1)
        self.assertEqual((sk[0]['loai'], sk[0]['coin']), ('btc_day', 'BTCUSDT'))
        self.assertIn('THẤP NHẤT 7 ngày', sk[0]['tieu_de'])
        self.assertIn('chưa chắc là đáy', sk[0]['noi_dung'])
        self.assertIn('KHÔNG đặt lệnh', sk[0]['noi_dung'])
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, sk[0]['noi_dung'])
        self.assertEqual(DD.su_kien(g, bay_gio + 3 * GIO), [])             # nen cuoi da cu qua 2 gio -> khong bao

    def test_muc_24_gio_khong_gui_mac_dinh(self):
        n = 100                                                            # chi du lich su cho muc 24 gio
        g = self._db(khung(song(n), cao={n - 1: 105.0}))
        bay_gio = T0 + n * GIO + 60000
        self.assertEqual(DD.su_kien(g, bay_gio), [])
        sk = DD.su_kien(g, bay_gio, muc_bao=0)
        self.assertEqual(sk[0]['loai'], 'btc_dinh')

    def test_van_ban_va_bot(self):
        n = 400
        g = self._db(khung(song(n)))
        vb = DD.van_ban(g, T0 + n * GIO + 60000)
        self.assertIn('7 ngày: đáy', vb)
        d_ = vb.split('\n')                                                            # B3 mau chung
        self.assertTrue(d_[1].startswith('KẾT LUẬN: ') and d_[-1].startswith('Số liệu '), vb)
        self.assertIn('không phải khuyến nghị đầu tư', vb)
        import lavita_bot_telegram as BOT
        self.assertIn('BTC – ĐÁY / ĐỈNH', BOT.tra_loi('/daydinh', g, T0 + n * GIO + 60000))
        self.assertIn('/daydinh', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)
        self.assertIn('Chưa có dữ liệu', DD.van_ban(tempfile.mkdtemp()))

    def test_hien_tai_thuan_khop_voi_ban_numpy(self):
        """hien_tai (chi thu vien chuan, giao dien dung) phai cho cung su kien voi muc_cham + loc_su_kien (numpy)."""
        r = np.random.default_rng(11)
        c = 100 * np.exp(np.cumsum(r.normal(0, 0.01, 1200)))
        h, l = c * (1 + r.uniform(0, 0.004, 1200)), c * (1 - r.uniform(0, 0.004, 1200))
        day, dinh = DD.muc_cham(h, l)
        sk = {('day', int(i)): int(day[i]) for i in DD.loc_su_kien(day)}
        sk.update({('dinh', int(i)): int(dinh[i]) for i in DD.loc_su_kien(dinh)})
        dong = [(T0 + i * GIO, c[i], h[i], l[i], c[i]) for i in range(1200)]
        thay = {}
        for n in range(900, 1200):
            ht = DD.hien_tai(dong[:n + 1], T0 + (n + 1) * GIO)
            for s in ht['su_kien']:
                thay[(s['phia'], n)] = s['muc']
        self.assertEqual(thay, {k: v for k, v in sk.items() if k[1] >= 900})
        self.assertGreater(len(thay), 3)

    def test_loai_canh_bao(self):
        import lavita_canh_bao_tm as CB
        for k in ('btc_day', 'btc_dinh'):
            self.assertEqual(len(CB.LOAI[k]), 4)


if __name__ == '__main__':
    unittest.main()
