# -*- coding: utf-8 -*-
"""Q5 - cong cu rui ro: co vi the, beta / kich ban BTC, nhat ky quyet dinh, so sanh quy tac. Khong mang, thu muc tam."""
import os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_cong_cu as CC   # noqa: E402

GIO, NGAY = 3600000, 86400000
T0 = 1795132800000            # 00:00 UTC


class CoViThe(unittest.TestCase):
    def test_tinh_dung(self):
        r = CC.co_vi_the(10000, 1, 100, 95, phi_pct=0)
        self.assertAlmostEqual(r['tien_rui_ro'], 100)
        self.assertAlmostEqual(r['gia_tri'], 2000)                 # mat 5% cua 2000 = 100
        self.assertAlmostEqual(r['so_luong'], 20)
        self.assertAlmostEqual(r['mat_neu_cham'], 100)
        self.assertEqual(r['canh_bao'], [])

    def test_co_phi_thi_vi_the_nho_hon(self):
        self.assertLess(CC.co_vi_the(10000, 1, 100, 95, phi_pct=0.1)['gia_tri'], 2000)

    def test_gioi_han_bang_von(self):
        r = CC.co_vi_the(1000, 5, 100, 99.5, phi_pct=0)
        self.assertAlmostEqual(r['gia_tri'], 1000)
        self.assertTrue(any('lớn hơn vốn' in c for c in r['canh_bao']))
        self.assertLess(r['mat_neu_cham'], 1000 * 0.05)

    def test_canh_bao_moc_dung_trong_vung(self):
        v = dict(q05=94.0, q15=97.0, q85=103.0)
        self.assertTrue(any('TRONG vùng' in c for c in CC.co_vi_the(10000, 1, 100, 98, vung_1d=v)['canh_bao']))
        self.assertTrue(any('vùng 90%' in c for c in CC.co_vi_the(10000, 1, 100, 95, vung_1d=v)['canh_bao']))
        self.assertEqual(CC.co_vi_the(10000, 1, 100, 90, vung_1d=v)['canh_bao'], [])

    def test_dau_vao_sai(self):
        for a in ((10000, 1, 100, 100), (10000, 1, 100, 120), (0, 1, 100, 90), (10000, 0, 100, 90), ('abc', 1, 100, 90), (10000, 1, float('nan'), 90)):
            with self.assertRaises(ValueError):
                CC.co_vi_the(*a)

    def test_khong_khuyen_mua_ban(self):
        t = str(CC.co_vi_the(10000, 1, 100, 95)).lower()
        self.assertNotIn('nên mua', t)
        self.assertIn('không phải khuyến nghị', t)


