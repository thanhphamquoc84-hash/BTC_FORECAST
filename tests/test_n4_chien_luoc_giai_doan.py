# -*- coding: utf-8 -*-
"""N4 (17/12/2026) - chien luoc BTC thang / thua theo giai doan (lavita/nghien_cuu/lavita_chien_luoc_giai_doan.py) + lenh bot /chienluoc.

1. Giai doan + chi so luc vao lenh KHONG nhin truoc: doi gia tu ngay D tro di khong doi gia tri cua ngay <= D.
2. phan_tich: chia theo xu huong / bien dong / phien / chieu; 12 thang gan nhat theo THANG, truoc do theo NAM; lenh gan nhat moi nhat truoc;
   so sanh chi so lenh thang / thua; o < 30 lenh danh dau it mau.
3. Danh gia: lo moi giai doan / co giai doan loi / gan day lo du ca giai doan loi.
4. Van ban + bot: /chienluoc (danh sach), /chienluoc <so> (chi tiet), so khong co, /chienluoc coin (bang cu).
5. Chay that tren CSDL gia tu sinh (khong co nen 15 phut -> chi 27 quy tac), ghi JSON.
"""
import json, os, shutil, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien')):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import numpy as np
    import pandas as pd
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False

GIO, NGAY = 3600000, 86400000
T0 = 1_700_000_000_000 // NGAY * NGAY


def _db(g, ngay=220, seed=1, sua_tu=None):
    os.makedirs(os.path.join(g, 'data'), exist_ok=True)
    p = os.path.join(g, 'data', 'btc.sqlite')
    if os.path.exists(p):
        os.remove(p)
    rg = np.random.default_rng(seed)
    r = rg.normal(0.0001, 0.006, ngay * 24)
    gia = 30000 * np.exp(np.cumsum(r))
    t = T0 + np.arange(ngay * 24) * GIO
    if sua_tu is not None:
        gia = np.where(t >= sua_tu, gia * 3, gia)
    c = sqlite3.connect(p)
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL, quote_volume REAL, taker_buy_base REAL)')
    c.execute('CREATE TABLE series (name TEXT, ts INTEGER, value REAL)')
    o = np.r_[gia[0], gia[:-1]]
    c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)',
                  [('BTCUSDT', '1h', int(t[i]), o[i], max(o[i], gia[i]) * 1.002, min(o[i], gia[i]) * 0.998, gia[i], 1, 1, 1) for i in range(len(t))])
    c.executemany('INSERT INTO series VALUES (?,?,?)', [('BTCUSDT:funding', int(t[i]), 0.0001) for i in range(0, len(t), 8)])
    c.commit()
    c.close()
    return p


