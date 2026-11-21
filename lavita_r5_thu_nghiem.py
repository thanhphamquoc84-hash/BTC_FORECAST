# -*- coding: utf-8 -*-
"""CAU NOI (E3, 21/11/2026) - ma that o lavita\\thu_nghiem_mo_hinh\\lavita_r5_thu_nghiem.py. KHONG sua file nay.
Giu ten cu de lich Windows, cac file .bat, lenh `python lavita_r5_thu_nghiem.py` va `import lavita_r5_thu_nghiem` van chay nhu truoc."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.thu_nghiem_mo_hinh.lavita_r5_thu_nghiem', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.thu_nghiem_mo_hinh.lavita_r5_thu_nghiem')
