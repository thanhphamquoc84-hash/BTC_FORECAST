# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - chay run.py (ma goc btc_forecast, khong sua) voi token Telegram tu Windows Credential Manager.
    python lavita_run.py <lenh run.py> [--only ...]      vd: python lavita_run.py testtg
Token doc NGAY TRONG tien trinh nay (khong qua dong lenh / file), moi nhat ky + stdout/stderr da che token.
"""
import os
import runpy
import sys

GOC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, GOC)

if __name__ == '__main__':
    import lavita_bi_mat
    lavita_bi_mat.nap_va_che()
    sys.argv = [os.path.join(GOC, 'run.py')] + sys.argv[1:]
    runpy.run_path(sys.argv[0], run_name='__main__')
