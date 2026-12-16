# -*- coding: utf-8 -*-
"""L1 - nghien cuu "5 mo hinh giao dich trong ngay": mo phong lenh dung quy tac (cat lo truoc, nhay gia, het gio), chi bao khong nhin truoc,
gio mo phien co doi gio mua he, lenh khong chong nhau, chay tron tren CSDL nen ngan gia lap, thieu file nen ngan -> bao loi ro (giu so cu)."""
import json, os, shutil, sqlite3, sys, tempfile, unittest
from datetime import datetime, timezone

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import lavita_nghien_cuu as NC
from lavita.nghien_cuu import lavita_trong_ngay as TN

M15 = 900000
T0 = 1640995200000 + 3 * 86400000          # 04/01/2022 00:00 UTC (thu Ba)
SO = 96 * 900                              # ~900 ngay nen 15 phut -> vat qua moc 2024


def _ms(*a):
    return int(datetime(*a, tzinfo=timezone.utc).timestamp() * 1000)


def tao_nen_ngan(g, khung=('15m',)):
    os.makedirs(os.path.join(g, 'data'), exist_ok=True)
    c = sqlite3.connect(os.path.join(g, 'data', 'nen_ngan.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
    r = np.random.default_rng(5)
    for k in khung:
        x = np.cumsum(r.normal(0, 0.003, SO)) + 0.3 * np.sin(np.arange(SO) / 400.0)
        gia = 30000 * np.exp(x)
        truoc = np.r_[gia[0], gia[:-1]]
        v = r.uniform(50, 150, SO) * (1 + 2 * (r.random(SO) < 0.05))
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?)',
                      [('BTCUSDT', k, T0 + i * TN.KHUNG_MS[k], float(truoc[i]), float(max(gia[i], truoc[i]) * (1 + r.random() * 0.003)),
                        float(min(gia[i], truoc[i]) * (1 - r.random() * 0.003)), float(gia[i]), float(v[i])) for i in range(SO)])
    c.commit()
    c.close()


class MoPhong(unittest.TestCase):
    #           nen:   0      1      2      3      4
    o = np.array([100.0, 100.0, 100.0, 100.0, 100.0])
    h = np.array([100.5, 101.0, 103.0, 100.5, 100.5])
    l = np.array([99.5, 99.0, 98.0, 99.5, 99.5])
    c = np.array([100.0, 100.0, 100.0, 100.2, 100.3])

    def _1(self, vao, chieu, sl, tp, giu=4, o=None):
        i, p = TN.mo_phong(self.o if o is None else o, self.h, self.l, self.c, np.array([vao]), np.array([float(chieu)]), np.array([sl]), np.array([tp]), giu)
        return int(i[0]), float(p[0])

    def test_cham_ca_hai_trong_mot_nen_tinh_cat_lo(self):
        self.assertEqual(self._1(2, 1, 98.5, 102.0), (2, 98.5))                      # nen 2 cham ca 98 va 103 -> cat lo

    def test_chot_loi_va_lenh_ban(self):
        self.assertEqual(self._1(1, 1, 97.0, 102.0), (2, 102.0))
        self.assertEqual(self._1(1, -1, 104.0, 98.5), (2, 98.5))

    def test_het_gio_dong_o_gia_dong(self):
        self.assertEqual(self._1(3, 1, 90.0, 110.0, giu=2), (4, 100.3))
        self.assertEqual(self._1(3, 1, 90.0, np.nan, giu=2), (4, 100.3))              # khong dat chot loi

    def test_gia_mo_nhay_qua_cat_lo_khop_o_gia_mo(self):
        o = self.o.copy()
        o[2] = 97.0                                                                   # mo cua nen 2 da duoi cat lo 98,5
        self.assertEqual(self._1(1, 1, 98.5, 110.0, o=o)[1], 97.0)


