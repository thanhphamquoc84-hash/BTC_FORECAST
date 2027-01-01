# -*- coding: utf-8 -*-
"""Bai trang phan tich / blog ca nhan / bao thuat lai loi nguoi noi tieng + trang Tin & phan tich - khong goi mang."""
import json, os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
sys.path.insert(0, os.path.join(GOC, 'tests'))
import nguon_phan_tich as PT  # noqa: E402
import nhan_dinh_coin as N  # noqa: E402
import tin_telegram as TG  # noqa: E402
import trang_tin_phan_tich as TP  # noqa: E402
from test_nhan_dinh_coin import get as GET_GIA  # noqa: E402

NOW = 1798768800000      # 01/01/2027 02:00 UTC
NGAY = PT.NGAY

RSS = b'''<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>
<item><title>Bitcoin on-chain week</title><link>https://a.example/1</link><pubDate>Fri, 01 Jan 2027 01:00:00 GMT</pubDate>
<description>&lt;p&gt;Holders &amp;amp; &lt;b&gt;ETH&lt;/b&gt; flows&lt;/p&gt;</description></item>
<item><title>Old macro note</title><link>https://a.example/2</link><pubDate>Mon, 14 Dec 2026 23:01:02 GMT</pubDate></item>
<item><title>Khong co ngay</title><link>https://a.example/3</link></item>
<item><title>Link la</title><link>javascript:alert(1)</link><pubDate>Fri, 01 Jan 2027 01:00:00 GMT</pubDate></item>
</channel></rss>'''
ATOM = b'''<?xml version="1.0" encoding="utf-8"?><feed xmlns="http://www.w3.org/2005/Atom"><title>v</title>
<entry><title>Ethereum roadmap</title><link href="https://v.example/e" rel="alternate"/><updated>2026-12-31T00:00:00Z</updated><summary>scaling</summary></entry>
</feed>'''


def tin_bao(*ds):
    it = ''.join('<item><title>%s - %s</title><link>https://news.google.com/rss/articles/%d</link><pubDate>%s</pubDate><source url="https://x">%s</source></item>'
                 % (td, ng, i, ngay, ng) for i, (td, ng, ngay) in enumerate(ds))
    return ('<?xml version="1.0"?><rss><channel>%s</channel></rss>' % it).encode('utf-8')


class TestRss(unittest.TestCase):
    def test_rss_va_atom(self):
        ds = PT.phan_tich_rss(RSS)
        self.assertEqual([x['link'] for x in ds], ['https://a.example/1', 'https://a.example/2'])     # bo bai khong ngay / link la
        self.assertEqual(ds[0]['mo_ta'], 'Holders & ETH flows')
        self.assertEqual(ds[0]['t'], NOW - 3600000)
        a = PT.phan_tich_rss(ATOM)[0]
        self.assertEqual((a['tieu_de'], a['link'], a['mo_ta']), ('Ethereum roadmap', 'https://v.example/e', 'scaling'))

    def test_tu_choi_trang_web_va_entity(self):
        with self.assertRaises(ValueError):
            PT.phan_tich_rss(b'<!DOCTYPE html><html><body>403</body></html>')
        with self.assertRaises(ValueError):
            PT.phan_tich_rss(b'<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaa">]><rss></rss>')

    def test_cau_hinh(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'n.json')
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(dict(rss=[dict(ten='A', loai='phan_tich', url='https://a'), dict(ten='B', loai='sai', url='https://b'),
                                    dict(ten='C', loai='bao', url='http://khong-https')], nguoi_x=[dict(ten='X', tim='X')]), f)
            rss, nguoi = PT.cau_hinh(p)
            self.assertEqual([x['ten'] for x in rss], ['A'])
            self.assertEqual(nguoi, [dict(ten='X', tim='X')])
            self.assertEqual(len(PT.cau_hinh(os.path.join(t, 'khong.json'))[0]), len(PT.RSS_MAC_DINH))


