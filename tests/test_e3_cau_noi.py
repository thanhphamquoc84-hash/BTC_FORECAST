# -*- coding: utf-8 -*-
"""E3 - chia ma vao lavita\\<nhom>\\: cau noi o ten cu phai tra ve dung module that, GOC van la goc repo, chay nhu lenh van duoc,
va khong con cho nao nap module da chuyen bang DUONG DAN FILE (se nap nham file cau noi)."""
import glob, importlib, os, re, subprocess, sys, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)


def cau_noi():
    ra = {}
    for p in glob.glob(os.path.join(GOC, 'lavita_*.py')):
        with open(p, encoding='utf-8') as f:
            s = f.read()
        m = re.search(r"import_module\('(lavita\.[a-z_]+\.lavita_[a-z0-9_]+)'\)", s)
        if 'CAU NOI' in s and m:
            ra[os.path.basename(p)[:-3]] = m.group(1)
    return ra


class CauNoi(unittest.TestCase):
    def test_co_cau_noi_va_file_that(self):
        cn = cau_noi()
        self.assertGreaterEqual(len(cn), 25)
        for ten, that in cn.items():
            self.assertTrue(os.path.isfile(os.path.join(GOC, *that.split('.')) + '.py'), that)
            self.assertEqual(that.split('.')[-1], ten)

    def test_import_ten_cu_ra_module_that_va_goc_dung(self):
        for ten, that in cau_noi().items():
            if ten.startswith(('lavita_p2_', 'lavita_r5_')):
                continue                                           # thu nghiem mo hinh: can thu vien nang, khong nap o day
            m = importlib.import_module(ten)
            self.assertEqual(m.__name__, that, ten)
            self.assertIs(m, importlib.import_module(that))
            if hasattr(m, 'GOC'):
                self.assertEqual(os.path.normcase(str(m.GOC)), os.path.normcase(GOC), ten)

    def test_chay_nhu_lenh(self):
        r = subprocess.run([sys.executable, 'lavita_tu_dien.py', 'bollinger'], cwd=GOC, capture_output=True, timeout=120,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        self.assertEqual(r.returncode, 0, r.stderr.decode('utf-8', 'replace')[-400:])
        self.assertIn('BOLLINGER', r.stdout.decode('utf-8', 'replace').upper())

    def test_khong_nap_module_da_chuyen_bang_duong_dan(self):
        """spec_from_file_location / open(...'lavita_x.py') tro vao file cau noi se sai -> ma chay that khong duoc lam vay voi module da chuyen."""
        cn = cau_noi()
        sai = []
        for p in glob.glob(os.path.join(GOC, 'giao_dien', '*.py')) + glob.glob(os.path.join(GOC, 'lavita', '*', '*.py')) + glob.glob(os.path.join(GOC, 'btcf', '*.py')):
            with open(p, encoding='utf-8') as f:
                s = f.read()
            for m in re.finditer(r"spec_from_file_location\([^)]*'(lavita_[a-z0-9_]+)\.py'", s):
                if m.group(1) in cn:
                    sai.append((os.path.relpath(p, GOC), m.group(1)))
        self.assertEqual(sai, [])


if __name__ == '__main__':
    unittest.main()
