# -*- coding: utf-8 -*-
"""CAU NOI (I1, 23/11/2026) - ma that o lavita\\van_hanh\\lavita_do_tai.py. KHONG sua file nay.
Giu ten phang de `python lavita_do_tai.py` va `import lavita_do_tai` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.van_hanh.lavita_do_tai', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.van_hanh.lavita_do_tai')
