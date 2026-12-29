# -*- coding: utf-8 -*-
"""N8 (20/12/2026) - trang Nen truc tiep nhan biet mau hinh nen: nhan dung mau 1 / 2 / 3 nen tren du lieu dung tay,
can boi canh (bua chi sau nhip giam), khong nhin truoc, bo nen dang chay, trang thai xac nhan / phu dinh,
danh gia lich su (it mau), ket luan khong goi y Long / Short. Chi thu vien chuan."""
import os, sys, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien')):
    if p not in sys.path:
        sys.path.insert(0, p)
import mau_hinh_nen as MH                  # noqa: E402
import trang_nen_truc_tiep as NT           # noqa: E402

K = 900000
T0 = 1700000000000


def n(o, h, l, c, i=0):
    return dict(t=T0 + i * K, o=float(o), h=float(h), l=float(l), c=float(c), v=1.0)


def giam(so=10, p=100.0):
    """Nhip giam deu: moi nen do 1 diem, rau 0,1."""
    ra = []
    for _ in range(so):
        ra.append(n(p, p + 0.1, p - 1.1, p - 1))
        p -= 1
    return ra


def tang(so=10, p=100.0):
    ra = []
    for _ in range(so):
        ra.append(n(p, p + 1.1, p - 0.1, p + 1))
        p += 1
    return ra


def danh_so(ds):
    return [dict(x, t=T0 + i * K) for i, x in enumerate(ds)]


def ma_cuoi(ds):
    ds = danh_so(ds)
    return MH.mau_tai(ds, len(ds) - 1)


class NhanDien(unittest.TestCase):
    def test_bua_chi_sau_nhip_giam(self):
        g = giam()
        p = g[-1]['c']
        bua = n(p, p + 0.35, p - 1.5, p + 0.3)
        self.assertIn('bua', ma_cuoi(g + [bua]))
        t = tang()
        p = t[-1]['c']
        self.assertIn('nguoi_treo_co', ma_cuoi(t + [n(p, p + 0.35, p - 1.5, p + 0.3)]))     # cung hinh, sau nhip tang

    def test_sao_bang_sau_nhip_tang(self):
        t = tang()
        p = t[-1]['c']
        self.assertIn('sao_bang', ma_cuoi(t + [n(p, p + 1.5, p - 0.35, p - 0.3)]))

    def test_nhan_chim_tang(self):
        g = giam()
        p = g[-1]['c']                                     # nen cuoi cua g la nen do o=p+1, c=p
        self.assertIn('nhan_chim_tang', ma_cuoi(g + [n(p - 0.1, p + 1.6, p - 0.2, p + 1.5)]))

    def test_nhan_chim_giam(self):
        t = tang()
        p = t[-1]['c']
        self.assertIn('nhan_chim_giam', ma_cuoi(t + [n(p + 0.1, p + 0.2, p - 1.6, p - 1.5)]))

    def test_sao_mai_va_sao_hom(self):
        g = giam()
        p = g[-1]['c']
        ds = g + [n(p, p + 0.1, p - 2.1, p - 2), n(p - 2.1, p - 1.9, p - 2.4, p - 2.2), n(p - 2.1, p - 0.4, p - 2.2, p - 0.5)]
        self.assertIn('sao_mai', ma_cuoi(ds))
        t = tang()
        p = t[-1]['c']
        ds = t + [n(p, p + 2.1, p - 0.1, p + 2), n(p + 2.1, p + 2.4, p + 1.9, p + 2.2), n(p + 2.1, p + 2.2, p + 0.4, p + 0.5)]
        self.assertIn('sao_hom', ma_cuoi(ds))

    def test_ba_chang_linh_trang(self):
        g = giam(8)
        p = g[-1]['c']
        ds = g + [n(p, p + 1.25, p - 0.05, p + 1.2), n(p + 0.6, p + 2.45, p + 0.55, p + 2.4), n(p + 1.8, p + 3.65, p + 1.75, p + 3.6)]
        self.assertIn('ba_linh_trang', ma_cuoi(ds))

    def test_harami_tang(self):
        g = giam(9)
        p = g[-1]['c']
        ds = g + [n(p, p + 0.1, p - 2.1, p - 2), n(p - 1.5, p - 0.9, p - 1.6, p - 1.0)]
        self.assertIn('harami_tang', ma_cuoi(ds))

    def test_doji(self):
        t = tang(10)
        p = t[-1]['c']
        self.assertEqual(ma_cuoi(giam(10) + [n(p, p + 0.6, p - 0.6, p + 0.02)])[:1], ['doji'])

    def test_nen_qua_nho_khong_nhan(self):
        g = giam()
        p = g[-1]['c']
        mot_nen = [m for m in ma_cuoi(g + [n(p, p + 0.05, p - 0.05, p + 0.01)]) if MH.MAU[m][3] == 1]
        self.assertEqual(mot_nen, [])                       # (van co the la harami vi nam gon trong than nen do truoc)

    def test_khong_nhin_truoc(self):
        g = giam()
        p = g[-1]['c']
        ds = danh_so(g + [n(p, p + 0.35, p - 1.5, p + 0.3), n(p + 0.3, p + 3, p + 0.2, p + 2.9), n(p + 2.9, p + 3, p - 5, p - 4.5)])
        for i in range(1, len(ds)):
            self.assertEqual(MH.mau_tai(ds[:i + 1], i), MH.mau_tai(ds, i), 'nen %d' % i)

    def test_trang_thai_xac_nhan_phu_dinh_cho(self):
        g = giam()
        p = g[-1]['c']
        bua = n(p, p + 0.35, p - 1.5, p + 0.3)
        q = [m for m in MH.quet(danh_so(g + [bua])) if m['ma'] == 'bua'][0]
        self.assertEqual(q['trang_thai'], 'cho')
        q = [m for m in MH.quet(danh_so(g + [bua, n(p + 0.3, p + 1.2, p + 0.2, p + 1.1)])) if m['ma'] == 'bua'][0]
        self.assertEqual(q['trang_thai'], 'xac_nhan')
        q = [m for m in MH.quet(danh_so(g + [bua, n(p + 0.3, p + 0.4, p - 2.5, p - 2.0)])) if m['ma'] == 'bua'][0]
        self.assertEqual(q['trang_thai'], 'phu_dinh')
        self.assertEqual(q['xu_huong'], 'sau nhịp giảm')


