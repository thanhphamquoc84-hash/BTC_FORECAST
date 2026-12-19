# -*- coding: utf-8 -*-
"""D1 - so theo doi tin hieu ve sau: ghi luc xuat hien, cham khi den han, chong trung, canh bao Telegram khi quy tac DAT thoa dieu kien vao.
Chi dung thu vien chuan (CSDL sqlite gia lap, ket qua chi so / chien luoc gia lap)."""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_theo_doi as TD
import lavita_chi_so as CSO
import lavita_canh_bao_tm as CB

GIO = 3600000
T0 = 1700006400000          # 15/11/2023 00:00 UTC


def tao(g, gia):
    """gia: {coin: [gia dong tung gio tu T0]} -> CSDL + ket qua chi so gia lap (bollinger CO GIA TRI, macd NGUOC, obv khong)."""
    os.makedirs(os.path.join(g, 'data'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL, quote_volume REAL, taker_buy_base REAL)')
    for s, ds in gia.items():
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)', [(s, '1h', T0 + i * GIO, p, p * 1.01, p * 0.99, p, 1, 1, 1) for i, p in enumerate(ds)])
    c.commit()
    c.close()
    tot = dict(n=500, p=1e-9, hon=0.05, dung=0.55, kv=0.5, nua=[0.04, 0.06], dt=0.56, dg=0.54, nt=250, ng=250, z=5)
    cs = dict(bollinger=tot, macd=dict(tot, hon=-0.04, dung=0.46, nua=[-0.03, -0.05]), obv=dict(tot, p=0.5, hon=0.001))
    for s in gia:
        CSO._ghi(os.path.join(g, 'reports', 'chi_so', 'coin', s + '.json'), dict(coin=s, khung={'1h': dict(N1=dict(N=1, n_mau=900, nen_tang=0.5, nen_giam=0.5, cs=cs, nhom={})),
                                                                                              '4h': dict(N1=dict(N=1, n_mau=900, nen_tang=0.5, nen_giam=0.5, cs=cs, nhom={}))}))
    CSO._ghi(os.path.join(g, 'reports', 'chi_so', 'tong_hop.json'), dict(nguong_p=0.01, coin=[dict(coin=s) for s in gia]))


def bao(g, coin, luc, cs, khung='1h'):
    CSO._ghi(os.path.join(g, 'reports', 'chi_so', 'hien_tai.json'), dict(coin={coin: {khung: dict(luc=luc, cs=cs)}}))


