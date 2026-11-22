# -*- coding: utf-8 -*-
"""CAU NOI (H8, 22/11/2026) - ma that o lavita\\nghien_cuu\\lavita_nghien_cuu.py. KHONG sua file nay.
Giu ten phang de `python lavita_nghien_cuu.py` va `import lavita_nghien_cuu` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.nghien_cuu.lavita_nghien_cuu', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.nghien_cuu.lavita_nghien_cuu')
