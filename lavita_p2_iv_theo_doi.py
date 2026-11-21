# -*- coding: utf-8 -*-
"""CAU NOI (E3, 21/11/2026) - ma that o lavita\\thu_nghiem_mo_hinh\\lavita_p2_iv_theo_doi.py. KHONG sua file nay.
Giu ten cu de lich Windows, cac file .bat, lenh `python lavita_p2_iv_theo_doi.py` va `import lavita_p2_iv_theo_doi` van chay nhu truoc."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.thu_nghiem_mo_hinh.lavita_p2_iv_theo_doi', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.thu_nghiem_mo_hinh.lavita_p2_iv_theo_doi')