class Beta(unittest.TestCase):
    def test_beta_va_ngay_btc_giam(self):
        btc = {i: (0.02 if i % 2 else -0.04) for i in range(100)}
        r = CC.beta({k: 1.5 * v for k, v in btc.items()}, btc)
        self.assertAlmostEqual(r['beta'], 1.5)
        self.assertAlmostEqual(r['tuong_quan'], 1.0)
        self.assertEqual(r['khi_btc_giam']['n'], 50)
        self.assertAlmostEqual(r['khi_btc_giam']['coin_tb'], -0.06)

    def test_thieu_lich_su_thi_khong_tinh(self):
        btc = {i: 0.01 * (i % 3 - 1) for i in range(100)}
        self.assertIsNone(CC.beta({i: 0.01 for i in range(30)}, btc))

    def test_kich_ban(self):
        b = {'BTCUSDT': dict(beta=1.0), 'ALTUSDT': dict(beta=2.0), 'MOIUSDT': None}
        k = CC.kich_ban_btc({'BTCUSDT': 1000.0, 'ALTUSDT': 1000.0, 'MOIUSDT': 500.0}, b, muc=(10, 60))
        self.assertEqual(k['thieu'], ['MOIUSDT'])
        self.assertAlmostEqual(k['beta_danh_muc'], 1.5)
        self.assertAlmostEqual(k['ds'][0]['mat'], -300.0)          # -100 - 200
        self.assertAlmostEqual(k['ds'][0]['mat_pct'], -300.0 / 2500)
        self.assertAlmostEqual(k['ds'][1]['mat'], -600.0 - 1000.0)  # ALT khong the mat qua 100%
        self.assertEqual(k['ds'][0]['nang_nhat'][0][0], 'ALTUSDT')
        self.assertFalse(CC.kich_ban_btc({'MOIUSDT': 1.0}, b)['co'])

    def test_doc_loi_suat_ngay_tu_sqlite(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, 'a.sqlite')
            c = sqlite3.connect(p)
            c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, close REAL)')
            for s, he in (('BTCUSDT', 1.0), ('ALTUSDT', 2.0)):
                g = 100.0
                for d in range(90):
                    g *= 1 + he * (0.01 if d % 2 else -0.01)
                    for h in range(24):
                        c.execute('INSERT INTO klines VALUES (?,?,?,?)', (s, '1h', T0 + d * NGAY + h * GIO, g))
            c.commit()
            c.close()
            b = CC.beta_btc(p, ['BTCUSDT', 'ALTUSDT', 'KHONGUSDT'])
            self.assertEqual(b['BTCUSDT']['beta'], 1.0)
            self.assertAlmostEqual(b['ALTUSDT']['beta'], 2.0, delta=0.05)
            self.assertIsNone(b['KHONGUSDT'])