@unittest.skipUnless(CO_PANDAS, 'can pandas (.venv)')
class GiaiDoan(unittest.TestCase):
    def setUp(self):
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        self.GD = GD
        self.g = tempfile.mkdtemp(prefix='n4_')

    def tearDown(self):
        shutil.rmtree(self.g, ignore_errors=True)

    def test_khong_nhin_truoc(self):
        D = T0 + 120 * NGAY
        a = self.GD.bang_ngay(_db(self.g))
        b = self.GD.bang_ngay(_db(self.g, sua_tu=D))
        cot = ['xh', 'r30', 'rsi', 'ma50', 'vol', 'fund']
        pd.testing.assert_frame_equal(a.loc[:D, cot], b.loc[:D, cot])          # ngay D dung du lieu den het ngay D-1
        self.assertFalse(np.allclose(a.loc[D + NGAY:, 'r30'].values[:5], b.loc[D + NGAY:, 'r30'].values[:5]))
        self.assertTrue(np.isclose(a.fund.dropna().iloc[-1], 0.0001))

    def test_phan_tich(self):
        ngay = pd.DataFrame(dict(xh=1, bd=0, r30=0.2, rsi=60.0, ma50=0.05, vol=0.02, fund=0.0001, dvol=np.nan),
                            index=T0 + np.arange(800) * NGAY)
        ngay.loc[ngay.index >= T0 + 400 * NGAY, ['xh', 'rsi']] = [-1, 30.0]
        t = T0 + (np.arange(0, 780, 2) * NGAY) + 10 * GIO
        lai = np.where(t >= T0 + 400 * NGAY, -0.01, 0.01)
        x = self.GD.phan_tich(t, lai, ngay, chieu=np.ones(len(t)))
        xh = {o['ten']: o for o in x['theo']['xu_huong']}
        self.assertAlmostEqual(xh[self.GD.TEN_XH[1]]['tb'], 0.01)
        self.assertAlmostEqual(xh[self.GD.TEN_XH[-1]]['tb'], -0.01)
        self.assertNotIn(self.GD.TEN_XH[0], xh)
        self.assertEqual(len(x['theo']['thang']), 12)                          # 12 thang gan nhat: theo thang
        self.assertTrue(all(o['ten'].startswith('Năm') for o in x['theo']['nam']))
        self.assertTrue(x['theo']['thang'][0]['it_mau'])
        self.assertEqual(x['gan'][0]['t'], int(t[-1]))                         # moi nhat truoc
        self.assertEqual(x['gan'][0]['cs']['rsi'], 30.0)
        self.assertEqual(x['so_sanh']['thang']['rsi'], 60.0)
        self.assertEqual(x['so_sanh']['thua']['rsi'], 30.0)
        self.assertEqual(x['theo']['phien'][0]['ten'], 'Âu (14–20 giờ VN)')    # 10 gio UTC
        self.assertIn('Có lời sau phí khi: BTC đang tăng', x['danh_gia'])
        self.assertIn('12 tháng gần nhất', x['danh_gia'])

    def test_danh_gia(self):
        o = lambda ten, tb, so=50: dict(ten=ten, so=so, thang=0.4, tb=tb, tong=tb * so, it_mau=so < 30)     # noqa: E731
        self.assertIn('Lỗ sau phí ở MỌI', self.GD.danh_gia(dict(xu_huong=[o('A', -0.001), o('B', -0.002)])))
        self.assertIn('Chưa giai đoạn nào đủ', self.GD.danh_gia(dict(xu_huong=[o('A', 0.01, 5)])))
        t = self.GD.danh_gia(dict(xu_huong=[o('A', 0.01)]), dict(so=40, thang=0.3, tb=-0.005, it_mau=False), dict(tb=0.004))
        self.assertIn('Gần đây đang LỖ dù cả giai đoạn có lời', t)

    def test_chay_that_va_bot(self):
        import lavita_bot_telegram as BOT
        _db(self.g, ngay=200)
        kq = self.GD.chay(self.g)
        self.assertTrue(20 <= len(kq['ds']) <= 27)                            # khong co nen_ngan.sqlite -> chi quy tac (quy tac khong co lenh thi bo)
        self.assertTrue(all(7 <= z['so'] <= 33 for z in kq['ds']))            # so co dinh theo vi tri quy tac
        self.assertTrue(os.path.isfile(os.path.join(self.g, 'reports', 'nghien_cuu', 'chien_luoc_giai_doan.json')))
        x = kq['ds'][0]
        self.assertIsNotNone(x['ngau_nhien']['hon'])
        ds = BOT.tra_loi('/chienluoc', self.g)
        self.assertIn('gõ /chienluoc <số>', ds)
        self.assertIn('CHƯA KIỂM ĐỊNH', ds)
        self.assertTrue(ds.split('\n')[1].startswith('KẾT LUẬN: ') and ds.split('\n')[-1].startswith('Số liệu đo '))
        self.assertLess(len(ds), 4096)
        ct = BOT.tra_loi('/chienluoc %d' % x['so'], self.g)
        for muc in ('CHIẾN LƯỢC %d:' % x['so'], 'KẾT LUẬN: ', '1) TỔNG', 'So với vào ngẫu nhiên', '12 tháng gần nhất', 'LỆNH GẦN NHẤT', 'THEO GIAI ĐOẠN', '/tuvan %d' % x['so']):   # B4 mau chung
            self.assertIn(muc, ct)
        self.assertIn('Không có chiến lược số 99', BOT.tra_loi('/chienluoc 99', self.g))
        self.assertIn('Chưa có kết quả', BOT.tra_loi('/chienluoc coin', self.g))
        for cam in ('nên mua', 'nên bán', 'hãy mua'):
            self.assertNotIn(cam, (ds + ct).lower())


class KhongPandas(unittest.TestCase):
    def test_chua_co_ket_qua(self):
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        self.assertIn('Chưa có kết quả chia giai đoạn', GD.van_ban_danh_sach(None))
        self.assertIn('Không có chiến lược số 3', GD.van_ban_chi_tiet(None, 3))


if __name__ == '__main__':
    unittest.main()
