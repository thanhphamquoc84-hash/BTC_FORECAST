# -*- coding: utf-8 -*-
"""H5 - to hop ADX + vung gia trong so theo doi: chi ghi lenh cho khi BTC TANG va coin TANG, gia dat mua = can duoi bien do 70% (khop voi lavita_bien_do),
cham bang nen 1 gio (khong khop / khop roi ban o gia dong cu / khop roi ban cuoi ngay), hien tren trang ADX, ban tin, /theodoi."""
import json, os, shutil, sqlite3, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
sys.path.insert(0, os.path.join(GOC, 'tests'))
import lavita_bien_do as BD
import lavita_theo_doi as TD
import test_h3_so_adx as H3

GIO, NGAY, DONG, COINS = TD.GIO, TD.NGAY, H3.DONG, H3.COINS
LUC = DONG + 5 * 60000


def tao(btc='tang', ngay_sau=None):
    """ngay_sau: {coin: [(high, low, close) so voi gia dong, 24 nen gio]} cua ngay ke tiep."""
    g = H3.tao(btc=btc)
    os.makedirs(os.path.join(g, 'thong_ke'))
    shutil.copy(os.path.join(GOC, 'thong_ke', 'bien_do.json'), os.path.join(g, 'thong_ke'))
    if ngay_sau:
        c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
        for coin, ds in ngay_sau.items():
            c0 = c.execute("SELECT close FROM klines WHERE symbol=? ORDER BY open_time DESC LIMIT 1", (coin,)).fetchone()[0]
            c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)',
                          [(coin, '1h', DONG + i * GIO, c0, c0 * (1 + h), c0 * (1 + l), c0 * (1 + cl), 1.0) for i, (h, l, cl) in enumerate(ds)])
        c.commit()
        c.close()
    return g


def chay(g, luc):
    return TD.chay(g, bay_gio=luc, coins=['BTCUSDT'], coins_adx=COINS, dk_vao=lambda *a: None, cham_cl=lambda *a: None)


def ngay(mau, **doi):
    """24 nen gio giong nhau `mau`, rieng cac gio trong `doi` (g5=(h,l,cl)) thi khac."""
    ds = [mau] * 24
    for k, v in doi.items():
        ds[int(k[1:])] = v
    return ds


class Ghi(unittest.TestCase):
    def test_chi_ghi_khi_btc_tang_va_coin_tang(self):
        g = tao()
        kq = chay(g, LUC)
        t = TD.tom_tat_vg(g)
        self.assertEqual(sorted(x['coin'] for x in t['cho']), ['LUIUSDT', 'TANGUSDT'])            # coin GIAM va BTC khong duoc ghi
        self.assertEqual(kq['moi_vg'], 2)
        self.assertNotIn('loi_adx', kq)
        self.assertEqual(chay(g, LUC + GIO)['moi_vg'], 0)                                          # cung ngay: khong ghi lai
        for btc in ('giam', 'ngang'):
            g2 = tao(btc=btc)
            chay(g2, LUC)
            self.assertEqual(TD.tom_tat_vg(g2)['cho'], [], btc)

    def test_gia_dat_mua_la_can_duoi_bien_do_70(self):
        g = tao()
        chay(g, LUC)
        x = [e for e in TD.tom_tat_vg(g)['cho'] if e['coin'] == 'TANGUSDT'][0]
        ht = BD.tinh_hien_tai(g, coins=['TANGUSDT'], bay_gio=LUC)['coin']['TANGUSDT']               # cung cong thuc voi trang Vung gia & moc
        self.assertAlmostEqual(x['mua'], ht['khung']['1d']['70']['duoi'], 6)
        self.assertEqual(x['ban'], x['gia'])
        self.assertLess(x['mua'], x['gia'])

    def test_thieu_he_so_vung_gia_thi_khong_ghi_nhung_luat_adx_van_chay(self):
        g = H3.tao()                                                                               # khong co thong_ke\bien_do.json
        kq = chay(g, LUC)
        self.assertEqual(kq['moi_vg'], 0)
        self.assertEqual(kq['moi_adx'], 1)


