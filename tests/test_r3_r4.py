# -*- coding: utf-8 -*-
"""R3 (boi canh thi truong) + R4 (gioi han thoi gian cap nhat, ghi mo hinh an toan). Khong mang, thu muc tam."""
import io, json, logging, os, sqlite3, sys, tempfile, time, types, unittest
from pathlib import Path

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_boi_canh as BC   # noqa: E402

GIO, NGAY = 3600000, 86400000
T0 = 1795132800000


class _Tra:
    def __init__(self, d):
        self.d = d

    def __enter__(self):
        return io.BytesIO(json.dumps(self.d).encode())

    def __exit__(self, *a):
        return False


def mo_gia(req, timeout=0):
    u = req.full_url
    if 'alternative.me' in u:
        return _Tra(dict(data=[dict(timestamp=str((T0 - i * NGAY) // 1000), value=str(20 + i % 60)) for i in range(100)]))
    if 'coingecko' in u:
        return _Tra(dict(data=dict(market_cap_percentage=dict(btc=57.3), total_market_cap=dict(usd=2.1e12))))
    raise AssertionError('goi URL la: ' + u)


class Tai(unittest.TestCase):
    def test_tai_luu_va_gian_cach_6_gio(self):
        with tempfile.TemporaryDirectory() as g:
            self.assertEqual(BC.tai(g, T0, mo_gia), dict(tai=True, loi=[]))
            d = BC.doc_tep(g)
            self.assertEqual(len(d['fng']), 100)
            self.assertEqual(d['fng'][-1], [T0, 20])                   # xep tang dan theo thoi gian
            self.assertEqual(d['dom'][-1][1], 57.3)
            self.assertFalse(BC.tai(g, T0 + GIO, mo_gia)['tai'])       # chua den 6 gio -> khong goi mang
            self.assertTrue(BC.tai(g, T0 + 7 * GIO, mo_gia)['tai'])
            self.assertEqual(len(BC.doc_tep(g)['dom']), 2)             # do thong tri tu tich luy lich su

    def test_nguon_loi_thi_giu_so_cu(self):
        def hong(req, timeout=0):
            raise TimeoutError('x')
        with tempfile.TemporaryDirectory() as g:
            BC.tai(g, T0, mo_gia)
            r = BC.tai(g, T0 + 7 * GIO, hong)
            self.assertEqual(len(r['loi']), 2)
            self.assertIn('TimeoutError', r['loi'][0])
            self.assertEqual(len(BC.doc_tep(g)['fng']), 100)


class The(unittest.TestCase):
    def test_phan_vi_va_muc(self):
        self.assertIsNone(BC.phan_vi(1, [1, 2, 3]))                    # it diem -> khong ket luan
        self.assertAlmostEqual(BC.phan_vi(50, list(range(1, 101))), 0.5)
        self.assertIn('rất cao', BC.muc(0.95))
        self.assertIn('rất thấp', BC.muc(0.05))
        self.assertIn('chưa đủ', BC.muc(None))

    def test_fng(self):
        fng = [[T0 - (99 - i) * NGAY, 50] for i in range(99)] + [[T0, 12]]
        x = BC.the_fng(fng, T0)
        self.assertIn('sợ hãi cực độ', x['gia_tri'])
        self.assertIn('rất thấp', x['so_voi'])
        self.assertFalse(x['cu'])
        self.assertTrue(BC.the_fng(fng, T0 + 5 * NGAY)['cu'])
        self.assertIsNone(BC.the_fng([], T0))

    def test_funding(self):
        ds = [(T0 - (200 - i) * 8 * GIO, 0.0001) for i in range(200)] + [(T0, 0.0005)]
        x = BC.the_funding(ds, T0)
        self.assertIn('/ 8 giờ', x['gia_tri'])
        self.assertIn('+54,8% / năm', x['gia_tri'])                    # 0.0005 x 3 x 365
        self.assertIn('long', x['dien_giai'])
        self.assertIn('short', BC.the_funding(ds[:-1] + [(T0, -0.0002)], T0)['dien_giai'])

    def test_oi_dvol_etf(self):
        oi = [(T0 - (200 - i) * GIO, 100.0 + i) for i in range(201)]
        self.assertIn('24 giờ: +8,7%', BC.the_oi(oi, T0)['so_voi'])    # 300 / 276
        self.assertIsNone(BC.the_oi(oi[:5], T0))
        dv = [(T0 - (100 - i) * NGAY, 40.0) for i in range(100)] + [(T0, 57.3)]
        self.assertIn('±3,0%', BC.the_dvol(dv, T0)['dien_giai'])       # 57.3 / sqrt(365)
        etf = [(T0 - (40 - i) * NGAY, 10.0) for i in range(41)]
        e = BC.the_etf(etf, T0)
        self.assertIn('70 triệu USD / 7 ngày', e['gia_tri'])
        self.assertIn('vào ròng', e['dien_giai'])
        self.assertIn('rút ròng', BC.the_etf([(t, -v) for t, v in etf], T0)['dien_giai'])

    def test_manh_yeu(self):
        gia = {'BTCUSDT': (110, 100, 100), 'AUSDT': (130, 100, 100), 'BUSDT': (90, 100, None), 'CUSDT': (None, 1, 1)}
        ds = BC.manh_yeu(gia)
        self.assertEqual([x['coin'] for x in ds], ['AUSDT', 'BUSDT'])
        self.assertAlmostEqual(ds[0]['hon7'], 0.20)
        self.assertIsNone(ds[1]['hon30'])
        self.assertEqual(BC.manh_yeu({'AUSDT': (1, 1, 1)}), [])

    def test_tong_hop_tu_sqlite_va_van_ban(self):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, 'data'))
            c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
            c.execute('CREATE TABLE series (name TEXT, ts INTEGER, value REAL)')
            c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, close REAL)')
            for i in range(60):
                c.execute('INSERT INTO series VALUES (?,?,?)', ('BTCUSDT:funding', T0 - (59 - i) * 8 * GIO, 0.0001))
            for s, he in (('BTCUSDT', 1.0), ('ALTUSDT', 1.5)):
                for d in (0, 7, 30):
                    c.execute('INSERT INTO klines VALUES (?,?,?,?)', (s, '1h', T0 - d * NGAY, 100.0 * (he if d == 0 else 1)))
            c.commit()
            c.close()
            BC.tai(g, T0, mo_gia)
            th = BC.tong_hop(g, 'BTCUSDT', T0, ['BTCUSDT', 'ALTUSDT'])
            self.assertEqual([x['ma'] for x in th['the']], ['fng', 'dom', 'funding'])     # thieu OI / DVOL / ETF -> bo, khong bia
            self.assertEqual(th['so_coin'], 1)
            t = BC.van_ban(th)
            self.assertIn('Funding BTC', t)
            self.assertIn('không phải khuyến nghị', t)
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, t.lower())
            t = BC.tin(th).split('\n')                                                    # B2 mau chung
            self.assertTrue(t[0].startswith('BỐI CẢNH THỊ TRƯỜNG – '))
            self.assertTrue(t[1].startswith('KẾT LUẬN: Tâm lý '))
            self.assertIn('1) TÂM LÝ VÀ ĐÒN BẨY', t)
            self.assertIn('2) DÒNG TIỀN', t)
            self.assertTrue(t[-1].startswith('Số liệu ') and t[-1].endswith('không phải khuyến nghị đầu tư.'))

    def test_trang(self):
        import trang_boi_canh as TB
        self.assertEqual(TB.TRANG['ma'], 'boi-canh')
        self.assertEqual(TB.TRANG['post'], {})
        self.assertIn('id="p-boi-canh"', TB.TRANG['html'])


class GioiHan(unittest.TestCase):
    def test_het_gio_ghi_loi_go_khoa_va_dung(self):
        import lavita_cap_nhat as CN
        with tempfile.TemporaryDirectory() as g:
            khoa = Path(g, 'lich.khoa')
            khoa.write_text('1')
            goi, thoat = [], []
            vh = types.SimpleNamespace(ket_thuc_lan=lambda ok, loi, giay: goi.append((ok, loi)))
            CN._het_gio(khoa, logging.getLogger('thu'), vh, time.time() - 200 * 60, thoat.append)
            self.assertFalse(khoa.exists())
            self.assertEqual(thoat, [3])
            self.assertFalse(goi[0][0])
            self.assertIn('Quá giới hạn', goi[0][1][0])
        self.assertLess(CN.GIOI_HAN_PHUT, 180)                         # phai nho hon han cua khoa (3 gio)

    def test_het_gio_van_dung_khi_ghi_loi_hong(self):
        import lavita_cap_nhat as CN
        with tempfile.TemporaryDirectory() as g:
            khoa, thoat = Path(g, 'k'), []
            khoa.write_text('1')
            vh = types.SimpleNamespace(ket_thuc_lan=lambda *a: (_ for _ in ()).throw(RuntimeError('x')))
            CN._het_gio(khoa, logging.getLogger('thu'), vh, time.time(), thoat.append)
            self.assertEqual(thoat, [3])
            self.assertFalse(khoa.exists())


class MoHinhAnToan(unittest.TestCase):
    def setUp(self):
        try:
            from btcf import models
        except ImportError as e:
            self.skipTest('thieu thu vien: %s' % e)
        self.M = models

    def test_ghi_tam_roi_doi_ten(self):
        with tempfile.TemporaryDirectory() as g:
            p = Path(g, 'model_1h.joblib')
            self.M.luu_an_toan({'a': 1}, p)
            self.assertEqual(self.M.joblib.load(p), {'a': 1})
            self.assertEqual(os.listdir(g), ['model_1h.joblib'])       # khong de lai file tam

    def test_ghi_hong_thi_giu_file_cu(self):
        with tempfile.TemporaryDirectory() as g:
            p = Path(g, 'model_1h.joblib')
            self.M.luu_an_toan({'cu': 1}, p)
            that = self.M.joblib.dump
            self.M.joblib.dump = lambda m, f: Path(f).write_bytes(b'\x00hong')       # gia lap ghi do
            try:
                with self.assertRaises(Exception):
                    self.M.luu_an_toan({'moi': 2}, p)
            finally:
                self.M.joblib.dump = that
            self.assertEqual(self.M.joblib.load(p), {'cu': 1})
            self.assertEqual(os.listdir(g), ['model_1h.joblib'])

    def test_nap_file_hong_tra_none(self):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, 'ADAUSDT'))
            Path(g, 'ADAUSDT', 'model_1h.joblib').write_bytes(b'\x00hong')
            cfg = types.SimpleNamespace(model_dir=Path(g))
            logging.disable(logging.CRITICAL)
            try:
                self.assertIsNone(self.M.load_model(cfg, 'ADAUSDT', '1h'))
                self.assertIsNone(self.M.load_model(cfg, 'ADAUSDT', '4h'))           # khong co file
            finally:
                logging.disable(logging.NOTSET)


if __name__ == '__main__':
    unittest.main()
