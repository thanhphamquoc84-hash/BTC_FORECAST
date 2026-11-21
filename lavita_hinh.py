# -*- coding: utf-8 -*-
"""CAU NOI (G1, 22/11/2026) - ma that o lavita\\tin\\lavita_hinh.py. KHONG sua file nay.
Giu ten phang de `python lavita_hinh.py` va `import lavita_hinh` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.tin.lavita_hinh', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.tin.lavita_hinh')
