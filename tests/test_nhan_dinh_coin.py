# -*- coding: utf-8 -*-
"""Trang Nhan dinh coin: ma coin, dem nen, moc gia, su kien, tin, nhat ky cham dung/sai - khong goi mang."""
import json, os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import mau_infographic as MI  # noqa: E402
import nhan_dinh_coin as N  # noqa: E402

NOW = 1798570800000          # 29/12/2026 19:00 UTC
BUOC = {'1M': 30 * 24, '1w': 168, '1d': 24, '4h': 4, '1h': 1, '15m': .25, '5m': 1 / 12, '1m': 1 / 60}


def nen(iv, n, doc=0.001, g=100.0):
    b = int(BUOC[iv] * N.GIO)
    t0 = NOW // b * b
    ra = []
    for i in range(n):
        o = g
        g *= 1 + doc + (0.004 if i % 2 else -0.004)
        t = t0 - (n - 1 - i) * b
        ra.append([t, o, max(o, g) * 1.002, min(o, g) * 0.998, g, 1000, t + b - 1, 1000 * g, 5, 520, 520, 0])
    return ra


def get(u):
    q = dict(x.split('=') for x in u.split('?')[1].split('&')) if '?' in u else {}
    if 'exchangeInfo' in u:
        return {'symbols': [dict(symbol=s, quoteAsset='USDT', contractType='PERPETUAL', status='TRADING') for s in ('BTCUSDT', 'ZECUSDT', '1000PEPEUSDT')]}
    if 'klines' in u:
        return nen(q['interval'], int(q['limit']), 0 if q['symbol'] == 'BTCUSDT' else 0.001)
    if 'premiumIndex' in u:
        return dict(lastFundingRate='0.0001', nextFundingTime=NOW + 5 * N.GIO)
    if 'ticker' in u:
        return dict(highPrice='110', lowPrice='90', quoteVolume='5e8')
    if 'depth' in u:
        return dict(bids=[[100 - i * .01, 5] for i in range(300)], asks=[[100.01 + i * .01, 5] for i in range(300)])
    if 'openInterest?' in u:
        return dict(openInterest='110')
    return [dict(sumOpenInterest='100', longShortRatio='1.5', buyVol='6', sellVol='5')] * 26


