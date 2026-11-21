# -*- coding: utf-8 -*-
"""LAVITA P2 (20/11/2026) - THU NGHIEM bien the mo hinh tren KIEM DINH LUI (walk-forward, chi qua khu).

Chay lai dung lavita_kiem_dinh_lui.chay() nhung voi bien the dac trung, ghi ra reports\\p2\\<bien_the>\\ (KHONG de
ket qua chinh). Bien the:
  goc  - nhu hien tai (doi chung, cung CSDL / cung ngay)
  arc  - them dac trung phai sinh nhieu nam da co trong CSDL (btcf/features_p2.py)
Chi doc CSDL (nen dung ban chep: --db data\\btc.sqlite trong worktree). Khong goi mang.

Chay:  .venv\\Scripts\\python.exe lavita_p2_thu_nghiem.py --bien_the arc --coin BTCUSDT,ETHUSDT --khung 1h,1d [--ngay 365]
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))

import lavita_kiem_dinh_lui as kdl          # noqa: E402
from btcf.config import HORIZONS, load_config   # noqa: E402
from btcf.features_p2 import them_dac_trung_arc  # noqa: E402

_dung_goc = kdl.dung_dac_trung


def _dung_arc(cfg, db, symbol, market=None):
    return them_dac_trung_arc(_dung_goc(cfg, db, symbol, market=market), db, symbol)


BIEN_THE = {'goc': _dung_goc, 'arc': _dung_arc}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--bien_the', choices=sorted(BIEN_THE), default='goc')
    ap.add_argument('--coin', default='BTCUSDT')
    ap.add_argument('--khung', default='1h,1d')
    ap.add_argument('--ngay', type=int, default=365)
    ap.add_argument('--huan_luyen_lai', type=int, default=30)
    ap.add_argument('--db', default=str(GOC / 'data' / 'btc.sqlite'))
    ap.add_argument('--ra', default='')
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', stream=sys.stdout)
    logging.getLogger('btcf').setLevel(logging.WARNING)
    kdl.dung_dac_trung = BIEN_THE[a.bien_the]
    cfg = load_config()
    ra = Path(a.ra) if a.ra else GOC / 'reports' / 'p2' / ('%s_%dd' % (a.bien_the, a.ngay))
    coins = [s.strip().upper() for s in a.coin.split(',') if s.strip()]
    khungs = [k for k in a.khung.split(',') if k in HORIZONS]
    tk = kdl.chay(cfg, kdl.mo_db_chi_doc(a.db), coins, khungs, a.ngay, a.huan_luyen_lai, ra)
    kdl.in_bang(tk)
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