class ChiSo(unittest.TestCase):
    def test_ghi_cham_va_chong_trung(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, dict(BTCUSDT=[100, 101, 102, 101, 100, 105, 110, 111, 112]))          # nen i dong luc T0 + (i+1) gio
            db = os.path.join(g, 'data', 'btc.sqlite')
            luc = T0 + 3 * GIO                                                           # nen 2 (gia 102) vua dong
            bao(g, 'BTCUSDT', luc, dict(bollinger=1, macd=1, obv=1, xa_ma=0))
            kq = TD.chay(g, db, luc + 60000, ['BTCUSDT'])
            self.assertEqual((kq['moi_cs'], kq['cham_cs']), (2, 0))                      # obv khong co nhan -> khong theo doi
            d = TD.doc(g)
            e = {x['ma']: x for x in d['cho']}
            self.assertEqual((e['bollinger']['du_doan'], e['macd']['du_doan']), (1, -1)) # chi so NGUOC: doc nguoc lai
            self.assertEqual(e['bollinger']['gia'], 102)
            self.assertEqual(e['bollinger']['han'], luc + GIO)
            self.assertEqual(TD.chay(g, db, luc + 120000, ['BTCUSDT'])['moi_cs'], 0)      # chay lai cung gio: khong ghi trung
            kq = TD.chay(g, db, luc + GIO + 60000, ['BTCUSDT'])                          # nen sau dong o 101 (< 102)
            self.assertEqual(kq['cham_cs'], 2)
            d = TD.doc(g)
            self.assertEqual(d['dem']['co_gia_tri|BTCUSDT|1h|bollinger'], [1, 0])        # bao tang, gia giam -> sai
            self.assertEqual(d['dem']['nguoc|BTCUSDT|1h|macd'], [1, 1])                  # doc nguoc -> dung
            self.assertEqual([x['dung'] for x in d['xong']], [False, True])
            self.assertEqual(d['dem_nen'], {'co_gia_tri|BTCUSDT|1h': [1, 0], 'nguoc|BTCUSDT|1h': [1, 1]})
            self.assertEqual([x for x in d['cho'] if x['k'] == 'cs'], [])

    def test_khong_ghi_bu_tin_cu_va_cho_nen_chua_ve(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, dict(BTCUSDT=[100, 101, 102]))
            db = os.path.join(g, 'data', 'btc.sqlite')
            luc = T0 + 3 * GIO
            bao(g, 'BTCUSDT', luc, dict(bollinger=-1))
            self.assertEqual(TD.chay(g, db, luc + 3 * GIO, ['BTCUSDT'])['moi_cs'], 0)     # nen dong da 3 gio: khong ghi bu
            self.assertEqual(TD.chay(g, db, luc + 60000, ['BTCUSDT'])['moi_cs'], 1)
            self.assertEqual(TD.chay(g, db, luc + 2 * GIO, ['BTCUSDT'])['cham_cs'], 0)    # nen han chua co trong CSDL -> cho
            self.assertEqual(len(TD.doc(g)['cho']), 1)
            self.assertEqual(TD.chay(g, db, luc + 5 * 24 * GIO, ['BTCUSDT'])['cham_cs'], 0)
            d = TD.doc(g)
            self.assertEqual((d['cho'], d['dem'], d['dem_nen']), ([], {}, {}))                             # qua 3 ngay van khong co nen: bo, khong doan

    def test_khung_4h_cham_sau_4_gio(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, dict(ETHUSDT=[10, 10, 10, 10, 9, 9, 9, 8, 8]))
            db = os.path.join(g, 'data', 'btc.sqlite')
            luc = T0 + 4 * GIO                                                           # nen 4h dau tien dong, gia 10
            bao(g, 'ETHUSDT', luc, dict(bollinger=-1), '4h')
            TD.chay(g, db, luc + 60000, ['ETHUSDT'])
            self.assertEqual(TD.chay(g, db, luc + 3 * GIO, ['ETHUSDT'])['cham_cs'], 0)
            self.assertEqual(TD.chay(g, db, luc + 4 * GIO + 1, ['ETHUSDT'])['cham_cs'], 1)
            self.assertEqual(TD.doc(g)['dem']['co_gia_tri|ETHUSDT|4h|bollinger'], [1, 1]) # bao giam, 10 -> 8

    def test_tom_tat_va_bot(self):
        import lavita_bot_telegram as BOT
        with tempfile.TemporaryDirectory() as g:
            self.assertIn('Chưa bắt đầu', BOT.tra_loi('/theodoi', g))
            self.assertFalse(TD.tom_tat(g)['co'])
            d = TD.doc(g)
            d.update(bat_dau=T0, cap_nhat=T0, dem_nen={'co_gia_tri|BTCUSDT|1h': [80, 48], 'co_gia_tri|ETHUSDT|4h': [40, 20], 'nguoc|BTCUSDT|1h': [10, 4]},
                     dem_cl={'chua_du|DOGEUSDT': [3, 2, 0.045]}, cho=[dict(k='cl', coin='NEARUSDT', nhan='dat', ten='Quy tắc X', luc=T0, cau_hinh={})])
            TD._ghi(d, g)
            t = TD.tom_tat(g)
            tong = [x for x in t['cs'] if x['coin'] == 'tat_ca' and x['nhan'] == 'co_gia_tri'][0]
            self.assertEqual((tong['n'], tong['dung'], tong['du']), (120, 68, True))
            self.assertFalse([x for x in t['cs'] if x['nhan'] == 'nguoc' and x['coin'] == 'tat_ca'][0]['du'])
            self.assertAlmostEqual(t['cl'][0]['lai_tb'], 0.015)
            v = BOT.tra_loi('/theodoi', g)
            self.assertIn('120 nến có tín hiệu đã chấm, đúng 56,7%', v)
            self.assertIn('còn ít, chưa kết luận', v)
            self.assertIn('Chiến lược DOGE (chưa đủ bằng chứng): 3 lệnh mô phỏng đã đóng, thắng 2, lãi TB mỗi lệnh +1,50%', v)
            self.assertIn('Đang theo dõi lệnh mô phỏng: NEAR', v)
            self.assertIn('không phải khuyến nghị', v)
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, v.lower())
            self.assertIn('/theodoi', BOT.TRO_GIUP)


