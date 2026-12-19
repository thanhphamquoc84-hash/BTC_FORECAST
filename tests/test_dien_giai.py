# -*- coding: utf-8 -*-
"""Q1 - dien giai ket qua: ham thuan, du lieu gia lap trong test (khong mang, khong CSDL)."""
import os, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import dien_giai as DG   # noqa: E402

GIO = 3600000
T0 = 1795000000000


def vung(g=100.0, rong=0.02, lap=T0, gio=24):
    return dict(gia=g, q05=g * (1 - 2 * rong), q15=g * (1 - rong), q50=g, q85=g * (1 + rong), q95=g * (1 + 2 * rong), lap=lap, den=lap + gio * GIO)


def dong(khung='1d', st=1, kc='khong', kd=(300, 0.71, 0.90), v=True, doi_tu=None, gio=24):
    r = dict(khung=khung, ten=DG.TEN[khung])
    if st is not None:
        r.update(state=st, xu_huong=DG.TT[st], score=2 * st, ly_do=[dict(diem=st, chu='đỉnh và đáy cao dần')],
                 moc=dict(loai='gay', gia=95.0, chu='Gãy cấu trúc tăng nếu nến ngày đóng dưới 95,00'), canh_bao=[], doi_tu=doi_tu,
                 kiem_chung=dict(ma=kc, chu='nghiêng tăng – đã kiểm chứng' if kc == 'co' else 'trạng thái mô tả, chưa có giá trị dự báo'))
    if v:
        r['vung'] = vung(gio=gio)
        r['do_dung'] = dict(kd=dict(n=kd[0], hit70=kd[1], hit90=kd[2]) if kd else None, tt=None)
    return r


class MucTin(unittest.TestCase):
    def test_cac_muc(self):
        f = lambda n, a, b: DG.muc_tin(dict(kd=dict(n=n, hit70=a, hit90=b)))['ma']   # noqa: E731
        self.assertEqual(f(300, 0.71, 0.90), 'cao')
        self.assertEqual(f(50, 0.71, 0.90), 'vua')            # it mau -> khong the "cao"
        self.assertEqual(f(300, 0.62, 0.86), 'vua')
        self.assertEqual(f(300, 0.55, 0.80), 'thap')
        self.assertEqual(DG.muc_tin(None)['ma'], 'chua')
        self.assertEqual(DG.muc_tin(dict(kd=None, tt=dict(n=12, hit70=0.6, hit90=0.9)))['ma'], 'chua')

    def test_thap_noi_ro_hep_hay_rong(self):
        self.assertIn('HẸP', DG.muc_tin(dict(kd=dict(n=300, hit70=0.55, hit90=0.80)))['ly_do'])
        self.assertIn('RỘNG', DG.muc_tin(dict(kd=dict(n=300, hit70=0.85, hit90=0.99)))['ly_do'])


class ViTri(unittest.TestCase):
    def test_vi_tri(self):
        v = vung()
        self.assertEqual(DG.vi_tri(100, v), 'giữa vùng 70%')
        self.assertEqual(DG.vi_tri(95, v), 'dưới cả vùng 90%')
        self.assertEqual(DG.vi_tri(103, v), 'trên vùng 70%, còn trong vùng 90%')
        self.assertIsNone(DG.vi_tri(None, v))


