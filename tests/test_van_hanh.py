# -*- coding: utf-8 -*-
"""P3 van hanh: kiem du lieu, nhat ky JSONL, dem loi + Telegram (gia), thu lai mang, sao luu, phien ban mo hinh, the giao dien.
Khong can mang, khong dung Credential Manager that, khong dung CSDL that."""
import datetime, json, os, shutil, sqlite3, sys, tempfile, unittest, urllib.error

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_kiem_du_lieu as KD   # noqa: E402
import lavita_van_hanh as VH       # noqa: E402
import van_hanh as VHG             # noqa: E402

H = 3_600_000
T0 = 1_790_000_000 // 3600 * 3600 * 1000          # moc tron gio (ms)


def tao_db(p, nen=None, forecasts=()):
    c = sqlite3.connect(p)
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL,'
              ' volume REAL, quote_volume REAL, taker_buy_base REAL, PRIMARY KEY (symbol, interval, open_time))')
    c.execute('CREATE TABLE forecasts (id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, created_ts INTEGER, horizon TEXT)')
    for s, rows in (nen or {}).items():
        c.executemany("INSERT INTO klines VALUES (?,'1h',?,?,?,?,?,?,0,0)", [(s,) + tuple(r) for r in rows])
    c.executemany('INSERT INTO forecasts (symbol, created_ts, horizon) VALUES (?,?,?)', forecasts)
    c.commit()
    c.close()


def chuoi(n, gia=100.0, tu=T0):
    return [(tu + i * H, gia, gia + 1, gia - 1, gia + (i % 3) * 0.1, 10 + i) for i in range(n)]


class MoGia:
    """Gia urlopen: tra ve lan luot theo ds (Exception -> nem)."""
    def __init__(self, ds):
        self.ds, self.goi = list(ds), []

    def __call__(self, req, timeout=None):
        self.goi.append(getattr(req, 'full_url', req))
        x = self.ds.pop(0) if self.ds else 200
        if isinstance(x, Exception):
            raise x
        mo = self

        class R:
            status = x
            def __enter__(s): return s
            def __exit__(s, *a): return False
        return R()


class CoGoc(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.g, 'data'))
        self.goc_vh, VH.GOC = VH.GOC, self.g
        self.ngu, VH._NGU = VH._NGU, lambda s: None
        self.tk, VH._TK[:] = list(VH._TK), ['']

    def tearDown(self):
        VH.GOC, VH._NGU = self.goc_vh, self.ngu
        VH._TK[:] = self.tk
        shutil.rmtree(self.g, ignore_errors=True)


class KiemDuLieu(CoGoc):
    def test_ok(self):
        r = chuoi(10)
        k = KD.kiem_coin(r, r[-1][0] + 2 * H)
        self.assertEqual(k['muc'], 'ok')
        self.assertEqual(k['cu_gio'], 1.0)

    def test_thieu_lap_bat_thuong_cu(self):
        r = chuoi(10)
        r = r[:3] + r[5:]                                    # thieu 2 nen
        r.append((r[-1][0] + H,) + r[-1][1:])                 # nen lap y het
        r.append((r[-1][0] + H, 100, 200, 99, 180, 5))         # +59% trong 1 gio
        r.append((r[-1][0] + H, 100, 90, 99, 95, 5))           # high < low
        k = KD.kiem_coin(r, r[-1][0] + 2 * H)
        self.assertEqual((k['thieu'], k['lap'], k['muc']), (2, 1, 'canh_bao'))
        self.assertGreaterEqual(k['bat_thuong'], 2)
        k = KD.kiem_coin(r, r[-1][0] + 10 * H, gio_cu=3)
        self.assertEqual(k['muc'], 'loi')
        self.assertIn('cũ', k['chi_tiet'][0])
        self.assertEqual(KD.kiem_coin([], T0)['muc'], 'loi')

    def test_kiem_db_chi_doc(self):
        p = os.path.join(self.g, 'data', 'btc.sqlite')
        tao_db(p, {'BTCUSDT': chuoi(30), 'ETHUSDT': chuoi(30), 'CU': chuoi(5, tu=T0 - 400 * H)})
        truoc = os.path.getmtime(p)
        k = KD.kiem(p, ['BTCUSDT', 'ETHUSDT', 'CU', 'KHONG'], bay_gio=(T0 + 31 * H) / 1000)
        self.assertEqual(k['coin']['BTCUSDT']['muc'], 'ok')
        self.assertEqual(k['coin']['CU']['muc'], 'loi')
        self.assertEqual(k['coin']['KHONG']['chi_tiet'], ['chưa có nến 1 giờ nào'])
        self.assertEqual(k['muc'], 'loi')                     # 2/4 coin loi -> loi chung
        self.assertEqual(os.path.getmtime(p), truoc)
        k = KD.kiem(p, ['BTCUSDT', 'ETHUSDT', 'CU'], bay_gio=(T0 + 31 * H) / 1000)
        self.assertEqual(k['muc'], 'canh_bao')
        k = KD.kiem(p, ['BTCUSDT'], bay_gio=(T0 + 40 * H) / 1000)       # BTC cu 10 gio -> loi
        self.assertEqual(k['muc'], 'loi')
        self.assertTrue(os.path.isfile(KD.luu(k, goc=self.g)))
        with open(os.path.join(self.g, 'config.yaml'), 'w', encoding='utf-8') as f:
            f.write('watchlist: [ETHUSDT, SOLUSDT]\n')
        self.assertEqual(KD._ds_coin(self.g), ['BTCUSDT', 'ETHUSDT', 'SOLUSDT'])


