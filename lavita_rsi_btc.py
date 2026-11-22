# -*- coding: utf-8 -*-
"""CAU NOI (H7, 22/11/2026) - ma that o lavita\\canh_bao\\lavita_rsi_btc.py. KHONG sua file nay.
Giu ten phang de `python lavita_rsi_btc.py` va `import lavita_rsi_btc` chay nhu cac module khac."""
import importlib
import sys

if __name__ == '__main__':
    import runpy
    runpy.run_module('lavita.canh_bao.lavita_rsi_btc', run_name='__main__', alter_sys=True)
else:
    sys.modules[__name__] = importlib.import_module('lavita.canh_bao.lavita_rsi_btc')
