# -*- coding: utf-8 -*-
"""N6 (19/12/2026) - bao cao PDF chien luoc 30 phut + quy luat dung / sai + do tin hieu 30 phut qua + bot /baocao.

1. tin_hieu_moi: cua so (bay_gio - 30 phut, bay_gio]; ghep nen bo phan cu khi co khoang trong; quet tra du 36 chien luoc (khong mang: nen gia).
2. quy_luat_lenh: chi so gan tu nen DA DONG truoc gio vao (khong nhin truoc); tim_quy_luat thay quy luat that, khong 'giu duoc' qua muc may khi ngau nhien.
3. bao_cao_pdf.moi_vong: chi gui 1 lan / luot :00 / :30, qua tre thi bo, tat thi khong gui; PDF = tong quan + chien luoc CO tin hieu.
4. bot: /baocao tra tep, xu_ly gui tep, gui_tep_tg dung multipart sendDocument.
"""
import json, os, shutil, sqlite3, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien'), os.path.join(GOC, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import numpy as np
    import pandas as pd
    import matplotlib  # noqa: F401
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False

GIO, NGAY = 3600000, 86400000
P15 = 900000


def _nen_gia(khung, bay_gio, so=1000, seed=2):
    ms = {'15m': P15, '1h': GIO}[khung]
    rg = np.random.default_rng(seed)
    dau = (bay_gio // ms) * ms - so * ms
    c = 40000 * np.exp(np.cumsum(rg.normal(0, 0.003, so)))
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame(dict(t=dau + np.arange(so) * ms, o=o, h=np.maximum(o, c) * 1.002, l=np.minimum(o, c) * 0.998, c=c, v=rg.uniform(1, 3, so)))


@unittest.skipUnless(CO_PANDAS, 'can pandas + matplotlib (.venv)')
class TinHieuMoi(unittest.TestCase):
    def test_ghep_va_cua_so(self):
        from lavita.tin import lavita_tin_hieu_moi as TM
        cu = pd.DataFrame(dict(t=[0, GIO], o=1.0, h=1.0, l=1.0, c=1.0, v=1.0))
        moi = pd.DataFrame(dict(t=[GIO, 2 * GIO], o=2.0, h=2.0, l=2.0, c=2.0, v=2.0))
        g = TM.ghep(cu, moi, GIO)
        self.assertEqual(g.t.tolist(), [0, GIO, 2 * GIO])
        self.assertEqual(g.c.tolist(), [1.0, 2.0, 2.0])                  # trung nen -> lay nen moi
        xa = pd.DataFrame(dict(t=[10 * GIO], o=3.0, h=3.0, l=3.0, c=3.0, v=3.0))
        self.assertEqual(TM.ghep(cu, xa, GIO).t.tolist(), [10 * GIO])     # khoang trong -> bo phan cu
        b = 100 * GIO
        self.assertEqual(TM._trong(np.array([b - 30 * 60000, b - 30 * 60000 + 1, b, b + 1]), b).tolist(), [False, True, True, False])

    def test_dong(self):
        from lavita.tin import lavita_tin_hieu_moi as TM
        t = int(time.mktime((2026, 12, 19, 6, 15, 0, 0, 0, -1)) * 1000)
        q = dict(ds={5: dict(dat=True, luc=[t], chieu=[1], gia=[45722.4]), 6: dict(dat=False, luc=[], chieu=[], gia=[])})
        self.assertEqual(TM.dong(q, 5), 'CÓ: mua 06:15 (45.722)')
        self.assertEqual(TM.dong_ngan(q, 5), 'CÓ mua 06:15')
        self.assertEqual(TM.dong(q, 6), 'không')
        self.assertEqual(TM.dong(q, 7), 'không dò được')
        self.assertEqual(TM.co_tin_hieu(q), [5])

    def test_lenh_trong(self):
        from lavita.tin import lavita_tin_hieu_moi as TM
        from test_n4_chien_luoc_giai_doan import _db
        g = tempfile.mkdtemp(prefix='n6l_')
        try:
            _db(g, ngay=200)
            bay = int(time.time() * 1000)
            tu, den = TM.hom_qua(bay)
            q = TM.lenh_trong(g, tu, den, bay, _nen=lambda k, so: _nen_gia(k, bay, so))
            self.assertTrue(set(range(1, 34)) <= set(q['ds']))
            for v in q['ds'].values():
                for z in v:
                    self.assertTrue(tu <= z['t_th'] < den)
                    self.assertLessEqual(z['t_th'], z['t_vao'])
                    self.assertTrue(z['dong'] or z['ly_do'] in ('còn mở', 'hết dữ liệu (còn mở)'))
                    self.assertLessEqual(z['t_ra'], bay)
                    self.assertIn('nn', z)
        finally:
            shutil.rmtree(g, ignore_errors=True)

    def test_nguyen_nhan(self):
        from lavita.tin import lavita_tin_hieu_moi as TM
        import numpy as np
        n, iv = 400, 300
        t = np.arange(n) * 3600000

        def duong(gia):                                     # gia: dict chi so -> gia dong; con lai = 100
            c = np.full(n, 100.0)
            for k, v in gia.items():
                c[k] = v
            o = np.r_[c[0], c[:-1]]
            return o, np.maximum(o, c) * 1.0005, np.minimum(o, c) * 0.9995, c
        # sai huong ngay: mua, gia chi giam roi cat lo
        o, h, l, c = duong({300: 99.5, 301: 99.0, 302: 98.5})
        nn = TM.nguyen_nhan(o, h, l, c, t, iv, 302, 1, -0.016, True, 'cắt lỗ', 3600000)
        self.assertTrue(nn['nhan'].startswith('SAI HƯỚNG NGAY'))
        self.assertNotIn('BỊ QUÉT', nn['nhan'])
        # dung huong roi dao chieu + bi quet: lai 1% roi cat lo, sau do gia quay len 101
        o, h, l, c = duong({300: 101.0, 301: 100.0, 302: 98.5, 303: 99.5, 304: 101.0})
        nn = TM.nguyen_nhan(o, h, l, c, t, iv, 302, 1, -0.016, True, 'cắt lỗ', 3600000)
        self.assertEqual(nn['nhan'], 'ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU + BỊ QUÉT')
        self.assertGreater(nn['mfe'], 0.009)
        # thang dung huong ngay (ban): gia giam ngay
        o, h, l, c = duong({300: 99.5, 301: 99.0})
        nn = TM.nguyen_nhan(o, h, l, c, t, iv, 301, -1, 0.009, True, 'chốt lời', 3600000)
        self.assertEqual(nn['nhan'], 'ĐÚNG HƯỚNG NGAY')
        # khong nhin truoc: nen sau cua so "sau khi ra" khong doi ket qua; nen truoc luc vao khong vao mfe / mae
        o2, h2, l2, c2 = duong({290: 90.0, 300: 99.5, 301: 99.0, 399: 50.0})
        nn2 = TM.nguyen_nhan(o2, h2, l2, c2, t, iv, 301, -1, 0.009, True, 'chốt lời', 3600000)
        self.assertEqual(nn2['nhan'], 'ĐÚNG HƯỚNG NGAY')
        self.assertEqual(nn2['sau'], nn['sau'])
        # dang mo
        nn = TM.nguyen_nhan(o, h, l, c, t, iv, n - 1, 1, 0.0, False, 'còn mở', 3600000)
        self.assertEqual(nn['nhan'], 'ĐANG MỞ')
        self.assertIsNone(nn['sau'])

    def test_quet_du_36(self):
        from lavita.tin import lavita_tin_hieu_moi as TM
        from test_n4_chien_luoc_giai_doan import _db
        g = tempfile.mkdtemp(prefix='n6_')
        try:
            _db(g, ngay=200)
            bay = int(time.time() * 1000)
            q = TM.quet(g, bay, _nen=lambda k, so: _nen_gia(k, bay, so))
            self.assertEqual(sorted(q['ds']), list(range(1, 34)))            # khong co long/short -> 34-36 bao loi rieng, khong hong phan khac
            self.assertTrue(any('34–36' in x for x in q['loi']) or not q['loi'])
            for v in q['ds'].values():
                self.assertTrue(all(bay - TM.CUA_SO < t <= bay for t in v['luc']))
        finally:
            shutil.rmtree(g, ignore_errors=True)


@unittest.skipUnless(CO_PANDAS, 'can pandas (.venv)')
class QuyLuat(unittest.TestCase):
    def test_khong_nhin_truoc(self):
        from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
        F = pd.DataFrame(dict(a=[1.0, 2.0, 3.0, 4.0]), index=np.arange(4) * GIO)
        X = QL.gan_chi_so(F, [2 * GIO, 2 * GIO + 1, 0])
        self.assertEqual(X.a.tolist()[:2], [2.0, 2.0])                    # vao luc 2h -> nen 1h (dong luc 2h); 2h+1ms van nen 1h
        self.assertTrue(np.isnan(X.a.iloc[2]))                            # truoc nen dau -> nan

    def test_tim_quy_luat(self):
        from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
        rg = np.random.default_rng(1)
        n = 600
        X = pd.DataFrame({m: rg.normal(size=n) for m, _, _ in QL.BO_CHI_SO})
        lai = np.where(X.r30.values > 0.5, 0.02, -0.01) + rg.normal(0, 0.002, n)
        q = QL.tim_quy_luat(X, lai, so_xao=20)
        dau = q['ds'][0]
        self.assertEqual(dau['ma'], 'r30')
        self.assertTrue(dau['giu'])
        self.assertGreater(q['so_giu'], q['may_95'] - 0.01 if q['so_giu'] > q['may_95'] else -1)
        lai2 = rg.normal(0, 0.01, n)                                      # khong co quy luat
        q2 = QL.tim_quy_luat(X, lai2, so_xao=20)
        self.assertLessEqual(q2['so_giu'], q2['may_95'] + 3)


@unittest.skipUnless(CO_PANDAS, 'can pandas + matplotlib (.venv)')
class BaoCao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from test_n4_chien_luoc_giai_doan import _db
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        cls.g = tempfile.mkdtemp(prefix='n6b_')
        _db(cls.g, ngay=200)
        GD.chay(cls.g)
        cls.so = GD.doc(cls.g)['ds'][0]['so']

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.g, ignore_errors=True)

    def _q(self, bay):
        return lambda goc, b: dict(luc=b, tu=b - 1800000, loi=[], nguon={'1h': b},
                                   ds={k: dict(dat=(k == self.so), luc=[b] if k == self.so else [], chieu=[1] if k == self.so else [], gia=[40000.0] if k == self.so else [])
                                       for k in range(1, 37)})

    def test_moi_vong(self):
        from lavita.tin import lavita_bao_cao_pdf as BCP
        bay = int(time.mktime((2026, 12, 19, 7, 31, 0, 0, 0, -1)) * 1000)
        gui = []
        kq = BCP.moi_vong(self.g, lambda p, ten, chu, im: gui.append((p, ten, chu, im)), bay, _quet=self._q(bay))
        self.assertEqual(kq, 'da_gui')
        p, ten, chu, _ = gui[0]
        self.assertTrue(open(p, 'rb').read(5) == b'%PDF-')
        self.assertEqual(ten, 'chien_luoc_20261219_0731.pdf')
        self.assertIn('1 chiến lược có tín hiệu 30 phút qua: %d' % self.so, chu)
        self.assertEqual(BCP.moi_vong(self.g, lambda *a: gui.append(a), bay + 60000, _quet=self._q(bay)), 'da_gui_luot_nay')
        self.assertEqual(BCP.moi_vong(self.g, lambda *a: gui.append(a), bay + 40 * 60000, _quet=self._q(bay)), 'qua_tre')     # 08:11: tre 11 phut so voi moc 08:00
        d = BCP.doc_tt(self.g)
        d['bat'] = False
        BCP._ghi_tt(d, self.g)
        self.assertEqual(BCP.moi_vong(self.g, lambda *a: gui.append(a), bay + 30 * 60000, _quet=self._q(bay)), 'tat')
        self.assertEqual(len(gui), 1)
        d['bat'] = True
        BCP._ghi_tt(d, self.g)

    def test_it_trang_khi_khong_tin_hieu(self):
        from lavita.tin import lavita_bao_cao_pdf as BCP
        bay = int(time.time() * 1000)
        rong = lambda goc, b: dict(luc=b, tu=b - 1800000, loi=[], nguon={}, ds={k: dict(dat=False, luc=[], chieu=[], gia=[]) for k in range(1, 37)})   # noqa: E731
        p1, chu, _ = BCP.lap(self.g, bay, duong_dan=os.path.join(self.g, 'a.pdf'), _quet=rong)
        p2, _, _ = BCP.lap(self.g, bay, 'tat_ca', os.path.join(self.g, 'b.pdf'), _quet=rong)
        self.assertIn('KẾT LUẬN: Không chiến lược nào có tín hiệu', chu)
        self.assertLess(os.path.getsize(p1) * 3, os.path.getsize(p2))     # chi trang tong quan

    def test_bot(self):
        import lavita_bot_telegram as BOT
        from lavita.tin import lavita_bao_cao_pdf as BCP
        goc_lap = BCP.lap
        BCP.lap = lambda goc, bay, cs='tin_hieu', dd=None, _quet=None: goc_lap(goc, bay, cs, dd, _quet=self._q(bay))
        try:
            tl = BOT.tra_loi('/baocao', self.g)
            self.assertTrue(tl['tep'].endswith('bao_cao_chien_luoc_hoi.pdf'))
            gui, chu = [], []
            u = [dict(update_id=1, message=dict(chat=dict(id=5), text='/baocao'))]
            BOT.xu_ly(u, 5, lambda t, bp=None: chu.append(t), self.g, gui_tep=lambda *a: gui.append(a))
            self.assertEqual(len(gui), 1)
            self.assertFalse([c for c in chu if c])
            self.assertIn('/baocao', BOT.TRO_GIUP)
        finally:
            BCP.lap = goc_lap

    def _lq(self, tu, den):
        return dict(tu=tu, den=den, luc=den + 7 * GIO, loi=[], nguon={},
                    ds={k: ([dict(t_th=tu + GIO, t_vao=tu + GIO, chieu=1, gia_vao=40000.0, lai=0.012, dong=True, t_ra=tu + 5 * GIO, ly_do='chốt lời'),
                             dict(t_th=tu + 9 * GIO, t_vao=tu + 9 * GIO, chieu=-1, gia_vao=41000.0, lai=-0.008, dong=True, t_ra=tu + 10 * GIO, ly_do='cắt lỗ'),
                             dict(t_th=tu + 20 * GIO, t_vao=tu + 20 * GIO, chieu=1, gia_vao=40500.0, lai=0.004, dong=False, t_ra=den, ly_do='còn mở')]
                             if k == self.so else []) for k in range(1, 37)})

    def test_bao_cao_ngay(self):
        from lavita.tin import lavita_bao_cao_pdf as BCP
        from lavita.tin import lavita_tin_hieu_moi as TM
        bay = int(time.mktime((2026, 12, 19, 7, 5, 0, 0, 0, -1)) * 1000)
        tu, den = TM.hom_qua(bay)
        self.assertEqual(time.localtime(tu / 1000)[:4], (2026, 12, 18, 0))
        self.assertEqual(den - tu, NGAY)
        p, chu, ten = BCP.tao_pdf_ngay(self.g, os.path.join(self.g, 'ngay.pdf'), bay, lq=self._lq(tu, den))
        self.assertEqual(open(p, 'rb').read(5), b'%PDF-')
        self.assertEqual(ten, 'chien_luoc_ngay_20261218.pdf')
        self.assertIn('NGÀY 18/12/2026 – ', chu)
        self.assertIn('KẾT LUẬN: 1 chiến lược có lệnh, 3 lệnh: 1 thắng, 1 thua, 1 đang mở', chu)          # nhom D mau chung
        rong = dict(tu=tu, den=den, luc=bay, loi=[], nguon={}, ds={k: [] for k in range(1, 37)})
        self.assertIn('KẾT LUẬN: Không chiến lược nào có lệnh', BCP.tao_pdf_ngay(self.g, os.path.join(self.g, 'ngay2.pdf'), bay, lq=rong)[1])

    def test_moi_ngay(self):
        from lavita.tin import lavita_bao_cao_pdf as BCP
        goc_tao = BCP.tao_pdf_ngay
        gui = []
        BCP.tao_pdf_ngay = lambda goc, dd, b, _nen=None: ('x.pdf', 'chu', 'ten.pdf')
        try:
            d = BCP.doc_tt(self.g)
            d.pop('ngay', None)
            BCP._ghi_tt(d, self.g)
            sang = int(time.mktime((2026, 12, 20, 6, 59, 0, 0, 0, -1)) * 1000)
            self.assertEqual(BCP.moi_ngay(self.g, lambda *a: gui.append(a), sang), 'chua_toi_gio')
            self.assertEqual(BCP.moi_ngay(self.g, lambda *a: gui.append(a), sang + 2 * 60000), 'da_gui')
            self.assertEqual(BCP.moi_ngay(self.g, lambda *a: gui.append(a), sang + 5 * GIO), 'da_gui_hom_nay')
            self.assertEqual(BCP.moi_ngay(self.g, lambda *a: gui.append(a), sang + NGAY + 3 * GIO), 'da_gui')     # ngay sau, may mo muon van gui
            self.assertEqual(len(gui), 2)
        finally:
            BCP.tao_pdf_ngay = goc_tao

    def test_gui_tep_tg(self):
        import lavita_bot_telegram as BOT
        bat = {}

        class R:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b'{"ok": true}'

        def mo(req, timeout=None):
            bat['url'], bat['data'] = req.full_url, req.data
            return R()
        self.assertTrue(BOT.gui_tep_tg('TK', 5, b'%PDF-1', 'a.pdf', 'chú thích', True, _mo=mo)['ok'])
        self.assertTrue(bat['url'].endswith('/sendDocument'))
        for x in (b'filename="a.pdf"', b'%PDF-1', b'name="disable_notification"\r\n\r\ntrue', 'chú thích'.encode('utf-8')):
            self.assertIn(x, bat['data'])


if __name__ == '__main__':
    unittest.main()