class NhatKy(CoGoc):
    def test_ghi_doc_don(self):
        VH.ghi('a', x=1)
        VH.ghi('b', x=2)
        self.assertEqual([d['loai'] for d in VH.doc_nhat_ky()], ['b', 'a'])
        self.assertEqual(VH.doc_nhat_ky(loai='a')[0]['x'], 1)
        p = os.path.join(self.g, 'logs', 'van_hanh.jsonl')
        cu = json.dumps(dict(ts=(datetime.datetime.now() - datetime.timedelta(days=31)).isoformat(timespec='seconds'), loai='cu'))
        with open(p, encoding='utf-8') as f:
            moi = f.read()
        with open(p, 'w', encoding='utf-8') as f:
            f.write(cu + '\n' + moi)
        self.assertEqual(VH.don_nhat_ky(), 1)
        self.assertEqual(len(VH.doc_nhat_ky()), 2)
        self.assertEqual(VH.don_nhat_ky(), 0)

    def test_che_token(self):
        VH._TK[:] = ['123456789:ABCDEFGHIJKLMNOP']
        VH.ghi('x', loi='url https://api.telegram.org/bot123456789:ABCDEFGHIJKLMNOP/send')
        with open(os.path.join(self.g, 'logs', 'van_hanh.jsonl'), encoding='utf-8') as f:
            s = f.read()
        self.assertNotIn('ABCDEFGHIJKLMNOP', s)
        self.assertIn('1234…MNOP', s)


class DemLoi(CoGoc):
    def test_bao_khi_hong_2_lan_va_hoi_phuc(self):
        tin = []
        gui = lambda t: tin.append(t) or True
        VH.ket_thuc_lan(True, giay=5, gui=gui)
        VH.ket_thuc_lan(False, ['Mất mạng <x>'], gui=gui)
        self.assertEqual(tin, [])
        tt = VH.ket_thuc_lan(False, ['Mất mạng'], gui=gui)
        self.assertEqual((tt['loi_lien_tiep'], tt['da_bao_hong'], len(tin)), (2, True, 1))
        self.assertIn('2 lần liên tiếp', tin[0])
        VH.ket_thuc_lan(False, ['x'], gui=gui)                 # khong bao lai
        self.assertEqual(len(tin), 1)
        tt = VH.ket_thuc_lan(True, gui=gui)
        self.assertEqual((tt['loi_lien_tiep'], tt['da_bao_hong'], len(tin)), (0, False, 2))
        self.assertIn('bình thường', tin[1])
        self.assertEqual([d['ok'] for d in VH.doc_nhat_ky(loai='lan_chay')], [True, False, False, False, True])

    def test_gui_that_bai_thi_bao_lai_lan_sau(self):
        VH.ket_thuc_lan(False, ['a'], gui=lambda t: False)
        tt = VH.ket_thuc_lan(False, ['a'], gui=lambda t: False)
        self.assertFalse(tt['da_bao_hong'])
        tin = []
        VH.ket_thuc_lan(False, ['a'], gui=lambda t: tin.append(t) or True)
        self.assertEqual(len(tin), 1)

    def test_gui_telegram_khong_lo_token(self):
        goc_lay = VH._lay_token
        try:
            VH._lay_token = lambda: (None, None)
            self.assertFalse(VH.gui_telegram('x', _mo=MoGia([])))
            VH._lay_token = lambda: ('123456789:ABCDEFGHIJKLMNOP', '42')
            VH._TK[:] = ['123456789:ABCDEFGHIJKLMNOP']
            mo = MoGia([200])
            self.assertTrue(VH.gui_telegram('xin chào', _mo=mo))
            self.assertIn('/sendMessage', mo.goi[0])
            loi = urllib.error.URLError('https://api.telegram.org/bot123456789:ABCDEFGHIJKLMNOP/sendMessage lỗi')
            self.assertFalse(VH.gui_telegram('x', _mo=MoGia([loi])))
            with open(os.path.join(self.g, 'logs', 'van_hanh.jsonl'), encoding='utf-8') as f:
                self.assertNotIn('ABCDEFGHIJKLMNOP', f.read())
        finally:
            VH._lay_token = goc_lay


