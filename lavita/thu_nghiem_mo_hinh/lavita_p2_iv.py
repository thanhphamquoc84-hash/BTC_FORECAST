# -*- coding: utf-8 -*-
"""P2 "huong 3" - Kiem dinh lui vung gia dung tu IV Deribit (DVOL) cho BTC / ETH. THU NGHIEM, chua gan vao du bao that.

Bien the (moi bien the deu khong nhin truoc: GARCH + phan vi z hoc lai moi --huan_luyen_lai ngay tu du lieu da den han):
  w0, w25, w50, w75, w100 : sigma tron GARCH / IV voi trong so IV = 0 / 0,25 / 0,5 / 0,75 / 1; phan vi z thuc nghiem.
                            (w50 = cach mo hinh nen hien tai dang lam; w100 = thuan IV co hieu chuan)
  iv_tho                  : thuan IV, phan vi chuan tac, KHONG hieu chuan (de thay phan bu rui ro cua IV)
  iv_c                    : thuan IV x he so c (bien dong thuc / IV tren lich su), phan vi chuan tac
  tu_chon                 : moi moc huan luyen tu chon trong so tot nhat tren du bao cu da den han (365 ngay)
So voi champion (CSV kiem dinh lui hien co: cot q.. = vung dang dung, b.. = mo hinh nen) tren CUNG moc du bao.
Chi doc sqlite (ban chep trong worktree), khong goi mang.

  .venv\\Scripts\\python.exe lavita_p2_iv.py --coin BTCUSDT,ETHUSDT --khung 8h,1d,1w,1m --ngay 1700
"""
import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))
from btcf import vung_iv as vi                                          # noqa: E402
from btcf.config import HORIZONS                                        # noqa: E402
from btcf.features import _asof                                         # noqa: E402
from btcf.models import fit_garch, garch_h_var, garch_next_var          # noqa: E402
from btcf.phien_ban import quyet_dinh                                   # noqa: E402
from lavita_kiem_dinh_lui import BUOC_GIO, chi_so_vung, mo_db_chi_doc   # noqa: E402

log = logging.getLogger('p2_iv')
COT_Q = ['q05', 'q15', 'q50', 'q85', 'q95']
MS = 3_600_000


def du_lieu(db, symbol):
    kl = db.load_klines(symbol, '1h')
    idx = (kl.index + pd.Timedelta(hours=1)).as_unit('ns')
    c = pd.Series(kl['close'].values, index=idx)
    c = c[~c.index.duplicated(keep='last')]
    dvol = _asof(c.index, db.load_series(f'{symbol}:dvol'), 3)
    return c, np.log(c).diff(), dvol


