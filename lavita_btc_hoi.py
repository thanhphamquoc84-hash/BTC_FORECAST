# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - xuat JSON trang thai "BTC hoi tu day 24 gio - chon coin" cho trang Du bao coin.
Chi DOC data\\btc.sqlite + data\\universe.json (khong goi mang, khong gui Telegram, khong ghi gi).
Chay bang moi truong rieng:  .venv\\Scripts\\python.exe lavita_btc_hoi.py
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from btcf import rebound as rb          # noqa: E402
from btcf.config import MARKET, load_config   # noqa: E402
from btcf.db import DB                  # noqa: E402


def _so(x):
    try:
        x = float(x)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def _ms(t):
    return int(t.timestamp() * 1000) if t is not None and hasattr(t, 'timestamp') else None


def main():
    cfg = load_config()
    db = DB(cfg.db_path)
    try:
        uni = json.loads((Path(cfg.db_path).parent / 'universe.json').read_text(encoding='utf-8')).get('coins', [])
    except Exception:
        uni = []
    syms = list(dict.fromkeys([MARKET] + [u['symbol'] for u in uni] + list(cfg.watchlist)))
    top_n = cfg.rs_top_n or cfg.universe_size or len(syms)
    cur = rb.current(db, syms, cfg, top_n)
    strat, proven = rb.choose_strategy(cfg, db)
    st = cur['state']
    sig = cur['signal']
    f = cur['features']
    k = rb.k_for(len(f), cfg.rebound_top_k) if f is not None and not f.empty else 0
    ds = []
    if k:
        for s, r in rb.pick(f, strat, k).iterrows():
            ds.append(dict(symbol=s, gia=_so(r.get('price')), beta=_so(r.get('beta')), giam=_so(r.get('dd')), alpha_giam=_so(r.get('dip_alpha')),
                           hoi=_so(r.get('bounce')), rs=_so(r.get('rs')), diem=_so(r.get(strat))))
    gan = []
    rec = cur.get('recent')
    if rec is not None and not rec.empty:
        for _, r in rec.sort_values('time').tail(5).iterrows():
            gan.append(dict(luc=_ms(r['time']), cap=int(r['level']), ten=rb.LEVEL_VN.get(int(r['level']), '')))
    print(json.dumps(dict(
        du_lieu_den=_ms(cur['time']),
        tin_hieu=(dict(cap=int(sig['level']), ten=rb.LEVEL_VN.get(int(sig['level']), '')) if sig else None),
        btc=dict(day=_so(st['low']), luc_day=_ms(st['t_low']), dinh=_so(st['peak']), luc_dinh=_ms(st['t_peak']), gia=_so(st['close']),
                 giam=_so(st['dd']), lay_lai=_so(st['retr']), gio_tu_day=int(st['hours_since_low'])),
        nguong=dict(giam_toi_thieu=cfg.rebound_dd_min, som=cfg.rebound_retr_early, xac_nhan=cfg.rebound_retr_confirm),
        cach_chon=strat, ten_cach_chon=rb.STRAT_VN.get(strat, strat), da_kiem_dinh=bool(proven), ds=ds, gan_day=gan), ensure_ascii=False))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