class ChienLuoc(unittest.TestCase):
    CH = dict(vao='giam_manh', vao_n=24, vao_pct=5, vung=90, vung_khung=24, ra_giu=72, ra_cat_lo=0, ra_chot_loi=0)

    def _kq(self, g, nhan):
        os.makedirs(os.path.join(g, 'reports', 'chien_luoc'))
        with open(os.path.join(g, 'reports', 'chien_luoc', 'ket_qua.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(ds=[dict(coin='NEARUSDT', nhan=nhan, ngoai_mau=dict(so_lenh=60, ty_le_thang=0.6, lai_tb=0.012), hien_tai=dict(ten='Quy tắc X', cau_hinh=self.CH)),
                               dict(coin='XRPUSDT', nhan='khong_dat', hien_tai=dict(ten='Y', cau_hinh=self.CH))]), f)

    def test_ghi_1_lenh_moi_coin_va_cham(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, dict(NEARUSDT=[5, 5, 5]))
            self._kq(g, 'chua_du')
            db, luc = os.path.join(g, 'data', 'btc.sqlite'), T0 + 3 * GIO
            goi = []
            dk = lambda p, coin, ch: (goi.append(coin) or True, luc)                     # noqa: E731
            kq = TD.chay(g, db, luc + 60000, ['NEARUSDT'], dk_vao=dk, cham_cl=lambda *a: None)
            self.assertEqual((kq['moi_cl'], goi), (1, ['NEARUSDT']))                     # XRP khong dat: khong xet
            kq = TD.chay(g, db, luc + GIO, ['NEARUSDT'], dk_vao=lambda *a: (True, luc + GIO), cham_cl=lambda *a: None)
            self.assertEqual(kq['moi_cl'], 0)                                            # dang co lenh mo phong: khong mo them
            self.assertEqual(TD.su_kien_dat(g, luc + GIO), [])                           # chua_du: khong bao Telegram
            kq = TD.chay(g, db, luc + 80 * GIO, ['NEARUSDT'], dk_vao=lambda *a: (False, 0), cham_cl=lambda p, e, b: dict(lai=0.03, ly_do='hết thời gian giữ', ra_luc=b))
            self.assertEqual(kq['cham_cl'], 1)
            d = TD.doc(g)
            self.assertEqual(d['dem_cl']['chua_du|NEARUSDT'], [1, 1, 0.03])
            self.assertEqual([e for e in d['cho'] if e['k'] == 'cl'], [])

    def test_dat_thi_bao_telegram_1_lan(self):
        with tempfile.TemporaryDirectory() as g:
            tao(g, dict(NEARUSDT=[5, 5, 5]))
            self._kq(g, 'dat')
            db, luc = os.path.join(g, 'data', 'btc.sqlite'), T0 + 3 * GIO
            TD.chay(g, db, luc + 60000, ['NEARUSDT'], dk_vao=lambda *a: (True, luc), cham_cl=lambda *a: None)
            sk = TD.su_kien_dat(g, luc + 60000)
            self.assertEqual(len(sk), 1)
            self.assertEqual(sk[0]['loai'], 'chien_luoc_vao')
            self.assertIn('60 lệnh, thắng 60%, lãi trung bình mỗi lệnh +1,20%', sk[0]['noi_dung'])
            self.assertIn('KHÔNG đặt lệnh', sk[0]['noi_dung'])
            self.assertEqual(TD.su_kien_dat(g, luc + 5 * GIO), [])                       # qua 3 gio: khong bao muon
            self.assertIn('chien_luoc_vao', CB.LOAI)
            gui = []
            bay_gio = luc + 60000 + (12 - ((luc // GIO + 7) % 24)) * GIO if False else luc + 60000
            CB.luu_cau_hinh(dict(yen_lang=dict(bat=False)), g)
            r = [x for x in CB.quet(g, bay_gio, gui=lambda t: gui.append(t) or True, coins=[]) if x['loai'] == 'chien_luoc_vao']
            self.assertEqual(len(r), 1)
            self.assertTrue(r[0]['da_gui'])
            self.assertEqual(len([t for t in gui if 'quy tắc đã kiểm thử'.upper() in t.upper()]), 1)
            self.assertIn('không phải khuyến nghị', gui[-1])
            for cam in ('nên mua', 'nên bán'):
                self.assertNotIn(cam, gui[-1].lower())
            r2 = [x for x in CB.quet(g, bay_gio + GIO, gui=lambda t: gui.append(t) or True, coins=[]) if x['loai'] == 'chien_luoc_vao']
            self.assertEqual(r2, [])                                                     # gio sau: khong gui lai


try:
    import numpy as np          # noqa: F401
    import pandas as pd         # noqa: F401
    import lavita_mo_phong as MP
    THIEU = None
except ImportError as e:
    THIEU = str(e)


@unittest.skipIf(THIEU, 'thieu thu vien: %s' % THIEU)
class ChienLuocThat(unittest.TestCase):
    """_dk_vao / _cham_cl voi bo mo phong that tren gia gia lap."""

    def test_giam_manh_roi_cham(self):
        with tempfile.TemporaryDirectory() as g:
            n0 = MP.CUA_SO_VUNG + 2 * 168 + 48 + 130
            gia = [100.0] * n0 + [90.0] + [95.0] * 80                                    # nen n0 giam 10% -> thoa 'giam_manh'
            tao(g, dict(NEARUSDT=gia[:n0 + 1]))
            db = os.path.join(g, 'data', 'btc.sqlite')
            ch = dict(vao='giam_manh', vao_n=24, vao_pct=5, vung=90, vung_khung=24, ra_giu=24, ra_cat_lo=0, ra_chot_loi=0)
            thoa, luc = TD._dk_vao(db, 'NEARUSDT', ch)
            self.assertTrue(thoa)
            self.assertEqual(luc, T0 + (n0 + 1) * GIO)
            e = dict(coin='NEARUSDT', cau_hinh=ch, luc=luc)
            self.assertIsNone(TD._cham_cl(db, e, luc + GIO))                             # chua co nen sau de khop
            c = sqlite3.connect(db)
            c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)', [('NEARUSDT', '1h', T0 + i * GIO, gia[i - 1], gia[i] * 1.001, gia[i] * 0.999, gia[i], 1, 1, 1)
                                                                              for i in range(n0 + 1, n0 + 11)])
            c.commit()
            self.assertIsNone(TD._cham_cl(db, e, luc + 10 * GIO))                        # moi giu 10 / 24 gio: lenh con mo
            c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)', [('NEARUSDT', '1h', T0 + i * GIO, gia[i - 1], gia[i] * 1.001, gia[i] * 0.999, gia[i], 1, 1, 1)
                                                                              for i in range(n0 + 11, n0 + 40)])
            c.commit()
            c.close()
            kq = TD._cham_cl(db, e, luc + 40 * GIO)
            self.assertIsNotNone(kq)
            self.assertAlmostEqual(kq['lai'], 95 / 90 - 1, delta=0.01)                   # vao 90 (gia mo nen sau), ra 95, tru phi
            self.assertFalse(TD._dk_vao(db, 'NEARUSDT', ch)[0])


if __name__ == '__main__':
    unittest.main()
