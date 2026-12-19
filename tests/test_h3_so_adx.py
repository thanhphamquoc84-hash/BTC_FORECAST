# -*- coding: utf-8 -*-
"""H3 - luat ADX khung ngay trong so theo doi: chi ghi khi du 3 dieu kien (BTC tang, coin tang, nen ngay vua dong giam manh), moi ngay 1 lan,
cham sau dung nen ngay ke tiep (cham +1% / khong cham), khong lam hong cac phan khac cua so, hien tren trang ADX va bot /theodoi."""
import json, math, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_theo_doi as TD

GIO, NGAY = TD.GIO, TD.NGAY
T0 = 1790000000000 // NGAY * NGAY
SO_NGAY = 120


def gia_ngay(kieu):
    """Gia dong tung ngay. 'tang': len deu 1,5%/ngay co nhieu nho. 'lui': nhu tang nhung ngay cuoi giam 6%. 'giam': xuong deu. 'ngang': di ngang."""
    ra, g = [], 100.0
    for i in range(SO_NGAY):
        b = dict(tang=0.015, lui=0.015, giam=-0.015, ngang=0.0)[kieu] + (0.004 if i % 2 else -0.004)
        if kieu == 'lui' and i == SO_NGAY - 1:
            b = -0.06
        g *= math.exp(b)
        ra.append(g)
    return ra


def ghi_coin(c, coin, dong_ngay, ngay_sau=None):
    """Moi ngay 24 nen 1 gio di thang tu gia dong hom truoc toi gia dong hom nay. ngay_sau = (dinh, dong) so voi gia dong cuoi -> them 1 ngay nua."""
    truoc, ds = dong_ngay[0], []
    for i, g in enumerate(dong_ngay):
        for h in range(24):
            x = truoc + (g - truoc) * (h + 1) / 24
            ds.append((coin, '1h', T0 + (i * 24 + h) * GIO, x, max(x, truoc) * 1.001, min(x, truoc) * 0.999, x, 1.0))
        truoc = g
    if ngay_sau:
        dinh, dong = ngay_sau
        for h in range(24):
            x = truoc * (1 + dong * (h + 1) / 24)
            ds.append((coin, '1h', T0 + (SO_NGAY * 24 + h) * GIO, x, truoc * (1 + dinh) if h == 5 else max(x, truoc), min(x, truoc) * 0.999, x, 1.0))
    c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)', ds)