class NhatKy(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.g = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_them_xem_xoa(self):
        r = CC.nk_them(dict(coin='btc', hanh_dong='mua', gia='100', ly_do='thử nghiệm quy tắc A', moc_dung='90'), self.g, T0)
        self.assertEqual(r['coin'], 'BTCUSDT')
        self.assertEqual(len(CC.nk_doc(self.g)), 1)
        self.assertEqual(CC.nk_xoa(r['id'], self.g), 0)
        with self.assertRaises(ValueError):
            CC.nk_xoa('khong-co', self.g)

    def test_dau_vao_sai(self):
        for d in (dict(coin='BTC', hanh_dong='mua', gia=1, ly_do='abc'),              # ly do qua ngan
                  dict(coin='BTC', hanh_dong='pha', gia=1, ly_do='ly do day du'),
                  dict(coin='../x', hanh_dong='mua', gia=1, ly_do='ly do day du'),
                  dict(coin='BTC', hanh_dong='mua', gia='x', ly_do='ly do day du')):
            with self.assertRaises(ValueError):
                CC.nk_them(d, self.g)
        self.assertEqual(CC.nk_doc(self.g), [])

    def test_doi_chieu(self):
        r = dict(luc=T0, coin='BTCUSDT', hanh_dong='mua', gia=100.0, moc_dung=90.0)
        x = CC.nk_doi_chieu(r, 110.0, 95.0, 112.0, T0 + 2 * NGAY)
        self.assertAlmostEqual(x['doi'], 0.10)
        self.assertFalse(x['cham_dung'])
        self.assertIn('THUẬN', x['nhan_xet'])
        self.assertIn('chưa nói lên', x['nhan_xet'])                 # khong cham diem dung / sai tu 1 ket qua
        y = CC.nk_doi_chieu(r, 85.0, 84.0, 101.0, T0 + NGAY)
        self.assertTrue(y['cham_dung'])
        self.assertIn('NGƯỢC', y['nhan_xet'])
        self.assertIn('Chưa có giá', CC.nk_doi_chieu(r, None)['nhan_xet'])
        self.assertNotIn('THUẬN', CC.nk_doi_chieu(dict(r, hanh_dong='giu'), 110.0)['nhan_xet'])


class SoSanh(unittest.TestCase):
    """Dung ham chay gia (khong can pandas / CSDL) de kiem phan xep hang + nhan xet."""
    def _kq(self, ch, dau, sau, lenh=40, pv=0.5, giu=0.0):
        return dict(cau_hinh=ch, tu=1, den=2, canh_bao=[], mua_giu=dict(lai=giu, sut_giam=-0.1), ngau_nhien=dict(phan_vi=pv),
                    quy_tac=dict(so_lenh=lenh, lai=(1 + dau) * (1 + sau) - 1, sut_giam=-0.2, ty_le_thang=0.5),
                    nua=[dict(lai=dau, so_lenh=lenh // 2), dict(lai=sau, so_lenh=lenh // 2)])

    def setUp(self):
        try:
            import lavita_so_sanh as SS
        except ImportError as e:                                    # can pandas (moi truong .venv)
            self.skipTest('thieu thu vien: %s' % e)
        self.SS = SS
        self.ch = lambda vao: SS.MP.chuan_hoa(dict(coin='BTCUSDT', vao=vao))

    def test_thu_hang_khong_giu_duoc(self):
        bang = {'pha_dinh': (0.30, -0.10), 'giam_manh': (0.05, 0.08)}
        r = self.SS.so_sanh(dict(ds=[dict(vao=k) for k in bang]), chay=lambda ch, db: self._kq(self.ch(ch['vao']), *bang[ch['vao']]))
        t = ' '.join(r['nhan_xet'])
        self.assertIn('KHÔNG còn đứng đầu', t)
        self.assertIn('khớp quá khứ', t)
        self.assertIn('hơn may rủi', t)
        self.assertIn('không phải khuyến nghị', t)
        self.assertEqual([x['so'] for x in r['ds']], [1, 2])

    def test_thu_hang_giu_duoc_va_quy_tac_loi(self):
        def chay(ch, db):
            if ch['vao'] == 'tren_tb':
                raise ValueError('Quá ít dữ liệu')
            return self._kq(self.ch(ch['vao']), *{'pha_dinh': (0.2, 0.1), 'giam_manh': (0.1, 0.05)}[ch['vao']], pv=0.99)
        r = self.SS.so_sanh(dict(ds=[dict(vao='pha_dinh'), dict(vao='giam_manh'), dict(vao='tren_tb')]), chay=chay)
        self.assertIn('vẫn đứng đầu', r['nhan_xet'][0])
        self.assertFalse(r['ds'][2]['co'])
        self.assertNotIn('hơn may rủi', ' '.join(r['nhan_xet']))

    def test_it_lenh_thi_khong_ket_luan(self):
        bang = {'pha_dinh': (0.30, 0.0), 'giam_manh': (0.05, 0.08)}
        r = self.SS.so_sanh(dict(ds=[dict(vao=k) for k in bang]),
                            chay=lambda ch, db: self._kq(self.ch(ch['vao']), *bang[ch['vao']], lenh=2 if ch['vao'] == 'pha_dinh' else 40))
        self.assertIn('KHÔNG đủ để kết luận', r['nhan_xet'][0])
        self.assertNotIn('tín hiệu tốt', ' '.join(r['nhan_xet']))
        self.assertIn('24 giờ', r['ds'][0]['ten'])                  # ten quy tac ghi so cu the, khong con "N gio"

    def test_so_luong_quy_tac(self):
        for ds in ([dict(vao='pha_dinh')], [dict(vao='pha_dinh')] * 6, None):
            with self.assertRaises(ValueError):
                self.SS.so_sanh(dict(ds=ds), chay=lambda ch, db: None)


class Trang(unittest.TestCase):
    def test_hop_dong(self):
        import trang_cong_cu as TC
        t = TC.TRANG
        self.assertEqual(t['ma'], 'cong-cu')
        self.assertIn('id="p-cong-cu"', t['html'])
        self.assertEqual(set(t['get']), {'tt', 'co_vi_the'})
        self.assertEqual(set(t['post']), {'nk_them', 'nk_xoa', 'so_sanh'})
        self.assertNotIn('__O__', t['html'])


if __name__ == '__main__':
    unittest.main()
