# -*- coding: utf-8 -*-
"""Kiem thu kiem dinh lui (walk-forward) btc_forecast/lavita_kiem_dinh_lui.py bang du lieu gia:
moi du bao chi dung du lieu truoc thoi diem do (sua gia tuong lai khong lam doi du bao qua khu), vung 90% trung hop ly.
Can moi truong rieng btc_forecast/.venv (pandas, scikit-learn, arch). Python LAVITA khong co pandas -> chay qua tien trinh con;
khong co .venv thi bo qua (dat bien LAVITA_COIN_PY = duong dan python.exe co du thu vien de chay o may khac / worktree).
"""
import os, subprocess, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _py():
    for p in (os.environ.get('LAVITA_COIN_PY', ''), os.path.join(GOC, '.venv', 'Scripts', 'python.exe')):
        if p and os.path.isfile(p):
            return p
    return None


class KiemDinhLui(unittest.TestCase):
    def test_file_co(self):
        with open(os.path.join(GOC, 'lavita_kiem_dinh_lui.py'), encoding='utf-8') as f:
            t = f.read()
        self.assertIn('def tu_kiem', t)
        self.assertIn("feat.loc[:T]", t)                     # huan luyen chi tren du lieu den moc T
        self.assertIn("feat.iloc[:pos + 1]", t)              # du bao chi tren qua khu

    def test_tu_kiem_khong_nhin_truoc(self):
        py = _py()
        if not py:
            self.skipTest('chua co btc_forecast/.venv (hoac bien LAVITA_COIN_PY)')
        r = subprocess.run([py, 'lavita_kiem_dinh_lui.py', '--tu_kiem'], cwd=GOC, capture_output=True, timeout=900, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
        ra = r.stdout.decode('utf-8', 'replace')
        self.assertEqual(r.returncode, 0, ra[-3000:] + r.stderr.decode('utf-8', 'replace')[-3000:])
        self.assertIn('TU KIEM DAT', ra)
        self.assertIn('không nhìn trước', ra)


if __name__ == '__main__':
    unittest.main()
