# -*- coding: utf-8 -*-
"""CAU NOI (E3, 21/11/2026) - ma that o lavita\\tin\\lavita_bieu_do.py. KHONG sua file nay.
Giu ten cu de lich Windows, cac file .bat, lenh `python lavita_bieu_do.py` va `import lavita_bieu_do` van chay nhu truoc."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.tin.lavita_bieu_do', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.tin.lavita_bieu_do')