class ChiBao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = tempfile.mkdtemp()
        tao_nen_ngan(cls.g)
        cls.d = TN.doc_nen(os.path.join(cls.g, 'data', 'nen_ngan.sqlite'), 'BTCUSDT', '15m')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.g, ignore_errors=True)

    def test_khong_nhin_truoc(self):
        n = 96 * 40 + 37                                                             # cat giua ngay, sau 07:00 UTC
        du, cat = TN.chi_bao(self.d), TN.chi_bao(self.d.iloc[:n].reset_index(drop=True))
        for k in ('atr', 'adx', 'rsi', 'ema20', 'vma', 'vwap', 'vsd', 'pdh', 'pdl', 'asia_h', 'asia_l', 'st', 'sar'):
            np.testing.assert_allclose(np.asarray(du[k][:n], float), np.asarray(cat[k], float), rtol=1e-9, equal_nan=True, err_msg=k)

    def test_bien_phien_a_chi_dung_tu_7h_utc(self):
        cb = TN.chi_bao(self.d)
        gio = (self.d.t.values % 86400000) // 3600000
        self.assertTrue(np.isnan(cb['asia_h'][gio < 7]).all())
        m = gio >= 7
        self.assertFalse(np.isnan(cb['asia_h'][m]).any())
        i = int(np.where(m)[0][0])                                                   # nen 07:00 ngay dau = dinh 28 nen 00:00-06:45
        self.assertAlmostEqual(cb['asia_h'][i], self.d.h.values[i - 28:i].max())

    def test_gio_mo_phien_doi_gio_mua_he(self):
        ngay = lambda *a: _ms(*a) // 86400000
        self.assertEqual(TN._mo_phien(ngay(2024, 1, 10), ngay(2024, 1, 10), 'America/New_York', 9, 30), [_ms(2024, 1, 10, 14, 30)])
        self.assertEqual(TN._mo_phien(ngay(2024, 7, 10), ngay(2024, 7, 10), 'America/New_York', 9, 30), [_ms(2024, 7, 10, 13, 30)])
        self.assertEqual(TN._mo_phien(ngay(2024, 7, 10), ngay(2024, 7, 10), 'Europe/London', 8, 0), [_ms(2024, 7, 10, 7, 0)])
        self.assertEqual(TN._mo_phien(ngay(2024, 7, 13), ngay(2024, 7, 14), 'Europe/London', 8, 0), [])       # thu Bay, Chu nhat

    def test_lenh_khong_chong_nhau_va_vao_sau_tin_hieu(self):
        cb = TN.chi_bao(self.d)
        for ma, _ in TN.MO_HINH:
            L = TN.chay_mo_hinh(self.d, cb, ma, M15)
            self.assertGreater(len(L), 0, ma)
            v, r = L.vao.values, L.ra.values
            self.assertTrue((r >= v).all(), ma)
            self.assertTrue((v[1:] - 1 > r[:-1] + TN.COOLDOWN).all(), ma)          # tin hieu (vao - 1) sau nen thoat + nghi
            self.assertTrue((r - v < 96).all(), ma)                                   # giu toi da 1 ngay

    def test_orb_chi_vao_sau_khung_mo_phien(self):
        cb = TN.chi_bao(self.d)
        L = TN.chay_mo_hinh(self.d, cb, 'orb', M15)
        phut = (L.t_vao.values % 86400000) // 60000
        hop = ((phut >= 7 * 60 + 45) & (phut <= 10 * 60 + 30)) | ((phut >= 14 * 60 + 15) & (phut <= 17 * 60))
        self.assertTrue(hop.all(), sorted(set(phut[~hop]))[:5])