class Mang(CoGoc):
    def test_mang_on_thu_lai(self):
        ok, _ = VH.mang_on(urls=('https://a/ping',), cho=(1, 1), _mo=MoGia([OSError(), OSError(), 200]))
        self.assertTrue(ok)
        ok, loi = VH.mang_on(urls=('https://a/ping',), cho=(1, 1), _mo=MoGia([OSError()] * 3))
        self.assertFalse(ok)
        self.assertIn('3 lần', loi)

    def test_thu_lai(self):
        dem = []

        def f():
            dem.append(1)
            if len(dem) < 3:
                raise ConnectionError('mat mang')
            return 'xong'
        self.assertEqual(VH.thu_lai(f, cho=(0, 0)), 'xong')
        dem.clear()
        with self.assertRaises(ConnectionError):
            VH.thu_lai(lambda: dem.append(1) or (_ for _ in ()).throw(ConnectionError()), cho=(0, 0))
        self.assertEqual(len(dem), 3)
        dem.clear()
        with self.assertRaises(ValueError):                    # loi khong phai mang -> khong thu lai
            VH.thu_lai(lambda: dem.append(1) or (_ for _ in ()).throw(ValueError()), cho=(0, 0))
        self.assertEqual(len(dem), 1)


class SaoLuu(CoGoc):
    def test_sao_luu_giu_7(self):
        p = os.path.join(self.g, 'data', 'btc.sqlite')
        tao_db(p, {'BTCUSDT': chuoi(50)})
        for i in range(9):
            kq = VH.sao_luu(p, ngay=datetime.date(2026, 11, 1) + datetime.timedelta(days=i))
            self.assertTrue(kq['lam'] and 'loi' not in kq, kq)
        ds = VH.ds_sao_luu()
        self.assertEqual(len(ds), 7)
        self.assertEqual(ds[0]['ten'], 'btc_20261109.sqlite')
        self.assertFalse(VH.sao_luu(p, ngay=datetime.date(2026, 11, 9))['lam'])      # 1 lan / ngay
        c = sqlite3.connect(os.path.join(self.g, 'data', 'sao_luu', ds[0]['ten']))
        self.assertEqual(c.execute('SELECT COUNT(*) FROM klines').fetchone()[0], 50)
        c.close()
        kq = VH.sao_luu(os.path.join(self.g, 'khong_co.sqlite'), ngay=datetime.date(2026, 12, 1))
        self.assertIn('loi', kq)
        self.assertFalse(os.path.exists(os.path.join(self.g, 'data', 'sao_luu', 'btc_20261201.sqlite.tam')))


