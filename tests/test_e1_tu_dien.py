# -*- coding: utf-8 -*-
"""E1 - tu dien chi so: du muc, xep nhom, bang chung lay tu file ket qua, tim kiem, bot /giaithich, trang, tai lieu."""
import json, os, sys, tempfile, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import lavita_tu_dien as TD
import lavita_chi_so as CS


class NoiDung(unittest.TestCase):
    def test_moi_muc_day_du(self):
        ma = [m['ma'] for m in TD.MUC]
        self.assertEqual(len(ma), len(set(ma)))
        self.assertGreaterEqual(len(ma), 40)
        for m in TD.MUC:
            self.assertIn(m['nhom'], TD.NHOM_TEN, m['ma'])
            for k in ('do_gi', 'cach_tinh', 'cach_doc', 'luu_y', 'o_dau'):
                self.assertGreater(len(m[k]), 8, '%s thieu %s' % (m['ma'], k))
            self.assertIn(m['bc'][0], ('cs', 'th', 'dd', 'co dinh'))
            if m['bc'][0] == 'co dinh':
                self.assertIn(m['bc'][1], TD.XEP, m['ma'])
        for n in TD.NHOM:
            self.assertTrue(any(m['nhom'] == n[0] for m in TD.MUC), n[0])       # nhom nao cung co muc

    def test_du_18_chi_so_cua_trang_chi_so(self):
        """Moi chi so tren trang 'Chi so & xac suat dung' phai co giai thich (trang do bam ten chi so la mo tu dien theo ma)."""
        for ma, *_ in CS.CHI_SO:
            self.assertIn(ma, TD.THEO_MA, ma)
            self.assertEqual(TD.THEO_MA[ma]['bc'], ('cs', ma))

    def test_khong_khuyen_mua_ban(self):
        vb = TD.tai_lieu(tempfile.mkdtemp())
        for cam in ('nên mua', 'nên bán', 'Nên mua', 'Nên bán', 'hãy mua', 'hãy bán'):
            self.assertNotIn(cam, vb)
        self.assertIn('không phải khuyến nghị đầu tư', vb)


class BangChung(unittest.TestCase):
    def _goc(self):
        g = tempfile.mkdtemp()
        os.makedirs(os.path.join(g, 'reports', 'chi_so'))
        x = lambda co, ng: dict(so_coin=40, co_gia_tri=co, nguoc=ng, hon=0.03, dung=0.54)     # noqa: E731
        bang = {k: {'N1': {'bollinger': x(30, 0), 'pha_20': x(0, 35), 'phan_ky': x(0, 0), 'xa_ma': x(12, 0)}} for k in ('1h', '4h', '1d')}
        with open(os.path.join(g, 'reports', 'chi_so', 'tong_hop.json'), 'w', encoding='utf-8') as f:
            json.dump(dict(bang=bang, tao_luc=5), f)
        return g

    def test_xep_hang_tu_file_ket_qua(self):
        d = {m['ma']: m for m in TD.du_lieu(self._goc())['muc']}
        self.assertEqual((d['bollinger']['xep'], d['pha_20']['xep'], d['phan_ky']['xep'], d['xa_ma']['xep']), ('co', 'nguoc', 'khong', 'yeu'))
        self.assertIn('30/40 coin CÓ GIÁ TRỊ', d['bollinger']['bang_chung'])
        self.assertEqual(d['macd']['xep'], 'chua')                               # chua co so do -> noi ro, khong bia
        self.assertEqual(d['rsi_20']['xep'], 'chua')

    def test_khong_co_file_thi_bao_chua_do(self):
        d = {m['ma']: m for m in TD.du_lieu(tempfile.mkdtemp())['muc']}
        for ma in ('gia_ma50', 'rsi_20', 'day_dinh'):
            self.assertEqual(d[ma]['xep'], 'chua', ma)
        self.assertEqual(d['vung_70']['xep'], 'co')

    def test_doc_duoc_thong_ke_that_trong_git(self):
        d = {m['ma']: m for m in TD.du_lieu(GOC)['muc']}
        self.assertEqual(d['rsi_20']['xep'], 'co')
        self.assertIn('lúc thường', d['rsi_20']['bang_chung'])
        self.assertIn('đáy 30 ngày', d['day_dinh']['bang_chung'])


class TimVaBot(unittest.TestCase):
    def test_tim_khong_dau(self):
        self.assertEqual(TD.tim('BOLLINGER')[0]['ma'], 'bollinger')
        self.assertEqual(TD.tim('vung 70')[0]['ma'], 'vung_70')
        self.assertEqual(TD.tim('funding rate')[0]['ma'], 'funding')
        self.assertEqual(TD.tim('rsi 20')[0]['ma'], 'rsi_20')
        self.assertGreaterEqual(len(TD.tim('rsi')), 4)
        self.assertEqual(TD.tim('khongcochisonay'), [])
        self.assertEqual(TD.tim(''), [])

    def test_van_ban(self):
        g = tempfile.mkdtemp()
        ml = TD.van_ban('', g)
        for n in TD.NHOM:
            self.assertIn(n[1].upper(), ml)
        mot = TD.van_ban('bollinger', g)
        for can in ('KẾT LUẬN: ', '1) CÁCH TÍNH', '2) CÁCH ĐỌC', '3) LƯU Ý', 'Xem ở: '):        # B5 mau chung
            self.assertIn(can, mot)
        nhieu = TD.van_ban('rsi', g)
        self.assertIn('mục khớp', nhieu)
        self.assertNotIn('CÁCH TÍNH', nhieu)                                    # nhieu muc khop -> liet ke, khong doan ho
        self.assertIn('Không tìm thấy', TD.van_ban('zzzz', g))

    def test_bot_giaithich(self):
        import lavita_bot_telegram as BOT
        g = tempfile.mkdtemp()
        self.assertIn('TỪ ĐIỂN CHỈ SỐ', BOT.tra_loi('/giaithich', g))
        self.assertIn('CÁCH ĐỌC', BOT.tra_loi('/giaithich macd', g))
        self.assertIn('/giaithich', BOT.TRO_GIUP)
        self.assertLess(max(len(d) for d in BOT.TRO_GIUP.split('\n')), 75)


class TrangVaTaiLieu(unittest.TestCase):
    def test_trang(self):
        import trang_tu_dien as T
        self.assertEqual((T.TRANG['ma'], T.TRANG['khi_mo']), ('tu-dien', 'tdTai()'))
        self.assertIn('id="p-tu-dien"', T.TRANG['html'])
        self.assertIn('tt', T.TRANG['get'])
        import trang_chi_so as C
        self.assertIn("csGT('${x.ma}')", C.TRANG['js'])                          # bam ten chi so -> mo tu dien

    def test_tai_lieu_khop_voi_ma_nguon(self):
        """docs/TU_DIEN_CHI_SO.md sinh tu ma nguon: moi muc phai co tieu de trong file (quen chay --tai-lieu la test bao)."""
        with open(os.path.join(GOC, 'docs', 'TU_DIEN_CHI_SO.md'), encoding='utf-8') as f:
            tl = f.read()
        for m in TD.MUC:
            self.assertIn('### ' + m['ten'], tl, m['ma'])
        for n in TD.NHOM:
            self.assertIn('## ' + n[1], tl)


if __name__ == '__main__':
    unittest.main()
