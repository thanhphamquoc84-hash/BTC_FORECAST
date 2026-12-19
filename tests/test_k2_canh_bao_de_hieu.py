# -*- coding: utf-8 -*-
"""K2 - tin canh bao gui Telegram kieu DE HIEU: 3 dong (chuyen gi / truoc day / nghia la), khong thuat ngu nang, khong loi khuyen;
ban chi tiet (noi_dung) van giu nguyen cho nhat ky; su kien khong co 'gon' van gui duoc kieu cu."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
import lavita_canh_bao_tm as CB                          # noqa: E402

BAY = 1795400000000
CAM = ('nên mua', 'nên bán', 'kiểm định lùi', 'cấu trúc đỉnh – đáy', 'ngoài mẫu', 'trung vị', 'Kiểm chứng quá khứ')


def mau():
    ds = [CB.kiem_ngoai_vung('BTCUSDT', 61120.0, BAY, dict(q05=53557.0, q95=61037.0, price_now=58030.0, created_ts=1), dict(hit90=0.88, n=365)),
          CB.kiem_ngoai_vung('ETHUSDT', 1500.0, BAY, dict(q05=1600.0, q95=1900.0, price_now=1750.0, created_ts=1), None)]
    ds += CB.kiem_gay_moc('SOLUSDT', {'4h': dict(state=0, **{'break': 1}, time=1, close=71.39), '1d': dict(state=-1, **{'break': -1}, time=1, close=70.0)})
    ds.append(CB.cap_nhat_doi('BTCUSDT', {'1h': dict(state=1), '4h': dict(state=1), '8h': dict(state=0)},
                              {'1h': [0, BAY - 3600000, 1], '4h': [0, BAY - 7200000, 1], '8h': [-1, None, 0]}, BAY)[1])
    ds.append(CB.kiem_vung_rong('BTCUSDT', 0.051, [0.03] * 60, 1.5, BAY))
    ds.append(CB.kiem_danh_muc(dict(co=True, tong=10000.0, rui_ro_1d=-1200.0, rui_ro_1d_pct=-0.12, dong=[dict(coin='BTCUSDT', mat_1d=-700.0)]), 10, BAY))
    return ds


class TinDeHieu(unittest.TestCase):
    def test_moi_loai_co_ban_gon_3_dong(self):
        ds = mau()
        self.assertEqual(len(ds), 7)
        self.assertTrue(all(ds))
        for sk in ds:
            t = CB.tin_nhan(sk)
            d = t.split('\n')
            self.assertIn(d[0][0], '🔴🟡', sk['loai'])
            self.assertTrue(d[1].startswith('KẾT LUẬN: '), t)                  # A3 mau chung: KET LUAN = cau 'nghia la'
            self.assertIn('1) CHUYỆN GÌ', t)
            self.assertTrue(d[-1].startswith('Số liệu ') and d[-1].endswith(CB.GHI_CHU), t)
            self.assertLess(len(t), 650, t)
            for cam in CAM:
                self.assertNotIn(cam, t, sk['loai'])
            self.assertTrue(sk['noi_dung'])                                        # ban chi tiet van con cho nhat ky / trang

    def test_cau_chu_tung_loai(self):
        ds = mau()
        t = CB.tin_nhan(ds[0])
        self.assertIn('BTC đi LÊN mạnh hơn dự báo'.upper(), t)
        self.assertIn('tăng 5,3% trong 24 giờ', t)
        self.assertIn('ra phía trên khoảng đó', t)
        self.assertIn('khoảng 12% số ngày', t)
        self.assertIn('ETH đi XUỐNG mạnh hơn dự báo'.upper(), CB.tin_nhan(ds[1]))
        self.assertNotIn('TRƯỚC ĐÂY', CB.tin_nhan(ds[1]))                        # chua do do dung -> khong bia cau "truoc day"
        self.assertIn('SOL vừa vượt đỉnh gần nhất (khung 4 giờ)'.upper(), CB.tin_nhan(ds[2]))
        self.assertIn('SOL vừa thủng đáy gần nhất (khung 1 ngày)'.upper(), CB.tin_nhan(ds[3]))
        self.assertIn('Xu hướng khung này đang: giảm.', CB.tin_nhan(ds[3]))
        self.assertIn('3 khung thời gian cùng đổi theo hướng LÊN'.upper(), CB.tin_nhan(ds[4]))
        self.assertIn('gấp 1,7 lần mức thường', CB.tin_nhan(ds[5]))
        self.assertIn('Danh mục của anh'.upper(), CB.tin_nhan(ds[6]))

    def test_cau_truoc_day_theo_kiem_chung(self):
        def kc(n, kl, khac):
            return {'SOLUSDT': dict(loai={'gay_moc_4h_len': dict(n=n, ket_luan=kl, khac_nen=khac)})}
        sk = lambda: CB.kiem_gay_moc('SOLUSDT', {'4h': dict(state=0, **{'break': 1}, time=1, close=71.39)})[0]      # noqa: E731
        t = CB.tin_nhan(CB.them_kiem_chung(sk(), kc(185, 'sau 24 giờ giá tăng 50% số lần – không khác bình thường: ...', False)))
        self.assertIn('   185 lần giống vậy, sau đó giá lên hay xuống cũng như mọi lúc khác.', t)
        t = CB.tin_nhan(CB.them_kiem_chung(sk(), kc(335, 'sau 24 giờ giá tăng 43% (bình thường 52%) – KHÁC bình thường rõ: 24 giờ nghiêng giảm', True)))
        self.assertIn('   335 lần giống vậy, sau đó giá có khác lúc thường: 24 giờ hay giảm.', t)
        t = CB.tin_nhan(CB.them_kiem_chung(sk(), kc(7, 'mới 7 lần trong lịch sử – chưa đủ để kết luận', False)))
        self.assertIn('   Chưa đủ số lần giống vậy để nói gì.', t)
        t = CB.tin_nhan(CB.them_kiem_chung(sk(), {}))
        self.assertIn('   Chưa đủ số lần giống vậy để nói gì.', t)

    def test_su_kien_khong_co_gon_va_ban_day_du(self):
        cu = dict(loai='gay_moc', coin='X', khoa='k', tieu_de='TIEU DE CU', noi_dung='NOI DUNG CU')
        t = CB.tin_nhan(cu)
        self.assertTrue(t.startswith('🔴 CẢNH BÁO: TIEU DE CU – '))
        self.assertIn('KẾT LUẬN: TIEU DE CU.', t)
        self.assertIn('1) CHI TIẾT\n   NOI DUNG CU', t)
        sk = mau()[2]
        t = CB.tin_nhan(sk, day_du=True)
        self.assertIn(sk['tieu_de'], t)
        self.assertIn(sk['noi_dung'], t)

    def test_gop_1_tin_moi_luot(self):
        ds = mau()[:3]
        self.assertEqual(CB.tin_gop(ds[:1]), CB.tin_nhan(ds[0]))
        t = CB.tin_gop(ds, '(hoãn) ')
        d = t.split('\n')
        self.assertTrue(d[0].startswith('(hoãn) 🔴 3 CẢNH BÁO – '))
        self.assertTrue(d[1].startswith('KẾT LUẬN: '))
        self.assertIn('1) 🔴', t)
        self.assertIn('3) ', t)
        self.assertIn('   Chuyện gì: ', t)
        self.assertLess(len(t), 4096)
        gui = []
        CB.GOP_TOI_DA, cu = 2, CB.GOP_TOI_DA
        try:
            self.assertEqual(CB._gui_gop(lambda x: gui.append(x) or True, ds), [True, True, True])
        finally:
            CB.GOP_TOI_DA = cu
        self.assertEqual(len(gui), 2)                                                  # 3 canh bao, toi da 2 / tin -> 2 tin

    def test_cac_loai_o_module_khac(self):
        import lavita_theo_doi as TD
        import lavita_rsi_btc as R
        cu, cu_r = TD.doc, R.rsi_ngay
        TD.doc = lambda goc=None: dict(cho=[dict(k='th', ma='rsi_80', coin='NIGHTUSDT', luc=BAY, rsi=81.2),
                                            dict(k='cl', nhan='dat', coin='ETHUSDT', luc=BAY, ten='Quy tắc A', qua_khu=dict(so_lenh=84, ty_le_thang=0.61, lai_tb=0.0042))])
        R.rsi_ngay = lambda c, b, coin='BTCUSDT': dict(luc=BAY, gia=61271.0, thay_doi=0.018, rsi=28.0, rsi_truoc=31.0, duoi_30=1, tren_70=0, tien_le=None)
        try:
            th = CB.tin_nhan(TD.su_kien_tinh_huong(None, BAY)[0])
            cl = CB.tin_nhan(TD.su_kien_dat(None, BAY)[0])
            g = __import__('tempfile').mkdtemp()
            os.makedirs(os.path.join(g, 'data'))
            __import__('sqlite3').connect(os.path.join(g, 'data', 'btc.sqlite')).close()
            rs = CB.tin_nhan(R.su_kien(g, BAY)[0])
        finally:
            TD.doc, R.rsi_ngay = cu, cu_r
        self.assertIn('NIGHT đang bị MUA rất mạnh (nến 1 giờ)'.upper(), th)
        self.assertIn('trên 80 là mua rất mạnh', th)
        self.assertIn('ETH: một quy tắc đã kiểm thử vừa thỏa điều kiện'.upper(), cl)
        self.assertIn('có lời ở 61% số lần', cl)
        self.assertIn('BTC bắt đầu bị bán quá mức'.upper(), rs)
        self.assertIn('ngày thứ 1 liên tiếp dưới 30', rs)
        for t in (th, cl, rs):
            self.assertIn('KHÔNG đặt lệnh', t)
            self.assertTrue(t.split('\n')[1].startswith('KẾT LUẬN: '))
            for cam in CAM:
                self.assertNotIn(cam, t)


if __name__ == '__main__':
    unittest.main()