class LichSu(unittest.TestCase):
    def test_thong_ke_va_danh_gia(self):
        ds = []
        for k in range(30):
            ds += giam(6, 100.0) + tang(6, 94.0)
        tk = MH.thong_ke(danh_so(ds))
        self.assertIn('_moi_nen', tk)
        for ma, x in tk.items():
            if ma != '_moi_nen':
                self.assertAlmostEqual(x['tb_sau'], x['tb_truoc'] - MH.PHI)
        ls = dict(giu=4, khung={'15m': dict(tu=T0, tat_ca=dict(bua=dict(n=34, dung=0.6, tb_truoc=0.003, tb_sau=0.0018), _moi_nen=dict(tb=0.0)), gan_12={})})
        self.assertEqual(MH.danh_gia_lich_su(ls, '15m', 'bua')['nhan'], 'it_mau')           # 34 lan lai van la it mau
        ls['khung']['15m']['tat_ca']['bua']['n'] = 500
        self.assertEqual(MH.danh_gia_lich_su(ls, '15m', 'bua')['nhan'], 'co_loi_the')
        ls['khung']['15m']['tat_ca']['bua'].update(tb_truoc=0.0001, tb_sau=-0.0011)
        self.assertEqual(MH.danh_gia_lich_su(ls, '15m', 'bua')['nhan'], 'khong')
        self.assertIsNone(MH.danh_gia_lich_su(ls, '4h', 'bua'))