class NghienCuu(unittest.TestCase):
    def test_do_tron_va_dung_khuon(self):
        g = tempfile.mkdtemp()
        try:
            tao_nen_ngan(g, ('15m', '5m'))
            db = os.path.join(g, 'data', 'btc.sqlite')
            kq = NC.do_trong_ngay(g, db, so_lap=5)
            b = kq['bang']
            self.assertEqual(len(b), 4)
            self.assertTrue(b[0]['tieu_de'].startswith('Nến 15m ') and b[1]['tieu_de'].startswith('Nến 5m '))
            for x in b:
                self.assertTrue(x['dong'])
                for r in x['dong']:
                    self.assertEqual(len(r), len(x['cot']), (x['tieu_de'], r))
                    self.assertTrue(all(isinstance(v, str) for v in r))
            self.assertEqual(len(b[0]['dong']), len(TN.MO_HINH))
            self.assertEqual(len(b[0]['cot']), 11)
            self.assertIn('ngẫu nhiên', b[0]['ghi_chu'])
            self.assertIn('Từ 2024', kq['hien_tai'])
            json.dumps(kq)
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_thieu_nen_ngan_bao_loi_ro(self):
        g = tempfile.mkdtemp()
        try:
            with self.assertRaises(RuntimeError) as e:
                NC.do_trong_ngay(g, os.path.join(g, 'data', 'btc.sqlite'))
            self.assertIn('nen_ngan', str(e.exception))
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_dang_ky_trong_kho(self):
        x = NC.THEO_MA['trong_ngay']
        self.assertTrue(x['nang'])
        self.assertNotEqual(x['nhan_dinh'], 'CHƯA VIẾT')
        self.assertIs(NC.HAM['trong_ngay'], NC.do_trong_ngay)


class TaiNenNgan(unittest.TestCase):
    """L2: tai nen ngan hang tuan - thang vua xong ma kho chua dang file (404) thi khong danh dau, tuan sau thu lai; thang cu 404 (chua niem yet) thi danh dau."""

    def test_thang_moi_404_tuan_sau_thu_lai(self):
        import time
        from lavita.nghien_cuu import lavita_tai_nen_ngan as TNN
        g = tempfile.mkdtemp()
        cu = TNN._tai
        try:
            os.makedirs(os.path.join(g, 'data'))
            c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
            c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL)')
            c.execute("INSERT INTO klines VALUES ('BTCUSDT', '1h', ?, 1, 1, 1, 1, 1)", (int(time.time() * 1000) - 150 * 86400000,))
            c.commit()
            c.close()
            thang = TNN.cac_thang(int(time.time() * 1000) - 150 * 86400000, int(time.time() * 1000))
            cuoi, dau = thang[-1], thang[0]
            goi = []

            def gia(v, thu=3):
                goi.append(v[2:])
                if v[2:] in (cuoi, dau):
                    return v, [], None                                                # 404
                return v, [(1000 * len(goi), 1.0, 1.0, 1.0, 1.0, 1.0)], None
            TNN._tai = gia
            TNN.chay(g, ['BTCUSDT'], ('15m',), in_ra=lambda s: None, luong=1)
            c = sqlite3.connect(os.path.join(g, 'data', 'nen_ngan.sqlite'))
            da = set((y, m) for y, m in c.execute('SELECT nam, thang FROM da_tai'))
            c.close()
            self.assertNotIn(cuoi, da)                                                 # thang moi chua co file -> chua danh dau
            self.assertIn(dau, da)                                                     # thang cu 404 (chua niem yet) -> danh dau, khong tai lai
            goi.clear()
            TNN.chay(g, ['BTCUSDT'], ('15m',), in_ra=lambda s: None, luong=1)
            self.assertEqual(goi, [cuoi])                                              # lan sau chi thu lai thang moi
        finally:
            TNN._tai = cu
            shutil.rmtree(g, ignore_errors=True)

    def test_cap_nhat_chu_nhat_tai_nen_truoc_khi_do_nghien_cuu(self):
        with open(os.path.join(GOC, 'lavita', 'van_hanh', 'lavita_cap_nhat.py'), encoding='utf-8') as f:
            s = f.read()
        a, b = s.find("__import__('lavita_tai_nen_ngan').chay(str(GOC)"), s.find("__import__('lavita_nghien_cuu').chay_tat_ca(")
        self.assertTrue(0 < a < b)


if __name__ == '__main__':
    unittest.main()
