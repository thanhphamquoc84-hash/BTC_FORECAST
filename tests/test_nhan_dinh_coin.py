# -*- coding: utf-8 -*-
"""Trang Nhan dinh coin: ma coin, dem nen, moc gia, su kien, tin, nhat ky cham dung/sai - khong goi mang."""
import json, os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import doan_nen_4h as D4  # noqa: E402
import ho_so_coin as HS  # noqa: E402
import mau_infographic as MI  # noqa: E402
import top_100 as T1  # noqa: E402
import nen_cap_btc as NC  # noqa: E402
import nguyen_nhan as NN  # noqa: E402
import nhan_dinh_coin as N  # noqa: E402

NOW = 1798570800000          # 29/12/2026 19:00 UTC
BUOC = {'1M': 30 * 24, '1w': 168, '1d': 24, '12h': 12, '4h': 4, '2h': 2, '1h': 1, '30m': .5, '15m': .25, '5m': 1 / 12, '1m': 1 / 60}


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

    def test_chuoi_khop_giua_dem_va_ke_tiep(self):
        # 5 nen do lien tiep: ca hai phan deu ra -5; nhom thong ke van cat o 4 (truoc day ke_tiep tra -4)
        ds = [dict(o=1, c=2, h=2.1, l=0.9), dict(o=2, c=1, h=2.1, l=0.9)] * 30 + [dict(o=2, c=1, h=2.1, l=0.9)] * 5
        self.assertEqual(N.dem_nen(ds)['chuoi'], -6)   # nen cuoi cua cap (2->1) cung do: 1 + 5
        q = N.nen_ke_tiep(ds)
        self.assertEqual((q['chuoi'], q['nhom']), (N.dem_nen(ds)['chuoi'], -4))

    def test_doc_xac_suat(self):
        self.assertEqual(N._doc(0.9, 0.5, 10)[0], 'it')          # it mau khong duoc ket luan du ty le cao
        self.assertEqual(N._doc(0.55, 0.5, 200)[0], 'thuong')
        self.assertEqual(N._doc(0.65, 0.5, 200)[0], 'hon')

    def test_day_du(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            k = N.chay('zec', get=get, tin=lambda s: [dict(t=NOW, tieu_de='Zcash', nguon='x', link='https://news.google.com/a')], db=db)
            self.assertEqual(k['nghieng'], 'tang')
            self.assertTrue(k['xu_huong']['12h'] and k['nen']['12h'] and k['dem']['12h'])
            self.assertIn('Khung 12 giờ', N.so_lieu_cho_ai(k))
            self.assertFalse([y for y in k['yeu_to'] if '12 giờ' in y['ten']])       # chi de xem, thang diem khong doi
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


class TestCanhBao(unittest.TestCase):
    def _k(self, **sua):
        ngay = NOW // (24 * N.GIO) * 24 * N.GIO
        x = lambda **a: dict(dict(huong=1, st=90, doi=NOW - 90 * 24 * N.GIO, rsi6=60, atr_pt=2.0), **a)
        k = dict(gia=100.0, luc=NOW, doi={'24h': 5.0}, xu_huong={'1d': x(), '4h': x(), '1h': x()}, so_lenh=[(0.2, 1e6, 1e6), (1.0, 5e6, 5e6)],
                 phai_sinh=dict(oi_doi={24: 10.0}, ls=1.5, ls_cu={24: 1.5}, top=1.5, top_cu={24: 1.5}), moc=dict(ht=[dict(tu=90, den=95)], kc=[dict(tu=105, den=110)]))
        k.update(sua)
        return k, x, ngay

    def test_binh_thuong_khong_canh_bao(self):
        self.assertEqual(N.canh_bao(self._k()[0]), [])
        self.assertEqual(N.canh_bao(self._k(phai_sinh=None, so_lenh=None, moc=dict(ht=[], kc=[]))[0]), [])

    def test_tung_canh_bao_va_doc_lai_tu_json(self):
        k, x, ngay = self._k(so_lenh=[(1.0, 31e3, 28e3)], moc=dict(ht=[dict(tu=99.5, den=99.5)], kc=[]),
                             phai_sinh=dict(oi_doi={24: 68.0}, ls=0.7, ls_cu={24: 1.24}, top=1.34, top_cu={24: 1.68}))
        k['xu_huong']['1d'] = x(doi=ngay, moc_doi=97.0, rsi6=92)
        r = N.canh_bao(k)
        self.assertEqual(len(r), 6)
        for s in ('dưới khoảng 97', '31 nghìn USD', 'chưa chắc là long mới', 'short đông hơn long', 'quá mua nặng', 'Mốc gần nhất chỉ cách giá 0,5%'):
            self.assertIn(s, ' '.join(r))
        self.assertEqual(N.canh_bao(json.loads(json.dumps(k))), r)

    def test_khung_12_gio_nguoc_huong(self):
        k, x, _ = self._k()
        k['xu_huong']['12h'] = x()
        self.assertEqual(N.canh_bao(k), [])
        k['xu_huong']['12h'] = x(huong=-1, st=104)
        r = N.canh_bao(k)
        self.assertEqual(len(r), 1)
        self.assertIn('12 giờ đang giảm', r[0])
        self.assertIn('trên khoảng 104', r[0])

    def test_moc_doi_dung_nguong(self):
        ds = [dict(t=i, o=0, h=200 - i + 1.0, l=200 - i - 1.0, c=200.0 - i, dong=i) for i in range(60)]
        ds[-1].update(h=175.0, c=174.0)
        r = N.xu_huong_khung(ds)
        self.assertEqual((r['huong'], r['doi']), (1, 59))
        for lech, huong in ((0.01, 1), (-0.01, -1)):
            ds[-1]['c'] = r['moc_doi'] + lech
            self.assertEqual(N.xu_huong_khung(ds)['huong'], huong)


class TestNguyenNhan(unittest.TestCase):
    BAI = [dict(nguon='en.a.com', tieu_de='Zcash jumps', chu='Zcash rose after the Hinoki upgrade was announced on Tuesday.'), dict(nguon='a.com', tieu_de='b', chu='Zcash volume doubled in a single day of trade.')]

    def test_kiem_cau_trich(self):
        y = lambda **a: dict(dict(loai='su_kien', noi_dung='x', bai=1, trich='after the Hinoki upgrade was “announced”'), **a)
        r = NN.kiem(dict(ket_luan='co', y=[y()]), self.BAI, NOW)
        self.assertEqual((r['ket_luan'], r['y'][0]['khop'], r['so_nguon']), ('co', True, 1))
        for z in (y(trich='after a big partnership with Google'), y(bai=2), y(bai=9), y(bai=0), y(bai='x'), y(trich='upgrade'), y(loai='mo_ta'), y(ngay='25/08/2026')):
            r = NN.kiem(dict(ket_luan='co', y=[z]), self.BAI, NOW)     # khong co su kien trich khop -> khong duoc noi 'co'
            self.assertEqual((r['ket_luan'], r['ha_bac']), ('chua_ro', True), z)
        self.assertEqual(NN.kiem(dict(ket_luan='chua_ro', y=[y()]), self.BAI, NOW)['ket_luan'], 'chua_ro')

    def test_chi_mo_dia_chi_cong_khai(self):
        for u in ('http://example.com/', 'https://127.0.0.1/', 'https://localhost/', 'https://192.168.1.1/', 'file:///c:/x', 'https://[::1]/', 'https://8.8.8.8:8766/'):
            self.assertFalse(NN._cong_khai(u), u)

    def test_ma_trung_tu_tieng_anh(self):
        for ma, co, khong in (('NEAR', ('NEAR jumps 5%', 'Near Protocol upgrade'), ('Shooting near Las Vegas', 'Near the river')),
                              ('HOME', ('HOME token rallies',), ('Late home sales',)), ('SUI', ('Sui outage', 'SUI falls'), ('Hara-kiri sui',)), ('ZEC', ('zcash halving', 'ZEC up'), ('Aztec',))):
            m = N.mau_ten(ma, N.TEN_COIN.get(ma, ''))
            self.assertTrue(all(m.search(x) for x in co), ma)
            self.assertFalse([x for x in khong if m.search(x)], ma)
        self.assertEqual(NN.ten_coin('NEARUSDT', 2.3, None), 'NEAR Protocol')

    def test_ten_coin_phai_khop_gia(self):
        mo = lambda u: json.dumps([dict(name='Banana Gun', current_price=3.9, market_cap=1), dict(name='Banana', current_price=0.01, market_cap=9)]).encode()
        self.assertEqual(NN.ten_coin('BANANAUSDT', 3.896, mo), 'Banana Gun')
        self.assertEqual(NN.ten_coin('BANANAUSDT', 50.0, mo), '')
        self.assertEqual(NN.ten_coin('1000BANANAUSDT', 10.0, mo), 'Banana')

    def test_luu_kiem_lai_va_khong_co_bai(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            i = N.chay('zec', get=get, tin=lambda s: [], db=db)['id']
            with self.assertRaises(ValueError):
                NN.ghi_kiem_lai(i, 'x', db)
            r = NN.lam(i, db, mo=lambda u: b'<rss><channel></channel></rss>', goi=lambda p: 1 / 0)      # khong co bai -> khong goi AI
            self.assertEqual((r['ket_luan'], r['y']), ('chua_ro', []))
            NN.ghi_kiem_lai(i, 'Đã kiểm <b>', db)
            self.assertIn('Đã kiểm &lt;b&gt;', MI.lap(i, db, get)[1])


class TestHoSo(unittest.TestCase):
    def test_luu_ho_so(self):
        with tempfile.TemporaryDirectory() as t:
            db, muc = os.path.join(t, 'a.sqlite'), os.path.join(t, 'drive')
            i = N.chay('zec', get=get, tin=lambda s: [], db=db)['id']
            N.sua_ghi_chu(i, 'BI MAT vi the cua toi', db)
            N._ghi(i, 'tong_hop', '# Kết luận\nNghiêng tăng.', db)
            r = HS.luu('ZECUSDT', db, get, muc)
            self.assertEqual((r['ten'], sorted(os.listdir(muc))), ('HO_SO_ZEC.md', ['CAU_HOI_NGHIEN_CUU.md', 'HO_SO_ZEC.md']))
            with open(os.path.join(muc, r['ten']), encoding='utf-8') as f:
                s = f.read()
            self.assertNotIn('BI MAT', s)                     # ghi chu rieng khong len Drive
            self.assertNotIn('None', s)
            self.assertNotIn('\n# Kết luận', s)
            for x in ('# Hồ sơ nghiên cứu ZEC', 'Nghiêng tăng.', 'Chưa tra lần nào.', 'sau 24 giờ chưa đến hạn', N.MIEN_TRU):
                self.assertIn(x, s)
            with self.assertRaises(ValueError):
                HS.luu('BTCUSDT', db, get, muc)
            with self.assertRaises(RuntimeError):
                HS.luu('ZECUSDT', db, get, os.path.join(t, 'khong_co', 'x'))


class TestTop100(unittest.TestCase):
    """BTC: gia +2, OI +10 -> vao_tang; AAA: gia -5, OI -20 -> dong_giam; BBB: khong lay duoc."""
    def _get(self, u):
        if 'exchangeInfo' in u:
            return dict(symbols=[dict(symbol=s, quoteAsset='USDT', contractType='PERPETUAL', status='TRADING', underlyingType='COIN') for s in ('BTCUSDT', 'AAAUSDT', 'BBBUSDT')])
        if 'ticker' in u:
            return [dict(symbol=s, lastPrice='10', priceChangePercent=p, quoteVolume=v) for s, p, v in (('BTCUSDT', '2', '9'), ('AAAUSDT', '-5', '8'), ('BBBUSDT', '1', '7'))]
        if 'premiumIndex' in u:
            return [dict(symbol='BTCUSDT', lastFundingRate='0.0001')]
        if 'BBB' in u:
            raise RuntimeError('mat mang')
        cuoi = 110.0 if 'BTC' in u else 80.0
        return [dict(timestamp=1798500000000 + i * 300000, sumOpenInterest=100.0 if i < 289 else cuoi, sumOpenInterestValue=cuoi * 10, longShortRatio=1.5 if 'BTC' in u else 0.5) for i in range(290)]

    def test_song_song_va_doi_chieu(self):
        nhan = []

        def goi(p):
            nhan.append(p)
            return ('{"dam_dong":"long","tom_tat":"OI tăng.","coin":[{"ma":"BTC","nhom":"vao_tang","ly_do":"OI 24 giờ +10,0%"},'
                    '{"ma":"AAAUSDT","nhom":"vao_giam","ly_do":"OI giảm 33,3%"},{"ma":"MA","nhom":"vao_tang","ly_do":""}]}', 'Gemini thử')
        with tempfile.TemporaryDirectory() as t:
            tep, db, muc = (os.path.join(t, x) for x in ('a.json', 'a.sqlite', 'drive'))
            k = T1.lam(True, self._get, goi, tep, db)
            self.assertEqual(([(x['ten'], x['nhom']) for x in k['coin']], k['thieu']), ([('BTC', 'vao_tang'), ('AAA', 'dong_giam')], ['BBB']))
            for x in T1.NHOM.values():
                self.assertNotIn(x, nhan[0])                  # Google AI khong thay nhom cua phan mem
            a = k['ai']
            self.assertEqual([(c['ten'], c['khop'], c['so_sai'], c['sai_chieu']) for c in a['coin']], [('BTC', True, [], False), ('AAA', False, [33.3], True)])
            self.assertAlmostEqual(k['tong']['oi_24h'], (1900 / 2000 - 1) * 100)
            self.assertEqual(len(T1.lich_su_ngay('BTCUSDT', db)), 1)

            def hong(p):
                raise RuntimeError('het luot')
            k = T1.lam(True, self._get, hong, tep, db)        # AI loi: so lieu van luu, ban AI cu con nguyen kem gio cu
            self.assertEqual((k['ai_loi'], T1.doc(tep)['ai']['luc']), ('het luot', a['luc']))
            s = T1.van_ban(T1.ghi_kiem_lai('Đã xem.', tep))
            for x in ('Không lấy được số liệu: BBB', 'Trùng nhóm với phần mềm 1/2', 'Có số không khớp', 'Claude kiểm lại: Đã xem.', N.MIEN_TRU):
                self.assertIn(x, s)
            self.assertNotIn('None', s)
            self.assertTrue(HS.luu_tep('BANG_100_COIN.md', lambda: s, muc))
            self.assertIsNone(HS.luu_tep('X.md', lambda: s, os.path.join(t, 'khong', 'co')))


class TestNenCap(unittest.TestCase):
    def setUp(self):
        NC._DEM.clear()
        NC._MA.update(luc=0, ds=set())

    def test_ghep_dung_moc(self):
        """Tuan bat dau 00:00 UTC thu Hai; bo nen dau; cao / thap / dong dung."""
        t2 = 1798416000000                       # 28/12/2026 00:00 UTC, thu Hai
        n = 12 * N.GIO
        ds = [(t2 - n, 1, 9, 0.5, 2), (t2, 2, 5, 1, 3), (t2 + n, 3, 4, 2, 2.5)]
        self.assertEqual(NC.ghep(ds, *(NC.KHUNG['1w'][i] for i in (0, 3))), [(t2, [2, 5, 1, 2.5])])

    def test_ti_so(self):
        """Coin va BTC cung tang nhu nhau -> coin/BTC dung yen; chi lay thoi diem ca hai cung co."""
        A = {i * 300000: [10 + i, 99, 1, 11 + i] for i in range(48)}
        B = {t: [x[0] * 100, 1, 1, x[3] * 100] for t, x in A.items() if t}
        cap, usdt = NC.dung(A, B, '1h')
        self.assertEqual([x[1:5] for x in cap], [[0.01] * 4] * 3)
        self.assertEqual(usdt[0][:5], [N.GIO, 22, 99, 1, 34])

    def test_moi_khung(self):
        for k in NC.KHUNG:
            self.assertLessEqual(NC.KHUNG[k][2], 1500)
            r = NC.lay('zec', k, get)
            self.assertEqual((r['sym'], len(r['btc']), len(r['usdt'])), ('ZECUSDT', NC.HIEN, NC.HIEN), k)
            self.assertTrue(all(x[3] <= min(x[1], x[4]) <= max(x[1], x[4]) <= x[2] and x[5] for x in r['btc']), k)
        self.assertIs(NC.lay('ZEC', '1h', None), NC.lay('ZEC', '1h', None))      # lay tu bo nho dem, khong goi mang

    def test_btc_va_nhap_sai(self):
        self.assertIsNone(NC.lay('BTC', '4h', get)['btc'])
        self.assertEqual(NC.lay('pepe', '4h', get)['ten'], '1000PEPE')
        for c, k in (('KHONGCO', '4h'), ('', '4h'), ('ZEC', '3m')):
            with self.assertRaises(ValueError):
                NC.lay(c, k, get)


class TestDoan4h(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self._cu, D4.DB = D4.DB, os.path.join(self._t.name, 'd4.sqlite')

    def tearDown(self):
        D4.DB = self._cu
        self._t.cleanup()

    def test_xac_suat(self):
        p = lambda g, con, s=1.0: D4.xac_suat(g, 100, 0.002, con, s)[0]
        self.assertAlmostEqual(p(100, 8), 0.5)
        self.assertAlmostEqual(p(100.4, 8) + D4.xac_suat(100, 100.4, 0.002, 8)[0], 1)          # doi xung xanh / do
        self.assertLess(p(100.2, 12), p(100.2, 4))                                          # cung khoang cach, cang gan dong cang chac
        self.assertLess(p(100.2, 4), p(100.4, 4))
        self.assertLess(p(100.4, 8, .5), p(100.4, 8))
        self.assertEqual((p(150, 0), p(50, 0)), (.99, .01))

    def test_moc_gio(self):
        ph = lambda m: D4.moc_gio(NOW // D4.H4 * D4.H4 + m * 60000, NOW // D4.H4 * D4.H4)
        self.assertEqual([ph(x) for x in (0, 45, 50, 60, 95, 105, 125, 185, 225, 239)], [0, 0, 1, 1, 1, 0, 2, 3, 0, 0])

    def test_ghi_va_cham(self):
        """Ghi 1 lan moi moc, cham dung gia dong cua chinh nen do, khong cham nen chua dong."""
        mo = 1798560000000
        r = dict(sym='ZECUSDT', mo=mo, luc=mo + N.GIO, gia_mo=100, gia=101, p_goc=.7, p=.7, yeu_to={k: [1, ''] for k, _ in D4.YEU_TO})
        self.assertTrue(D4.ghi(r))
        self.assertFalse(D4.ghi(r))
        self.assertFalse(D4.ghi(dict(r, luc=mo + 60000)))
        k = lambda u: [[mo, 100, 103, 99, 102, 1, mo + D4.H4 - 1, 1, 1, 1, 1, 0]]
        self.assertEqual(D4.cham(k, mo + 2 * N.GIO), 0)
        self.assertEqual(D4.cham(k, mo + D4.H4 + 1000), 1)
        t = D4.thanh_tich()
        self.assertEqual((t['n'], t['dung'], t['yeu_to']['mua']), (1, 100, dict(n=1, dung=100)))
        self.assertEqual(D4.he_so()['s'], 1.0)

    def test_tu_sua(self):
        """Noi 80% ma chi dung 60% -> do doc giam duoi 1; dung nhu da noi -> giu quanh 1; it mau -> khong sua."""
        ds = lambda n, dung: [dict(x=100, gia=100, p=.8, p_goc=.8, yt={}, moc=1, dong=101 if i % 10 < dung else 99) for i in range(n)]
        self.assertEqual(D4.he_so(ds(100, 6))['s'], 1.0)
        self.assertLess(D4.he_so(ds(1000, 6))['s'], .6)
        self.assertAlmostEqual(D4.he_so(ds(1000, 8))['s'], 1, delta=.02)

    def test_tinh(self):
        r = D4.tinh('ZECUSDT', get, NOW + 60000, 1.0)
        self.assertEqual(set(r['yeu_to']), {k for k, _ in D4.YEU_TO})
        self.assertTrue(0 < r['p'] < 1 and r['tu'] < r['gia'] < r['den'])
        self.assertEqual(r['con_phut'], (r['mo'] + D4.H4 - NOW) // 60000 - 1)


class TestInfographic(unittest.TestCase):
    def test_lap(self):
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, 'a.sqlite')
            for ma in ('zec', 'btc'):
                k = N.chay(ma, get=get, tin=lambda s: [dict(t=NOW, tieu_de='<script>x</script>', nguon='"b"', link='https://news.google.com/a')], db=db)
                ten, h = MI.lap(k['id'], db, get)
                self.assertRegex(ten, r'^nhan_dinh_%s_\d{6}_\d{4}\.html$' % ma)
                self.assertNotIn('<script', h)                       # tin ben ngoai phai duoc thoat ky tu
                self.assertEqual(h.count('<section>'), 9)
                self.assertIn('Nến ZEC so với BTC' if ma == 'zec' else 'Nến 12 giờ', h)
                self.assertIn('Nến 4 giờ đang chạy', h)
                self.assertGreaterEqual(h.count('<rect '), 40)
                self.assertEqual('So với BTC</h3>' in h, ma == 'zec')
                self.assertIn(N.gia(k['gia']), h)
                self.assertIn(N.MIEN_TRU, h)
                self.assertNotIn('None', h)

            def mat(u):
                raise RuntimeError('mang')
            self.assertIn('Không có dữ liệu nến', MI.lap(k['id'], db, mat)[1])

    def test_chi_lay_so_lieu_toi_luc_nhan_dinh(self):
        url = []
        g = MI._toi(lambda u: url.append(u) or [], 123)
        g('/fapi/v1/klines?symbol=ZECUSDT&interval=1h&limit=5')
        g('/fapi/v1/ticker/24hr?symbol=ZECUSDT')
        self.assertEqual(url, ['/fapi/v1/klines?symbol=ZECUSDT&interval=1h&limit=5&endTime=123', '/fapi/v1/ticker/24hr?symbol=ZECUSDT'])
        k = dict(sym='ZECUSDT', ten='ZEC', luc=NOW - 5 * N.GIO + 600000)
        c = MI.lay_cap(k, get)
        self.assertLessEqual(c['toi'], k['luc'])                 # nen 1 gio dang chay luc nhan dinh khong duoc ghep vao
        self.assertTrue(c['btc'] and all(x[0] < k['luc'] for x in c['btc']))
        self.assertIn('ZEC/BTC', MI.the_cap(k, c))
        b = MI.lay_cap(dict(k, sym='BTCUSDT', ten='BTC'), get)
        self.assertIsNone(b['btc'])
        self.assertIn('BTC/USDT', MI.the_cap(dict(k, sym='BTCUSDT', ten='BTC'), b))

    def test_duong_trung_binh_ngoai_khung(self):
        nen = [[i * N.GIO, 10, 11, 9, 10] for i in range(10)]
        h = MI.bieu_do(nen, None, [50, 50, 10, 10, None, 10, 10, 10, 10, 10])
        d = h.split('stroke="#ffd84d"')[0].rsplit('<path d="', 1)[1]
        self.assertTrue(d.startswith('M'))                       # diem dau ngoai khung hinh: van bat dau bang M
        self.assertEqual(d.count('M'), 2)

    def test_nen_4h(self):
        k = dict(sym='ZECUSDT', ten='ZEC', luc=NOW + 60000, gia=123.0)
        r = MI.lay_4h(k, get, s=1.0)
        self.assertEqual(r['gia'], 123.0)                        # gia dung luc nhan dinh, khong phai gia ve sau
        self.assertIsNotNone(r['dong'])                          # nen da dong -> co ket qua that
        h = MI.the_4h(k, r)
        self.assertIn('Khoảng giá đóng (70%)', h)
        self.assertIn('Kết quả thật', h)
        self.assertNotIn('None', h)
        self.assertIn('Không lấy được: mạng', MI.the_4h(k, 'mạng'))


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
