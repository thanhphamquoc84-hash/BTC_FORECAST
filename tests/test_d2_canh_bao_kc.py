# -*- coding: utf-8 -*-
"""D2 - kiem chung canh bao 'gay moc' va 'nhieu khung doi xu huong': gia 24 gio / 3 ngay / 7 ngay sau so voi binh thuong. Du lieu gia lap."""
import os, sys, tempfile, unittest, unittest.mock

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_canh_bao_tm as CB
try:
    import numpy as np
    import pandas as pd
    import lavita_canh_bao_kc as KC
    THIEU = None
except ImportError as e:                                   # can pandas (moi truong .venv)
    THIEU = str(e)

GIO = 3600000
T0 = 1640995200000


def nen(n, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    o = np.concatenate(([100.0], c[:-1]))
    v = rng.uniform(50, 150, n)
    df = pd.DataFrame(dict(open_time=T0 + np.arange(n, dtype=np.int64) * GIO, open=o, high=np.maximum(o, c) * 1.002, low=np.minimum(o, c) * 0.998,
                           close=c, volume=v, quote_volume=v * c, taker_buy_base=v / 2))
    df.index = pd.DatetimeIndex(pd.to_datetime(df['open_time'], unit='ms', utc=True)).as_unit('ns')
    return df


class GanVaoTin(unittest.TestCase):
    KC_ = {'BTCUSDT': dict(loai={'gay_moc_4h_xuong': dict(n=227, ket_luan='sau 24 giờ giá tăng 49% số lần', khac_nen=False),
                                 'doi_nhieu_len': dict(n=335, ket_luan='KHÁC bình thường rõ: 24 giờ nghiêng giảm', khac_nen=True),
                                 'gay_moc_1w_len': dict(n=0, ket_luan='chưa có sự kiện nào trong lịch sử', khac_nen=False)})}

    def test_gay_moc(self):
        sk = CB.them_kiem_chung(dict(loai='gay_moc', coin='BTCUSDT', khoa='BTCUSDT|4h|1700000000000|-1', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertIn('Kiểm chứng quá khứ (227 lần tương tự): sau 24 giờ giá tăng 49%', sk['noi_dung'])
        self.assertFalse(sk['kiem_chung']['khac_nen'])
        sk = CB.them_kiem_chung(dict(loai='gay_moc', coin='BTCUSDT', khoa='BTCUSDT|4h|1700000000000|1', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertIn('chưa đo', sk['noi_dung'])                                 # chieu LEN khung 4h chua co so
        sk = CB.them_kiem_chung(dict(loai='gay_moc', coin='BTCUSDT', khoa='BTCUSDT|1w|1700000000000|1', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertIn('chưa đo', sk['noi_dung'])                                 # n = 0 -> khong khoe so
        sk = CB.them_kiem_chung(dict(loai='gay_moc', coin='BTCUSDT', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertEqual(sk['noi_dung'], 'x.')                                   # khong co khoa -> de nguyen

    def test_doi_nhieu_khung(self):
        sk = CB.them_kiem_chung(dict(loai='doi_nhieu_khung', coin='BTCUSDT', khoa='BTCUSDT|1|1h+4h+8h', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertIn('(335 lần tương tự): KHÁC bình thường rõ', sk['noi_dung'])
        self.assertTrue(sk['kiem_chung']['khac_nen'])
        sk = CB.them_kiem_chung(dict(loai='doi_nhieu_khung', coin='ETHUSDT', khoa='ETHUSDT|-1|1h+4h+8h', tieu_de='t', noi_dung='x.'), self.KC_)
        self.assertIn('chưa đo', sk['noi_dung'])

    def test_khoa_that_cua_canh_bao(self):
        """Khoa do kiem_gay_moc / cap_nhat_doi sinh ra phai khop cach doc o them_kiem_chung."""
        sk = CB.kiem_gay_moc('BTCUSDT', {'4h': dict(state=-1, time=1700000000000, close=100.0, swing_hi=110, swing_lo=101)})
        self.assertEqual(sk, [])
        sk = CB.kiem_gay_moc('BTCUSDT', {'4h': dict(state=-1, **{'break': -1}, time=1700000000000, close=100.0, swing_hi=110, swing_lo=101)})[0]
        self.assertIn('227 lần', CB.them_kiem_chung(sk, self.KC_)['noi_dung'])
        ht = lambda st: {k: dict(state=st) for k in ('1h', '4h', '8h')}          # noqa: E731
        doi, _ = CB.cap_nhat_doi('BTCUSDT', ht(0), None, 1000)
        _, sk = CB.cap_nhat_doi('BTCUSDT', ht(1), doi, 2000)
        self.assertIn('335 lần', CB.them_kiem_chung(sk, self.KC_)['noi_dung'])


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class SoSanhTam(unittest.TestCase):
    def test_khong_su_kien_va_it_mau(self):
        c = nen(5000)['close'].to_numpy()
        self.assertEqual(KC.so_sanh_tam(c, np.zeros(5000, bool))['ket_luan'], 'chưa có sự kiện nào trong lịch sử')
        m = np.zeros(5000, bool)
        m[[100, 900, 2000]] = True
        r = KC.so_sanh_tam(c, m)
        self.assertEqual(r['n'], 3)
        self.assertIn('chưa đủ', r['ket_luan'])
        self.assertFalse(r['khac_nen'])

    def test_ngau_nhien_khong_khac(self):
        rng = np.random.default_rng(3)
        c = nen(40000, seed=4)['close'].to_numpy()
        r = KC.so_sanh_tam(c, rng.random(40000) < 0.02)
        self.assertGreater(r['n'], 300)
        self.assertFalse(r['khac_nen'])
        self.assertIn('không khác bình thường', r['ket_luan'])
        self.assertLessEqual(r['tam']['168']['n'], r['tam']['72']['n'])            # tam dai: su kien thua hon (khong chong lan)
        self.assertLess(r['tam']['168']['n'], 40000 / 168 + 1)

    def test_su_kien_that_thi_khac(self):
        """Sau moi su kien gia tang deu 24 gio -> phai bao KHAC binh thuong, nghieng tang o tam 24 gio."""
        rng = np.random.default_rng(5)
        n = 30000
        lr = rng.normal(0, 0.005, n)
        m = np.zeros(n, bool)
        m[np.arange(500, n - 500, 250)] = True
        for i in np.flatnonzero(m):
            lr[i + 1:i + 25] += 0.002
        r = KC.so_sanh_tam(100 * np.exp(np.cumsum(lr)), m)
        self.assertTrue(r['khac_nen'])
        self.assertIn('24 giờ nghiêng tăng', r['ket_luan'])
        self.assertGreater(r['tam']['24']['z'], 2.6)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class KiemXuHuong(unittest.TestCase):
    def test_du_loai_va_khong_nhin_truoc(self):
        kl = nen(24 * 600, seed=7)
        r = KC.kiem_xu_huong(kl)
        self.assertEqual(set(r), {'gay_moc_%s_%s' % (k, d) for k in ('4h', '1d', '1w') for d in ('len', 'xuong')} | {'doi_nhieu_len', 'doi_nhieu_xuong'})
        self.assertEqual(set(r), set(KC.TEN) - {'ngoai_vung_duoi', 'ngoai_vung_tren', 'vung_rong'})
        self.assertGreater(r['gay_moc_4h_len']['n'], 10)
        self.assertGreater(r['doi_nhieu_len']['n'] + r['doi_nhieu_xuong']['n'], 10)
        for v in r.values():
            self.assertIn('ket_luan', v)
        # su kien cua nua dau lich su khong doi khi co them du lieu ve sau
        from unittest import mock
        ghi = []
        that = KC.so_sanh_tam
        with mock.patch.object(KC, 'so_sanh_tam', side_effect=lambda c, m: ghi.append(np.asarray(m).copy()) or that(c, m)):
            KC.kiem_xu_huong(kl)
            day = ghi[:]
            del ghi[:]
            KC.kiem_xu_huong(kl.iloc[:24 * 450])
        self.assertEqual(len(day), len(ghi))
        for a, b in zip(day, ghi):
            self.assertTrue((a[:len(b)] == b).all())

    def test_chay_ghi_file_va_trang(self):
        from btcf.db import DB
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, 'data'))
            p = os.path.join(g, 'data', 'btc.sqlite')
            DB(p).upsert_klines('BTCUSDT', '1h', nen(24 * 400, seed=2))
            d = KC.chay(['BTCUSDT', 'KHONGCOUSDT'], g, p)
            x = d['coin']['BTCUSDT']
            self.assertNotIn('loi_xu_huong', x)
            self.assertIn('ngoai_vung_duoi', x['loai'])
            self.assertIn('doi_nhieu_xuong', x['loai'])
            self.assertIn('loi', d['coin']['KHONGCOUSDT'])
            self.assertIn('không phải khuyến nghị', d['ghi_chu'])
            self.assertEqual(KC.doc(g)['ten']['gay_moc_1d_xuong'], 'Thủng đáy khung 1 ngày')
            import trang_canh_bao_tm as TM
            with unittest.mock.patch.object(TM, '_goc', lambda: g), unittest.mock.patch.object(CB, '_watchlist', lambda goc=None: ['BTCUSDT']):
                ds = TM._kiem_chung()['ds']
            self.assertIn('Nhiều khung đổi xu hướng XUỐNG', [r['loai'] for r in ds])
            self.assertTrue(all(r['n'] or r['loai'] in ('Ra DƯỚI vùng 90%', 'Ra TRÊN vùng 90%', 'Vùng rộng bất thường') for r in ds))


if __name__ == '__main__':
    import unittest.mock  # noqa: F401
    unittest.main()