def tao(btc='tang', coin=None, ngay_sau=None):
    g = tempfile.mkdtemp()
    os.makedirs(os.path.join(g, 'data'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    ghi_coin(c, 'BTCUSDT', gia_ngay(btc), (0.0, 0.0) if ngay_sau else None)
    for ten, kieu in (coin or dict(LUIUSDT='lui', TANGUSDT='tang', GIAMUSDT='giam')).items():
        ghi_coin(c, ten, gia_ngay(kieu), (ngay_sau or {}).get(ten))
    c.commit()
    c.close()
    return g


def mo(g):
    return sqlite3.connect('file:%s?mode=ro' % os.path.join(g, 'data', 'btc.sqlite').replace('\\', '/'), uri=True)


COINS = ['BTCUSDT', 'LUIUSDT', 'TANGUSDT', 'GIAMUSDT']
DONG = T0 + SO_NGAY * NGAY                    # gio dong cua nen ngay cuoi


class Ghi(unittest.TestCase):
    def test_chi_ghi_khi_du_3_dieu_kien(self):
        g = tao()
        d, c = TD.doc(g), mo(g)
        try:
            self.assertEqual(TD.ghi_adx_lui(d, c, COINS, DONG + 5 * 60000), 1)
            e = d['cho'][0]
            self.assertEqual((e['k'], e['coin'], e['ma'], e['luc']), ('adx', 'LUIUSDT', TD.ADX_MA, DONG))        # coin tang deu / coin giam / BTC khong duoc ghi
            self.assertLess(e['lui'], -TD.ADX_SIGMA)
            self.assertAlmostEqual(e['gia'], gia_ngay('lui')[-1], 6)                                              # gia vao = gia DONG nen ngay
            self.assertEqual(TD.ghi_adx_lui(d, c, COINS, DONG + 65 * 60000), 0)                                   # cung ngay: khong ghi lai
            self.assertEqual(len(d['cho']), 1)
        finally:
            c.close()

    def test_btc_khong_tang_thi_khong_ghi(self):
        for kieu in ('giam', 'ngang'):
            g = tao(btc=kieu)
            d, c = TD.doc(g), mo(g)
            try:
                self.assertEqual(TD.ghi_adx_lui(d, c, COINS, DONG + 5 * 60000), 0, kieu)
                self.assertEqual(d['adx_ngay'], DONG)                                                             # da kiem ngay nay roi, khong kiem lai moi gio
            finally:
                c.close()

    def test_nen_ngay_chua_dong_thi_cho(self):
        g = tao()
        d, c = TD.doc(g), mo(g)
        try:
            self.assertEqual(TD.ghi_adx_lui(d, c, COINS, DONG - 3 * GIO), 0)                                      # con 3 gio nua nen ngay moi dong: dung nen ngay TRUOC
            self.assertEqual(d['adx_ngay'], DONG - NGAY)
            self.assertEqual(TD.ghi_adx_lui(d, c, COINS, DONG + 5 * 60000), 1)
        finally:
            c.close()

    def test_thieu_du_lieu_khong_loi(self):
        g = tao(coin=dict(LUIUSDT='lui'))
        d, c = TD.doc(g), mo(g)
        try:
            self.assertEqual(TD.ghi_adx_lui(d, c, ['BTCUSDT', 'KHONGCOUSDT'], DONG + 5 * 60000), 0)
            self.assertEqual(TD.ghi_adx_lui(TD.doc(g), c, COINS, DONG + 30 * NGAY), 0)                            # du lieu cu: nen ngay moi nhat chua co -> khong danh dau, khong ghi
        finally:
            c.close()


class Cham(unittest.TestCase):
    def _chay(self, ngay_sau):
        g = tao(ngay_sau=dict(LUIUSDT=ngay_sau))
        d, c = TD.doc(g), mo(g)
        try:
            TD.ghi_adx_lui(d, c, COINS, DONG + 5 * 60000)
            self.assertEqual(TD.cham_adx_lui(d, c, DONG + 20 * GIO), 0)                                           # chua het nen ngay ke tiep -> chua cham
            self.assertEqual(len(d['cho']), 1)
            self.assertEqual(TD.cham_adx_lui(d, c, DONG + NGAY + 5 * 60000), 1)
        finally:
            c.close()
        return d

    def test_cham_1_phan_tram(self):
        d = self._chay((0.015, -0.04))                                # trong ngay len +1,5% roi dong -4%: lenh ban dat san +1% da khop
        e, dem = d['xong'][-1], d['dem_adx'][TD.ADX_MA]
        self.assertTrue(e['cham'])
        self.assertAlmostEqual(e['lai'], TD.ADX_MUC - TD.PHI_TH, 9)
        self.assertEqual(dem[:2], [1, 1])
        self.assertEqual(dem[3], 0)                                   # nen ngay ke tiep la nen GIAM
        self.assertEqual(d['cho'], [])

    def test_khong_cham_tinh_gia_dong(self):
        d = self._chay((0.005, -0.03))
        e = d['xong'][-1]
        self.assertFalse(e['cham'])
        self.assertAlmostEqual(e['lai'], -0.03 - TD.PHI_TH, 6)
        self.assertEqual(d['dem_adx'][TD.ADX_MA][1], 0)

    def test_het_han_thi_bo_khong_cham_bua(self):
        g = tao()
        d, c = TD.doc(g), mo(g)
        try:
            TD.ghi_adx_lui(d, c, COINS, DONG + 5 * 60000)
            self.assertEqual(TD.cham_adx_lui(d, c, DONG + 10 * NGAY), 0)                                          # khong co nen ngay ke tiep, da qua han
            self.assertEqual(d['cho'], [])
            self.assertEqual(d['dem_adx'], {})
        finally:
            c.close()


class CaSo(unittest.TestCase):
    def test_chay_ca_so_va_tom_tat(self):
        g = tao(ngay_sau=dict(LUIUSDT=(0.02, 0.01)))
        k1 = TD.chay(g, bay_gio=DONG + 5 * 60000, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)
        self.assertEqual(k1['moi_adx'], 1)
        self.assertNotIn('loi_adx', k1)
        t = TD.tom_tat_adx(g)
        self.assertEqual([x['coin'] for x in t['cho']], ['LUIUSDT'])
        self.assertEqual(t['n'], 0)
        self.assertIn('đang chờ chấm: LUI', TD.van_ban(g))
        k2 = TD.chay(g, bay_gio=DONG + NGAY + 5 * 60000, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)
        self.assertEqual(k2['cham_adx'], 1)
        t = TD.tom_tat_adx(g)
        self.assertEqual((t['n'], t['cham'], t['tang'], t['so_ngay']), (1, 1, 1, 1))
        self.assertAlmostEqual(t['lai_tb'], TD.ADX_MUC - TD.PHI_TH, 9)
        self.assertFalse(t['du'])
        vb = TD.van_ban(g)
        self.assertIn('Luật ADX', vb)
        self.assertIn('còn ít, chưa kết luận', vb)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, vb + t['chot'])
        self.assertIn('ĐANG THEO DÕI', t['chot'])
        self.assertEqual(TD.tom_tat(g)['cho_th'], [])                                                             # khong lan vao phan tinh huong RSI
        json.dumps(t)

    def test_so_cu_chua_co_muc_adx_van_doc_duoc(self):
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'data'))
        with open(os.path.join(g, 'data', 'tin_hieu_theo_doi.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(cho=[dict(k='th', coin='ETHUSDT', ma='rsi_20', luc=1, gia=1.0, rsi=18.0)], xong=[], dem={}, bat_dau=1), f)
        t = TD.tom_tat_adx(g)
        self.assertEqual((t['n'], t['cho'], t['lai_tb']), (0, [], None))

    def test_trang_adx_co_luat(self):
        import trang_adx as TA
        import xu_huong as XH
        g = tao()
        TD.chay(g, bay_gio=DONG + 5 * 60000, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)
        cu = dict(XH._G)
        XH._G.update(goc=g, watchlist=lambda: ['BTCUSDT'], bat_dau=lambda *a: None)
        try:
            d = TA.tt({})
            self.assertEqual(d['luat']['cho'][0]['coin'], 'LUIUSDT')
            self.assertEqual(d['luat']['qua_khu']['thoi_diem'], 273)
            json.dumps(d)
        finally:
            XH._G.clear()
            XH._G.update(cu)
        self.assertIn('id="adLuat"', TA.HTML)
        self.assertIn('đang theo dõi', TA.HTML)
        self.assertIn('KHÔNG đặt lệnh', TA.HTML)


class BaoCaoHangNgay(unittest.TestCase):
    """H4: muc ADX trong ban tin sang (gui Telegram moi ngay) + lenh bot /adx."""

    def test_muc_adx_trong_ban_tin(self):
        import lavita_adx as AD
        import lavita_ban_tin as BT
        g = tao(ngay_sau=dict(LUIUSDT=(0.02, 0.01)))
        luc = DONG + 5 * 60000
        self.assertEqual(BT.muc_adx(g, COINS, luc), [])                                                  # chua co so lieu ADX -> bo muc, khong loi
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=luc)
        TD.chay(g, bay_gio=luc, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)
        m = '\n'.join(BT.muc_adx(g, COINS, luc))
        self.assertIn('ADX – XU HƯỚNG MẠNH HAY YẾU', m)
        self.assertIn('• BTC: 1h', m)
        self.assertIn('đang chờ chấm: LUI (vào', m)
        self.assertIn('chưa có lần nào được chấm', m)
        self.assertIn('KHÔNG phải dự báo', m)
        sau = DONG + NGAY + 5 * 60000
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=sau)
        TD.chay(g, bay_gio=sau, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)
        m = '\n'.join(BT.muc_adx(g, COINS, sau))
        self.assertIn('Vừa chấm: LUI chạm +1%', m)
        self.assertIn('Từ khi theo dõi: 1 lần trong 1 ngày, chạm +1% 1 lần', m)
        self.assertIn('còn ít, chưa kết luận', m)
        t = BT.noi_dung(g, sau, coins=COINS)
        self.assertIn('LUẬT ĐANG THEO DÕI', t)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, t)

    def test_btc_giam_thi_bao_khong_ap_dung(self):
        import lavita_adx as AD
        import lavita_ban_tin as BT
        g = tao(btc='giam')
        luc = DONG + 5 * 60000
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=luc)
        m = '\n'.join(BT.muc_adx(g, COINS, luc))
        self.assertIn('Hôm nay không áp dụng: BTC nến ngày đang GIẢM', m)

    def test_muc_rsi_ngay_btc(self):
        import lavita_ban_tin as BT
        luc = DONG + 5 * 60000
        for kieu, can in (('giam', 'liên tiếp dưới 30'), ('tang', 'liên tiếp trên 70')):
            g = tao(btc=kieu)
            c = mo(g)
            try:
                x = BT.rsi_ngay_btc(c, luc)
                m = '\n'.join(BT.muc_rsi(c, luc))
                self.assertEqual(x['luc'], DONG)                                                # chi nen ngay DA DONG
                self.assertEqual(BT.rsi_ngay_btc(c, DONG - 3 * 3600000)['luc'], DONG - NGAY)
            finally:
                c.close()
            self.assertIn('RSI NẾN NGÀY CỦA BTC', m)
            self.assertIn(can, m)
            self.assertIn('không phải dự báo', m)
            self.assertEqual((x['duoi_30'] > 0, x['tren_70'] > 0), (kieu == 'giam', kieu == 'tang'))
            self.assertIn('Chưa có tiền lệ', m)                                                 # ca lich su la 1 dot duy nhat -> khong tu lay chinh dot hien tai lam tien le
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, m)
        g = tao(btc='ngang')
        c = mo(g)
        try:
            m = '\n'.join(BT.muc_rsi(c, luc))
        finally:
            c.close()
        self.assertIn('vùng giữa', m)
        self.assertNotIn('Tiền lệ', m.replace('Tiền lệ rất ít lần', ''))
        self.assertEqual(BT.muc_rsi(None, luc), [])
        self.assertIn('RSI NẾN NGÀY CỦA BTC', BT.noi_dung(tao(), luc, coins=COINS))

    def test_bot_adx(self):
        import lavita_adx as AD
        import lavita_bot_telegram as BOT
        g = tao()
        luc = DONG + 5 * 60000
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=luc)
        tl = BOT.tra_loi('/adx lui', g, luc)
        self.assertIn('ADX + DI (14) – LUI', tl)
        self.assertTrue(tl.split('\n')[1].startswith('KẾT LUẬN: '))                    # B2 mau chung
        self.assertIn('1) THEO KHUNG', tl)
        self.assertIn('2) LUẬT ĐANG THEO DÕI', tl)
        self.assertTrue(tl.split('\n')[-1].startswith('Số liệu '))
        self.assertIn('ĐANG THEO DÕI', tl)
        self.assertIn('Chưa có số liệu ADX của ABC', BOT.tra_loi('/adx abc', g, luc))
        self.assertIn('/adx', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)


if __name__ == '__main__':
    unittest.main()
