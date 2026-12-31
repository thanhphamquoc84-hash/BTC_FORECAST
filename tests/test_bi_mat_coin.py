# -*- coding: utf-8 -*-
"""Kiem thu btc_forecast/lavita_bi_mat.py (token Telegram trong Windows Credential Manager) - dung kho GIA, chay moi may."""
import importlib.util, os, subprocess, sys, tempfile, textwrap, unittest
from unittest import mock

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_sp = importlib.util.spec_from_file_location('lavita_bi_mat_test', os.path.join(GOC, 'lavita_bi_mat.py'))
BM = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(BM)
TK = '9065123456:AAEbcdefghijklmnopqrstuvwxyzeovk'


class KhoGia:
    def __init__(self, loi=None):
        self.d, self.loi = {}, loi

    def ghi(self, target, user, blob):
        self.d[target] = (user, bytes(blob))

    def doc(self, target):
        if self.loi:
            raise OSError(5, 'tu choi')
        return self.d.get(target)

    def xoa(self, target):
        return self.d.pop(target, None) is not None


class BiMat(unittest.TestCase):
    def setUp(self):
        self.cu, BM._KHO = BM._KHO, KhoGia()
        self.tep, BM.TEP_TAT = BM.TEP_TAT, os.path.join(os.path.dirname(__file__), 'khong_co.json')      # khong phu thuoc cong tac that

    def tearDown(self):
        BM._KHO, BM.TEP_TAT = self.cu, self.tep

    def test_luu_doc_xoa(self):
        self.assertEqual(BM.doc(), (None, None))
        self.assertEqual(BM.luu(TK, ' 123456789 '), '9065…eovk')
        self.assertEqual(BM.doc(), (TK, '123456789'))
        self.assertEqual(BM.trang_thai(), dict(da_luu=True, che='9065…eovk', chat_id='123456789', loi='', tat=False))
        self.assertTrue(BM.xoa())
        self.assertFalse(BM.xoa())
        self.assertFalse(BM.trang_thai()['da_luu'])

    def test_kiem_dang(self):
        for tk, ch in (('', '1'), ('abc', '1'), ('123:a b', '1'), (TK, ''), (TK, '12a'), (TK, '@a')):
            with self.assertRaises(ValueError):
                BM.kiem(tk, ch)
        self.assertEqual(BM.kiem('123:TEST', '@kenh_lavita'), ('123:TEST', '@kenh_lavita'))
        self.assertEqual(BM.kiem(TK, '-1001234567890')[1], '-1001234567890')

    def test_che(self):
        self.assertEqual(BM.che(TK), '9065…eovk')
        self.assertEqual(BM.che('123:TEST'), '…')                 # ngan -> khong lo phan nao
        self.assertEqual(BM.che(''), '')

    def test_nap_env_uu_tien_credential_manager(self):
        env = {'TELEGRAM_BOT_TOKEN': 'cu_tu_env', 'TELEGRAM_CHAT_ID': '1'}
        self.assertIsNone(BM.nap_env(env))                         # chua luu -> giu .env / bien cu
        self.assertEqual(env['TELEGRAM_BOT_TOKEN'], 'cu_tu_env')
        BM.luu(TK, '777')
        self.assertEqual(BM.nap_env(env), TK)
        self.assertEqual((env['TELEGRAM_BOT_TOKEN'], env['TELEGRAM_CHAT_ID']), (TK, '777'))

    def test_kho_loi_khong_vo(self):
        BM._KHO = KhoGia(loi=True)
        self.assertEqual(BM.doc(), (None, None))
        self.assertFalse(BM.trang_thai()['da_luu'])

    def test_kho_windows_ctypes_gia(self):
        """Gia lap advapi32: CredWriteW nhan dung cau truc, CredReadW tra lai, CredDeleteW het -> ERROR_NOT_FOUND."""
        if os.name != 'nt':
            self.skipTest('ctypes.WinDLL chi co tren Windows')
        import ctypes
        kho = {}

        class Ham:
            def __init__(self, f):
                self.f = f

            def __call__(self, *a):
                return self.f(*a)

        def ghi(pc, flags):
            c = pc._obj
            kho[c.TargetName] = (c.Type, c.Persist, c.UserName, ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize))
            return 1

        loi = [0]
        k = BM._KhoWindows()                                       # tao that (chi nap ham), roi thay ham bang gia
        k.w, k.f = Ham(ghi), Ham(lambda p: None)
        k.d = Ham(lambda t, ty, fl: 1 if kho.pop(t, None) else (loi.__setitem__(0, 1168) or 0))
        k.r = Ham(lambda t, ty, fl, pp: 0)
        with mock.patch.object(ctypes, 'get_last_error', lambda: loi[0]):
            k.ghi(BM.TARGET, '123', TK.encode())
            self.assertEqual(kho[BM.TARGET], (1, 2, '123', TK.encode()))
            loi[0] = 1168
            self.assertIsNone(k.doc(BM.TARGET))                    # khong co -> None
            self.assertTrue(k.xoa(BM.TARGET))
            self.assertFalse(k.xoa(BM.TARGET))
            loi[0] = 5
            with self.assertRaises(OSError):
                k.doc(BM.TARGET)

    def test_che_nhat_ky_tien_trinh_con(self):
        """Tien trinh con: nap token (kho gia) -> log loi co URL token, traceback, print -> file + stdout khong con token."""
        d = tempfile.mkdtemp()
        log = os.path.join(d, 'x.log')
        ma = textwrap.dedent('''
            import importlib.util, logging, os, sys
            sp = importlib.util.spec_from_file_location('lavita_bi_mat', sys.argv[1]); BM = importlib.util.module_from_spec(sp); sp.loader.exec_module(BM)
            class K:
                def doc(self, t): return ('42', sys.argv[3].encode())
            BM._KHO = K()
            assert BM.nap_va_che() == sys.argv[3] and os.environ['TELEGRAM_CHAT_ID'] == '42'
            logging.basicConfig(level=logging.INFO, handlers=[logging.FileHandler(sys.argv[2], encoding='utf-8'), logging.StreamHandler(sys.stdout)])
            tk = os.environ['TELEGRAM_BOT_TOKEN']
            logging.getLogger('btcf.notify').error('Gui Telegram loi: %s', '401 for url: https://api.telegram.org/bot%s/sendMessage' % tk)
            try:
                raise RuntimeError('url .../bot' + tk + '/x')
            except RuntimeError:
                logging.getLogger('a').exception('hong')
            print('in ra', tk)
            sys.stderr.write('err ' + tk + chr(10))
        ''')
        r = subprocess.run([sys.executable, '-c', ma, os.path.join(GOC, 'lavita_bi_mat.py'), log, TK],
                           capture_output=True, text=True, encoding='utf-8', timeout=60,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8'))     # nhu lavita_cap_nhat.bat / trang
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(log, encoding='utf-8') as f:
            nk = f.read()
        for s in (nk, r.stdout, r.stderr):
            self.assertNotIn(TK, s)
            self.assertNotIn(TK.split(':')[1], s)
        self.assertIn('bot9065…eovk/sendMessage', nk)
        self.assertIn('Traceback', nk)
        self.assertIn('in ra 9065…eovk', r.stdout)
        self.assertIn('err 9065…eovk', r.stderr)


if __name__ == '__main__':
    unittest.main()