def kiem_iv(c, r1, dvol, khungs, ngay, ngay_hl, symbol, cho_ngay=365, buoc_gio=None):
    """Walk-forward. Tra ve bang dai: symbol, khung, bien_the, t, t_hl, gia, y, sigma, q05..q95 (+ c_iv)."""
    idx = c.index
    co_iv = dvol.dropna()
    if co_iv.empty:
        return pd.DataFrame()
    tu = max(co_iv.index[0] + pd.Timedelta(days=cho_ngay), idx[-1] - pd.Timedelta(days=ngay)).floor('D')
    hl = pd.date_range(tu, idx[-1], freq='%dD' % ngay_hl)
    t_ms = (idx.asi8 // 1_000_000)
    y = {hz: c.reindex(idx + pd.Timedelta(hours=HORIZONS[hz])).values for hz in khungs}
    ra = []
    for i, T in enumerate(hl):
        T_sau = hl[i + 1] if i + 1 < len(hl) else idx[-1] + pd.Timedelta(seconds=1)
        try:
            g = fit_garch(r1.loc[:T])                              # CHI du lieu da biet tai T
        except Exception as e:                                     # noqa: BLE001
            log.warning('%s GARCH tai %s loi: %s', symbol, T, e)
            continue
        nv = garch_next_var(r1.loc[:T_sau], g)                     # loc nhan qua: gia tri tai t chi dung r <= t
        pos = idx.get_indexer(nv.index)
        gia_all = c.values[pos]
        tt = t_ms[pos]
        T_ms = int(T.value // 1_000_000)
        for hz in khungs:
            h = HORIZONS[hz]
            gv = garch_h_var(nv, g, h).values
            iv = vi.phuong_sai_iv(dvol.values[pos], h)
            yy = y[hz][pos]
            ret = np.log(yy / gia_all)
            da_han = (tt + h * MS <= T_ms) & np.isfinite(ret) & np.isfinite(iv) & (tt >= int(co_iv.index[0].value // 1_000_000))
            gio = nv.index.hour.values
            thu = (nv.index >= T) & (nv.index < T_sau) & (gio % (buoc_gio or BUOC_GIO)[hz] == 0) & np.isfinite(ret) & np.isfinite(iv)
            if not thu.any() or da_han.sum() < 200:
                continue
            co = dict(symbol=symbol, khung=hz, t=tt[thu], t_hl=T_ms, gia=gia_all[thu], y=yy[thu])

            def them(ten, sig, zq, **kw):
                d = pd.DataFrame(dict(co, bien_the=ten, sigma=sig[thu], **kw))
                for k, cq in enumerate(COT_Q):
                    d[cq] = d['gia'].values * np.exp(zq[k] * sig[thu])
                ra.append(d)

            for ten, w in vi.TRONG_SO.items():
                sig = vi.sigma_tron(gv, iv, w)
                them(ten, sig, vi.phan_vi_z(ret[da_han] / sig[da_han]))
            s_iv = np.sqrt(iv)
            them('iv_tho', s_iv, vi.Z_CHUAN)
            he = vi.he_so_iv(ret[da_han], iv[da_han])
            them('iv_c', s_iv, vi.Z_CHUAN * he, c_iv=he)
        log.info('%s: moc %s xong', symbol, T.strftime('%d/%m/%Y'))
    if not ra:
        return pd.DataFrame()
    d = pd.concat(ra, ignore_index=True)
    tc = [vi.tu_chon(g, HORIZONS[hz]) for hz, g in d.groupby('khung')]
    return pd.concat([d] + tc, ignore_index=True)


def _cs(d):
    r = chi_so_vung(d, COT_Q)
    if r.get('n'):
        q = np.log(d[COT_Q].values / d['gia'].values[:, None])
        r['rong70_log'] = round(float(np.mean(q[:, 3] - q[:, 1])), 5)
        r['rong90_log'] = round(float(np.mean(q[:, 4] - q[:, 0])), 5)
    return r


def tom_tat(d, champion_dirs, ngay_gan=365):
    """Chi so tung coin x khung x bien_the: toan bo, 365 ngay gan nhat, va so voi champion tren cung moc."""
    tk = {}
    champ = {}
    for cd in champion_dirs:
        for sym in d.symbol.unique():
            p = Path(cd) / f'kiem_dinh_lui_{sym}.csv'
            if p.exists() and p.stat().st_size > 100:
                x = pd.read_csv(p)
                for hz, g in x.groupby('khung'):
                    if (sym, hz) not in champ or len(g) > len(champ[(sym, hz)][1]):
                        champ[(sym, hz)] = (str(cd), g)
    for (sym, hz), g in d.groupby(['symbol', 'khung']):
        moc_gan = g.t.max() - ngay_gan * 24 * MS
        o = dict(bien_the={}, champion=None)
        ch = champ.get((sym, hz))
        for b, x in g.groupby('bien_the'):
            e = dict(toan_bo=_cs(x), gan=_cs(x[x.t >= moc_gan]))
            if b == 'iv_c':
                e['c_iv_tb'] = round(float(x.c_iv.mean()), 3)
            if b == 'tu_chon':
                e['w_chon_tb'] = round(float(x.w_chon.mean()), 3)
            if ch is not None:
                m = x.merge(ch[1][['t'] + COT_Q + ['b' + q[1:] for q in COT_Q]], on='t', suffixes=('', '_ch'))
                if len(m) >= 50:
                    mc = m.drop(columns=COT_Q).rename(columns={q + '_ch': q for q in COT_Q})
                    c_ch, c_moi = chi_so_vung(mc, COT_Q), chi_so_vung(m, COT_Q)
                    e['so_champion'] = dict(n=len(m), champion=c_ch, moi=c_moi, **quyet_dinh(c_ch, c_moi, hz),
                                            ty_le_is=round((c_moi['is70'] + c_moi['is90']) / (c_ch['is70'] + c_ch['is90']), 4))
            o['bien_the'][b] = e
        if ch is not None:
            o['champion'] = ch[0]
        # champion noi bo cho khung chua co CSV (4h, 8h) va cho giai doan dai: w50 = cach nen hien tai
        nb = o['bien_the'].get('w50', {}).get('toan_bo')
        for b, e in o['bien_the'].items():
            if b != 'w50' and nb and e['toan_bo'].get('n'):
                e['so_w50'] = dict(**quyet_dinh(nb, e['toan_bo'], hz),
                                   ty_le_is=round((e['toan_bo']['is70'] + e['toan_bo']['is90']) / (nb['is70'] + nb['is90']), 4))
        tk[f'{sym}|{hz}'] = o
    return tk


def in_bang(tk):
    for k, o in tk.items():
        print('\n== %s  (champion CSV: %s)' % (k, o['champion']))
        print('  %-8s %6s %11s %8s %8s | %6s %11s %8s | %s' % ('bien the', 'n', 'trung70/90', 'IS', 'vs w50', 'n 1nam', 'trung70/90', 'IS', 'so champion (IS lan, thang?)'))
        for b, e in o['bien_the'].items():
            a, g = e['toan_bo'], e['gan']
            sc = e.get('so_champion')
            print('  %-8s %6d %5.1f/%5.1f %8.4f %8s | %6d %5.1f/%5.1f %8.4f | %s' % (
                b, a['n'], a['hit70'] * 100, a['hit90'] * 100, a['is70'] + a['is90'],
                ('%.3f%s' % (e['so_w50']['ty_le_is'], '*' if e['so_w50']['thang'] else '')) if 'so_w50' in e else '-',
                g.get('n', 0), g.get('hit70', 0) * 100, g.get('hit90', 0) * 100, g.get('is70', 0) + g.get('is90', 0),
                ('%.3f %s (n=%d, champion %.1f/%.1f, moi %.1f/%.1f)' % (
                    sc['ty_le_is'], 'THANG' if sc['thang'] else 'thua', sc['n'], sc['champion']['hit70'] * 100,
                    sc['champion']['hit90'] * 100, sc['moi']['hit70'] * 100, sc['moi']['hit90'] * 100)) if sc else '-'))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Kiem dinh lui vung gia tu IV Deribit (DVOL)')
    ap.add_argument('--coin', default='BTCUSDT,ETHUSDT')
    ap.add_argument('--khung', default='4h,8h,1d,1w,1m')
    ap.add_argument('--ngay', type=int, default=1700)
    ap.add_argument('--huan_luyen_lai', type=int, default=30)
    ap.add_argument('--db', default=str(GOC / 'data' / 'btc.sqlite'))
    ap.add_argument('--champion', default=','.join([str(GOC / 'reports' / 'p2' / 'goc_1460d'), str(GOC.parents[2] / 'reports')]),
                    help='thu muc CSV kiem dinh lui champion (phay), lay bo co nhieu dong hon')
    ap.add_argument('--ra', default=str(GOC / 'reports' / 'p2'))
    ap.add_argument('--chi_tong_hop', action='store_true')
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
    ra = Path(a.ra) / ('iv_%dd' % a.ngay)
    ra.mkdir(parents=True, exist_ok=True)
    khungs = [k for k in a.khung.split(',') if k in HORIZONS]
    bang = []
    for sym in a.coin.split(','):
        p = ra / f'du_bao_{sym}.csv'
        if a.chi_tong_hop and p.exists():
            bang.append(pd.read_csv(p))
            continue
        c, r1, dvol = du_lieu(mo_db_chi_doc(a.db), sym)
        d = kiem_iv(c, r1, dvol, khungs, a.ngay, a.huan_luyen_lai, sym)
        if d.empty:
            log.warning('%s: khong co DVOL / khong du du lieu', sym)
            continue
        d.to_csv(p, index=False)
        bang.append(d)
    if not bang:
        return 1
    d = pd.concat(bang, ignore_index=True)
    tk = tom_tat(d, [x for x in a.champion.split(',') if x])
    (Path(a.ra) / ('iv_%dd.json' % a.ngay)).write_text(json.dumps(dict(
        cau_hinh=dict(coin=a.coin, khung=khungs, ngay=a.ngay, huan_luyen_lai=a.huan_luyen_lai, buoc_gio=BUOC_GIO,
                      tu=int(d.t.min()), den=int(d.t.max())), ket_qua=tk), ensure_ascii=False, indent=1), encoding='utf-8')
    in_bang(tk)
    return 0


if __name__ == '__main__':
    sys.exit(main())
