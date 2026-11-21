# -*- coding: utf-8 -*-
"""CAU NOI (F1, 21/11/2026) - ma that o lavita\\tin_hieu\\lavita_bien_do.py. KHONG sua file nay.
Giu ten phang de `python lavita_bien_do.py` va `import lavita_bien_do` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.tin_hieu.lavita_bien_do', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.tin_hieu.lavita_bien_do')