class CapNhat(unittest.TestCase):
    """Nut "Cap nhat so lieu": tai nen moi (chi nen da dong, nhieu trang 1000 nen, chay lai khong trung) + do lai chay nen, khong chay chong."""
    def setUp(self):
        import sqlite3, tempfile
        self.g = tempfile.mkdtemp(prefix='n8_')
        os.makedirs(os.path.join(self.g, 'data'))
        c = sqlite3.connect(os.path.join(self.g, 'data', 'nen_ngan.sqlite'))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL, '
                  'PRIMARY KEY (symbol, interval, open_time)) WITHOUT ROWID')
        c.execute("INSERT INTO klines VALUES ('BTCUSDT','15m',?,1,1,1,1,1)", (T0,))
        c.commit()
        c.close()
        self.url = []

    def tearDown(self):
        import shutil
        shutil.rmtree(self.g, ignore_errors=True)

    def mo(self, rq, timeout=0):
        import json, re
        self.url.append(rq.full_url)
        tu = int(re.search(r'startTime=(\d+)', rq.full_url).group(1))
        ms = 900000 if 'interval=15m' in rq.full_url else 300000
        a = [[tu + j * ms, '1', '2', '0.5', '1.5', '10'] for j in range(1000) if tu + j * ms <= self.bay]       # Binance tra ca nen dang chay

        class R:
            def read(s):
                return json.dumps(a).encode()

            def __enter__(s):
                return s

            def __exit__(s, *x):
                return False
        return R()

    def dem(self):
        import sqlite3
        c = sqlite3.connect(os.path.join(self.g, 'data', 'nen_ngan.sqlite'))
        try:
            return c.execute("SELECT COUNT(*), MAX(open_time) FROM klines WHERE interval='15m'").fetchone()
        finally:
            c.close()

    def test_tai_nen_moi_nhieu_trang_chi_nen_dong_khong_trung(self):
        self.bay = T0 + 1500 * K + 60000                                    # nen T0+1500K dang chay
        kq = MH.tai_nen_moi(self.g, khung=('15m',), bay_gio=self.bay, _mo=self.mo)
        self.assertEqual(kq, {'15m': 1499})
        self.assertEqual(self.dem(), (1500, T0 + 1499 * K))
        self.assertEqual(len(self.url), 2)                                   # 1000 + 499
        self.assertIn('startTime=%d' % (T0 + K), self.url[0])
        self.assertEqual(MH.tai_nen_moi(self.g, khung=('15m',), bay_gio=self.bay, _mo=self.mo), {'15m': 0})
        self.assertEqual(self.dem()[0], 1500)

    def test_cap_nhat_chay_nen_khong_chay_chong(self):
        import threading
        cho = threading.Event()
        goi = []
        kq = MH.cap_nhat(self.g, _tai=lambda g: (cho.wait(5), {'15m': 3})[1], _do=lambda g: goi.append(g))
        self.assertTrue(MH.cap_nhat(self.g, _tai=lambda g: {}, _do=lambda g: goi.append('chong')).get('da_dang_chay'))
        self.assertTrue(MH.trang_thai_cap_nhat(self.g)['dang_chay'])
        cho.set()
        kq['_luong'].join(5)
        t = MH.trang_thai_cap_nhat(self.g)
        self.assertFalse(t['dang_chay'])
        self.assertEqual((t['buoc'], t['them'], goi), ('Xong', {'15m': 3}, [self.g]))

    def test_mat_mang_van_do_lai(self):
        def hong(g):
            raise RuntimeError('Không tải được nến 15m từ Binance (URLError).')
        goi = []
        MH.cap_nhat(self.g, _tai=hong, _do=lambda g: goi.append(g))['_luong'].join(5)
        t = MH.trang_thai_cap_nhat(self.g)
        self.assertEqual((t['buoc'], goi), ('Xong', [self.g]))
        self.assertIn('Đã đo lại trên dữ liệu đang có', t['loi'])

    def test_trang_co_nut_va_chi_admin_duoc_bam_tu_xa(self):
        self.assertIn('cap_nhat', NT.TRANG['post'])
        self.assertIn('tt_cap_nhat', NT.TRANG['get'])
        self.assertTrue(NT.TRANG.get('post_admin'))
        self.assertFalse(NT.TRANG.get('chi_admin'))                          # moi nguoi van xem duoc trang
        self.assertIn('ntCapNhat()', NT.HTML)


class Trang(unittest.TestCase):
    def test_bo_nen_dang_chay_va_ket_luan_khong_goi_y_long_short(self):
        g = giam(30)
        p = g[-1]['c']
        bua = n(p, p + 0.35, p - 1.5, p + 0.3)
        bay = int(time.time() * 1000)
        ds = [dict(x, t=bay - (len(g) + 1 - i) * K - K, v=1.0) for i, x in enumerate(g + [bua])]       # tat ca da dong
        so, mau = NT.nhan_dien_mau(ds, '15m', bay)
        self.assertEqual(so, len(ds))
        self.assertIn('bua', [m['ma'] for m in mau if m['i'] == len(ds) - 1])
        dang_chay = ds[:-1] + [dict(bua, t=bay - 60000)]                                            # cay cuoi chua dong
        so, mau = NT.nhan_dien_mau(dang_chay, '15m', bay)
        self.assertEqual(so, len(ds) - 1)
        self.assertFalse([m for m in mau if m['i'] == len(ds) - 1])
        pt = NT.phan_tich_nen(ds + [dict(ds[-1], t=bay - 60000)], '15m')
        self.assertIn('Búa', pt['mau_nen'] + pt['mau_nen_giai_thich'])          # bua nay cung la harami tang -> co the dung thu 2
        self.assertIn('mau_hinh', pt)
        for cam in ('Long', 'Short', 'nên mua', 'nên bán'):
            self.assertNotIn(cam, pt['ket_luan'])
        self.assertIn('không phải khuyến nghị', pt['mien_tru'])
        self.assertIn('id="ntMauHinh"', NT.HTML)
        self.assertIn('ntVeMauHinh', NT.JS)

    def test_du_mau_trong_tu_dien(self):
        for ma, v in MH.MAU.items():
            self.assertEqual(len(v), 6, ma)
            self.assertIn(v[2], (1, 0, -1))


if __name__ == '__main__':
    unittest.main()
