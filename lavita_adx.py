# -*- coding: utf-8 -*-
"""CAU NOI (H2, 22/11/2026) - ma that o lavita\\tin_hieu\\lavita_adx.py. KHONG sua file nay.
Giu ten phang de `python lavita_adx.py` va `import lavita_adx` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.tin_hieu.lavita_adx', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.tin_hieu.lavita_adx')
