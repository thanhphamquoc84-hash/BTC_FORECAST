# -*- coding: utf-8 -*-
"""CAU NOI (F3, 21/11/2026) - ma that o lavita\\tin_hieu\\lavita_moc_gia.py. KHONG sua file nay.
Giu ten phang de `python lavita_moc_gia.py` va `import lavita_moc_gia` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.tin_hieu.lavita_moc_gia', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.tin_hieu.lavita_moc_gia')
