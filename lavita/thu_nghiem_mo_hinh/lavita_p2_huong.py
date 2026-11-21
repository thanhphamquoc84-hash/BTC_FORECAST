# -*- coding: utf-8 -*-
"""LAVITA P2 (20/11/2026) - THU NGHIEM MO HINH HUONG (xac suat tang) moi tren kiem dinh lui (walk-forward).

Moi moc huan luyen T (30 ngay/lan): hoc tren dong co nhan da biet tai T (t + h <= T); du bao cac moc trong [T, T+30 ngay).
Bien the:
  nen     - ty le tang trong tap hoc (doi chung)
  logit   - hoi quy logistic (chuan hoa, phat manh C=0.05) tren dac trung xu huong + phai sinh, co ve ty le goc theo k
            chon tren 20% cuoi tap hoc (co khoang trong h)
  su_kien - theo "trang thai": dau(dist_ma25d) x dau(ret_168) x funding cao/thap -> tan suat tang lich su,
            co ve ty le goc (prior Beta 300 mau)
Dat khi: Brier <= 0.995 x Brier ty le goc VA ECE <= 0.05 (giong lavita_kiem_dinh_lui.chi_so_xs).
Chi doc CSDL. Ghi reports\\p2\\huong_<ngay>d.json + in bang.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))

import numpy as np          # noqa: E402
import pandas as pd         # noqa: E402
from sklearn.linear_model import LogisticRegression   # noqa: E402

import lavita_kiem_dinh_lui as kdl                    # noqa: E402
from btcf.config import HORIZONS, MARKET, load_config  # noqa: E402
from btcf.features_p2 import COT_ARC, them_dac_trung_arc   # noqa: E402

log = logging.getLogger('lavita.p2_huong')
COT_XH = ['ret_24', 'ret_168', 'ret_720', 'dist_ma7d', 'dist_ma25d', 'dist_ma99d', 'rsi_14d', 'range_pos_7d',
          'dd_from_30d_high', 'rv_ratio', 'taker_buy_24h', 'funding', 'funding_7d', 'rel_strength_7d', 'btc_ret_168']


def _ece(p, y):
    nhom = np.digitize(p, kdl.BIN_XS[1:-1])
    return float(sum((nhom == b).sum() / len(p) * abs(p[nhom == b].mean() - y[nhom == b].mean())
                     for b in range(len(kdl.BIN_XS) - 1) if (nhom == b).any()))


def _logit(Xtr, ytr, Xte, h):
    med = Xtr.median()
    A, B = Xtr.fillna(med), Xte.fillna(med)
    mu, sd = A.mean(), A.std().replace(0, 1)
    A, B = ((A - mu) / sd).clip(-5, 5), ((B - mu) / sd).clip(-5, 5)
    n = len(A)
    cut = int(n * 0.8)
    br = ytr[:cut].mean()
    m = LogisticRegression(C=0.05, max_iter=500).fit(A.iloc[:max(1, cut - h)], ytr[:max(1, cut - h)])
    pc = m.predict_proba(A.iloc[cut:])[:, 1]
    yc = ytr[cut:]
    best_k, best_b = 0.0, np.mean((br - yc) ** 2)
    for k in np.linspace(0.1, 1.0, 10):
        b = np.mean((br + k * (pc - br) - yc) ** 2)
        if b < best_b:
            best_k, best_b = float(k), b
    base = ytr.mean()
    m = LogisticRegression(C=0.05, max_iter=500).fit(A, ytr)
    return np.clip(base + best_k * (m.predict_proba(B)[:, 1] - base), 0.01, 0.99), best_k


def _trang_thai(F):
    a = (F['dist_ma25d'] > 0).astype(int)
    b = (F['ret_168'] > 0).astype(int)
    fz = F['funding_z_90d'] if 'funding_z_90d' in F else pd.Series(0.0, index=F.index)
    c = (fz.fillna(0) > 1).astype(int) - (fz.fillna(0) < -1).astype(int) + 1
    return (a * 6 + b * 3 + c).values


def _su_kien(Ftr, ytr, Fte, prior=300):
    base = ytr.mean()
    s_tr, s_te = _trang_thai(Ftr), _trang_thai(Fte)
    p = np.full(len(Fte), base)
    for s in np.unique(s_te):
        k = s_tr == s
        p[s_te == s] = (ytr[k].sum() + prior * base) / (k.sum() + prior)
    return p


def kiem_huong(feat: pd.DataFrame, hz: str, tu: pd.Timestamp, ngay_hl=30, symbol='') -> pd.DataFrame:
    h = HORIZONS[hz]
    idx = feat.index
    y_all = (feat['close'].shift(-h) > feat['close']).astype(float).where(feat['close'].shift(-h).notna())
    cot = [c for c in COT_XH + COT_ARC if c in feat]
    het = idx[-1] - pd.Timedelta(hours=h)
    moc = pd.date_range(tu.floor('D'), het, freq='%dh' % kdl.BUOC_GIO[hz])
    moc = moc[moc.isin(idx)]
    hl = pd.date_range(moc[0], moc[-1], freq='%dD' % ngay_hl)
    stride = max(1, h // 4)
    ra = []
    for i, T in enumerate(hl):
        T_sau = hl[i + 1] if i + 1 < len(hl) else moc[-1] + pd.Timedelta(seconds=1)
        pos_T = idx.get_loc(T)
        hoc_end = pos_T - h                       # nhan cua dong <= pos_T - h da biet tai T
        sl = np.arange(max(0, hoc_end - 24 * 365 * 4), hoc_end + 1, stride)
        sl = sl[y_all.iloc[sl].notna().values]
        Ftr, ytr = feat.iloc[sl], y_all.iloc[sl].values
        keep = [c for c in cot if Ftr[c].notna().mean() > 0.5]
        mm = moc[(moc >= T) & (moc < T_sau)]
        Fte = feat.loc[mm]
        p_log, k = _logit(Ftr[keep], ytr, Fte[keep], max(1, h // stride))
        ra.append(pd.DataFrame(dict(symbol=symbol, khung=hz, t=mm.astype('int64') // 10 ** 6, y=y_all.loc[mm].values,
                                    nen=ytr.mean(), logit=p_log, k_logit=k, su_kien=_su_kien(Ftr, ytr, Fte))))
    return pd.concat(ra) if ra else pd.DataFrame()


def tom_tat(d: pd.DataFrame) -> dict:
    y = d['y'].values
    b0 = float(np.mean((d['nen'].values - y) ** 2))
    out = dict(n=int(len(d)), brier_nen=round(b0, 4), ty_le_tang=round(float(y.mean()), 3))
    for c in ('logit', 'su_kien'):
        p = d[c].values
        b, e = float(np.mean((p - y) ** 2)), _ece(p, y)
        out[c] = dict(brier=round(b, 4), ece=round(e, 4), dung_huong=round(float(np.mean((p >= 0.5) == (y > 0))), 3),
                      dat=bool(b <= b0 * 0.995 and e <= 0.05))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--coin', default='BTCUSDT,ETHUSDT,SOLUSDT,BNBUSDT')
    ap.add_argument('--khung', default='1h,4h,8h,1d,1w,1m')
    ap.add_argument('--ngay', type=int, default=365)
    ap.add_argument('--db', default=str(GOC / 'data' / 'btc.sqlite'))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', stream=sys.stdout)
    logging.getLogger('btcf').setLevel(logging.WARNING)
    cfg = load_config()
    db = kdl.mo_db_chi_doc(a.db)
    tu = (db.load_klines(MARKET, '1h').index.max() - pd.Timedelta(days=a.ngay)).floor('D')
    market = kdl.dung_dac_trung(cfg, db, MARKET)
    kq, ds = {}, []
    for s in [x.strip().upper() for x in a.coin.split(',') if x.strip()]:
        t0 = time.time()
        f = market if s == MARKET else kdl.dung_dac_trung(cfg, db, s, market=market)
        f = them_dac_trung_arc(f, db, s)
        for hz in [k for k in a.khung.split(',') if k in HORIZONS]:
            d = kiem_huong(f, hz, tu, symbol=s)
            if d.empty:
                continue
            ds.append(d)
            kq.setdefault(s, {})[hz] = r = tom_tat(d)
            print('%-8s %-3s n=%5d Brier nen=%.4f | logit %.4f ECE %.3f %s | su_kien %.4f ECE %.3f %s' % (
                s, hz, r['n'], r['brier_nen'], r['logit']['brier'], r['logit']['ece'], 'DAT' if r['logit']['dat'] else '-',
                r['su_kien']['brier'], r['su_kien']['ece'], 'DAT' if r['su_kien']['dat'] else '-'), flush=True)
        log.info('%s xong (%.0f giay)', s, time.time() - t0)
    ra = GOC / 'reports' / 'p2'
    ra.mkdir(parents=True, exist_ok=True)
    pd.concat(ds).to_csv(ra / ('huong_%dd.csv' % a.ngay), index=False)
    (ra / ('huong_%dd.json' % a.ngay)).write_text(json.dumps(kq, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
