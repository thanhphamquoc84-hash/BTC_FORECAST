# -*- coding: utf-8 -*-
"""D7 - so tay tinh huong khung 1 gio: dieu kien khong nhin truoc, mau khong chong lan, chon o phan HOC - kiem o phan KIEM."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import numpy as np
import pandas as pd
import lavita_tinh_huong as TH


def nen(n=4000, hat=1, bat_dau='2023-06-01'):
    r = np.random.default_rng(hat)
    c = 100 * np.exp(np.cumsum(r.normal(0, 0.01, n)))
    o = np.r_[c[0], c[:-1]]
    h, l = np.maximum(o, c) * (1 + r.uniform(0, 0.004, n)), np.minimum(o, c) * (1 - r.uniform(0, 0.004, n))
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c, volume=r.uniform(50, 150, n)), index=pd.date_range(bat_dau, periods=n, freq='1h'))


class DieuKien(unittest.TestCase):
    def test_du_tinh_huong_va_co_xay_ra(self):
        kl = nen()
        dk = TH.dieu_kien(kl, kl['close'].pct_change())
        self.assertEqual(set(dk), set(TH.TEN))
        self.assertGreaterEqual(len(TH.TINH_HUONG), 20)
        for ma, m in dk.items():
            self.assertEqual(len(m), len(kl), ma)
        for ma in ('rsi_30', 'bb_duoi', 'bb_tren', 'pha_dinh_20', 'do_5', 'bb_duoi_xh_giam'):
            self.assertGreater(dk[ma].sum(), 0, ma)
        self.assertTrue((dk['rsi_20'] <= dk['rsi_30']).all())                       # sau hon la tap con
        self.assertTrue(((dk['bb_duoi_xh_tang'] | dk['bb_duoi_xh_giam']) <= dk['bb_duoi']).all())

    def test_khong_nhin_truoc(self):
        kl = nen()
        sau = kl.copy()
        sau.iloc[3000:] *= 1.7                                                       # doi tuong lai
        a, b = TH.dieu_kien(kl, kl['close'].pct_change()), TH.dieu_kien(sau, sau['close'].pct_change())
        for ma in a:
            self.assertTrue((a[ma][:3000] == b[ma][:3000]).all(), ma)

    def test_khong_co_btc_thi_bo_2_tinh_huong_btc(self):
        dk = TH.dieu_kien(nen())
        self.assertNotIn('btc_roi_2', dk)


class Cham(unittest.TestCase):
    def test_khong_chong(self):
        self.assertEqual(TH.khong_chong([1, 2, 3, 10, 11, 30], 4), [1, 10, 30])
        self.assertEqual(TH.khong_chong([1, 2, 3], 1), [1, 2, 3])
        self.assertEqual(TH.khong_chong([], 8), [])

    def test_cham_coin_theo_thang(self):
        kl = nen(6000, bat_dau='2023-09-01')                                         # vat qua dau 2024
        kq = TH.cham_coin(kl, kl['close'].pct_change())
        x = kq['bb_duoi'][1]
        self.assertGreater(TH._cong(x, False)[0], 0)
        self.assertGreater(TH._cong(x, True)[0], 0)
        self.assertEqual(TH._cong(kq['_nen'][1], False)[0] + TH._cong(kq['_nen'][1], True)[0], len(kl) - 1)   # nen thuong = moi nen
        self.assertLessEqual(TH._cong(kq['bb_duoi'][24], False)[0], TH._cong(x, False)[0])   # tam dai: it mau hon vi khong chong lan

    def test_khung_ngan(self):
        kl = nen(9000, bat_dau='2023-11-01')
        kl.index = pd.date_range('2023-11-01', periods=len(kl), freq='15min')
        kq = TH.cham_coin(kl, kl['close'].pct_change(4), '15m')
        self.assertEqual(set(kq['_nen']), set(TH.TAM_KHUNG['15m']))
        d = TH.tong_hop({'A': kq}, '15m')[0]
        self.assertEqual(d['khung'], '15m')
        self.assertEqual(TH._tg(dict(tam=2, khung='15m')), '30 phút')
        self.assertEqual(TH._tg(dict(tam=288, khung='5m')), '24 giờ')

    def _kq(self, hoc, kiem, nen_tb=0.0):
        """hoc / kiem: loi trung binh moi lan cua tinh huong o tam 4; 12 thang moi phan, 40 lan / thang; nen thuong = nen_tb."""
        def thang(tb, nam, lech=0.002):
            return {nam * 100 + m: [40, 40 * (tb + (lech if m % 2 else -lech)), 24, 16] for m in range(1, 13)}
        ra = {'_nen': {H: {**thang(nen_tb, 2023, 0), **thang(nen_tb, 2025, 0)} for H in TH.TAM}}
        ra['rsi_30'] = {H: {**thang(hoc if H == 4 else nen_tb, 2023), **thang(kiem if H == 4 else nen_tb, 2025)} for H in TH.TAM}
        return ra

    def _d(self, kq, so=3):
        return [x for x in TH.tong_hop({'C%d' % i: kq for i in range(so)}) if x['ma'] == 'rsi_30'][0]

    def test_tong_hop_chon_o_hoc_kiem_o_kiem(self):
        d = self._d(self._kq(0.01, 0.008))
        self.assertEqual((d['tam'], d['chieu'], d['nhan']), (4, 1, 'dat'))
        self.assertAlmostEqual(d['loi_kiem'], 0.008 - TH.PHI)
        self.assertEqual((d['coin_co_loi'], d['so_coin'], d['thang_hon'], d['so_thang']), (3, 3, 12, 12))
        self.assertEqual(self._d(self._kq(0.01, -0.004))['nhan'], 'mat')             # hoc hon, kiem am
        self.assertEqual(self._d(self._kq(0.001, 0.001))['nhan'], 'khong')           # hon it hon phi
        d = self._d(self._kq(-0.01, -0.009))
        self.assertEqual((d['chieu'], d['nhan']), (-1, 'dat'))

    def test_loi_do_thi_truong_tang_chung_khong_duoc_tinh(self):
        """Tinh huong +1% nhung luc thuong cung +1% (thi truong tang chung) -> khong hon luc thuong -> khong DAT."""
        d = self._d(self._kq(0.01, 0.01, nen_tb=0.01))
        self.assertNotEqual(d['nhan'], 'dat')
        self.assertIn(d['nhan'], ('khong', 'mat', 'yeu'))

    def test_van_ban_khong_khuyen_mua_ban(self):
        vb = TH.van_ban(TH.tong_hop({'A': self._kq(0.01, 0.008)}))
        self.assertIn('không phải khuyến nghị đầu tư', vb)
        self.assertIn('lúc thường', vb)
        for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán'):
            self.assertNotIn(cam, vb)


class ChotLoi(unittest.TestCase):
    def _nen(self, cao, thap, dong_cuoi):
        """1 lan mua o gia 100 tai nen 0; 24 nen sau: cao / thap la {vi tri: gia}; con lai dung yen o 100."""
        n = TH.CUA_SO + 1
        c, h, l = np.full(n, 100.0), np.full(n, 100.0), np.full(n, 100.0)
        for i, g in cao.items():
            h[i] = g
        for i, g in thap.items():
            l[i] = g
        c[-1] = dong_cuoi
        return c, h, l, np.array([0])

    def test_cham_muc_chot_thi_loi_dung_muc(self):
        loi, duoc = TH.ket_qua_chot(*self._nen({5: 101.3}, {}, 100), (0.01, None))
        self.assertTrue(duoc[0])
        self.assertAlmostEqual(loi[0], 0.01)
        loi, duoc = TH.ket_qua_chot(*self._nen({5: 101.1}, {}, 100), (0.01, None))     # +1,1% chua du 1% + phi 0,2%
        self.assertFalse(duoc[0])
        self.assertAlmostEqual(loi[0], -TH.PHI)                                        # ban o gia dong nen cuoi = hoa, mat phi

    def test_khong_cham_thi_ban_cuoi_ngay(self):
        loi, duoc = TH.ket_qua_chot(*self._nen({}, {7: 90}, 93), (0.02, None))
        self.assertFalse(duoc[0])
        self.assertAlmostEqual(loi[0], -0.07 - TH.PHI)

    def test_cat_lo_truoc_va_cung_nen_tinh_la_cat(self):
        loi, duoc = TH.ket_qua_chot(*self._nen({9: 103}, {4: 96}, 103), (0.02, 0.03))  # cat lo o nen 4, truoc khi len
        self.assertFalse(duoc[0])
        self.assertAlmostEqual(loi[0], -0.03 - TH.PHI)
        loi, duoc = TH.ket_qua_chot(*self._nen({4: 103}, {4: 96}, 103), (0.02, 0.03))  # cung nen -> than trong: cat lo
        self.assertFalse(duoc[0])
        loi, duoc = TH.ket_qua_chot(*self._nen({3: 103}, {4: 96}, 90), (0.02, 0.03))   # chot truoc
        self.assertTrue(duoc[0])
        self.assertAlmostEqual(loi[0], 0.02)

    def test_cham_coin_chot_va_tong_hop(self):
        kl = nen(6000, bat_dau='2023-09-01')
        kq = TH.cham_coin_chot(kl, kl['close'].pct_change())
        self.assertEqual(set(kq['_nen']), set(TH.PHUONG_AN))
        x = TH._cong(kq['_nen'][(0.01, None)], True)
        self.assertGreaterEqual(x[2], x[3])                                            # cham muc chot thi chac chan co loi
        ds = TH.tong_hop({'A': kq, 'B': kq}, '1h', TH.PHUONG_AN, (1,))
        self.assertEqual(len(ds), len(TH.TINH_HUONG))
        self.assertTrue(all(d.get('chieu', 1) == 1 for d in ds))                       # chi xet chieu mua
        vb = TH.van_ban_chot(ds)
        self.assertIn('không phải khuyến nghị đầu tư', vb)
        self.assertEqual(len(TH.bang_nen_chot({'A': kq})), len(TH.PHUONG_AN))


class ThongKe(unittest.TestCase):
    def test_file_thong_ke_trong_git_va_bang_tra(self):
        tk = TH.doc_thong_ke(GOC)
        self.assertIsNotNone(tk, 'thieu thong_ke/tinh_huong.json')
        self.assertEqual(set(tk['khung']), {'1h', '15m', '5m'})
        self.assertEqual(len(tk['khung']['1h']['tinh_huong']), len(TH.TINH_HUONG))
        self.assertIn('chot_loi', tk)
        self.assertIn('mua_dan', tk)
        vb = TH.the_tra_cuu(GOC)
        for can in ('BẢNG TRA TÌNH HUỐNG', 'RSI(14) dưới 20', 'lúc thường', 'Chia 3', 'KHÔNG có lợi thế', 'không phải khuyến nghị đầu tư'):
            self.assertIn(can, vb, can)
        d_ = vb.split('\n')                                                            # B3 mau chung
        self.assertTrue(d_[1].startswith('KẾT LUẬN: ') and d_[-1].startswith('Số liệu '), vb)
        for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán'):
            self.assertNotIn(cam, vb)

    def test_luu_thong_ke_tu_reports(self):
        import json, tempfile
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'reports', 'tinh_huong'))
        with open(os.path.join(g, 'reports', 'tinh_huong', 'tong_hop_1h.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(so_coin=1, tao_luc=1, tinh_huong=[dict(ma='rsi_20', ten='RSI', nhan='it_mau', n_hoc=1, n_kiem=1)]), f)
        tk = TH.luu_thong_ke(g)
        self.assertEqual(list(tk['khung']), ['1h'])
        self.assertTrue(os.path.isfile(os.path.join(g, 'thong_ke', 'tinh_huong.json')))
        self.assertIn('BẢNG TRA', TH.the_tra_cuu(g))
        self.assertIn('Chưa có thống kê', TH.the_tra_cuu(tempfile.mkdtemp()))

    def test_bot_tinhhuong(self):
        import lavita_bot_telegram as BOT
        self.assertIn('BẢNG TRA TÌNH HUỐNG', BOT.tra_loi('/tinhhuong', GOC))
        self.assertIn('/tinhhuong', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split(chr(10))), 75)


if __name__ == '__main__':
    unittest.main()
