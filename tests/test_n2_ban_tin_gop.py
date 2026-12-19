# -*- coding: utf-8 -*-
"""N2 (17/12/2026) - BAN TIN SANG GOP: 1 tin 07:00 thay ban tin gon + bao cao du bao chi tiet, moi muc co dong giai thich.

1. Du so lieu -> co cac muc chinh, moi muc co dong "↳", so trong khoang gia dung voi bang forecasts, do tin cay tinh dung.
2. Thieu cot / thieu file -> khong nem loi, van co TOM TAT.
3. Khong co loi khuyen mua / ban.
4. gui() mac dinh dung ban gop; kieu 'gon' -> ban gon nhu K1; luu_cau_hinh kiem kieu.
5. Bot: /bantin = ban gop, /bantin gon = ban gon.
6. pipeline.daily_job(gui=False): van cap nhat du lieu nhung KHONG gui bao cao chi tiet.
"""
import json, os, sqlite3, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien'), os.path.join(GOC, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)
import lavita_ban_tin as BT                                   # noqa: E402
from lavita.tin import lavita_ban_tin_gop as GOP               # noqa: E402
from test_d4_ban_tin import tao, ms, COINS                    # noqa: E402

GIO = 3600000


def tao_du(g, bay_gio):
    """Du lieu day du: nen 1 gio 200 gio, du bao 1d / 1w moi nhat + 20 lan da cham moi khung, xu huong co moc."""
    os.makedirs(os.path.join(g, 'data'))
    os.makedirs(os.path.join(g, 'reports'))
    c = sqlite3.connect(os.path.join(g, 'data', 'btc.sqlite'))
    c.execute('CREATE TABLE klines (symbol TEXT, interval TEXT, open_time INTEGER, open REAL, high REAL, low REAL, close REAL, volume REAL, quote_volume REAL, taker_buy_base REAL)')
    c.execute('CREATE TABLE forecasts (id INTEGER PRIMARY KEY, symbol TEXT, created_ts INTEGER, horizon TEXT, target_ts INTEGER, price_now REAL, '
              'q05 REAL, q15 REAL, q50 REAL, q85 REAL, q95 REAL, p_up REAL, sigma_base REAL, model TEXT, actual REAL, hit70 INTEGER, hit90 INTEGER, '
              'up_correct INTEGER, pinball REAL, scored_ts INTEGER)')
    t0 = bay_gio // GIO * GIO - 200 * GIO
    for s, p0 in (('BTCUSDT', 50000.0), ('ETHUSDT', 2000.0)):
        c.executemany('INSERT INTO klines VALUES (?,?,?,?,?,?,?,?,?,?)', [(s, '1h', t0 + i * GIO, p0, p0, p0, p0, 1, 1, 1) for i in range(200)])
    moi = bay_gio - GIO
    dong = []
    for s, p0 in (('BTCUSDT', 50000.0), ('ETHUSDT', 2000.0)):
        for hz, r in (('1d', 0.02), ('1w', 0.08)):
            dong.append((s, moi, hz, p0, p0 * (1 - 1.6 * r), p0 * (1 - r), p0, p0 * (1 + r), p0 * (1 + 1.6 * r), 0.5, 'base', None, None, None, None))
            for i in range(20):                                          # 20 lan da cham: trung 70% 15/20, 90% 18/20, dung chieu 10/20
                dong.append((s, moi - (i + 30) * GIO, hz, p0, p0, p0, p0, p0, p0, 0.5, 'base', int(i < 15), int(i < 18), i % 2, moi))
    c.executemany('INSERT INTO forecasts (symbol, created_ts, horizon, price_now, q05, q15, q50, q85, q95, p_up, model, hit70, hit90, up_correct, scored_ts) '
                  'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', dong)
    c.commit()
    c.close()
    xh = {'1h': dict(state=1), '4h': dict(state=1), '1d': dict(state=-1, close=50000.0, swing_hi=55000.0, swing_lo=45000.0, div=1, overext=0),
          '1w': dict(state=-1, close=50000.0, swing_hi=60000.0, swing_lo=40000.0, div=0, overext=0)}
    with open(os.path.join(g, 'reports', 'xu_huong_hien_tai.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(coin=dict(BTCUSDT=xh, ETHUSDT={'1d': dict(state=-1)})), f)


class BanTinGop(unittest.TestCase):
    def test_du_so_lieu(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 12, 17, 7, 5)
            tao_du(g, b)
            t = GOP.noi_dung_gop(g, b, coins=COINS)
            self.assertTrue(t.startswith('BẢN TIN SÁNG – thứ Năm 17/12/2026'))
            for muc in ('TÓM TẮT', 'KHOẢNG GIÁ BTC THEO DỰ BÁO', 'XU HƯỚNG BTC VÀ MỐC ĐẢO CHIỀU', 'CÁC COIN ĐANG THEO DÕI', 'DỰ BÁO GẦN ĐÂY ĐÚNG ĐẾN ĐÂU'):
                self.assertIn(muc, t)
            self.assertIn('1 ngày tới: 49.000 – 51.000 (70%) · 48.400 – 51.600 (90%) · tức khoảng ±2,0% quanh giá', t)
            self.assertIn('1 tuần tới: 46.000 – 54.000 (70%)', t)
            self.assertIn('đổi sang TĂNG nếu nến ngày đóng trên 55.000 (cách giá đóng nến gần nhất +10,0%)', t)
            self.assertIn('Phân kỳ dương', t)
            self.assertIn('hồi trong xu hướng giảm', t)                                  # ngan han tang, ngay + tuan giam
            self.assertIn('1 ngày: vùng 70% trúng 75% · vùng 90% trúng 90% · đoán chiều đúng 50%', t)
            self.assertIn('tung đồng xu', t)
            self.assertIn('ETH 2.000,0 · 24 giờ +0,0% · dao động 1 ngày ±2,0%', t)
            self.assertGreaterEqual(t.count('↳'), 5)
            thap = t.lower()
            for cam in ('nên mua', 'nên bán', 'hãy mua', 'hãy bán', 'khuyến nghị mua'):
                self.assertNotIn(cam, thap)

    def test_thieu_so_lieu_khong_loi(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 11, 23, 7)
            tao(g, b)                                     # bang forecasts thieu cot gia / phan vi
            t = GOP.noi_dung_gop(g, b, coins=COINS)
            self.assertIn('TÓM TẮT', t)
            self.assertNotIn('KHOẢNG GIÁ BTC', t)
        with tempfile.TemporaryDirectory() as g:
            t = GOP.noi_dung_gop(g, ms(2026, 11, 23, 7), coins=COINS)        # thu muc trong
            self.assertTrue(t.startswith('BẢN TIN SÁNG'))

    def test_tuan(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 12, 20, 8)
            tao_du(g, b)
            self.assertIn('TUẦN QUA', GOP.noi_dung_gop(g, b, tuan=True, coins=COINS))

    def test_gui_mac_dinh_gop_va_kieu_gon(self):
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 12, 17, 7, 5)
            tao_du(g, b)
            ra = []
            self.assertTrue(BT.gui(g, b, gui_ham=lambda t: ra.append(t) or True, coins=COINS))
            self.assertIn('↳', '\n'.join(ra))
            BT.luu_cau_hinh({'kieu': 'gon'}, g)
            ra = []
            BT.gui(g, b, gui_ham=lambda t: ra.append(t) or True, coins=COINS)
            self.assertNotIn('↳', '\n'.join(ra))
            self.assertIn('TÓM TẮT', '\n'.join(ra))
            with self.assertRaises(ValueError):
                BT.luu_cau_hinh({'kieu': 'khac'}, g)

    def test_bot(self):
        import lavita_bot_telegram as BOT
        with tempfile.TemporaryDirectory() as g:
            b = ms(2026, 12, 17, 12)
            tao_du(g, b)
            self.assertIn('↳', BOT.tra_loi('/bantin chu', g, b))
            gon = BOT.tra_loi('/bantin gon', g, b)
            self.assertIn('TÓM TẮT', gon)
            self.assertNotIn('↳', gon)
            self.assertIn('"gon"', BOT.TRO_GIUP)


def _tn_dong(ten, sau_phi, hon='−0,004% · không hơn'):
    return [ten, '10', '30%', '+0,0%', hon, sau_phi, '1.000', '35%', '+0,050%', hon, sau_phi]


class ChienLuoc(unittest.TestCase):
    def _tao(self, g, sau_phi='−0,066%'):
        os.makedirs(os.path.join(g, 'reports', 'nghien_cuu'))
        os.makedirs(os.path.join(g, 'reports', 'chien_luoc'))
        bang = [dict(tieu_de='Nến 15m của BTC – trước 2024 và từ 2024', dong=[
            _tn_dong('Phá biên đầu phiên (ORB)', sau_phi, '+0,001% · mô hình hơn'), _tn_dong('Hồi quy về VWAP', '−0,133%')])]
        with open(os.path.join(g, 'reports', 'nghien_cuu', 'trong_ngay.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(bang=bang), f)
        with open(os.path.join(g, 'reports', 'chien_luoc', 'ket_qua.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(tao_luc=ms(2026, 12, 13, 7), so_quy_tac=27, ds=[dict(coin='BTCUSDT', co=True, nhan='khong_dat', mua_giu=0.117,
                      ngoai_mau=dict(so_lenh=132, ty_le_thang=0.4167, lai_tb=-0.0033, lai=-0.464))]), f)

    def test_muc_chien_luoc(self):
        with tempfile.TemporaryDirectory() as g:
            self._tao(g)
            t = '\n'.join(GOP.muc_chien_luoc(g))
            self.assertIn('ORB – phá biên đầu phiên: 1.000 lệnh, thắng 35%, lời TB +0,050%/lệnh trước phí, −0,066%/lệnh SAU phí · đoán chiều tốt hơn', t)
            self.assertIn('Hồi quy về trung bình (VWAP ±2σ): 1.000 lệnh', t)
            self.assertIn('Quét thanh khoản (PDH/PDL, biên phiên Á): chưa kiểm định', t)        # khong co trong ket qua
            self.assertIn('Dòng lệnh (CVD, sổ lệnh): chưa kiểm định (cần dữ liệu', t)
            self.assertIn('132 lệnh, thắng 42%, lời TB −0,3%/lệnh, cộng dồn −46,4% (mua rồi giữ cùng giai đoạn +11,7%) · KHÔNG ĐẠT', t)
            self.assertIn('đo 13/12/2026', t)
            self.assertIn('Chưa quy tắc nào đã đo có lời sau phí', t)

    def test_co_mo_hinh_loi_sau_phi(self):
        with tempfile.TemporaryDirectory() as g:
            self._tao(g, sau_phi='+0,010%')
            t = '\n'.join(GOP.muc_chien_luoc(g))
            self.assertIn('Có mô hình lời sau phí', t)
            self.assertNotIn('Chưa quy tắc nào', t)

    def test_khong_co_ket_qua(self):
        with tempfile.TemporaryDirectory() as g:
            self.assertEqual(GOP.muc_chien_luoc(g), [])


try:
    import pandas  # noqa: F401
    from btcf import pipeline as PL
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False


@unittest.skipUnless(CO_PANDAS, 'can pandas (.venv)')
class DailyJob(unittest.TestCase):
    def test_khong_gui_khi_gop(self):
        cu = {k: getattr(PL, k) for k in ('symbols', 'update_data', 'daily_report', 'send_telegram')}
        goi = []
        try:
            PL.symbols = lambda cfg: [{'symbol': 'BTCUSDT', 'watch': True}]
            PL.update_data = lambda *a, **k: goi.append('cap_nhat')
            PL.daily_report = lambda *a, **k: ['bao cao']
            PL.send_telegram = lambda cfg, m: goi.append('gui')
            PL.daily_job(None, None, gui=False)
            self.assertEqual(goi, ['cap_nhat'])
            PL.daily_job(None, None)
            self.assertEqual(goi, ['cap_nhat', 'cap_nhat', 'gui'])
        finally:
            for k, v in cu.items():
                setattr(PL, k, v)


if __name__ == '__main__':
    unittest.main()