class TestTinh(unittest.TestCase):
    def test_ma(self):
        ds = N.ds_ma(get)
        self.assertEqual([N.chuan_ma(x, ds) for x in ('zec', 'ZEC/USDT', ' pepe ')], ['ZECUSDT', 'ZECUSDT', '1000PEPEUSDT'])
        for x in ('', None, 'khongco', 'ZEC&limit=1'):
            with self.assertRaises(ValueError):
                N.chuan_ma(x, ds)
        self.assertEqual(N._goc('1000PEPEUSDT'), 'PEPE')

    def test_dem_nen(self):
        ds = [dict(o=1, c=2)] * 6 + [dict(o=2, c=1)] * 3 + [dict(o=1, c=2)] * 2
        d = N.dem_nen(ds)
        self.assertEqual((d['chuoi'], d['dai_xanh'], d['dai_do'], d['ca']), (2, 6, 3, dict(xanh=8, do=3)))
        self.assertEqual(d['dem'], [dict(n=10, xanh=7, do=3)])

    def test_doc_xac_suat(self):
        self.assertEqual(N._doc(0.9, 0.5, 10)[0], 'it')          # it mau khong duoc ket luan du ty le cao
        self.assertEqual(N._doc(0.55, 0.5, 200)[0], 'thuong')
        self.assertEqual(N._doc(0.65, 0.5, 200)[0], 'hon')

    def test_day_du(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            k = N.chay('zec', get=get, tin=lambda s: [dict(t=NOW, tieu_de='Zcash', nguon='x', link='https://news.google.com/a')], db=db)
            self.assertEqual(k['nghieng'], 'tang')
            self.assertGreater(k['hon']['7d'], 0)
            self.assertEqual(k['thieu'], [])
            for z in k['moc']['ht']:
                self.assertLess(z['den'], k['gia'])
            for z in k['moc']['kc']:
                self.assertGreater(z['tu'], k['gia'])
            self.assertEqual(json.loads(json.dumps(N.xem(k['id'], db)['ket_luan'])), k['ket_luan'])
            b = N.chay('btc', get=get, tin=lambda s: 1 / 0, db=db)
            self.assertIsNone(b['hon'])
            self.assertEqual(b['thieu'], ['tin tức'])
            self.assertEqual(N.nhat_ky(db=db)['tong'], 2)
            N.sua_ghi_chu(k['id'], ' theo dõi ', db)
            self.assertEqual(N.nhat_ky('ZECUSDT', db)['ds'][0]['ghi_chu'], 'theo dõi')
            N.xoa(k['id'], db)
            with self.assertRaises(ValueError):
                N.xem(k['id'], db)

    def test_cham_ket_qua(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            goc = dict(sym='ZECUSDT', gia=100.0, gia_btc=1.0, diem=3, toi_da=7)
            for luc, ng in ((0, 'tang'), (N.GIO, 'tang'), (30 * N.GIO, 'giam'), (60 * N.GIO, 'lan')):
                N.luu(dict(goc, luc=luc, nghieng=ng), db)
            goi = []
            N.cham_ket_qua(lambda u: goi.append(u) or [[int(u.split('startTime=')[1].split('&')[0]), '110']], db, now=100 * N.GIO)
            self.assertEqual(len(goi), 4)                          # 7 ngay chua den han thi khong goi
            k = N.nhat_ky(db=db)
            self.assertEqual([x['sau_24h']['dung'] for x in k['ds']], [None, False, True, True])
            self.assertEqual(k['tk_24h'], dict(n=2, dung=1))      # 2 lan cach 1 gio chi tinh 1
            self.assertIsNone(k['ds'][0]['sau_7d'])


class TestAI(unittest.TestCase):
    def test_doc_lap_va_luu(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            k = N.chay('zec', get=get, tin=lambda s: [], db=db)
            nhan = []
            a = N.lam_ai(k['id'], db, goi=lambda p: (nhan.append(p), ('HƯỚNG: GIẢM\n**Xu hướng**\nGiá %s, mốc lạ %s.' % (N.gia(k['gia']), N.gia(k['gia'] * 1.234)), 'Gemini thử'))[1])
            for x in k['ket_luan'][:1] + ['nghiêng', 'điểm']:      # khong lo ket luan cua phan mem cho AI
                self.assertNotIn(x, nhan[0])
            self.assertEqual((a['huong'], a['ra']['khop'], a['ra']['khong_khop']), ('giam', 1, [N.gia(k['gia'] * 1.234)]))
            v = N.xem(k['id'], db)
            self.assertIn('TRÁI NGƯỢC', v['doi_chieu'])
            self.assertTrue(v['ai']['text'].startswith('Xu hướng'))
            self.assertEqual(N.nhat_ky(db=db)['ds'][0]['ai'], 'giam')

    def test_so_va_huong(self):
        self.assertIn(848.77, N._doc_so('848,77'))
        self.assertEqual(N._doc_so('5,5'), {5.5})
        self.assertEqual(N.ra_gia('giảm 5,5 phần trăm', 'đổi −5,5%', 50.0), dict(khop=1, khong_khop=[]))
        self.assertEqual(N.ra_gia('tăng +36%', '30 ngày +13,6%', 846.0)['khong_khop'], ['36%'])
        self.assertIn(47770.0, N._doc_so('47.770'))
        self.assertEqual(N.ra_gia('giá 0,2373 và 0.2999, 0,25%', 'gia 0,2373, 0,25%', 0.2373), dict(khop=2, khong_khop=['0.2999']))
        self.assertEqual(N.tach_huong('HƯỚNG: LẪN LỘN\nabc'), ('lan', 'abc'))
        self.assertEqual(N.tach_huong('abc'), (None, 'abc'))
        self.assertIn('cùng', N.doi_chieu('tang', dict(huong='tang')))


class TestInfographic(unittest.TestCase):
    def test_lap(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            for ma in ('zec', 'btc'):
                k = N.chay(ma, get=get, tin=lambda s: [dict(t=NOW, tieu_de='<script>x</script>', nguon='"b"', link='https://news.google.com/a')], db=db)
                ten, h = MI.lap(k['id'], db, get)
                self.assertRegex(ten, r'^nhan_dinh_%s_\d{6}_\d{4}\.html$' % ma)
                self.assertNotIn('<script', h)                       # tin ben ngoai phai duoc thoat ky tu
                self.assertEqual(h.count('<section>'), 7)
                self.assertGreaterEqual(h.count('<rect '), 40)
                self.assertEqual('So với BTC</h3>' in h, ma == 'zec')
                self.assertIn(N.gia(k['gia']), h)
                self.assertIn(N.MIEN_TRU, h)
                self.assertNotIn('None', h)

            def mat(u):
                raise RuntimeError('mang')
            self.assertIn('Không có dữ liệu nến', MI.lap(k['id'], db, mat)[1])


class TestSuKien(unittest.TestCase):
    def test_lich(self):
        ds = N.sap_toi(NOW)
        self.assertEqual((ds[0]['ten'], ds[0]['con_gio']), ('Biên bản họp Fed tháng 12', 24.0))
        self.assertIn('Đáo hạn quyền chọn tháng BTC / ETH', {x['ten'] for x in ds})
        self.assertEqual([x['t'] for x in ds], sorted(x['t'] for x in ds))

    def test_tin(self):
        it = '<item><title>%s - Bao</title><link>%s</link><source>Bao</source><pubDate>Tue, 29 Dec 2026 10:00:00 GMT</pubDate></item>'
        g = 'https://news.google.com/x'
        x = '<rss><channel>' + it % ('Zcash upgrade', g) + it % ('Zcash upgrade', g) + it % ('Zcash price prediction', g) + it % ('Other coin', g) + it % ('ZEC hack', 'javascript:alert(1)') + '</channel></rss>'
        ra = N.lay_tin('ZECUSDT', mo=lambda u: x.encode(), now=NOW)
        self.assertEqual([r['tieu_de'] for r in ra], ['Zcash upgrade'])
        with self.assertRaises(ValueError):
            N.lay_tin('ZECUSDT', mo=lambda u: b'<!DOCTYPE a [<!ENTITY b "c">]><rss/>', now=NOW)


if __name__ == '__main__':
    unittest.main()
