# -*- coding: utf-8 -*-
"""N5 (19/12/2026) - chien luoc 34-36: giu 3 ngay theo BTC 30 ngay + ty le long/short (lavita_chien_luoc_giai_doan.ds_loc_ls).

1. tin_hieu_ls: chi xet nen dong o boi so 4 gio; ls lay diem co ts <= gio dong - 1 gio (khong nhin truoc), cu qua 6 gio -> nan.
2. chay_ls: mua gia mo nen sau, ban gia dong sau 72 nen, tru phi; 1 lenh mot luc.
3. doc_ls: noi ls_ratio (gan day) sau moc cuoi cua ls_ratio_arc.
4. Chay that tren CSDL gia tu sinh co long/short: co 34-36, bot /chienluoc hien nhom + dong LUC NAY; khong co long/short -> bo qua, khong loi.
"""
import os, shutil, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien'), os.path.join(GOC, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import numpy as np
    import pandas as pd
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False

GIO, NGAY = 3600000, 86400000


@unittest.skipUnless(CO_PANDAS, 'can pandas (.venv)')
class LocLongShort(unittest.TestCase):
    def setUp(self):
        from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
        self.GD = GD
        self.g = tempfile.mkdtemp(prefix='n5_')

    def tearDown(self):
        shutil.rmtree(self.g, ignore_errors=True)

    def test_tin_hieu_khong_nhin_truoc(self):
        T0 = 1_700_000_000_000 // NGAY * NGAY
        t = T0 + np.arange(48) * GIO
        ngay = pd.DataFrame(dict(r30=0.3), index=T0 + np.arange(5) * NGAY)
        ls_ts = np.array([T0 + 2 * GIO, T0 + 3 * GIO, T0 + 4 * GIO], dtype=np.int64)
        ls_v = np.array([1.0, 2.0, 9.0])
        i, r30, ls = self.GD.tin_hieu_ls(t, ngay, ls_ts, ls_v)
        self.assertTrue(np.all((t[i] + GIO) % (4 * GIO) == 0))
        self.assertEqual(int(i[0]), 3)                                   # nen 03:00 dong luc 04:00
        self.assertEqual(ls[0], 2.0)                                     # diem 04:00 (cung luc dong) KHONG dung
        self.assertEqual(ls[1], 9.0)                                     # 08:00: diem 04:00 cu 4 gio -> dung
        self.assertTrue(np.isnan(ls[2]))                                 # 12:00: cu 8 gio -> bo
        self.assertTrue(np.all(r30 == 0.3))

    def test_chay_ls(self):
        n = 400
        o = np.full(n, 100.0)
        c = np.full(n, 110.0)
        i = np.array([10, 20, 90, 200])
        vao, lai = self.GD.chay_ls(o, c, i, np.ones(4, dtype=bool))
        self.assertEqual(vao.tolist(), [11, 91, 201])                    # 20 trung lenh dang mo (10..82) -> bo
        self.assertTrue(np.allclose(lai, 0.1 - self.GD.PHI_LS))
        vao, _ = self.GD.chay_ls(o, c, np.array([n - 50]), np.array([True]))
        self.assertEqual(len(vao), 0)                                    # khong du 3 ngay phia sau -> khong tinh

    def _db(self, co_ls=True):
        from test_n4_chien_luoc_giai_doan import _db
        p = _db(self.g, ngay=400, seed=3)
        if co_ls:
            c = sqlite3.connect(p)
            t0 = c.execute("SELECT min(open_time), max(open_time) FROM klines").fetchone()
            ts = np.arange(t0[0], t0[1] + GIO, GIO)
            v = 1.6 + 1.2 * np.sin(np.arange(len(ts)) / 50.0)
            moc = len(ts) - 48
            c.executemany('INSERT INTO series VALUES (?,?,?)', [('BTCUSDT:ls_ratio_arc', int(a), float(b)) for a, b in zip(ts[:moc], v[:moc])])
            c.executemany('INSERT INTO series VALUES (?,?,?)', [('BTCUSDT:ls_ratio', int(a), 7.0) for a in ts[moc - 10:]])
            c.commit()
            c.close()
        return p

    def test_doc_ls_noi(self):
        ts, v = self.GD.doc_ls(self._db())
        self.assertTrue(np.all(np.diff(ts) > 0))
        self.assertEqual(v[-1], 7.0)
        self.assertEqual(int((v == 7.0).sum()), 48)                     # chi lay phan sau moc cuoi cua arc

    def test_chay_that_va_bot(self):
        import lavita_bot_telegram as BOT
        self._db()
        kq = self.GD.chay(self.g)
        ls = [z for z in kq['ds'] if z['nhom'] == 'loc_ls']
        self.assertTrue(ls)
        self.assertTrue(all(34 <= z['so'] <= 36 for z in ls))
        x = next(z for z in ls if z['so'] == 36)
        self.assertTrue(x['hien_tai']['dat'])                            # ls cuoi = 7 > 2,24
        ds = BOT.tra_loi('/chienluoc', self.g)
        self.assertIn('36 Đối chứng', ds)                                   # B4 mau chung: xep theo danh gia
        self.assertRegex(ds.split('\n')[1], r'Lúc này đang thỏa điều kiện: .*36')
        ct = BOT.tra_loi('/chienluoc 36', self.g)
        for muc in ('CHIẾN LƯỢC 36:', 'giữ 3 ngày', 'Lúc này: ĐANG THỎA', 'Ngưỡng:', 'So với vào ngẫu nhiên', 'KẾT LUẬN: '):
            self.assertIn(muc, ct)
        self.assertNotIn('%%', ct)
        for cam in ('nên mua', 'hãy mua'):
            self.assertNotIn(cam, (ds + ct).lower())

    def test_khong_co_long_short(self):
        self._db(co_ls=False)
        kq = self.GD.chay(self.g)
        self.assertFalse([z for z in kq['ds'] if z['nhom'] == 'loc_ls'])


if __name__ == '__main__':
    unittest.main()
