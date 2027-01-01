# -*- coding: utf-8 -*-
"""Doc bai kenh Telegram cong khai (t.me/s/<kenh>): tach bai, gio VN, link, loi tung kenh, gop vao tin Nhan dinh coin - khong goi mang."""
import json, os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
sys.path.insert(0, os.path.join(GOC, 'tests'))
import nhan_dinh_coin as N  # noqa: E402
import tin_telegram as TG  # noqa: E402
from test_nhan_dinh_coin import get as GET_GIA  # noqa: E402

NOW = 1798768800000      # 01/01/2027 02:00 UTC = 09:00 gio Viet Nam


def bai(kenh, so, iso, chu, reply=''):
    return ('<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message text_not_supported_wrap js-widget_message" data-post="%s/%d">'
            '<div class="tgme_widget_message_bubble">%s<div class="tgme_widget_message_text js-message_text" dir="auto">%s</div>'
            '<div class="tgme_widget_message_footer"><a class="tgme_widget_message_date" href="https://t.me/%s/%d"><time datetime="%s" class="time">09:08</time></a></div>'
            '</div></div></div>') % (kenh, so, reply, chu, kenh, so, iso)


TRANG = ('<html><body>'
         + bai('kenhA', 10, '2027-01-01T01:00:00+00:00', 'Zcash jumps 20%<br/><br/>Details &#036;ZEC — <a href="https://x.com/a?b=1&amp;amp;c=2">link</a>')
         + bai('kenhA', 11, '2027-01-01T01:30:00+00:00', 'Bitcoin ETF inflow <b>big</b>',
               reply='<a class="tgme_widget_message_reply" href="https://t.me/kenhA/3"><div class="tgme_widget_message_author">X</div>'
                     '<div class="tgme_widget_message_text js-message_text">Bai cu ZEC bi trich</div></a>')
         + bai('kenhA', 12, '2027-01-01T01:40:00+00:00', '')          # bai chi co anh: bo
         + '</body></html>')


class TestTachBai(unittest.TestCase):
    def test_tach_gio_noi_dung_link(self):
        ds = TG.phan_tich(TRANG, 'kenhA')
        self.assertEqual([x['link'] for x in ds], ['https://t.me/kenhA/11', 'https://t.me/kenhA/10'])      # moi nhat truoc, bo bai rong
        a = ds[1]
        self.assertEqual(a['gio_vn'], '08:00 01/01/2027')
        self.assertEqual(a['noi_dung'], 'Zcash jumps 20%\nDetails $ZEC — link')
        self.assertEqual(a['link_ngoai'], ['https://x.com/a?b=1&c=2'])
        self.assertEqual(ds[0]['noi_dung'], 'Bitcoin ETF inflow big')         # khong lan phan trich bai khac

    def test_chuan_ten_kenh(self):
        for x in ('cointelegraph', '@cointelegraph', 't.me/cointelegraph', 'https://t.me/s/cointelegraph/123?x=1'):
            self.assertEqual(TG.chuan_kenh(x), 'cointelegraph')
        for x in ('', 'a b', '../etc', 'ab'):
            with self.assertRaises(ValueError):
                TG.chuan_kenh(x)

    def test_tep_cau_hinh(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'k.json')
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(dict(kenh=['@kenhA', 'https://t.me/kenhA', 'sai ten', 'kenhB']), f)
            self.assertEqual(TG.ds_kenh(p), ['kenhA', 'kenhB'])
            self.assertEqual(TG.ds_kenh(os.path.join(t, 'khong_co.json')), list(TG.KENH_MAC_DINH))


