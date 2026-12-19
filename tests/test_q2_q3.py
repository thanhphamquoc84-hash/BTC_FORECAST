# -*- coding: utf-8 -*-
"""Q2 (bot Telegram chi doc + giam sat) va Q3 (canh bao tu dong): khong mang, khong Telegram that, thu muc tam."""
import datetime, json, os, sqlite3, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_bot_telegram as BOT   # noqa: E402
import lavita_canh_bao_tm as CB     # noqa: E402

GIO, NGAY = 3600000, 86400000
T0 = int(datetime.datetime(2026, 11, 21, 12, 0).timestamp() * 1000)       # 12:00 trua gio may (ngoai gio yen lang)


def goc_tam(t, du_bao_moi=T0 - GIO, gia=100.0, vung_cu=(96.0, 104.0), xh=None):
    """Thu muc du an gia: sqlite co 1 nen 1h moi nhat + du bao 1d cu (dich = gio dong nen) + du bao moi; reports/xu_huong_hien_tai.json."""
    d = tempfile.mkdtemp(dir=t)
    os.makedirs(os.path.join(d, 'data'))
    os.makedirs(os.path.join(d, 'reports'))
    c = sqlite3.connect(os.path.join(d, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, close REAL)')
    c.execute('CREATE TABLE forecasts (symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL)')
    c.execute("INSERT INTO klines VALUES ('BTCUSDT','1h',?,?)", (T0 - GIO, gia))
    c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,'1d',?,100,?,98,100,102,?)", (T0 - NGAY, T0, vung_cu[0], vung_cu[1]))
    for i in range(60):                                   # 60 du bao 1d cu, vung ±2%
        c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,'1d',?,100,96,98,100,102,104)", (du_bao_moi - (i + 2) * 6 * GIO, 0))
    c.execute("INSERT INTO forecasts VALUES ('BTCUSDT',?,'1d',?,100,96,98,100,102,104)", (du_bao_moi, du_bao_moi + NGAY))
    c.commit()
    c.close()
    with open(os.path.join(d, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(du_lieu_den=T0 - GIO, coin={'BTCUSDT': xh or {}}), f)
    return d


class Tam(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = self._t.name

    def tearDown(self):
        self._t.cleanup()


class KiemThuan(unittest.TestCase):
    def test_ngoai_vung(self):
        cu = dict(created_ts=1, price_now=100.0, q05=96.0, q95=104.0)
        self.assertIsNone(CB.kiem_ngoai_vung('BTCUSDT', 100.0, T0, cu))
        self.assertIsNone(CB.kiem_ngoai_vung('BTCUSDT', 90.0, T0, None))               # khong co du bao cu -> khong bao
        sk = CB.kiem_ngoai_vung('BTCUSDT', 90.0, T0, cu, dict(n=365, hit90=0.88))
        self.assertIn('DƯỚI', sk['tieu_de'])
        self.assertIn('-10,0%', sk['noi_dung'])
        self.assertIn('trúng 88%', sk['noi_dung'])
        self.assertIn('chưa đo', CB.kiem_ngoai_vung('BTCUSDT', 110.0, T0, cu)['noi_dung'])   # chua kiem dinh -> noi ro

    def test_gay_moc_chi_khung_lon(self):
        xh = {'1h': dict(state=-1, time=1, close=99.0, **{'break': -1}), '1d': dict(state=-1, time=2, close=99.0, **{'break': -1}),
              '1w': dict(state=1, time=3, close=99.0, **{'break': 0})}
        sk = CB.kiem_gay_moc('BTCUSDT', xh)
        self.assertEqual([x['khoa'] for x in sk], ['BTCUSDT|1d|2|-1'])
        self.assertIn('thủng đáy', sk[0]['tieu_de'])

    def test_doi_nhieu_khung(self):
        st = lambda a, b, c, d: {'1h': dict(state=a), '4h': dict(state=b), '8h': dict(state=c), '1d': dict(state=d)}   # noqa: E731
        doi, sk = CB.cap_nhat_doi('BTCUSDT', st(1, 1, 1, 1), None, T0)
        self.assertIsNone(sk)                                                           # lan dau: khong bao
        doi, sk = CB.cap_nhat_doi('BTCUSDT', st(-1, -1, 1, 1), doi, T0 + GIO)
        self.assertIsNone(sk)                                                           # moi 2 khung
        doi, sk = CB.cap_nhat_doi('BTCUSDT', st(-1, -1, 0, 1), doi, T0 + 2 * GIO)
        self.assertIn('3 khung', sk['tieu_de'])
        self.assertIn('XUỐNG', sk['tieu_de'])
        doi, sk = CB.cap_nhat_doi('BTCUSDT', st(-1, -1, 0, 1), doi, T0 + 3 * GIO)
        self.assertIsNone(sk)                                                           # khong co gi moi doi -> khong bao lai
        doi, sk = CB.cap_nhat_doi('BTCUSDT', st(-1, -1, 0, 1), doi, T0 + 30 * GIO)
        self.assertIsNone(sk)

    def test_vung_rong(self):
        self.assertIsNone(CB.kiem_vung_rong('BTCUSDT', 0.05, [0.02] * 10))              # it mau -> khong ket luan
        self.assertIsNone(CB.kiem_vung_rong('BTCUSDT', 0.025, [0.02] * 60))
        self.assertIn('2,5 lần', CB.kiem_vung_rong('BTCUSDT', 0.05, [0.02] * 60, lap=T0)['noi_dung'])

    def test_yen_lang(self):
        yl = dict(bat=True, tu=22, den=7)
        gio = lambda h: int(datetime.datetime(2026, 11, 21, h, 30).timestamp() * 1000)   # noqa: E731
        self.assertTrue(CB.trong_yen_lang(yl, gio(23)))
        self.assertTrue(CB.trong_yen_lang(yl, gio(3)))
        self.assertFalse(CB.trong_yen_lang(yl, gio(12)))
        self.assertFalse(CB.trong_yen_lang(dict(yl, bat=False), gio(23)))


class Quet(Tam):
    def test_bao_1_lan_roi_chong_trung(self):
        g = goc_tam(self.t, gia=90.0)
        tin = []
        ra = CB.quet(g, T0, lambda t: tin.append(t) or True, ['BTCUSDT'])
        self.assertEqual([x['loai'] for x in ra], ['ngoai_vung_90'])
        self.assertTrue(ra[0]['da_gui'])
        self.assertEqual(len(tin), 1)
        self.assertIn('khuyến nghị đầu tư', tin[0])
        self.assertEqual(CB.quet(g, T0 + GIO, lambda t: tin.append(t) or True, ['BTCUSDT']), [])              # gio sau: khong bao lai
        self.assertEqual(len(tin), 1)
        self.assertEqual(len(CB.doc(g)['nhat_ky']), 1)

    def test_trong_vung_khong_bao(self):
        tin = []
        self.assertEqual(CB.quet(goc_tam(self.t, gia=101.0), T0, lambda t: tin.append(t) or True, ['BTCUSDT']), [])
        self.assertEqual(tin, [])

    def test_gio_yen_lang_hoan_tin_thuong_gui_tin_cao(self):
        dem = int(datetime.datetime(2026, 11, 21, 23, 0).timestamp() * 1000)
        g = goc_tam(self.t, gia=90.0)
        doi = {'BTCUSDT': {'1h': [1, None, 0], '4h': [1, None, 0], '8h': [1, None, 0]}}
        CB._ghi(dict(doi=doi), g)
        with open(os.path.join(g, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(coin={'BTCUSDT': {k: dict(state=-1) for k in ('1h', '4h', '8h')}}), f)
        tin = []
        ra = {x['loai']: x for x in CB.quet(g, dem, lambda t: tin.append(t) or True, ['BTCUSDT'])}
        self.assertTrue(ra['ngoai_vung_90']['da_gui'])                                   # uu tien cao: gui ngay
        self.assertFalse(ra['doi_nhieu_khung']['da_gui'])                                # thuong: hoan
        self.assertEqual(len(tin), 1)
        sang = int(datetime.datetime(2026, 11, 22, 8, 0).timestamp() * 1000)
        CB.quet(g, sang, lambda t: tin.append(t) or True, ['BTCUSDT'])
        self.assertTrue(any('hoãn từ giờ yên lặng' in t for t in tin))
        self.assertEqual(CB.doc(g)['cho'], [])

    def test_tat_loai_va_tat_tat_ca(self):
        g = goc_tam(self.t, gia=90.0)
        CB.luu_cau_hinh(dict(loai=dict(ngoai_vung_90=False)), g)
        self.assertEqual(CB.quet(g, T0, lambda t: True, ['BTCUSDT']), [])
        CB.luu_cau_hinh(dict(bat=False, loai=dict(ngoai_vung_90=True)), g)
        self.assertEqual(CB.quet(g, T0, lambda t: True, ['BTCUSDT']), [])

    def test_cau_hinh_sai_bi_tu_choi(self):
        g = goc_tam(self.t)
        with self.assertRaises(ValueError):
            CB.luu_cau_hinh(dict(yen_lang=dict(tu=25)), g)
        ch = CB.luu_cau_hinh(dict(loai=dict(la=True), khoa_la=1, yen_lang=dict(tu=21)), g)
        self.assertNotIn('la', ch['loai'])
        self.assertNotIn('khoa_la', ch)
        self.assertEqual(ch['yen_lang']['tu'], 21)


class GiamSat(Tam):
    def test_khong_van_de(self):
        self.assertEqual(BOT.giam_sat(goc_tam(self.t), T0), [])

    def test_so_lieu_cu_va_chay_lau(self):
        g = goc_tam(self.t, du_bao_moi=T0 - 9 * GIO)
        khoa = os.path.join(g, 'data', 'lich.khoa')
        open(khoa, 'w').close()
        os.utime(khoa, (T0 / 1000 - 3 * 3600,) * 2)
        vd = dict(BOT.giam_sat(g, T0))
        self.assertIn('9 giờ', vd['so_lieu_cu'])
        self.assertIn('180 phút', vd['chay_lau'])

    def test_nhac_lai_va_bao_het(self):
        vd = [('so_lieu_cu', 'cũ')]
        gui, db = BOT.can_bao(vd, {}, T0)
        self.assertEqual(len(gui), 1)
        gui, db = BOT.can_bao(vd, db, T0 + GIO)
        self.assertEqual(gui, [])                                                        # chua den gio nhac lai
        gui, db = BOT.can_bao(vd, db, T0 + 7 * GIO)
        self.assertEqual(len(gui), 1)
        gui, db = BOT.can_bao([], db, T0 + 8 * GIO)
        self.assertTrue(gui[0].startswith('✅'))
        self.assertEqual(db, {})

    def test_tin_giam_sat_mau_chung(self):
        vd = [('so_lieu_cu', 'Dự báo mới nhất lập cách đây 5 giờ.'), ('csdl', 'Không đọc được cơ sở dữ liệu (X).')]
        gui, db = BOT.can_bao(vd, {}, T0)
        t = BOT.tin_giam_sat(gui, vd, T0).split('\n')
        self.assertTrue(t[0].startswith('⚠ GIÁM SÁT MÁY – '))
        self.assertEqual(t[1], 'KẾT LUẬN: 2 vấn đề – số liệu cũ; không đọc được cơ sở dữ liệu.')
        self.assertIn('1) SỐ LIỆU CŨ', t)
        self.assertTrue(any(x.startswith('   → Xử lý: ') for x in t))
        self.assertNotIn('khuyến nghị', '\n'.join(t))
        gui, db = BOT.can_bao([], db, T0 + GIO)
        self.assertTrue(BOT.tin_giam_sat(gui, [], T0 + GIO).startswith('✅ GIÁM SÁT MÁY – '))
        self.assertIsNone(BOT.tin_giam_sat([], [], T0))


class Bot(Tam):
    def test_chi_tra_loi_dung_chat(self):
        tin = []
        cn = [dict(update_id=5, message=dict(chat=dict(id=999), text='/trogiup')),          # nguoi la
              dict(update_id=6, message=dict(chat=dict(id=111), text='/trogiup')),
              dict(update_id=7, message=dict(chat=dict(id=111)))]                           # khong co chu
        off, tra, bo = BOT.xu_ly(cn, '111', tin.append, self.t, T0)
        self.assertEqual((off, tra, bo), (8, 1, 2))
        self.assertEqual(len(tin), 1)
        self.assertIn('/xuhuong', tin[0])

    def test_lenh_la_va_khong_phai_lenh(self):
        self.assertEqual(BOT.tra_loi('xin chào', self.t, T0), BOT.TRO_GIUP)
        self.assertEqual(BOT.tra_loi('/../../etc', self.t, T0), BOT.TRO_GIUP)
        self.assertEqual(BOT.tra_loi('', self.t, T0), BOT.TRO_GIUP)

    def test_suc_khoe_bao_so_lieu_cu(self):
        t = BOT.tra_loi('/suckhoe', goc_tam(self.t, du_bao_moi=T0 - 9 * GIO), T0)
        self.assertIn('9 giờ', t)
        self.assertIn('KẾT LUẬN: Ổn – không thấy vấn đề', BOT.tra_loi('/suckhoe', goc_tam(self.t), T0))

    def test_canh_bao_va_coin_khong_co(self):
        g = goc_tam(self.t, gia=90.0)
        self.assertIn('Chưa có cảnh báo', BOT.tra_loi('/canhbao', g, T0))
        CB.quet(g, T0, lambda t: True, ['BTCUSDT'])
        self.assertIn('BTC ĐI XUỐNG MẠNH HƠN DỰ BÁO', BOT.tra_loi('/canhbao', g, T0))           # B5 mau chung
        self.assertIn('Không có số liệu', BOT.tra_loi('/khongco', self.t, T0))

    def test_loi_trong_lenh_khong_lam_chet_bot_va_khong_lo_chi_tiet(self):
        cu, BOT.tra_loi = BOT.tra_loi, lambda *a: (_ for _ in ()).throw(RuntimeError('bi mat 123:ABC'))
        try:
            tin = []
            BOT.xu_ly([dict(update_id=1, message=dict(chat=dict(id=1), text='/btc'))], '1', tin.append)
        finally:
            BOT.tra_loi = cu
        self.assertIn('RuntimeError', tin[0])
        self.assertNotIn('bi mat', tin[0])

    def test_cat_tin_dai(self):
        ds = BOT.cat('\n'.join(['x' * 100] * 100))
        self.assertGreater(len(ds), 1)
        self.assertTrue(all(len(x) <= BOT.TG_MAX for x in ds))

    def test_khong_co_lenh_ghi(self):
        with open(os.path.join(GOC, 'lavita', 'tin', 'lavita_bot_telegram.py'), encoding='utf-8') as f:
            src = f.read()
        for cam in ('subprocess', 'os.system', 'luu_cau_hinh', 'schtasks', 'INSERT ', 'UPDATE ', 'DELETE '):
            self.assertNotIn(cam, src)


class TrangTM(unittest.TestCase):
    def test_hop_dong(self):
        import trang_canh_bao_tm as TM
        self.assertEqual(TM.TRANG['ma'], 'canh-bao-tm')
        self.assertIn('id="p-canh-bao-tm"', TM.TRANG['html'])
        self.assertEqual(set(TM.TRANG['get']), {'tt', 'ban_tin'})
        self.assertEqual(set(TM.TRANG['post']), {'luu', 'ban_tin_luu', 'ban_tin_gui'})


if __name__ == '__main__':
    unittest.main()