class TestDoc(unittest.TestCase):
    def setUp(self):
        PT._BO_NHO.clear()
        self.tep = os.path.join(tempfile.mkdtemp(), 'n.json')
        with open(self.tep, 'w', encoding='utf-8') as f:
            json.dump(dict(rss=[dict(ten='Glassnode', loai='phan_tich', url='https://g/rss'), dict(ten='Hayes', loai='ca_nhan', url='https://h/rss'),
                                dict(ten='Hong', loai='bao', url='https://hong/rss'), dict(ten='Defiant', loai='bao', url='https://d/rss')],
                           nguoi_x=[dict(ten='Michael Saylor', tim='Saylor')]), f)
        self.cu = PT.CAU_HINH

    def mo(self, u):
        if 'hong' in u:
            raise OSError('HTTP Error 403: Forbidden')
        if 'news.google' in u:
            return tin_bao(('Saylor buys more Bitcoin', 'CoinDesk', 'Fri, 01 Jan 2027 00:00:00 GMT'),
                           ('Saylor buys more Bitcoin', 'Yahoo', 'Fri, 01 Jan 2027 00:10:00 GMT'),          # trung tieu de
                           ('Bitcoin price prediction by Saylor fans', 'X', 'Fri, 01 Jan 2027 00:00:00 GMT'),   # bai doan gia
                           ('Bitcoin ETF flows', 'Y', 'Fri, 01 Jan 2027 00:00:00 GMT'))                      # khong co ten
        if '//d/' in u:
            return tin_bao(*[('Bitcoin news %d' % i, 'D', 'Fri, 01 Jan 2027 00:%02d:00 GMT' % i) for i in range(5)])
        return RSS if '//g/' in u else ATOM

    def test_nguon_loi_khong_chan_nguon_khac(self):
        bai, loi = PT.doc_tat_ca(mo=self.mo, ngay=7, now=NOW, bo_nho=False, tep=self.tep)
        self.assertEqual(list(loi), ['Hong'])
        self.assertIn('403', loi['Hong'])
        self.assertNotIn('https://a.example/2', [b['link'] for b in bai])              # qua 7 ngay
        sx = [b for b in bai if b['nhom'] == 'nguoi_x']
        self.assertEqual([(b['tieu_de'], b['nguon']) for b in sx], [('Saylor buys more Bitcoin', 'Michael Saylor – báo Yahoo')])     # trung tieu de: giu ban moi hon
        self.assertTrue(all(b['gio_vn'] for b in bai))
        chi = PT.doc_tat_ca(['ca_nhan'], mo=self.mo, ngay=7, now=NOW, bo_nho=False, tep=self.tep)[0]
        self.assertEqual({b['nhom'] for b in chi}, {'ca_nhan'})

    def test_tin_coin_uu_tien_bai_goc(self):
        cu = PT.doc_tat_ca
        PT.doc_tat_ca = lambda mo=None, ngay=7, now=None: cu(mo=self.mo, ngay=ngay, now=now, bo_nho=False, tep=self.tep)
        try:
            r = PT.tin_coin('BTCUSDT', now=NOW, so=4)
            self.assertEqual([x['nguon'] for x in r], ['Glassnode (trang phân tích)', 'Michael Saylor – báo Yahoo', 'Defiant (trang tin)', 'Defiant (trang tin)'])
            self.assertEqual(r, sorted(r, key=lambda x: -x['t']))
            self.assertEqual([x['nguon'] for x in PT.tin_coin('ETHUSDT', now=NOW)], ['Glassnode (trang phân tích)', 'Hayes (cá nhân)'])  # ETH trong tom tat
            PT.doc_tat_ca = lambda mo=None, ngay=7, now=None: ([], {'A': 'loi'})
            with self.assertRaises(ValueError):
                PT.tin_coin('BTCUSDT', now=NOW)
        finally:
            PT.doc_tat_ca = cu