class PhienBan(CoGoc):
    def test_ghi_phien_ban(self):
        p = os.path.join(self.g, 'data', 'btc.sqlite')
        tao_db(p, forecasts=[('BTCUSDT', T0, '1h'), ('ETHUSDT', T0, '1h')])
        md = os.path.join(self.g, 'models', 'BTCUSDT')
        os.makedirs(md)
        with open(os.path.join(md, 'model_1h.joblib'), 'wb') as f:
            f.write(b'mo hinh')
        self.assertEqual(VH.id_du_bao_cuoi(p), 2)
        self.assertEqual(VH.ghi_phien_ban(p, 0, os.path.join(self.g, 'models')), 1)       # ETH khong co file -> bo qua
        c = sqlite3.connect(p)
        r = c.execute('SELECT symbol, forecast_id, model_hash FROM lavita_phien_ban_du_bao').fetchall()
        cols = [x[1] for x in c.execute('PRAGMA table_info(forecasts)')]
        c.close()
        self.assertEqual(r, [('BTCUSDT', 1, __import__('hashlib').sha1(b'mo hinh').hexdigest()[:12])])
        self.assertEqual(cols, ['id', 'symbol', 'created_ts', 'horizon'])                 # bang cu khong doi
        self.assertEqual(VH.ghi_phien_ban(p, 2, os.path.join(self.g, 'models')), 0)
        tt = VH.phien_ban_tom_tat(p)
        self.assertEqual((tt['so_dong'], tt['so_mo_hinh']), (1, 1))

    def test_lenh_lich(self):
        l = VH.lenh_lich_khong_dang_nhap(r'E:\X', user=r'MAY\anh')
        for s in ('/RU "MAY\\anh"', '/RP *', '/SC HOURLY', '/ST 00:05', 'LAVITA_DU_BAO_COIN', r'E:\X\lavita_cap_nhat.bat'):
            self.assertIn(s, l)


class TheGiaoDien(CoGoc):
    def setUp(self):
        super().setUp()
        self.goc_g, VHG.GOC = VHG.GOC, self.g

    def tearDown(self):
        VHG.GOC = self.goc_g
        super().tearDown()

    def test_van_hanh_trong_va_co_du_lieu(self):
        d = VHG.van_hanh({})
        self.assertEqual((d['nhat_ky'], d['sao_luu'], d['kiem'], d['phien_ban']), ([], [], None, None))
        VH.ket_thuc_lan(False, ['lỗi thử'], gui=lambda t: True)
        KD.luu(dict(muc='canh_bao', tom_tat='t', coin={'A': dict(muc='ok'), 'B': dict(muc='loi', chi_tiet=['x'])}), goc=self.g)
        d = VHG.van_hanh({'n': '5'})
        self.assertEqual(d['trang_thai']['lan_cuoi_loi'], ['lỗi thử'])
        self.assertEqual(list(d['kiem']['coin']), ['B'])
        self.assertEqual(d['nhat_ky'][0]['loai'], 'lan_chay')
        self.assertIn('/RP *', VHG.lich_kdn_lenh()['lenh'])

    def test_ghep_khung_p4(self):
        """P4: trang Van hanh cam vao khung qua TRANG (ma 'van-hanh'), khong con ghep vao trang coin -> khong trung id vh..."""
        import khung as K
        import trang_coin as C
        self.assertNotIn('id="vhThe"', C.TRANG['html'])
        self.assertNotIn('van_hanh', C.TRANG['get'])
        K.chuan_bi()
        self.assertEqual(set(K._tim('van-hanh')['get']), set(VHG.GET))
        self.assertEqual(K.HTML.count('id="vhThe"'), 1)
        self.assertIn('KHI_MO["van-hanh"]=()=>{vhTai(1)}', K.HTML)
        self.assertNotIn('Trang Vận hành chưa được cài', K.HTML)

    def test_hop_dong_trang_p4(self):
        t = VHG.TRANG
        self.assertEqual((t['ma'], t['ten']), ('van-hanh', 'Vận hành'))
        self.assertTrue(t['html'].startswith('<section class="page" id="p-van-hanh">'))
        self.assertIn('id="vhThe"', t['html'])
        self.assertIn("var VHM='van-hanh'", t['js'])
        self.assertNotIn('CNM', t['js'])
        self.assertEqual(set(t['get']), {'van_hanh', 'lich_kdn_lenh'})
        self.assertEqual(set(t['post']), {'lich_kdn_mo'})
        self.assertEqual(t['khi_mo'], 'vhTai(1)')


if __name__ == '__main__':
    unittest.main()
