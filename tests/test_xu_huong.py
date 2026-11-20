# -*- coding: utf-8 -*-
"""P1 - the 'Xu huong & vung gia' + ma tran top 50 (giao_dien/xu_huong.py, khong can pandas)
va tu kiem module xu huong (run.py trendselftest, can .venv hoac bien LAVITA_COIN_PY)."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import xu_huong as XH       # noqa: E402

H = 3600000
T0 = 1795000000000


def _h(state, score, hi=110.0, lo=90.0, parts=(1, 1, 1)):
    return dict(state=state, prev_state=state, score=score, parts=list(parts), close=100.0, ma=95.0, swing_hi=hi, swing_lo=lo,
                **{'break': 0}, div=0, overext=0, mom=0.05, mom_dz=0.01, time=T0)


def _kc(kl_tang='khong', kl_giam='khong'):
    def mau(N):
        return dict(N=N, n=500, nen_tang=0.5, nen_tb=0.0,
                    tang=dict(n=200, ty_le_tang=0.55, loi_tb=0.001, chenh=0.05, ci=[0.01, 0.09], nua=[0.04, 0.06], ket_luan=kl_tang),
                    giam=dict(n=150, ty_le_tang=0.47, loi_tb=-0.001, chenh=-0.03, ci=[-0.06, 0.01], nua=[-0.02, -0.04], ket_luan=kl_giam),
                    ngang=dict(n=150, ty_le_tang=0.5, loi_tb=0.0))
    return dict(N1=mau(1), Ne=mau(6))


class TheXuHuong(unittest.TestCase):
    def setUp(self):
        self.g = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.g, 'reports'))
        os.makedirs(os.path.join(self.g, 'data'))
        XH.gan(goc=self.g, watchlist=lambda: ['BTCUSDT', 'ETHUSDT'])
        ht = dict(tao_luc=T0, du_lieu_den=T0, coin={
            'BTCUSDT': {k: _h(1, 3) for k in XH.KHUNG},
            'ETHUSDT': dict({k: _h(1, 2) for k in XH.KHUNG}, **{'1d': _h(-1, -2, parts=(-1, -1, 0))}),
            'SOLUSDT': {'4h': _h(-1, -3, parts=(-1, -1, -1)), '1d': _h(-1, -2), '1w': _h(-1, -2), '1h': _h(0, 0, parts=(1, -1, 0))}})
        kc = dict(tao_luc=T0, tieu_chi='tieu chi', khung=[dict(key=k, ten=XH.TEN[k], eval=6) for k in XH.KHUNG],
                  ket_qua={'BTCUSDT': {'1h': _kc('nguoc_giam', 'nguoc_tang'), '4h': _kc('tang'), '1d': _kc()}},
                  tong_hop={'1h': dict(N1=dict(so_coin=1, tang_dat=0, giam_dat=0, nguoc=2), Ne=dict(so_coin=1, nguoc=0)),
                            '4h': dict(N1=dict(so_coin=1, tang_dat=1, giam_dat=0, nguoc=0), Ne=dict(so_coin=1)),
                            '1d': dict(N1=dict(so_coin=1), Ne=dict(so_coin=1))})
        kd = dict(ket_qua={'BTCUSDT': {'1d': dict(chon=dict(n=365, hit70=0.71, hit90=0.9))}})
        for ten, obj in (('xu_huong_hien_tai.json', ht), ('xu_huong.json', kc), ('kiem_dinh_lui.json', kd)):
            with open(os.path.join(self.g, 'reports', ten), 'w', encoding='utf-8') as f:
                json.dump(obj, f)
        c = sqlite3.connect(os.path.join(self.g, 'data', 'btc.sqlite'))
        c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL,'
                  ' q50 REAL, q85 REAL, q95 REAL, p_up REAL, model TEXT, actual REAL, hit70 INTEGER, hit90 INTEGER)')
        c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,'1d',?,100,80,90,100,110,120,0.5,'ml',NULL,NULL,NULL)", (T0, T0 + 24 * H))
        c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,'1d',?,99,1,2,3,4,5,0.5,'ml',NULL,NULL,NULL)", (T0 - H, T0 + 23 * H))   # cu hon - bo
        c.commit(); c.close()

    def tearDown(self):
        XH.gan(goc=GOC)
        shutil.rmtree(self.g, ignore_errors=True)

    def test_dong_btc(self):
        d = XH.xu_huong({})
        self.assertEqual(d['coin'], 'BTCUSDT')
        r = {x['khung']: x for x in d['dong']}
        self.assertEqual(list(r), XH.KHUNG)
        x = r['1d']
        self.assertEqual(x['xu_huong'], 'TĂNG')
        self.assertEqual(x['vung']['q15'], 90)                        # du bao moi nhat
        self.assertIn('71%', x['do_dung']['chu'])
        self.assertIn('Gãy cấu trúc tăng nếu nến ngày đóng dưới 90', x['moc']['chu'])
        self.assertEqual(x['kiem_chung']['ma'], 'khong')
        self.assertIn('chưa có giá trị dự báo', x['cau'])
        self.assertEqual(r['4h']['kiem_chung']['ma'], 'co')
        self.assertIn('nghiêng tăng', r['4h']['kiem_chung']['chu'])
        self.assertEqual(r['1h']['kiem_chung']['ma'], 'nguoc')
        self.assertEqual(r['8h']['kiem_chung']['ma'], 'chua')

    def test_ket_luan_giam_ngang(self):
        k = _kc(kl_giam='giam')
        self.assertEqual(XH.ket_luan(-1, k, '1d', 7)['ma'], 'co')
        self.assertIn('nghiêng giảm', XH.ket_luan(-1, k, '1d', 7)['chu'])
        self.assertEqual(XH.ket_luan(0, k, '1d', 7)['ma'], 'mo_ta')
        self.assertEqual(XH.ket_luan(1, _kc('it_mau'), '1d', 7)['ma'], 'it')

    def test_ma_tran_dong_thuan(self):
        m = {x['symbol']: x for x in XH.xu_huong({})['ma_tran']}
        self.assertEqual(m['BTCUSDT']['dong_thuan'], 1)
        self.assertEqual(m['ETHUSDT']['dong_thuan'], 0)                # 1 ngay GIAM
        self.assertEqual(m['SOLUSDT']['dong_thuan'], -1)
        self.assertTrue(m['BTCUSDT']['theo_doi'] and not m['SOLUSDT']['theo_doi'])
        self.assertEqual(m['SOLUSDT']['khung']['4h'], [-1, -3])

    def test_coin_ngoai_watchlist(self):
        d = XH.xu_huong({'coin': 'solusdt'})
        self.assertEqual(d['coin'], 'SOLUSDT')
        self.assertIn('SOLUSDT', d['ds_coin'])
        self.assertEqual(XH.xu_huong({'coin': 'XXXUSDT'})['coin'], 'BTCUSDT')

    def test_tong_ket(self):
        t = {x['khung']: x for x in XH.xu_huong({})['tong_ket']}
        self.assertEqual(t['1h']['ma'], 'nguoc')
        self.assertEqual(t['4h']['ma'], 'co')
        self.assertEqual(t['1d']['ma'], 'khong')

    def test_khong_du_lieu(self):
        for f in os.listdir(os.path.join(self.g, 'reports')):
            os.remove(os.path.join(self.g, 'reports', f))
        d = XH.xu_huong({})
        self.assertFalse(d['co'])
        self.assertEqual(d['tong_ket'], [])

    def test_gia(self):
        self.assertEqual(XH.gia(91234.4), '91.234')
        self.assertEqual(XH.gia(3215.43), '3.215,4')
        self.assertEqual(XH.gia(0.45213), '0,4521')
        self.assertEqual(XH.pt(0.0123, True), '+1,2%')


class GhepTrang(unittest.TestCase):
    def test_ghep(self):
        """P4: trang Xu huong cam vao khung qua TRANG (ma 'xu-huong'); trang coin khong ghep lai (JS khong nap 2 lan)."""
        import khung as K
        import trang_coin as C
        self.assertNotIn('xu_huong', C.TRANG['get'])
        self.assertNotIn('id="xhThe"', C.TRANG['html'])
        K.chuan_bi()
        self.assertEqual(set(K._tim('xu-huong')['post']), {'xu_huong_chay'})
        self.assertEqual(K.HTML.count('id="xhThe"'), 1)
        self.assertEqual(K.HTML.count("const XH_MA="), 1)
        self.assertIn('KHI_MO["xu-huong"]=()=>{xhTai()}', K.HTML)
        for k in ('Xu hướng', 'Mốc gãy', 'Kiểm chứng xu hướng', 'Độ đúng đã đo', 'Đồng thuận'):
            self.assertIn("['%s'," % k, C.TRANG['js'])                  # thuat ngu trong CN_YN

    def test_nut_chay(self):
        goi = []
        XH.gan(bat_dau=lambda ten, b: goi.append((ten, b)) or dict(thong_bao='ok'), py=lambda: 'py.exe', can_venv=lambda: None)
        try:
            XH.xu_huong_chay({'chi_hien_tai': 1})
            XH.xu_huong_chay({})
        finally:
            import trang_coin as C
            XH.gan(bat_dau=C._bat_dau, py=C._py, can_venv=C._can_venv)
        self.assertEqual(goi[0][1], [['py.exe', 'lavita_xu_huong.py', '--hien-tai']])
        self.assertEqual(goi[1][1], [['py.exe', 'lavita_xu_huong.py']])

    def test_hop_dong_trang_p4(self):
        T = XH.TRANG
        self.assertEqual(T['ma'], 'xu-huong')
        self.assertIn('id="p-xu-huong"', T['html'])
        self.assertTrue(T['js'].startswith("const XH_MA='xu-huong';"))
        self.assertIn('xu_huong', T['get'])
        self.assertIn('xu_huong_chay', T['post'])
        self.assertIsInstance(XH.bao_cao_tuan_html(), str)

    def test_moc_lich(self):
        with open(os.path.join(GOC, 'lavita_cap_nhat.py'), encoding='utf-8') as f:
            self.assertIn("__import__('lavita_xu_huong').moi_gio(", f.read())


def _py():
    for p in (os.environ.get('LAVITA_COIN_PY', ''), os.path.join(GOC, '.venv', 'Scripts', 'python.exe')):
        if p and os.path.isfile(p):
            return p
    return None


class TuKiemXuHuong(unittest.TestCase):
    def test_trendselftest(self):
        py = _py()
        if not py:
            self.skipTest('chua co .venv (hoac bien LAVITA_COIN_PY)')
        r = subprocess.run([py, 'run.py', 'trendselftest'], cwd=GOC, capture_output=True, timeout=900, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra[-3000:] + r.stderr.decode('utf-8', 'replace')[-3000:])
        self.assertIn('TRENDSELFTEST ĐẠT', ra)
        self.assertIn('6 khung mới', ra)


if __name__ == '__main__':
    unittest.main()