class Cham(unittest.TestCase):
    def _kq(self, ds):
        g = tao(ngay_sau=dict(TANGUSDT=ds, LUIUSDT=ngay((0.001, -0.001, 0.0)), BTCUSDT=ngay((0.001, -0.001, 0.0))))
        chay(g, LUC)
        self.assertEqual(chay(g, DONG + 20 * GIO)['cham_vg'], 0)                                   # chua het ngay -> chua cham
        chay(g, DONG + NGAY + 5 * 60000)
        t = TD.tom_tat_vg(g)
        return t, [x for x in t['gan_day'] if x['coin'] == 'TANGUSDT'][0]

    def test_khong_khop(self):
        t, x = self._kq(ngay((0.002, -0.002, 0.001)))
        self.assertFalse(x['khop'])
        self.assertEqual((t['dat'], t['khop'], t['lai_tb']), (2, 0, None))

    def test_khop_roi_ban_o_gia_dong_cu(self):
        t, x = self._kq(ngay((0.002, -0.002, 0.0), g3=(0.0, -0.30, -0.25), g9=(0.01, -0.01, 0.0)))  # gio 3 roi sau -> khop; gio 9 len lai gia dong cu
        self.assertTrue(x['khop'] and x['cham'])
        self.assertGreater(x['lai'], 0)
        self.assertEqual((t['khop'], t['thang'], t['cham']), (1, 1, 1))

    def test_khop_khong_len_lai_thi_ban_cuoi_ngay(self):
        t, x = self._kq(ngay((-0.20, -0.30, -0.25), g0=(0.0, -0.30, -0.25)))                       # roi ngay gio dau va nam duoi suot
        self.assertTrue(x['khop'])
        self.assertFalse(x['cham'])
        self.assertLess(x['lai'], 0)
        self.assertEqual((t['khop'], t['thang']), (1, 0))

    def test_cung_nen_khop_khong_tinh_ban(self):
        t, x = self._kq(ngay((-0.20, -0.30, -0.25), g0=(0.02, -0.30, -0.25)))                      # nen khop co dinh cao hon gia ban: KHONG tinh (khong biet thu tu trong nen)
        self.assertTrue(x['khop'])
        self.assertFalse(x['cham'])

    def test_loi_dung_cong_thuc(self):
        g = tao(ngay_sau=dict(TANGUSDT=ngay((0.002, -0.002, 0.0), g3=(0.0, -0.30, -0.25), g9=(0.01, -0.01, 0.0))))
        chay(g, LUC)
        e = [x for x in TD.tom_tat_vg(g)['cho'] if x['coin'] == 'TANGUSDT'][0]
        d, c = TD.doc(g), H3.mo(g)
        try:
            TD.cham_vung_gia(d, c, DONG + NGAY + 5 * 60000)
        finally:
            c.close()
        x = [z for z in d['xong'] if z['coin'] == 'TANGUSDT'][0]
        self.assertAlmostEqual(x['lai'], e['ban'] / e['mua'] - 1 - TD.PHI_TH, 9)


class HienThi(unittest.TestCase):
    def test_trang_ban_tin_theo_doi(self):
        import lavita_adx as AD
        import lavita_ban_tin as BT
        import trang_adx as TA
        import xu_huong as XH
        g = tao(ngay_sau=dict(TANGUSDT=ngay((0.002, -0.002, 0.0), g3=(0.0, -0.30, -0.25), g9=(0.01, -0.01, 0.0)),
                              LUIUSDT=ngay((0.001, -0.001, 0.0)), BTCUSDT=ngay((0.001, -0.001, 0.0))))
        chay(g, LUC)
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=LUC)
        m = '\n'.join(BT.muc_adx(g, COINS, LUC))
        self.assertIn('ADX + VÙNG GIÁ', m)
        self.assertIn('Lệnh chờ mô phỏng hôm nay:', m)
        self.assertIn('TANG mua', m)
        cu = dict(XH._G)
        XH._G.update(goc=g, watchlist=lambda: ['BTCUSDT'], bat_dau=lambda *a: None)
        try:
            d = TA.tt({})
            self.assertEqual(len(d['vg']['cho']), 2)
            self.assertEqual(d['vg']['qua_khu']['so_lan_kiem'], 791)
            json.dumps(d)
        finally:
            XH._G.clear()
            XH._G.update(cu)
        sau = DONG + NGAY + 5 * 60000
        chay(g, sau)
        AD.tinh_hien_tai(g, coins=COINS, bay_gio=sau)
        m = '\n'.join(BT.muc_adx(g, COINS, sau))
        self.assertIn('Hôm qua: 2 lệnh chờ, khớp 1: TANG', m)
        self.assertIn('Từ khi theo dõi: 2 lệnh chờ, khớp 1, có lời 1', m)
        vb = TD.van_ban(g)
        self.assertIn('ADX + vùng giá', vb)
        self.assertIn('còn ít, chưa kết luận', vb)
        for cam in ('nên mua', 'nên bán'):
            self.assertNotIn(cam, vb + m + TD.VG_CHOT)
        self.assertIn('id="adVg"', TA.HTML)
        self.assertIn('lệnh mô phỏng', TA.HTML)
        self.assertEqual(TD.tom_tat(g)['cho_th'], [])


if __name__ == '__main__':
    unittest.main()
