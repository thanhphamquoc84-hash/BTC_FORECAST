# -*- coding: utf-8 -*-
"""CAU NOI (E3, 21/11/2026) - ma that o lavita\\van_hanh\\lavita_van_hanh.py. KHONG sua file nay.
Giu ten cu de lich Windows, cac file .bat, lenh `python lavita_van_hanh.py` va `import lavita_van_hanh` van chay nhu truoc."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.van_hanh.lavita_van_hanh', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.van_hanh.lavita_van_hanh')
