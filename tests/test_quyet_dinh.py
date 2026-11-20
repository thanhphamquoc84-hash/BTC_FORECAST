# -*- coding: utf-8 -*-
"""Kiem thu P5 - cong cu ra quyet dinh (giao_dien/quyet_dinh.py + lavita_mo_phong.py).
Phan loc / danh muc chi can thu vien chuan. Phan mo phong can pandas -> chay qua tien trinh con .venv
(dat LAVITA_COIN_PY = python.exe co pandas khi chay o worktree); khong co thi bo qua."""
import json, math, os, shutil, sqlite3, subprocess, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import quyet_dinh as QD  # noqa: E402

H = 3600000
T0 = 1790000000000 // H * H


def _py():
    for p in (os.environ.get('LAVITA_COIN_PY', ''), os.path.join(GOC, '.venv', 'Scripts', 'python.exe')):
        if p and os.path.isfile(p):
            return p
    return None


def tao_db(goc, so_gio=3000, coins=(('BTCUSDT', 100.0, 0.01), ('ETHUSDT', 10.0, -0.005))):
    """Nen 1 gio dang song (sin) + du bao moi nhat 1d / 1w cho moi coin."""
    os.makedirs(os.path.join(goc, 'data'), exist_ok=True)
    c = sqlite3.connect(os.path.join(goc, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL,'
              ' PRIMARY KEY (symbol, interval, open_time))')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL,'
              ' q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, model TEXT)')
    for s, g0, troi in coins:
        for i in range(so_gio):
            g = g0 * (1 + 0.1 * math.sin(i / 50.0)) * (1 + troi * i / so_gio)
            c.execute("INSERT INTO klines VALUES (?,'1h',?,?,?,?,?,1)", (s, T0 + i * H, g, g * 1.001, g * 0.999, g))
        gc = c.execute("SELECT close FROM klines WHERE symbol=? ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()[0]
        t = T0 + so_gio * H
        for hz, r in (('1d', 0.05), ('1w', 0.15)):
            c.execute("INSERT INTO forecasts VALUES (?,?,?,?,?,?,?,?,?,?,0.5,'ml')",
                      (s, t - 10 * H, hz, t + 24 * H, gc, gc * (1 - r), gc * (1 - r / 2), gc, gc * (1 + r / 2), gc * (1 + r)))
            c.execute("INSERT INTO forecasts VALUES (?,?,?,?,?,?,?,?,?,?,0.5,'ml')",          # ban cu hon - khong duoc dung
                      (s, t - 20 * H, hz, t, gc, 1, 1, 1, 1, 1))
    c.commit()
    c.close()


class Goc(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()
        self.cu = dict(QD._G)
        QD.gan(goc=self.g)
        QD._G['py'] = None
        QD._CACHE.clear()

    def tearDown(self):
        QD._G.clear()
        QD._G.update(self.cu)
        shutil.rmtree(self.g, ignore_errors=True)

    def ghi(self, ten, noi_dung):
        os.makedirs(os.path.join(self.g, 'reports'), exist_ok=True)
        with open(os.path.join(self.g, 'reports', ten), 'w', encoding='utf-8') as f:
            f.write(noi_dung)


class BoLoc(Goc):
    def test_chua_co_du_lieu(self):
        self.assertEqual(QD.loc(), dict(co=False))

    def test_loc_khong_co_rs_va_xu_huong(self):
        tao_db(self.g)
        d = QD.loc()
        self.assertTrue(d['co'])
        self.assertFalse(d['co_rs'])
        self.assertFalse(d['co_xu_huong'])                                    # thieu file P1 van chay
        b = next(x for x in d['coin'] if x['symbol'] == 'BTCUSDT')
        self.assertEqual(set(b['vung']), {'1d', '1w'})
        self.assertAlmostEqual(b['vung']['1d']['q05'] / b['vung']['1d']['price_now'], 0.95)   # ban moi nhat
        self.assertIsNotNone(b['doi_24h'])
        self.assertIsNone(b['xh'])

    def test_loc_co_rs_va_xu_huong(self):
        tao_db(self.g)
        self.ghi('rs_vs_btc.csv', 'symbol,price,beta,score,rank,alpha_1d,alpha_1w\nETHUSDT,10,1.3,72.5,1,0.01,0.02\n')
        self.ghi('xu_huong_hien_tai.json', json.dumps(dict(tao_luc=5, coin=dict(ETHUSDT={'4h': dict(state=1), '1d': dict(state=-1), '1w': dict(state=7)}))))
        d = QD.loc()
        e = next(x for x in d['coin'] if x['symbol'] == 'ETHUSDT')
        self.assertTrue(d['co_rs'] and d['co_xu_huong'])
        self.assertEqual(e['rs']['score'], 72.5)
        self.assertEqual(e['xh'], {'4h': 1, '1d': -1})                       # trang thai la bi bo
        self.assertEqual(d['xh_luc'], 5)

    def test_xu_huong_hong(self):
        tao_db(self.g)
        self.ghi('xu_huong_hien_tai.json', '{hong')
        self.ghi('xu_huong.json', json.dumps(dict(ket_qua={})))              # file kiem chung (khong co trang thai)
        self.assertFalse(QD.loc()['co_xu_huong'])


class DanhMuc(Goc):
    def test_luu_va_kiem(self):
        tao_db(self.g)
        for ds, loi in (([dict(coin="BTC';--", so_luong=1, gia_von=1)], 'coin'), ([dict(coin='BTC', so_luong=0, gia_von=1)], 'số lượng'),
                        ([dict(coin='BTC', so_luong=1, gia_von=-1)], 'giá vốn'), ([dict(coin='BTC', so_luong=1, gia_von=1)] * 101, 'tối đa')):
            with self.assertRaises(ValueError) as e:
                QD.danh_muc_luu(dict(ds=ds))
            self.assertIn(loi, str(e.exception))
        self.assertFalse(os.path.exists(os.path.join(self.g, 'data', 'danh_muc.json')))
        d = QD.danh_muc_luu(dict(ds=[dict(coin=' btc ', so_luong='2', gia_von=90, ghi_chu='x' * 300), dict(coin='ethusdt', so_luong=10, gia_von=12)]))
        self.assertEqual([x['coin'] for x in d['ds']], ['BTCUSDT', 'ETHUSDT'])
        self.assertEqual(len(d['ds'][0]['ghi_chu']), 100)
        self.assertEqual(QD.danh_muc()['ds'], d['ds'])                       # doc lai tu file
        self.assertIn('1d', d['coin']['BTCUSDT']['vung'])
        ls = d['lich_su']
        self.assertEqual(set(ls), {'1h', '4h', '8h', '1d', '1w', '1m'})
        self.assertTrue(all(-1 < ls[k]['q05'] < 0 for k in ls))              # gia dao dong -> 5% xau nhat la giam
        self.assertLess(ls['1d']['q05'], ls['1h']['q05'])                    # khung dai rui ro lon hon

    def test_rui_ro_lich_su_gia_dung_yen(self):
        tao_db(self.g, coins=(('BTCUSDT', 100.0, 0.0),))
        c = sqlite3.connect(os.path.join(self.g, 'data', 'btc.sqlite'))
        c.execute('UPDATE klines SET close=50')
        c.commit()
        c.row_factory = sqlite3.Row
        ls = QD._rui_ro_lich_su(c, {'BTCUSDT': 1.0})
        c.close()
        self.assertEqual(ls['1d']['q05'], 0)
        self.assertEqual(ls['1d']['doc_lap'], ls['1d']['n'] // 24)

    def test_coin_khong_co_gia(self):
        tao_db(self.g)
        d = QD.danh_muc_luu(dict(ds=[dict(coin='ABCUSDT', so_luong=1, gia_von=1)]))
        self.assertIsNone(d['coin']['ABCUSDT']['gia'])
        self.assertEqual(d['lich_su'], {})


class MoPhong(Goc):
    def test_chua_co_venv(self):
        cu = os.environ.pop('LAVITA_COIN_PY', None)
        try:
            with self.assertRaises(RuntimeError):
                QD.mo_phong(dict(coin='BTC'))
        finally:
            if cu is not None:
                os.environ['LAVITA_COIN_PY'] = cu

    def test_mo_phong_that(self):
        py = _py()
        if not py:
            self.skipTest('chua co .venv (hoac bien LAVITA_COIN_PY)')
        QD.gan(py=py)
        shutil.copy(os.path.join(GOC, 'lavita_mo_phong.py'), self.g)
        tao_db(self.g)
        kq = QD.mo_phong(dict(coin='btc', vao='pha_dinh', vao_n=24, ngay=60, ra_giu=48, ra_cat_lo=3, ngau_nhien=20))
        self.assertTrue(kq['co'])
        self.assertEqual(kq['cau_hinh']['coin'], 'BTCUSDT')
        self.assertGreater(kq['quy_tac']['so_lenh'], 0)
        self.assertIn('lai', kq['mua_giu'])
        self.assertTrue(kq['canh_bao'])                                      # it lenh / thua mua giu ... luon co canh bao
        self.assertEqual(kq['da_thu'], 1)
        self.assertEqual(QD.mo_phong(dict(coin='BTC', vao='pha_dinh', vao_n=24, ngay=60, ra_giu=48, ra_cat_lo=3, ngau_nhien=5))['da_thu'], 1)   # cung quy tac
        self.assertEqual(QD.mo_phong(dict(coin='BTC', vao='pha_dinh', vao_n=12, ngay=60, ra_giu=48, ngau_nhien=0))['da_thu'], 2)
        with self.assertRaises(ValueError):
            QD.mo_phong(dict(coin='BTC', ra_giu=0))
        with self.assertRaises(ValueError):
            QD.mo_phong(dict(coin='XYZ'))                                    # khong co nen

    def test_tu_kiem_khong_nhin_truoc(self):
        py = _py()
        if not py:
            self.skipTest('chua co .venv (hoac bien LAVITA_COIN_PY)')
        r = subprocess.run([py, 'lavita_mo_phong.py', '--tu_kiem'], cwd=GOC, capture_output=True, timeout=300, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra[-3000:] + r.stderr.decode('utf-8', 'replace')[-3000:])
        self.assertIn('TU KIEM DAT', ra)
        self.assertIn('không nhìn trước', ra)


class Trang(unittest.TestCase):
    def test_module_trang(self):
        t = QD.TRANG
        self.assertEqual(t['ma'], 'quyet-dinh')
        self.assertIn('id="p-quyet-dinh"', t['html'])
        self.assertIn('"quyet-dinh"', t['js'])
        self.assertNotIn('__QDM__', t['js'])
        self.assertEqual(set(t['get']), {'qd_loc', 'qd_danh_muc'})
        self.assertIn('qd_mo_phong', t['post'])
        self.assertIn('không phải khuyến nghị đầu tư', t['html'])

    def test_ghep_vao_khung(self):
        """P4: trang Ra quyet dinh cam vao khung qua TRANG (ma 'quyet-dinh'); trang coin khong ghep lai (khong trung id)."""
        import khung as K
        import trang_coin as C
        self.assertNotIn('id="qdLocThe"', C.TRANG['html'])
        self.assertNotIn('qd_loc', C.TRANG['get'])
        self.assertIn('nen', C.TRANG['get'])                                # lenh cu van con
        K.chuan_bi()
        self.assertEqual(K.HTML.count('id="qdLocThe"'), 1)
        self.assertEqual(set(K._tim('quyet-dinh')['get']), {'qd_loc', 'qd_danh_muc'})
        self.assertIn('KHI_MO["quyet-dinh"]=()=>{qdTai()}', K.HTML)
        self.assertIn('quyet-dinh', [m[1] for m in K.muc_menu()])

    def test_thuat_ngu(self):
        import coin_chi_tiet as CT
        for k in ('Sụt giảm lớn nhất', 'Tỷ lệ thắng', 'Mua rồi giữ', 'Quá khớp', 'Vị trí trong vùng', 'Theo lịch sử 2 năm'):
            self.assertIn("['%s'," % k, CT.JS)


if __name__ == '__main__':
    unittest.main()
