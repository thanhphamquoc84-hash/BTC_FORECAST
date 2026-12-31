# -*- coding: utf-8 -*-
"""Kiem thu trang Du bao coin (khong can mang, khong can thu vien btc_forecast)."""
import os, shutil, sys, tempfile, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "giao_dien"))
import trang_coin as C   # noqa: E402


class KhoGia:
    """Gia lap Windows Credential Manager (ghi/doc/xoa theo target)."""
    def __init__(self):
        self.d = {}

    def ghi(self, target, user, blob):
        self.d[target] = (user, bytes(blob))

    def doc(self, target):
        return self.d.get(target)

    def xoa(self, target):
        return self.d.pop(target, None) is not None


class TrangCoin(unittest.TestCase):
    def setUp(self):
        self.goc_cu = C.GOC
        self.g = tempfile.mkdtemp()
        C.GOC = os.path.join(self.g, 'btc_forecast')
        os.makedirs(os.path.join(C.GOC, 'reports'))
        os.makedirs(os.path.join(C.GOC, 'docs'))
        with open(os.path.join(C.GOC, 'run.py'), 'w') as f:
            f.write('import sys\nprint("chay", sys.argv[1:])\nsys.exit(3 if "loi" in sys.argv else 0)\n')
        with open(os.path.join(C.GOC, 'reports', 'rs_vs_btc.html'), 'w', encoding='utf-8') as f:
            f.write('<html>rs</html>')
        with open(os.path.join(C.GOC, 'docs', 'mau.html'), 'w', encoding='utf-8') as f:
            f.write('<html>mau</html>')
        with open(os.path.join(self.g, 'bi_mat.html'), 'w') as f:
            f.write('x')
        shutil.copy(os.path.join(self.goc_cu, 'lavita_run.py'), C.GOC)            # boc that; bi_mat gia (khong dung Credential Manager that)
        with open(os.path.join(C.GOC, 'lavita_bi_mat.py'), 'w') as f:
            f.write('def nap_va_che():\n    return None\n')
        self.kho_cu, C.BM._KHO = C.BM._KHO, KhoGia()
        self.tep_cu, C.BM.TEP_TAT = C.BM.TEP_TAT, os.path.join(os.path.dirname(__file__), 'khong_co.json')      # khong phu thuoc cong tac that
        C._V.update(proc=None, ten='', log='', bat_dau=0, ket_thuc=0, ma_thoat=None, dung=False)

    def tearDown(self):
        C.BM._KHO, C.BM.TEP_TAT = self.kho_cu, self.tep_cu
        C.GOC = self.goc_cu
        shutil.rmtree(self.g, ignore_errors=True)

    def test_khung_trang(self):
        for k in ('ma', 'ten', 'html', 'js', 'get', 'post'):
            self.assertIn(k, C.TRANG)
        self.assertIn('id="p-coin"', C.TRANG['html'])
        self.assertTrue(os.path.isfile(os.path.join(self.goc_cu, 'run.py')))          # goi that da chep vao ma nguon

    def test_tom_tat_va_bao_cao(self):
        t = C.tom_tat({})
        self.assertTrue(t['co_goi'])
        self.assertFalse(t['co_venv'])
        self.assertEqual([b['ten'] for b in t['bao_cao']], ['reports/rs_vs_btc.html', 'docs/mau.html'])
        self.assertEqual(C.bao_cao({'ten': 'reports/rs_vs_btc.html'})['html'], '<html>rs</html>')
        for xau in ('../bi_mat.html', 'run.py', '..\\bi_mat.html', ''):
            with self.assertRaises(ValueError):
                C.bao_cao({'ten': xau})

    def test_du_bao_tu_sqlite(self):
        import json, sqlite3
        self.assertEqual(C.du_bao({}), dict(co=False))                                    # chua co du lieu
        os.makedirs(os.path.join(C.GOC, 'data'))
        c = sqlite3.connect(os.path.join(C.GOC, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE forecasts (id INTEGER PRIMARY KEY, symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL,'
                  ' q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, model TEXT, actual REAL, hit70 INTEGER, hit90 INTEGER, up_correct INTEGER)')
        bay_gio = int(time.time() * 1000)
        dong = [('BTCUSDT', 1, '1d', 100.0, 'ml+p', 0.6, None), ('BTCUSDT', 2, '1d', 110.0, 'ml+p', 0.58, None),     # lay ban moi nhat (created 2)
                ('BTCUSDT', 2, '1w', 110.0, 'base', 0.52, None), ('SOLUSDT', 2, '1w', 50.0, 'ml+p', 0.4, None),
                ('ETHUSDT', 2, '1d', 20.0, 'ml', 0.5, None), ('ETHUSDT', 0, '1d', 19.0, 'ml', 0.5, 19.5)]               # 1 dong da cham
        for s, ct, h, g, m, p, a in dong:
            c.execute('INSERT INTO forecasts (symbol, created_ts, horizon, target_ts, price_now, q05, q15, q50, q85, q95, p_up, model, actual, hit70, hit90, up_correct)'
                      ' VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (s, ct, h, bay_gio, g, g * .9, g * .95, g, g * 1.05, g * 1.1, p, m, a, 1 if a else None, 1 if a else None, 0 if a else None))
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL)')
        goc_t = 1795000000000 // 86400000 * 86400000
        for h in range(72):                                                                   # 3 ngay nen 1 gio
            c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,0,?,?,?)", (goc_t + h * 3600000, 100 + h + 1, 100 + h - 1, 100 + h))
        c.commit(); c.close()
        with open(os.path.join(C.GOC, 'data', 'universe.json'), 'w', encoding='utf-8') as f:
            json.dump({'coins': [{'symbol': 'BTCUSDT', 'name': 'Bitcoin', 'rank': 1}, {'symbol': 'SOLUSDT', 'name': 'Solana', 'rank': 5}]}, f)
        with open(os.path.join(C.GOC, 'config.yaml'), 'w', encoding='utf-8') as f:
            f.write('watchlist: [ETHUSDT, SOLUSDT]\n')
        d = C.du_bao({})
        self.assertTrue(d['co'])
        self.assertEqual([w['symbol'] for w in d['watch']], ['BTCUSDT', 'ETHUSDT', 'SOLUSDT'])   # BTC luon dau
        btc = d['watch'][0]
        self.assertEqual(btc['gia'], 110.0)
        self.assertEqual([k['hz'] for k in btc['khung']], ['1d', '1w'])
        self.assertTrue(btc['khung'][1]['nen'])                                                  # model base -> vung nen
        self.assertEqual([t['symbol'] for t in d['top']], ['BTCUSDT', 'SOLUSDT', 'ETHUSDT'])     # theo hang von hoa, chua co hang cuoi
        self.assertAlmostEqual(d['top'][0]['bien_1d'], 5.0)
        self.assertIsNone(d['top'][0]['tang_1w'])                                                # 1w cua BTC khong co ky nang -> khong hien
        self.assertIsNone(d['top'][1]['tang_1w'])                                                # 20/11: chua kiem dinh lui -> an xac suat
        self.assertIsNone(btc['khung'][0]['xs_dat'])
        os.makedirs(os.path.join(C.GOC, 'reports'), exist_ok=True)
        with open(os.path.join(C.GOC, 'reports', 'kiem_dinh_lui.json'), 'w', encoding='utf-8') as f:
            json.dump({'ket_qua': {'SOLUSDT': {'1w': {'xs_tang': {'dat': True}}}, 'BTCUSDT': {'1d': {'xs_tang': {'dat': False}}}}}, f)
        d = C.du_bao({})
        self.assertEqual(d['top'][1]['tang_1w'], 0.4)                                             # dat kiem dinh -> hien
        k = d['watch'][0]['khung'][0]
        self.assertEqual((k['hz'], k['xs_dat'], k['hien_xs']), ('1d', False, False))
        self.assertEqual(d['diem']['1d']['n'], 1)
        self.assertEqual([p[1] for p in d['lich_su']['BTCUSDT']], [123.0, 147.0, 171.0])     # gia dong cua cuoi moi ngay
        db = C._mo_db()
        try:
            g = C._gia_gio(db, 'BTCUSDT', 5)
        finally:
            db.close()
        self.assertEqual([p[3] for p in g], [167.0, 168.0, 169.0, 170.0, 171.0])
        self.assertEqual(g[-1][1:3], [172.0, 170.0])

    def test_do_trung(self):
        import sqlite3
        self.assertEqual(C.do_trung({}), dict(co=False))
        os.makedirs(os.path.join(C.GOC, 'data'))
        c = sqlite3.connect(os.path.join(C.GOC, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL,'
                  ' q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, actual REAL)')
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL)')
        D, H = 86400000, 3600000
        t = 1795000000000 // D * D
        for ct, h, tg, p, a in ((t, '1h', t + H, 0.6, 104.0),           # da cham (actual): trong 70%, dung huong
                                (t, '1d', t + D, 0.6, None),            # tu cham bang nen gio: 108 -> ngoai 70%, trong 90%, dung huong
                                (t + D, '1h', t + D + H, 0.4, None),    # tu cham: 120 -> ngoai 90%, sai huong (du tang)
                                (t + D, '1w', t + 8 * D, 0.5, None)):   # chua den han
            c.execute('INSERT INTO forecasts VALUES (?,?,?,?,100,90,95,100,105,110,?,?)', ('BTCUSDT', ct, h, tg, p, a))
        for ot, cl in ((t + D - H, 108.0), (t + D, 120.0)):
            c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,0,0,0,?)", (ot, cl))
        c.commit(); c.close()
        d = C.do_trung({})
        self.assertTrue(d['co'])
        self.assertEqual(d['cho'], {'1w': 1})
        self.assertEqual((d['tong']['1h']['n'], d['tong']['1h']['hit70'], d['tong']['1h']['hit90'], d['tong']['1h']['huong']), (2, 0.5, 0.5, 0.5))
        self.assertEqual((d['tong']['1d']['hit70'], d['tong']['1d']['hit90']), (0, 1))
        self.assertEqual([p[0] for p in d['ngay']['1h']], [t, t + D])
        self.assertEqual(d['so_lan'], 2)
        tc = d['theo_coin']['BTCUSDT']['1h']
        self.assertEqual((tc['n'], tc['hit70'], tc['hit90']), (2, 0.5, 0.5))
        self.assertEqual(tc['n30'], 2)                                                     # den han trong 30 ngay gan nhat

    def _kd(self, mau='xanh'):
        import json
        os.makedirs(os.path.join(C.GOC, 'reports'), exist_ok=True)
        k = dict(n=300, chon=dict(n=300, hit70=0.71, hit90=0.9), nen=dict(n=300, hit70=0.7, hit90=0.89), mau=mau, nhan_xet='x',
                 xs_tang=dict(n=300, dat=False), thang=[], giai_doan={})
        with open(os.path.join(C.GOC, 'reports', 'kiem_dinh_lui.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(tao_luc=1, cau_hinh=dict(ngay=365), ket_qua={'BTCUSDT': {'1d': k, '1w': dict(k, mau='do')}, 'ETHUSDT': {'1h': k}}), f)

    def test_suc_khoe(self):
        import sqlite3
        self.assertFalse(C.suc_khoe({})['co'])                                            # chua kiem dinh, chua du bao
        self._kd()
        d = C.suc_khoe({})
        self.assertTrue(d['co'])
        self.assertEqual(d['coin'], ['BTCUSDT', 'ETHUSDT'])
        self.assertEqual((d['o']['BTCUSDT']['1d']['mau'], d['o']['BTCUSDT']['1w']['mau']), ('xanh', 'do'))
        self.assertEqual(d['canh_bao'], [])
        # do trung thuc te 30 ngay tut -> do, co canh bao de xuat huan luyen lai
        os.makedirs(os.path.join(C.GOC, 'data'))
        c = sqlite3.connect(os.path.join(C.GOC, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL,'
                  ' q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, actual REAL)')
        c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL)')
        H = 3600000
        t = 1795000000000 // H * H
        c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,0,0,0,100)", (t + 40 * H,))
        for i in range(30):                                                                 # 30 du bao 1d: 20 ngoai vung 90%
            c.execute('INSERT INTO forecasts VALUES (?,?,?,?,100,90,95,100,105,110,0.5,?)', ('BTCUSDT', t + i * H, '1d', t + i * H + 24 * H, 120.0 if i < 20 else 100.0))
        c.commit(); c.close()
        d = C.suc_khoe({})
        o = d['o']['BTCUSDT']['1d']
        self.assertEqual((o['mau_kd'], o['mau_tt'], o['mau']), ('xanh', 'do', 'do'))
        self.assertEqual(o['tt']['n30'], 30)
        self.assertEqual(len(d['canh_bao']), 1)
        self.assertIn('huấn luyện lại', d['canh_bao'][0])
        self.assertEqual(C.danh_gia_thuc_te(dict(n30=5, hit70_30=0, hit90_30=0)), ('xam', ''))
        self.assertEqual(C.danh_gia_thuc_te(dict(n30=50, hit70_30=0.7, hit90_30=0.9))[0], 'xanh')
        self.assertEqual(C.danh_gia_thuc_te(dict(n30=50, hit70_30=0.6, hit90_30=0.9))[0], 'vang')

    def test_lenh_kiem_dinh_lui(self):
        with self.assertRaises(RuntimeError):
            C.kiem_dinh_lui({})                                                            # chua co .venv
        self.assertIn('kiem_dinh_lui', C.TRANG['post'])
        self.assertIn('kiem_dinh_lui', C.TRANG['quyen'])
        self.assertIn('suc_khoe', C.TRANG['get'])
        self.assertIn('cnSK()', C.TRANG['khoi_dong'])
        self.assertTrue(os.path.isfile(os.path.join(self.goc_cu, 'lavita_kiem_dinh_lui.py')))
        with open(os.path.join(C.GOC, 'lavita_kiem_dinh_lui.py'), 'w') as f:
            f.write('import sys\nprint("kdl", sys.argv[1:])\n')
        py_cu, C._py = C._py, lambda: sys.executable
        try:
            with self.assertRaises(ValueError):
                C.kiem_dinh_lui({'chi_coin': 'ETH; del'})
            C.kiem_dinh_lui({'chi_coin': 'ethusdt'})
            for _ in range(100):
                if not C._dang_chay():
                    break
                time.sleep(0.1)
            v = C.tom_tat({})['viec']
            self.assertEqual(v['ma_thoat'], 0)
            self.assertIn("kdl ['--coin', 'ETHUSDT']", '\n'.join(v['dong']))
        finally:
            C._py = py_cu

    def test_theo_doi(self):
        import sqlite3
        with open(os.path.join(C.GOC, 'config.yaml'), 'w', encoding='utf-8') as f:
            f.write('# cau hinh\nwatchlist: [BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT]\nuniverse_size: 50\n')
        os.makedirs(os.path.join(C.GOC, 'data'))
        c = sqlite3.connect(os.path.join(C.GOC, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE forecasts (symbol TEXT)')
        c.execute("INSERT INTO forecasts VALUES ('XRPUSDT')")
        c.commit(); c.close()
        r = C.theo_doi({'symbol': 'xrp', 'them': 1})                                          # da co du bao -> khong chay viec
        self.assertEqual(r['theo_doi'], ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT'])
        self.assertNotIn('huấn luyện', r['thong_bao'])
        self.assertEqual(C._watchlist()[-1], 'XRPUSDT')
        C.theo_doi({'symbol': 'ETHUSDT', 'them': 0})
        with open(os.path.join(C.GOC, 'config.yaml'), encoding='utf-8') as f:
            t = f.read()
        self.assertIn('watchlist: [BTCUSDT, SOLUSDT, BNBUSDT, XRPUSDT]\n', t)
        self.assertIn('# cau hinh\n', t)                                                        # giu phan khac
        self.assertIn('universe_size: 50', t)
        with self.assertRaises(ValueError):
            C.theo_doi({'symbol': 'BTC', 'them': 0})                                          # BTC luon giu
        with self.assertRaises(ValueError):
            C.theo_doi({'symbol': 'XRP; del', 'them': 1})
        with self.assertRaises(RuntimeError):
            C.theo_doi({'symbol': 'DOGE', 'them': 1})                                         # chua co du bao, chua cai .venv -> bao
        self.assertNotIn('DOGEUSDT', C.ds_coin({})['theo_doi'])                                # loi -> khong ghi config

    def test_lich(self):
        goi = []
        cu_s, cu_py = C._schtasks, C._py
        C._py = lambda: sys.executable
        open(os.path.join(C.GOC, 'lavita_cap_nhat.bat'), 'w').close()
        try:
            C._schtasks = lambda *a: (goi.append(a), (1, '', 'ERROR: not found'))[1]
            self.assertFalse(C.lich_xem({})['co'])
            with self.assertRaises(ValueError):
                C.lich_bat({'che_do': 'phut'})
            with self.assertRaises(RuntimeError):
                C.lich_bat({'che_do': 'gio'})                                                   # schtasks loi -> bao loi
            C._schtasks = lambda *a: (goi.append(a), (0, 'OK', ''))[1]
            C.lich_bat({'che_do': 'ngay'})
            a = goi[-1]
            self.assertEqual(a[:3], ('/Create', '/TN', C.TEN_LICH))
            self.assertIn('lavita_cap_nhat.bat', a[4])
            self.assertEqual(a[5:9], ('/SC', 'DAILY', '/ST', '07:05'))
            C._schtasks = lambda *a: (0, '"MAY","\\LAVITA_DU_BAO_COIN","20/11/2026 10:05:00","Ready","Interactive only","20/11/2026 09:05:00","0","PC","X.bat"', '')
            x = C.lich_xem({})
            self.assertTrue(x['co'])
            self.assertEqual((x['trang_thai'], x['lan_toi'], x['ket_qua']), ('Ready', '20/11/2026 10:05:00', '0'))
            def qua_gio(*a):                                                                # may qua tai: schtasks qua 30 giay
                raise C.subprocess.TimeoutExpired('schtasks', 30)
            C._schtasks = qua_gio
            y = C.lich_xem({})                                                              # khong nem loi (truoc day -> HTTP 400), tra lan doc gan nhat
            self.assertTrue(y['chua_doc_duoc'] and y['co'])
            self.assertEqual(y['trang_thai'], 'Ready')
            self.assertIn('nhat_ky', y)
        finally:
            C._schtasks, C._py = cu_s, cu_py
        self.assertTrue(os.path.isfile(os.path.join(self.goc_cu, 'lavita_cap_nhat.py')))

    def test_btc_hoi(self):
        C._HOI.update(luc=0, kq=None)
        self.assertFalse(C.btc_hoi({})['co'])                                                # chua cai .venv
        self.assertTrue(os.path.isfile(os.path.join(self.goc_cu, 'lavita_btc_hoi.py')))
        os.makedirs(os.path.join(C.GOC, 'data'))
        open(os.path.join(C.GOC, 'data', 'btc.sqlite'), 'w').close()
        with open(os.path.join(C.GOC, 'lavita_btc_hoi.py'), 'w', encoding='utf-8') as f:
            f.write('import json, sys\nif len(sys.argv) > 9: sys.exit(2)\nprint("canh bao")\nprint(json.dumps({"tin_hieu": None, "ds": [{"symbol": "ETHUSDT"}]}))\n')
        py_cu, C._py = C._py, lambda: sys.executable
        try:
            d = C.btc_hoi({})
            self.assertTrue(d['co'])
            self.assertEqual(d['ds'][0]['symbol'], 'ETHUSDT')                               # lay dong JSON cuoi
            with open(os.path.join(C.GOC, 'lavita_btc_hoi.py'), 'w', encoding='utf-8') as f:
                f.write('import sys\nsys.stderr.write("RuntimeError: Can >= 1000 gio\\n")\nsys.exit(1)\n')
            self.assertIs(C.btc_hoi({}), d)                                                   # nho 10 phut
            loi = C.btc_hoi({'lam_moi': '1'})
            self.assertFalse(loi['co'])
            self.assertIn('1000 gio', loi['ly_do'])
        finally:
            C._py = py_cu
            C._HOI.update(luc=0, kq=None)

    def test_chan_lenh_la_va_chua_cai(self):
        with self.assertRaises(RuntimeError):
            C.chay({'ma': 'forecast'})                                                    # chua co .venv
        py_cu, C._py = C._py, lambda: sys.executable
        try:
            with self.assertRaises(ValueError):
                C.chay({'ma': 'daemon'})
            with self.assertRaises(ValueError):
                C.chay({'ma': 'rs', 'chi_coin': 'ETH; del *'})
            C.chay({'ma': 'rs', 'chi_coin': 'ethusdt, solusdt'})
            with self.assertRaises(RuntimeError):
                C.chay({'ma': 'rs'})                                                      # 1 lenh 1 luc
            for _ in range(100):
                if not C._dang_chay():
                    break
                time.sleep(0.1)
            v = C.tom_tat({})['viec']
            self.assertEqual(v['ma_thoat'], 0)
            self.assertIn("chay ['rs', '--only', 'ETHUSDT,SOLUSDT']", '\n'.join(v['dong']))
        finally:
            C._py = py_cu

    def test_telegram_credential_manager(self):
        import json
        TK = '9065123456:AAEbcdefghijklmnopqrstuvwxyzeovk'
        self.assertFalse(C.tom_tat({})['tg']['da_luu'])
        with self.assertRaises(ValueError) as cm:
            C.tg_luu({'token': 'sai dang ' + TK[-6:], 'chat_id': '123'})
        self.assertNotIn(TK[-6:], str(cm.exception))                                     # loi khong lap lai token
        with self.assertRaises(ValueError):
            C.tg_luu({'token': TK, 'chat_id': 'abc'})
        d = {'token': ' ' + TK + ' ', 'chat_id': '-1001234567'}
        r = C.tg_luu(d)
        self.assertNotIn('token', d)                                                     # khong con trong du lieu yeu cau
        self.assertNotIn(TK, json.dumps(r, ensure_ascii=False))
        self.assertIn('9065…eovk', r['thong_bao'])
        self.assertEqual(C.BM._KHO.d[C.BM.TARGET], ('-1001234567', TK.encode()))
        t = C.tom_tat({})
        self.assertNotIn(TK, json.dumps(t, ensure_ascii=False))
        self.assertEqual((t['tg']['da_luu'], t['tg']['che'], t['tg']['chat_id']), (True, '9065…eovk', '-1001234567'))
        with self.assertRaises(RuntimeError):
            C.tg_thu({})                                                                  # chua co .venv
        py_cu, C._py = C._py, lambda: sys.executable
        try:
            C.tg_thu({})
            for _ in range(100):
                if not C._dang_chay():
                    break
                time.sleep(0.1)
            v = C.tom_tat({})['viec']
            self.assertEqual(v['ma_thoat'], 0)
            self.assertIn("lavita_run.py testtg", '\n'.join(v['dong']))
            self.assertIn("chay ['testtg']", '\n'.join(v['dong']))
        finally:
            C._py = py_cu
        self.assertIn('Đã xóa', C.tg_xoa({})['thong_bao'])
        self.assertFalse(C.tom_tat({})['tg']['da_luu'])
        self.assertIn('Chưa có', C.tg_xoa({})['thong_bao'])
        py_cu, C._py = C._py, lambda: sys.executable
        try:
            with self.assertRaises(RuntimeError):
                C.tg_thu({})                                                              # chua luu token
        finally:
            C._py = py_cu
        for k in ('tg_luu', 'tg_xoa', 'tg_thu'):
            self.assertIn(k, C.TRANG['post'])
            self.assertEqual(C.TRANG['quyen'][k], ('SO_HOA', 'GHI'))
        self.assertIn('type="password"', C.TRANG['html'])


if __name__ == '__main__':
    unittest.main()