class TestGopVaoNhanDinh(unittest.TestCase):
    def test_gop_bo_trung_va_bao_thieu(self):
        g = [dict(t=NOW - 3600000, tieu_de='Zcash news', nguon='CoinDesk', link='https://news.google.com/a')]
        pt = [dict(t=NOW - 60000, tieu_de='Zcash view', nguon='Glassnode (trang phân tích)', link='https://g/1'),
              dict(t=NOW - 60000 * 30, tieu_de='Zcash  News!', nguon='The Defiant (trang tin)', link='https://d/1')]      # trung tieu de Google
        D = N.lay('ZECUSDT', GET_GIA, lambda s: list(g), tg=lambda s: [], pt=lambda s: list(pt))
        self.assertEqual([x['nguon'] for x in D['tin']], ['Glassnode (trang phân tích)', 'The Defiant (trang tin)'])
        self.assertNotIn('tin_pt', D)
        D = N.lay('ZECUSDT', GET_GIA, lambda s: list(g), tg=lambda s: [], pt=lambda s: 1 / 0)
        self.assertEqual(D['tin'], g)
        self.assertIn('bài phân tích và cá nhân', D['thieu'])

    def test_tin_gia_khong_goi_mang(self):
        cu = PT.tin_coin
        PT.tin_coin = lambda s: self.fail('không được gọi mạng khi test truyền tin giả')
        try:
            N.lay('ZECUSDT', GET_GIA, lambda s: [])
        finally:
            PT.tin_coin = cu


class TestTrang(unittest.TestCase):
    def setUp(self):
        b = [dict(t=NOW - 60000, gio_vn='08:59 01/01/2027', nhom='phan_tich', nguon='Glassnode', tieu_de='Bitcoin range', mo_ta='', link='https://g/1'),
             dict(t=NOW - 120000, gio_vn='08:58 01/01/2027', nhom='ca_nhan', nguon='Hayes', tieu_de='Macro', mo_ta='', link='javascript:x')]
        self.cu = PT.doc_tat_ca, TG.doc_nhieu
        self.goi = []
        PT.doc_tat_ca = lambda nhom=None, ngay=7, now=None: (self.goi.append(('pt', nhom, ngay)), (list(b), {'Kaiko': 'HTTP Error 403'}))[1]
        TG.doc_nhieu = lambda gio=24, now=None: (self.goi.append(('tg', gio)), ([dict(t=NOW, gio_vn='09:00 01/01/2027', kenh='kenhA', noi_dung='ZEC up\nchi tiet',
                                                                                     link='https://t.me/kenhA/1', link_ngoai=[])], {'kenhB': 'het gio'}))[1]

    def tearDown(self):
        PT.doc_tat_ca, TG.doc_nhieu = self.cu

    def test_xem(self):
        d = TP.api_xem({'ngay': '3'})
        self.assertEqual([x['nguon'] for x in d['bai']], ['@kenhA', 'Glassnode'])       # bo link khong phai http
        self.assertEqual(d['bai'][0]['tieu_de'], 'ZEC up')
        self.assertEqual(d['loi'], [dict(nguon='@kenhB', loi='het gio'), dict(nguon='Kaiko', loi='HTTP Error 403')])
        self.assertEqual(d['dem'], {'telegram': 1, 'phan_tich': 1})
        self.assertIn(('tg', 72.0), self.goi)
        self.assertEqual([x['nguon'] for x in TP.api_xem({'coin': 'zec'})['bai']], ['@kenhA'])
        self.goi.clear()
        TP.api_xem({'nhom': 'telegram'})
        self.assertEqual([x[0] for x in self.goi], ['tg'])
        self.goi.clear()
        TP.api_xem({'nhom': 'ca_nhan', 'ngay': '999'})
        self.assertEqual(self.goi, [('pt', ['ca_nhan'], 30.0)])

    def test_dau_vao_sai(self):
        for q in ({'coin': 'BTC<script>'}, {'nhom': 'khac'}):
            with self.assertRaises(ValueError):
                TP.api_xem(q)


if __name__ == '__main__':
    unittest.main()
