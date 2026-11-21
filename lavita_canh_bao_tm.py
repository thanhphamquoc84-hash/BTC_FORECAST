# -*- coding: utf-8 -*-
"""CAU NOI (E3, 21/11/2026) - ma that o lavita\\canh_bao\\lavita_canh_bao_tm.py. KHONG sua file nay.
Giu ten cu de lich Windows, cac file .bat, lenh `python lavita_canh_bao_tm.py` va `import lavita_canh_bao_tm` van chay nhu truoc."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.canh_bao.lavita_canh_bao_tm', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.canh_bao.lavita_canh_bao_tm')
