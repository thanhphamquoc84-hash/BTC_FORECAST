# -*- coding: utf-8 -*-
"""Bao cao BTC da thi truong: lap du 12 muc tu so gia, nguon loi khong lam hong bao cao, khong ghi de ban cu - khong goi mang."""
import os, re, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_nhan_dinh_coin as T  # noqa: E402  (nap duong dan giao_dien + so lieu gia Binance)
import bao_cao_da_thi_truong as B  # noqa: E402
import nhan_dinh_coin as N  # noqa: E402

NOW = int(time.time() * 1000)


def get(u):
    if 'openInterestHist' in u and 'limit=500' in u:
        cuoi = int(u.split('endTime=')[1]) if 'endTime' in u else NOW
        return [dict(sumOpenInterest=str(100 + (cuoi // N.GIO - i) % 7), timestamp=(cuoi // N.GIO - i) * N.GIO) for i in range(300)][::-1]
    if 'fundingRate' in u:
        return [dict(fundingTime=NOW - i * 8 * N.GIO, fundingRate='0.0001') for i in range(21)][::-1]
    if '/futures/data/' in u:
        return [dict(sumOpenInterest='100', sumOpenInterestValue='10000', longShortRatio='2.5', buySellRatio='1.2', buyVol='6', sellVol='5', timestamp=NOW - i * N.GIO) for i in range(26)][::-1]
    return T.get(u)


def ky(n_ngay):
    return time.strftime('%y%m%d', time.gmtime(NOW / 1000 + n_ngay * 86400))


def mo(u):
    ks = range(80, 125, 5)
    ma = [ky(i) for i in (2, 3, 4, 8, 30)]
    if 'eapi/v1/mark' in u:
        return [dict(symbol='BTC-%s-%d-%s' % (m, k, p), markPrice='3', markIV=str(0.5 + (100 - k) / 1000)) for m in ma for k in ks for p in 'CP']
    if 'eapi/v1/ticker' in u:
        return [dict(symbol='BTC-%s-%d-%s' % (m, k, p), askPrice='4') for m in ma for k in ks for p in 'CP']
    if 'eapi/v1/openInterest' in u:
        return [dict(symbol='BTC-%s-%d-%s' % (u[-6:], k, p), sumOpenInterest='10') for k in ks for p in 'CP']
    if 'deribit' in u:
        t = time.gmtime(NOW / 1000 + 8 * 86400)
        return dict(result=[dict(instrument_name='BTC-%d%s%02d-%d-%s' % (t.tm_mday, B.THANG[t.tm_mon - 1], t.tm_year % 100, k, p), open_interest=7.0) for k in ks for p in 'CP'])
    if 'books-full' in u:
        return dict(data=[dict(bids=[[str(100 - i * .01), '5', '1'] for i in range(300)], asks=[[str(100.01 + i * .01), '5', '1'] for i in range(300)])])
    if 'public/instruments' in u:
        return dict(data=[dict(ctVal='0.01')])
    if 'liquidation-orders' in u:
        t = int(u.split('after=')[1]) if 'after=' in u else NOW
        return dict(code='0', data=[dict(details=[dict(ts=str(t - i * N.GIO), posSide='long' if i % 2 else 'short', side='buy', sz='100', bkPx='100') for i in range(1, 9)])])
    if 'yahoo' in u:
        buoc = 86400 if 'interval=1d' in u else 1800
        return dict(chart=dict(result=[dict(meta=dict(regularMarketPrice=101.0, regularMarketTime=NOW // 1000 - 600, currentTradingPeriod=dict(regular=dict(start=NOW // 1000 + 3600))),
                                            timestamp=[NOW // 1000 - i * buoc for i in range(5)][::-1], indicators=dict(quote=[dict(close=[100.0, None, 100.0, 100.0, 101.0])]))]))
    raise AssertionError(u)


def etf():
    return [(time.gmtime(NOW / 1000 - i * 86400), 10.0 * i) for i in range(6, 1, -1)]


def tin(sym):
    return [dict(t=NOW - N.GIO, tieu_de='<script>x</script> Bitcoin', nguon='A&B', link='https://news.google.com/a?x=1&y="2')]


def ghi_ai(i, db):
    N._ghi(i, 'ai', N.json.dumps(dict(nguon='Gemini <thử>', luc=NOW, huong='giam', text='Xu hướng\nGiá <b>yếu</b>', ra=dict(khop=1, khong_khop=['999']))), db)


class TestBaoCao(unittest.TestCase):
    def setUp(self):
        T.NOW, self.cu = NOW, T.NOW
        self.tam = tempfile.TemporaryDirectory()
        self.db, self.muc = os.path.join(self.tam.name, 'nk.sqlite'), os.path.join(self.tam.name, 'bc')

    def tearDown(self):
        T.NOW = self.cu
        self.tam.cleanup()

    def lap(self, **k):
        return B.lap(**dict(dict(ai=False, get=get, mo=mo, tin=tin, etf=etf, db=self.db, muc=self.muc, drive=False), **k))

    def doc(self, r):
        return B.doc(r['ma'], self.muc).decode('utf-8')

    def test_du_12_muc(self):
        r = self.lap(ai=True, viec_ai=dict(loi_ai=ghi_ai, loi_nn=lambda i, db: 1 / 0))
        h = self.doc(r)
        self.assertEqual(re.findall(r'<h2>([IVX]+)\.', h), 'I II III IV V VI VII VIII IX X XI XII'.split())
        for s in ('Max Pain', 'Google AI lỗi', 'nghiêng GIẢM', '999', N.MIEN_TRU, 'không phải toàn thị trường', 'ước lượng từ mô hình', 'Cụm long lớn nhất', 'OKX futures', 'Binance giao ngay'):
            self.assertIn(s, h)
        self.assertIsNone(re.search(r'\b(nan|inf|None)\b', h))
        for s in ('<script', '<thử>', 'Giá <b>yếu'):          # chu lay tu ngoai phai thoat ky tu
            self.assertNotIn(s, h)
        self.assertTrue(r['ai'])
        self.assertEqual(len(N.nhat_ky(N.BTC, self.db)['ds']), 1)

    def test_nguyen_nhan_dang_truoc(self):
        def nn(gio_truoc):
            y = dict(loai='su_kien', ngay='', cu=False, noi_dung='Nâng cấp <x>.', bai=1, trich='a', khop=True)
            v = dict(ket_luan='co', tom_tat='tt', y=[y], bai=[dict(t=NOW - gio_truoc * N.GIO, tieu_de='a', url='https://a.com/1', nguon='a.com')], nguon='', kiem_lai='')
            return lambda i, db: N._ghi(i, 'nguyen_nhan', N.json.dumps(v), db)
        for h, co in ((40, True), (0, False)):
            t = self.doc(self.lap(ai=True, viec_ai=dict(loi_nn=nn(h))))
            self.assertIn('https://a.com/1', t)
            self.assertEqual('không giải thích được nến đó' in t, co)

    def test_nguon_loi(self):
        def hong(u):
            raise OSError('mất mạng')
        r = self.lap(mo=hong, etf=lambda: [])
        h = self.doc(r)
        self.assertEqual(len(re.findall('<h2>', h)), 12)
        self.assertGreaterEqual(h.count(B.CHUA), 5)
        self.assertIn('mất mạng', h)
        self.assertIn('thanh lý OKX', r['loi'])
        with self.assertRaises(OSError):                      # khong co gia Binance thi khong ra bao cao
            self.lap(get=hong)

    def test_ma_va_khong_ghi_de(self):
        a = self.lap()
        cu = self.doc(a)
        b = self.lap()
        self.assertEqual([a['ma'][-2:], b['ma'][-2:]], ['01', '02'])
        self.assertEqual(self.doc(a), cu)
        self.assertEqual({x['ma'] for x in B.danh_sach(self.muc)}, {a['ma'], b['ma']})
        for x in ('../x', 'BTC-20270101-01/..', '', None, 'BTC-20270101-99'):
            with self.assertRaises(ValueError):
                B.doc(x, self.muc)

    def test_ban_do(self):
        nen = lambda c, h=None, l=None, i=0: dict(t=i * N.GIO, h=h or c, l=l or c, c=c, v=10.0, mua=7.5)
        h1 = [nen(100, i=i) for i in range(200)]
        oi = [((i + 1) * N.GIO, 100.0 if i < 198 else 200.0) for i in range(200)]
        b = B.ban_do(oi, h1, 100.0, 200.0)                    # 100 coin moi o gia 100, 75% long; muc thanh ly 100x cach 0,5%, 50x 1,5%, 25x 3,5%
        giam, dai = 0.5 ** (1 / 168), b['dai']
        for x, w in zip(dai, (0.10, 0.15, 0, 0.30, 0)):
            self.assertAlmostEqual(x['long'], 100 * 100 * .75 * w * giam, delta=1)
            self.assertAlmostEqual(x['short'], 100 * 100 * .25 * w * giam, delta=1)
        self.assertAlmostEqual(b['cum_long'][1], 96.5, delta=0.3)
        h1[-1] = nen(100, l=96, i=199)                        # gia quet xuong 96: cac muc long phia tren bi xoa, short con nguyen
        b = B.ban_do(oi, h1, 100.0, 175.0)
        self.assertLess(sum(x['long'] for x in b['dai'] if x['den'] <= 3), sum(x['short'] for x in b['dai'] if x['den'] <= 3))
        with self.assertRaises(RuntimeError):
            B.ban_do(oi[:50], h1[:50], 100.0, 100.0)

    def test_max_pain_va_ky(self):
        self.assertEqual(B.max_pain([(90, 'P', 1), (100, 'C', 5), (100, 'P', 5), (110, 'C', 1)]), 100)
        self.assertIsNone(B.max_pain([(90, 'P', 0)]))
        self.assertEqual([x[0] for x in B.chon_ky({('a', 60000), ('b', B.NGAY), ('c', 2 * B.NGAY), ('d', 3 * B.NGAY), ('e', 4 * B.NGAY), ('f', 7 * B.NGAY), ('g', 30 * B.NGAY)}, 0)], ['b', 'c', 'd', 'f', 'g'])

    def test_cham_lai(self):
        z = lambda a, b: dict(tu=a, den=b)
        cu = dict(luc=0, moc=dict(ht=[z(98, 99), z(90, 92)], kc=[z(101, 102), z(110, 111)]))
        nen = lambda *ds: [dict(t=i * N.GIO, dong=(i + 1) * N.GIO - 1, h=h, l=l, c=c) for i, (h, l, c) in enumerate(ds)]
        cham = lambda *ds: [x[3] for x in B.cham_lai(cu, nen(*ds), 99 * N.GIO)]
        self.assertEqual(cham((101, 99, 100)), ['Không kích hoạt'] * 2)
        self.assertEqual(cham((100, 97, 97), (97, 91, 95))[0], 'Đúng, đã tới mốc')
        self.assertEqual(cham((100, 91, 97))[0], 'Vừa kích hoạt, chưa có nến nào sau đó')     # day cua chinh nen xac nhan khong tinh
        self.assertEqual(cham((100, 97, 97), (103, 97, 103), (103, 90, 91))[0], 'Sai, hết hiệu lực trước khi tới mốc')
        self.assertEqual(cham((103, 100, 103), (112, 102, 109))[1], 'Đúng, đã tới mốc')

    def test_vi_mo_va_etf(self):
        x = lambda ma, d: dict(ma=ma, ten=ma, kieu='pt', doi=d)
        self.assertEqual([B.cham_vi_mo(v)[0] for v in ([x('^TNX', 14), x('^GSPC', -0.9)], [x('^TNX', -14), x('^GSPC', 0.9)], [x('^TNX', 14), x('^GSPC', 0.9)], [x('^TNX', 14)], None)], ['x', 't', 'k', '0', '0'])
        t = lambda s: B.calendar.timegm(time.strptime(s, '%Y-%m-%d %H')) * 1000
        self.assertEqual(B.phien_etf_cho(t('2027-01-03 12'), [[t('2026-12-31 00'), 1]]), t('2027-01-01 00'))      # chu nhat -> phien thu sau
        self.assertIsNone(B.phien_etf_cho(t('2027-01-03 12'), [[t('2027-01-01 00'), 1]]))

    def test_markdown(self):
        m = B.sang_md('<html><style>x</style><body><h2>I. A</h2><div class="bang"><table><tr><th>Mốc</th><th>Giá</th><th>Lúc</th></tr><tr><td><b>X</b></td><td>1 &lt; 2</td><td>3</td></tr></table></div><ul><li>a <b>b</b></li></ul></body></html>')
        for s in ('## I. A', '- X: Giá: 1 < 2; Lúc: 3', '- a b', N.MIEN_TRU):
            self.assertIn(s, m)


if __name__ == '__main__':
    unittest.main()
