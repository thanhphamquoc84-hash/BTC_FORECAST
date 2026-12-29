# -*- coding: utf-8 -*-
import json, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import manh_hon_btc as M  # noqa: E402
import mau_bang_tin_btc as MB  # noqa: E402

K = [k for k, _, _ in M.KHUNG]
d = lambda *v: dict(zip(K, v))


class TestManhHonBTC(unittest.TestCase):
    def test_thay_doi_dung_moc_va_thieu_lich_su(self):
        r = M.thay_doi([80.0] + [100.0] * 240 + [110.0] * 36 + [120.0] * 11 + [121.0], [50.0] + [100.0] * 167 + [121.0])   # 289 nen 5 phut
        self.assertAlmostEqual(r['1h'], 10)                 # du 12 nen 5 phut
        self.assertAlmostEqual(r['4h'], 21)
        self.assertAlmostEqual(r['24h'], 51.25)
        self.assertAlmostEqual(r['7d'], 142)
        self.assertIsNone(r['30d'])

    def test_xep_hang_khi_btc_giam(self):
        D = {'BTCUSDT': d(-1, -2, -3, 5, -10), 'AUSDT': d(-0.5, 1, 2, 80, 3), 'BUSDT': d(-2, 3, -4, 6, -20), 'CUSDT': d(1, 1, 1, None, None)}
        bang, moi, dem = M.xep_hang(D)
        self.assertEqual([x[0] for x in bang['1h']], ['CUSDT', 'AUSDT'])        # giam it hon BTC van la manh hon
        self.assertEqual((moi, dem['4h'], dem['7d']), (['AUSDT'], (3, 3), (2, 2)))
        s, m = M.bao_cao(dict(luc=0, gia_btc=48000.0, coin=D), dict(luc=0, ca_5=['BUSDT']))
        self.assertEqual(m, ['AUSDT'])
        self.assertIn('mới vào nhóm 5 khung: A; rời nhóm: B', s)
        self.assertIn('Tăng sốc (> 60% / 7 ngày): A', s)

    def test_chon_coin_bo_hop_dong_khac(self):
        c = lambda s, **k: dict(dict(symbol=s, quoteAsset='USDT', contractType='PERPETUAL', status='TRADING', underlyingType='COIN'), **k)
        info = dict(symbols=[c('BTCUSDT'), c('AUSDT'), c('BUSDT'), c('TSLAUSDT', underlyingType='EQUITY'), c('XUSDT', status='SETTLING')])
        tk = [dict(symbol=s, quoteVolume=v) for s, v in (('BTCUSDT', 9), ('AUSDT', 1), ('BUSDT', 2), ('TSLAUSDT', 8), ('XUSDT', 7))]
        self.assertEqual(M.chon_coin(info, tk), ['BUSDT', 'AUSDT'])

    def test_do_sau_chi_giu_muc_phu_het(self):
        so = dict(bids=[['99.9', '1'], ['99.4', '2']], asks=[['100.1', '1'], ['100.7', '3']])
        r = M.do_sau(so)
        self.assertEqual([x[0] for x in r], [0.2, 0.5])
        self.assertAlmostEqual(r[0][1], 99.9)
        self.assertAlmostEqual(r[1][2], 100.1)

    def test_dong_tien_thieu_nguon_van_bao(self):
        def get(u):
            raise RuntimeError('mat mang')
        d = M.muc_dong_tien(48000.0, ['AUSDT'], get, db='khong_co.sqlite')
        self.assertEqual(sum('KHÔNG LẤY ĐƯỢC' in x for x in d), 3)
        self.assertEqual(d[-1], 'ETF BTC: chưa có số liệu')


class TestBangTin(unittest.TestCase):
    D = {'BTCUSDT': d(0.2, -0.4, -1.5, 1.8, -20.5), 'HOMEUSDT': d(1, 2, 8, 97, 269), 'ETHUSDT': d(0.5, -0.5, -1.3, 0.5, -8), 'XRPUSDT': d(0.2, -0.3, -2.2, -2.8, None)}
    P = dict(oi=120000.0, oi_doi={1: 0.0, 4: 0.4, 24: 2.1}, ls=1.93, ls_cu={4: 1.78, 24: 1.73}, top=2.01, top_cu={4: 2.0, 24: 1.87}, taker={1: 0.83, 4: 0.92, 24: 0.97}, funding=0.01)

    def _b(self, dt):
        # qua JSON nhu khi doc tu tep: khoa so thanh chuoi
        return json.loads(json.dumps(dict(x=dict(luc=1798576623, gia_btc=47872.0, duong=[47000.0 + i for i in range(289)], coin=self.D), dong_tien=dt, truoc=dict(luc=1798574760, vao=['HOMEUSDT'], roi=[]))))

    def test_du_so_lieu(self):
        h = MB.dung(self._b(dict(btc=self.P, coin=dict(HOMEUSDT=self.P), so_lenh=dict(futures=[(0.2, 23.3e6, 18.5e6)], spot=[(1.0, 13.9e6, 12.4e6)]), thanh_ly=dict(long=44323, short=51497),
                                 etf=dict(phien=[('28/12', 147.8)], thang=-1551.2, so_thang=12))))
        for s in ('1,93 ↑', '4 giờ trước 1,78 · 24 giờ trước 1,73', '120.000 BTC', '−1.551,2', 'Mua 23,3 triệu', '44.323', '1 coin mạnh hơn BTC ở cả 5 khung', 'hơn BTC 0,2', 'kém BTC 0,7', 'dồn về phía long'):
            self.assertIn(s, h)
        self.assertNotIn('None', h)
        self.assertNotIn('Không lấy được số liệu', h)

    def test_khong_in_am_khong(self):
        self.assertEqual((MB.pt(-0.04), MB.pt(0.04), MB.mau(-0.04), MB.pt(-0.05001)), ('0,0%', '0,0%', '0,0%', '−0,1%'))

    def test_thieu_so_lieu_noi_ro(self):
        h = MB.dung(self._b({}))
        self.assertIn('Long/short, OI, funding: không lấy được', h)
        self.assertIn('Sổ lệnh: không lấy được', h)
        self.assertIn('Không lấy được số liệu', h)

    def test_kho_nhan_so_lieu_tho(self):
        kho = {}
        r = [dict(sumOpenInterest='100', longShortRatio='1.5', buyVol='6', sellVol='5')] * 26
        so = dict(bids=[[100 - i * .01, 5] for i in range(300)], asks=[[100.01 + i * .01, 5] for i in range(300)])
        M.muc_dong_tien(100.0, ['AUSDT'], lambda u: dict(openInterest='110') if 'openInterest?' in u else dict(lastFundingRate='0.0001') if 'premium' in u else so if 'depth' in u else r, db='khong_co.sqlite', kho=kho)
        self.assertEqual(sorted(kho), ['btc', 'coin', 'so_lenh'])
        self.assertAlmostEqual(kho['btc']['funding'], 0.01)


if __name__ == '__main__':
    unittest.main()