class DienGiai(unittest.TestCase):
    def test_khong_so_lieu(self):
        d = DG.dien_giai('ABCUSDT', [])
        self.assertFalse(d['co'])
        self.assertIn('Chưa có số liệu', DG.van_ban(d))

    def test_con_so_dung(self):
        d = DG.dien_giai('BTCUSDT', [dong()], bay_gio=T0 + GIO)
        t = DG.van_ban(d)
        self.assertIn('98,00 – 102,00', t)                    # vung 70%
        self.assertIn('96,00 – 104,00', t)                    # vung 90%
        self.assertIn('-2,0% … +2,0%', t)
        self.assertIn('CAO', t)
        self.assertNotIn('SỐ LIỆU CŨ', t)
        self.assertIn(DG.GHI_CHU, t)

    def test_xu_huong_chua_kiem_chung_khong_duoc_coi_la_du_bao(self):
        t = DG.van_ban(DG.dien_giai('BTCUSDT', [dong(kc='khong')]))
        self.assertIn('chưa có giá trị dự báo', t)
        self.assertIn('KHÔNG đoán được', t)
        t2 = DG.van_ban(DG.dien_giai('BTCUSDT', [dong(kc='co')]))
        self.assertIn('đã kiểm chứng', t2)
        self.assertNotIn('KHÔNG đoán được', t2)

    def test_so_lieu_cu_va_qua_han(self):
        d = DG.dien_giai('BTCUSDT', [dong('1h', gio=1), dong('1d')], bay_gio=T0 + 9 * GIO)
        self.assertTrue(any('SỐ LIỆU CŨ' in x and '9 giờ' in x for x in d['luu_y']))
        self.assertTrue(d['khung'][0]['het_han'])
        self.assertFalse(d['khung'][1]['het_han'])

    def test_xu_huong_cu_hon_du_bao(self):
        r = dong('1d')
        r['luc'] = T0 - 10 * GIO
        self.assertTrue(any('XU HƯỚNG CŨ' in x and '10 giờ' in x for x in DG.dien_giai('BTCUSDT', [r])['luu_y']))
        r['luc'] = T0 - GIO
        self.assertFalse(any('XU HƯỚNG CŨ' in x for x in DG.dien_giai('BTCUSDT', [r])['luu_y']))

    def test_b1_mau_chung_tin_coin_va_khung(self):
        d = DG.dien_giai('BTCUSDT', [dong('1h', -1), dong('1d', 1, kc='khong')], bay_gio=T0 + GIO)
        t = DG.tin_coin(d).split('\n')
        self.assertRegex(t[0], r'^BTC – ĐỌC KẾT QUẢ – \d\d:\d\d \d\d/\d\d$')
        self.assertTrue(t[1].startswith('KẾT LUẬN: Giá '))
        self.assertIn('1) KHOẢNG GIÁ 1 NGÀY TỚI', t)
        self.assertIn('2) XU HƯỚNG THEO KHUNG', t)
        self.assertTrue(t[-1].startswith('Số liệu ') and t[-1].endswith(DG.GHI_CHU))
        k = next(x for x in d['khung'] if x['khung'] == '1d')
        t = DG.tin_khung(d, k).split('\n')
        self.assertIn('KHUNG 1 NGÀY', t[0])
        self.assertIn('7/10 lần trong', t[1])
        self.assertIn('chỉ mô tả', t[1])
        self.assertTrue(t[-1].startswith('Số liệu '))
        self.assertIn('Chưa có số liệu', DG.tin_coin(DG.dien_giai('ABCUSDT', [])))

    def test_khung_nguoc_nhau(self):
        d = DG.dien_giai('BTCUSDT', [dong('1h', -1), dong('4h', -1), dong('1d', 1), dong('1w', 1)])
        self.assertTrue(any('NGƯỢC' in x for x in d['tom_tat']))
        d2 = DG.dien_giai('BTCUSDT', [dong('1h', 1), dong('1d', 1)])
        self.assertTrue(any('đồng thuận' in x for x in d2['tom_tat']))

    def test_luu_y_muc_tin_thap_va_chua_do(self):
        d = DG.dien_giai('BTCUSDT', [dong('1d', kd=(300, 0.5, 0.8)), dong('1w', kd=None)])
        self.assertTrue(any('THẤP' in x and '1 ngày' in x for x in d['luu_y']))
        self.assertTrue(any('CHƯA ĐO' in x and '1 tuần' in x for x in d['luu_y']))

    def test_kich_ban_va_rui_ro(self):
        d = DG.dien_giai('BTCUSDT', [dong('1d')])
        self.assertTrue(any('đóng dưới 95,00' in x for x in d['kich_ban']))
        self.assertTrue(any('1 trong 20' in x and '96,00' in x and '-4,0%' in x for x in d['kich_ban']))

    def test_thay_doi(self):
        cu = dict(gia=100.0, q15=99.0, q85=101.0)             # truoc ±1%, nay ±2% -> rong ra
        d = DG.dien_giai('BTCUSDT', [dong('1d', doi_tu='GIẢM')], truoc={'1d': {'1 ngày trước': cu}})
        t = ' '.join(d['thay_doi'])
        self.assertIn('RỘNG ra', t)
        self.assertIn('chưa có dự báo cũ để so', t)           # 1 tuan truoc thieu -> noi ro, khong bia
        self.assertIn('từ GIẢM sang TĂNG', t)

    def test_khong_co_loi_khuyen_mua_ban(self):
        d = DG.dien_giai('BTCUSDT', [dong(k, s) for k, s in (('1h', 1), ('4h', -1), ('1d', 0), ('1w', 1))],
                         truoc={'1d': {'1 ngày trước': dict(gia=100.0, q15=97.0, q85=103.0)}}, bay_gio=T0 + 5 * GIO)
        t = DG.van_ban(d).lower()
        for cam in ('nên mua', 'nên bán', 'khuyên mua', 'khuyên bán', 'chắc chắn tăng', 'chắc chắn giảm'):
            self.assertNotIn(cam, t)

    def test_van_ban_ngan(self):
        d = DG.dien_giai('BTCUSDT', [dong('1d')])
        ngan, dai = DG.van_ban(d, day_du=False), DG.van_ban(d)
        self.assertLess(len(ngan), len(dai))
        self.assertNotIn('<', dai)                            # van ban thuan, khong HTML


class HoiDap(unittest.TestCase):
    def test_du_cau_va_vi_du_tu_so_that(self):
        d = DG.dien_giai('BTCUSDT', [dong('1d')])
        ds = DG.hoi_dap(d)
        self.assertGreaterEqual(len(ds), 15)
        self.assertTrue(any(x['vi_du'] and '98,00 – 102,00' in x['vi_du'] for x in ds))

    def test_khong_so_lieu_thi_khong_co_vi_du(self):
        ds = DG.hoi_dap(None)
        self.assertGreaterEqual(len(ds), 15)
        self.assertTrue(all(x['vi_du'] is None for x in ds))
        self.assertTrue(all(x['hoi'] and x['dap'] for x in ds))


class Trang(unittest.TestCase):
    def test_hop_dong_trang(self):
        import trang_hoi_dap as HD
        t = HD.TRANG
        self.assertEqual(t['ma'], 'hoi-dap')
        self.assertIn('id="p-hoi-dap"', t['html'])
        self.assertEqual(set(t['get']), {'doc', 'hoi_dap'})
        self.assertEqual(t['post'], {})                       # chi doc, khong co lenh thay doi
        self.assertEqual(HD._coin({'coin': 'btc; DROP'}), HD._coin({}))   # ma coin la -> ve mac dinh


if __name__ == '__main__':
    unittest.main()