class TestDocKenh(unittest.TestCase):
    def test_lat_trang_truoc(self):
        goi = []

        def mo(u):
            goi.append(u)
            return TRANG if 'before' not in u else bai('kenhA', 9, '2027-01-01T00:00:00+00:00', 'cu hon')
        ds = TG.doc_kenh('kenhA', mo, trang=2, bo_nho=False)
        self.assertEqual(goi, ['https://t.me/s/kenhA', 'https://t.me/s/kenhA?before=10'])
        self.assertEqual([x['link'][-2:] for x in ds], ['11', '10', '/9'])

    def test_kenh_loi_khong_chan_kenh_khac(self):
        def mo(u):
            if 'kenhB' in u:
                raise OSError('het gio')
            if 'kenhC' in u:
                return '<html>không có bài</html>'
            return TRANG
        ds, loi = TG.doc_nhieu(['kenhA', 'kenhB', 'kenhC'], mo, gio=24, now=NOW, bo_nho=False)
        self.assertEqual(len(ds), 2)
        self.assertEqual(sorted(loi), ['kenhB', 'kenhC'])
        self.assertIn('het gio', loi['kenhB'])
        self.assertIn('không có trang xem trước', loi['kenhC'])
        self.assertEqual(TG.doc_nhieu(['kenhA'], lambda u: TRANG, gio=0.5, now=NOW, bo_nho=False)[0][0]['link'], 'https://t.me/kenhA/11')  # loc theo gio

    def test_tin_coin(self):
        TG._BO_NHO.clear()
        cu = TG.ds_kenh
        TG.ds_kenh = lambda: ['kenhA']
        try:
            r = TG.tin_coin('ZECUSDT', mo=lambda u: TRANG if 'before' not in u else '', now=NOW)
            self.assertEqual(r, [dict(t=1798765200000, tieu_de='Zcash jumps 20%', nguon='Telegram @kenhA', link='https://t.me/kenhA/10')])
            TG._BO_NHO.clear()
            with self.assertRaises(ValueError):                  # tat ca kenh loi -> bao loi de hien 'thieu tin Telegram'
                TG.tin_coin('ZECUSDT', mo=lambda u: 1 / 0, now=NOW)
        finally:
            TG.ds_kenh = cu
            TG._BO_NHO.clear()

    def test_gioi_han_moi_kenh(self):
        trang = ''.join(bai('whale', i, '2027-01-01T01:%02d:00+00:00' % i, '%d $ZEC transferred' % i) for i in range(1, 6))
        cu = TG.ds_kenh
        TG.ds_kenh = lambda: ['whale'] if 'whale' in trang else ['kenhA']
        try:
            TG._BO_NHO.clear()
            self.assertEqual(len(TG.tin_coin('ZECUSDT', mo=lambda u: trang if 'before' not in u else '', now=NOW)), 2)
            TG._BO_NHO.clear()
            trang = bai('kenhA', 1, '2027-01-01T01:00:00+00:00', 'Market recap<br/>$BTC -40%<br/>$ZEC +92%')
            self.assertEqual(TG.tin_coin('ZECUSDT', mo=lambda u: trang if 'before' not in u else '', now=NOW)[0]['tieu_de'], 'Market recap … $ZEC +92%')
        finally:
            TG.ds_kenh = cu
            TG._BO_NHO.clear()


class TestGopVaoNhanDinh(unittest.TestCase):
    def test_gop_tin_va_bao_thieu(self):
        g = [dict(t=NOW - 3600000, tieu_de='Zcash news', nguon='CoinDesk', link='https://news.google.com/a')]
        tg = [dict(t=NOW - 60000, tieu_de='ZEC tg', nguon='Telegram @kenhA', link='https://t.me/kenhA/1')]
        D = N.lay('ZECUSDT', GET_GIA, lambda s: list(g), tg=lambda s: list(tg))
        self.assertEqual([x['nguon'] for x in D['tin']], ['Telegram @kenhA', 'CoinDesk'])
        self.assertNotIn('tin_tg', D)
        D = N.lay('ZECUSDT', GET_GIA, lambda s: list(g), tg=lambda s: 1 / 0)
        self.assertEqual(D['tin'], g)
        self.assertIn('tin Telegram', D['thieu'])

    def test_tin_gia_khong_goi_telegram(self):
        cu = TG.tin_coin
        TG.tin_coin = lambda s: self.fail('không được gọi mạng khi test truyền tin giả')
        try:
            N.lay('ZECUSDT', GET_GIA, lambda s: [])
        finally:
            TG.tin_coin = cu


if __name__ == '__main__':
    unittest.main()
