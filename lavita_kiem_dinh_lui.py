# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - KIEM DINH LUI THEO THOI GIAN (walk-forward) cho mo hinh vung gia btc_forecast.

Mo phong "chay du bao hang ngay" ~1 nam qua cho tung coin x khung (1h, 4h, 8h, 1d, 1w, 1m):
  - Moi MOC HUAN LUYEN T (mac dinh 30 ngay/lan): train_horizon() tren feat.loc[:T] = CHI du lieu da biet tai T
    (nhan tuong lai trong train_horizon tu cat o T vi bang da bi cat).
  - Moi MOC DU BAO t trong [T, T ke tiep): du bao bang mo hinh T, dac trung + GARCH chi tu feat.iloc[:t] (giong run_forecast).
  - Cham bang gia dong cua that tai t + h.
Dac trung (build_features) chi dung du lieu qua khu (rolling / merge_asof lui) - tu kiem chung minh: sua gia tuong lai
khong lam doi du bao qua khu (--tu_kiem).

Chi so (theo coin x khung, ca mo hinh dang dung "chon" lan mo hinh nen "nen" = phan vi co dinh cua z):
  trung vung 70% / 90%, interval score (70 + 90, tren log-loi nhuan), pinball 5 phan vi, do rong vung;
  tach giai doan thi truong (loi nhuan 30 ngay truoc moc du bao cua chinh coin: >+10% tang, <-10% giam, con lai di ngang);
  xac suat tang: Brier so voi ty le goc, dung huong, bang hieu chuan (reliability) + ECE -> "dat" / "khong dat".
Ket qua: reports\\kiem_dinh_lui.json (tom tat cho trang Du bao coin) + reports\\kiem_dinh_lui_<COIN>.csv (tung du bao).
CHI DOC data\\btc.sqlite (khong ghi CSDL, khong goi mang). So lieu tham khao, khong phai khuyen nghi dau tu.

Chay (moi truong rieng):  .venv\\Scripts\\python.exe lavita_kiem_dinh_lui.py [--coin BTCUSDT,ETHUSDT] [--khung 1d,1w]
                          [--ngay 365] [--huan_luyen_lai 30] [--db duong_dan.sqlite] [--ra thu_muc] [--chi_tong_hop]
Tu kiem (du lieu gia, ~1 phut):  .venv\\Scripts\\python.exe lavita_kiem_dinh_lui.py --tu_kiem
"""
from __future__ import annotations

import argparse
import copy
import json
import logging
import math
import sys
import tempfile
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC))

import numpy as np          # noqa: E402
import pandas as pd         # noqa: E402

from btcf.config import HORIZONS, MARKET, load_config     # noqa: E402
from btcf.db import DB                                     # noqa: E402
from btcf.features import build_features                   # noqa: E402
from btcf.models import QS, interval_score, sigma_cuoi, train_horizon   # noqa: E402

log = logging.getLogger('lavita.kiem_dinh_lui')
BUOC_GIO = {'1h': 4, '4h': 4, '8h': 8, '1d': 24, '1w': 24, '1m': 24}     # khoang cach giua 2 lan du bao mo phong
NGUONG_GD = 0.10                                        # +-10% trong 30 ngay -> tang / giam
GIAI_DOAN = ('tang', 'giam', 'ngang')
BIN_XS = [0.0, 0.40, 0.45, 0.50, 0.55, 0.60, 1.0001]   # cac nhom xac suat tang cho bang hieu chuan
COT_Q = ['q05', 'q15', 'q50', 'q85', 'q95']
COT_B = ['b05', 'b15', 'b50', 'b85', 'b95']


def mo_db_chi_doc(path) -> DB:
    """DB khong chay __init__ (khong migrate / ghi meta) -> chi doc."""
    db = DB.__new__(DB)
    db.path = str(path)
    return db


def dung_dac_trung(cfg, db, symbol, market=None):
    """build_features + ban do thanh ly (khong ghi CSDL, khac pipeline.add_liq_features)."""
    feat = build_features(db, symbol, market=market)
    if cfg.use_liq_map and symbol in cfg.liq_set:
        try:
            from btcf import liqmap
            from btcf.sources import binance_archive
            oi = binance_archive.load_oi_hourly(db, symbol)
            if not oi.empty:
                f, _, _ = liqmap.compute(db.load_klines(symbol, '1h'), oi, binance_archive.load_taker_share(db, symbol),
                                         cfg.liq_leverage, cfg.liq_mm, cfg.liq_half_life_h)
                if not f.empty:
                    feat = feat.join(f[liqmap.MODEL_COLS], how='left')
        except Exception as e:                       # noqa: BLE001
            log.warning('%s: bo qua ban do thanh ly (%s)', symbol, e)
    return feat


# ======================= du bao 1 moc (chi qua khu) =======================
def du_bao_tai(m, qua_khu: pd.DataFrame, cfg) -> dict:
    """Du bao tai dong cuoi cua `qua_khu` (bang dac trung DA CAT den moc du bao) - giong forecast.run_forecast.
    Tra ve gia cac phan vi cua mo hinh dang dung (q..) va mo hinh nen (b..) + p_up."""
    last = qua_khu.iloc[[-1]]
    sig = sigma_cuoi(m, qua_khu, cfg)
    X = last.reindex(columns=m.features)
    gia = float(last['close'].iloc[0])
    zq = m.z_quantiles(X)[0]
    mb = copy.copy(m)
    mb.use_ml_bands = False
    zb = mb.z_quantiles(X)[0]
    out = dict(gia=gia, sigma=sig, p_up=float(m.p_up(X)[0]))
    out.update({c: gia * math.exp(z * sig) for c, z in zip(COT_Q, zq)})
    out.update({c: gia * math.exp(z * sig) for c, z in zip(COT_B, zb)})
    return out


def giai_doan(ret_720) -> str:
    if ret_720 is None or not np.isfinite(ret_720):
        return 'ngang'
    if ret_720 > math.log(1 + NGUONG_GD):
        return 'tang'
    if ret_720 < math.log(1 - NGUONG_GD):
        return 'giam'
    return 'ngang'


def kiem_dinh_khung(feat: pd.DataFrame, hz: str, cfg, tu: pd.Timestamp, ngay_hl: int = 30, symbol: str = '') -> list[dict]:
    """Walk-forward 1 khung. Moi dong ket qua co t (moc du bao), t_hl (moc huan luyen <= t), du lieu_hl (dong cuoi dung de hoc)."""
    h = HORIZONS[hz]
    idx = feat.index
    cuoi = idx[-1]
    het = cuoi - pd.Timedelta(hours=h)                         # moc du bao cuoi con cham duoc
    if tu > het:
        return []
    moc = pd.date_range(tu.floor('D'), het, freq='%dh' % BUOC_GIO[hz])
    moc = moc[(moc >= tu) & moc.isin(idx)]
    if not len(moc):
        return []
    ra = []
    hl = pd.date_range(moc[0], moc[-1], freq='%dD' % ngay_hl)
    for i, T in enumerate(hl):
        T_sau = hl[i + 1] if i + 1 < len(hl) else moc[-1] + pd.Timedelta(seconds=1)
        hoc = feat.loc[:T]                                       # CHI du lieu da biet tai T
        try:
            m = train_horizon(hoc, hz, cfg)
        except Exception as e:                                   # noqa: BLE001
            log.warning('%s %s huan luyen tai %s loi: %s', symbol, hz, T, e)
            continue
        for t in moc[(moc >= T) & (moc < T_sau)]:
            pos = idx.get_loc(t)
            qk = feat.iloc[:pos + 1]                             # CHI qua khu den t
            assert qk.index[-1] == t and hoc.index[-1] <= t
            j = idx.get_indexer([t + pd.Timedelta(hours=h)])[0]
            if j < 0:
                continue                                         # thieu nen dung gio den han
            fc = du_bao_tai(m, qk, cfg)
            ra.append(dict(symbol=symbol, khung=hz, t=int(t.value // 1_000_000), t_hl=int(T.value // 1_000_000),
                           du_lieu_hl=int(hoc.index[-1].value // 1_000_000), y=float(feat['close'].iloc[j]),
                           mo_hinh='ml' if m.use_ml_bands else 'base', k_up=m.k_up, base_rate=m.base_rate,
                           giai_doan=giai_doan(qk['ret_720'].iloc[-1] if 'ret_720' in qk else None), **fc))
        log.info('%s %s: moc huan luyen %s xong (%d du bao)', symbol, hz, T.strftime('%d/%m/%Y'), len(ra))
    return ra


# ======================= chi so =======================
def _f(x, nd=4):
    try:
        x = float(x)
        return round(x, nd) if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def chi_so_vung(d: pd.DataFrame, cot) -> dict:
    """Trung vung / interval score / pinball tren log(gia/gia hien tai)."""
    if d.empty:
        return dict(n=0)
    y = np.log(d['y'] / d['gia']).values
    q = np.log(d[cot].values / d['gia'].values[:, None])
    pin = np.mean([np.mean(np.maximum(a * (y - q[:, i]), (a - 1) * (y - q[:, i]))) for i, a in enumerate(QS)])
    return dict(n=int(len(d)),
                hit70=_f(np.mean((q[:, 1] <= y) & (y <= q[:, 3]))), hit90=_f(np.mean((q[:, 0] <= y) & (y <= q[:, 4]))),
                is70=_f(interval_score(q[:, 1], q[:, 3], y, 0.30)), is90=_f(interval_score(q[:, 0], q[:, 4], y, 0.10)),
                pinball=_f(pin, 5), rong70=_f(np.mean(np.exp(q[:, 3]) - np.exp(q[:, 1]))), rong90=_f(np.mean(np.exp(q[:, 4]) - np.exp(q[:, 0]))))


def chi_so_xs(d: pd.DataFrame) -> dict:
    """Hieu chuan xac suat tang: Brier so voi ty le goc (base_rate cua mo hinh), dung huong, reliability + ECE."""
    if d.empty:
        return dict(n=0)
    up = (d['y'] > d['gia']).astype(float).values
    p = d['p_up'].values
    br = float(np.mean((p - up) ** 2))
    br0 = float(np.mean((d['base_rate'].values - up) ** 2))
    bins, ece = [], 0.0
    nhom = np.digitize(p, BIN_XS[1:-1])
    for b in range(len(BIN_XS) - 1):
        k = nhom == b
        if k.sum():
            bins.append(dict(tu=BIN_XS[b], den=min(BIN_XS[b + 1], 1.0), n=int(k.sum()), p_tb=_f(p[k].mean()), tan_suat=_f(up[k].mean())))
            ece += k.sum() / len(p) * abs(p[k].mean() - up[k].mean())
    co_ky_nang = bool((d['k_up'] > 0).mean() >= 0.5)
    dat = bool(co_ky_nang and br <= br0 * 0.995 and ece <= 0.05)      # hon ty le goc it nhat 0,5% (it hon = nhieu)
    return dict(n=int(len(d)), brier=_f(br), brier_nen=_f(br0), dung_huong=_f(np.mean((p >= 0.5) == (up > 0))),
                ty_le_tang=_f(up.mean()), ece=_f(ece), bins=bins, co_ky_nang=co_ky_nang, dat=dat,
                ket_luan='đạt – có thể hiện xác suất tăng' if dat else 'không đạt – chỉ hiện vùng giá')


def danh_gia(hz: str, chon: dict, nen: dict) -> tuple[str, str]:
    """Mau suc khoe xanh / vang / do + nhan xet. Dung sai noi rong theo so mau hieu dung
    (du bao chong lan: khung dai, buoc ngan -> it mau doc lap)."""
    n = chon.get('n', 0)
    if n < 20:
        return 'xam', 'chưa đủ mẫu'
    n_hd = max(2.0, n * min(1.0, BUOC_GIO[hz] / HORIZONS[hz]))
    se70, se90 = math.sqrt(0.21 / n_hd), math.sqrt(0.09 / n_hd)
    l70, l90 = abs(chon['hit70'] - 0.70), abs(chon['hit90'] - 0.90)
    ty = (chon['is70'] + chon['is90']) / max(1e-12, nen['is70'] + nen['is90']) if nen.get('n') else 1.0
    if l70 > max(0.12, 2.5 * se70) or l90 > max(0.10, 2.5 * se90):
        mau = 'do'
    elif l70 <= max(0.05, 1.5 * se70) and l90 <= max(0.04, 1.5 * se90) and ty <= 1.02:
        mau = 'xanh'
    else:
        mau = 'vang'
    if mau == 'xanh' and n_hd < 30:
        mau = 'vang'                                             # it mau doc lap: chua du chung cu de goi la tot
    nx = []
    if chon['hit90'] < 0.90 - max(0.04, 1.5 * se90):
        nx.append('vùng hẹp quá (tự tin quá)')
    elif chon['hit90'] > 0.90 + max(0.04, 1.5 * se90):
        nx.append('vùng rộng quá')
    nx.append('tốt hơn mô hình nền %.0f%%' % ((1 - ty) * 100) if ty < 0.99 else ('kém mô hình nền %.0f%%' % ((ty - 1) * 100) if ty > 1.01 else 'ngang mô hình nền'))
    if n_hd < 30:
        nx.append('ít mẫu độc lập (~%d)' % n_hd)
    return mau, '; '.join(nx)


def tom_tat_khung(d: pd.DataFrame, hz: str) -> dict:
    chon, nen = chi_so_vung(d, COT_Q), chi_so_vung(d, COT_B)
    mau, nx = danh_gia(hz, chon, nen)
    gd = {g: dict(chon=chi_so_vung(d[d.giai_doan == g], COT_Q), nen=chi_so_vung(d[d.giai_doan == g], COT_B)) for g in GIAI_DOAN}
    thang = []
    if not d.empty:
        th = pd.to_datetime(d['t'], unit='ms', utc=True).dt.tz_localize(None).dt.to_period('M')
        for p, g in d.groupby(th):
            c, b = chi_so_vung(g, COT_Q), chi_so_vung(g, COT_B)
            thang.append([int(p.to_timestamp().value // 1_000_000), c['n'], c['hit70'], c['hit90'], b['hit70'], b['hit90']])
    return dict(n=int(len(d)), tu=int(d['t'].min()) if len(d) else None, den=int(d['t'].max()) if len(d) else None,
                so_lan_hl=int(d['t_hl'].nunique()) if len(d) else 0,
                dung_ml=_f(np.mean(d['mo_hinh'] == 'ml')) if len(d) else None,
                chon=chon, nen=nen, ty_le_is=_f((chon['is70'] + chon['is90']) / (nen['is70'] + nen['is90'])) if chon.get('n') else None,
                giai_doan=gd, xs_tang=chi_so_xs(d), thang=thang, mau=mau, nhan_xet=nx)


def tong_hop(ds_csv: list[Path], cau_hinh: dict) -> dict:
    kq = {}
    du_lieu_den = 0
    for p in ds_csv:
        try:
            d = pd.read_csv(p)
        except pd.errors.EmptyDataError:                    # 20/11: coin lich su ngan (vd HYPE) -> 0 du bao -> CSV rong
            continue
        if d.empty:
            continue
        for (s, hz), g in d.groupby(['symbol', 'khung']):
            kq.setdefault(s, {})[hz] = tom_tat_khung(g.sort_values('t'), hz)
        du_lieu_den = max(du_lieu_den, int(d['t'].max()))
    return dict(phien_ban=1, tao_luc=int(time.time() * 1000), cau_hinh=cau_hinh, ket_qua=kq,
                ghi_chu='Mỗi lần dự báo chỉ dùng dữ liệu trước thời điểm đó; huấn luyện lại theo mốc. Tham khảo, không phải khuyến nghị đầu tư.')


def in_bang(tk: dict) -> None:
    print('\n%-9s %-4s %5s | %-17s | %-17s | %6s | %-5s | %s' % ('coin', 'khung', 'n', 'trúng 70/90 (MH)', 'trúng 70/90 (nền)', 'IS/nền', 'xs↑', 'đánh giá'))
    for s, kh in tk['ket_qua'].items():
        for hz in HORIZONS:
            if hz not in kh:
                continue
            k = kh[hz]
            c, b = k['chon'], k['nen']
            print('%-9s %-4s %5d | %5.1f%% / %5.1f%% | %5.1f%% / %5.1f%% | %6.3f | %-5s | %s – %s' % (
                s[:-4] if s.endswith('USDT') else s, hz, k['n'], c['hit70'] * 100, c['hit90'] * 100, b['hit70'] * 100, b['hit90'] * 100,
                k['ty_le_is'] or 0, 'đạt' if k['xs_tang'].get('dat') else 'không', k['mau'].upper(), k['nhan_xet']))


# ======================= chay =======================
def chay(cfg, db, coins, khungs, ngay, ngay_hl, ra: Path) -> dict:
    ra.mkdir(parents=True, exist_ok=True)
    cuoi_btc = db.load_klines(MARKET, '1h').index.max() + pd.Timedelta(hours=1)
    tu = (cuoi_btc - pd.Timedelta(days=ngay)).floor('D')
    log.info('Kiem dinh lui %s, khung %s, tu %s, huan luyen lai moi %d ngay', coins, khungs, tu.date(), ngay_hl)
    market = dung_dac_trung(cfg, db, MARKET) if any(s != MARKET for s in coins) else None
    csv = []
    for s in coins:
        t0 = time.time()
        try:
            feat = market if (s == MARKET and market is not None) else dung_dac_trung(cfg, db, s, market=None if s == MARKET else market)
        except Exception as e:                                  # noqa: BLE001
            log.warning('%s: khong dung duoc dac trung (%s)', s, e)
            continue
        dong = []
        for hz in khungs:
            dong += kiem_dinh_khung(feat, hz, cfg, tu, ngay_hl, s)
        p = ra / ('kiem_dinh_lui_%s.csv' % s)
        if dong and set(khungs) != set(HORIZONS) and p.exists():      # chay 1 so khung -> giu ket qua cac khung khac
            try:
                cu = pd.read_csv(p)
                dong = cu[~cu['khung'].isin(khungs)].to_dict('records') + dong
            except (pd.errors.EmptyDataError, KeyError):
                pass
        if not dong:
            log.warning('%s: khong co du bao nao (lich su qua ngan cho kiem dinh lui) - bo qua', s)
            continue
        pd.DataFrame(dong).to_csv(p, index=False)
        csv.append(p)
        log.info('%s xong: %d du bao (%.0f giay)', s, len(dong), time.time() - t0)
    tk = tong_hop(csv, dict(coin=coins, khung=khungs, ngay=ngay, huan_luyen_lai_ngay=ngay_hl, buoc_gio=BUOC_GIO, nguong_giai_doan=NGUONG_GD,
                            tu=int(tu.value // 1_000_000), du_lieu_den=int(cuoi_btc.value // 1_000_000)))
    (ra / 'kiem_dinh_lui.json').write_text(json.dumps(tk, ensure_ascii=False), encoding='utf-8')
    return tk


# ======================= tu kiem (du lieu gia) =======================
def tu_kiem() -> None:
    """(1) moi du bao: moc huan luyen va du lieu hoc <= moc du bao; (2) sua gia SAU moc X -> moi du bao lap truoc X giu nguyen;
    (3) chuoi gia ngau nhien kieu GARCH: vung 90% trung trong khoang hop ly; (4) tong hop + danh gia chay duoc."""
    from btcf.config import Config
    from btcf.selftest import _garch_path, _store
    gio = 24 * 170
    ket = []
    with tempfile.TemporaryDirectory() as td:
        def tao(duong, nhan):
            db = DB(Path(td) / duong)
            rng = np.random.default_rng(11)
            end = pd.Timestamp('2026-06-01', tz='UTC')
            idx = pd.date_range(end=end, periods=gio, freq='h', tz='UTC').as_unit('ns')
            sig, e = _garch_path(rng, gio)
            r = sig * e
            r[-24 * 12:] *= nhan                          # sua 12 ngay cuoi (tuong lai so voi moc X)
            _store(db, 'BTCUSDT', idx, r, 20000, rng)
            return db, idx
        cfg = Config(watchlist=['BTCUSDT'], use_liq_map=False, calib_days={'1h': 20, '1d': 30, '1w': 30, '1m': 30})
        cfg.db_path = Path(td) / 'x.sqlite'
        kq = {}
        for ten, nhan in (('goc', 1.0), ('sua', 3.0)):
            db, idx = tao(ten + '.sqlite', nhan)
            feat = dung_dac_trung(cfg, db, 'BTCUSDT')
            tu = idx[-1] - pd.Timedelta(days=30)
            d = pd.DataFrame(kiem_dinh_khung(feat, '1h', cfg, tu, 10, 'BTCUSDT') + kiem_dinh_khung(feat, '1d', cfg, tu, 10, 'BTCUSDT'))
            kq[ten] = (d, idx)
        d, idx = kq['goc']
        assert len(d) > 100, 'qua it du bao: %d' % len(d)
        assert (d['t_hl'] <= d['t']).all() and (d['du_lieu_hl'] <= d['t']).all(), 'mo hinh hoc du lieu sau moc du bao'
        ket.append('(1) %d dự báo, mọi mốc huấn luyện ≤ mốc dự báo' % len(d))
        x = int((idx[-24 * 12] + pd.Timedelta(hours=1)).value // 1_000_000)   # gio dong nen dau tien bi sua
        a = d[d.t < x].set_index(['khung', 't'])
        b = kq['sua'][0]
        b = b[b.t < x].set_index(['khung', 't'])
        assert len(a) == len(b) > 50
        cot = COT_Q + COT_B + ['p_up', 'gia', 'sigma']
        assert np.allclose(a[cot].values, b.loc[a.index, cot].values, rtol=1e-9), 'du bao qua khu bi doi khi sua gia tuong lai -> NHIN TRUOC'
        sau = kq['sua'][0]
        sau = sau[sau.t >= x].set_index(['khung', 't'])
        goc_sau = d[d.t >= x].set_index(['khung', 't'])
        assert not np.allclose(goc_sau['gia'].values, sau.loc[goc_sau.index, 'gia'].values), 'phep thu khong co tac dung'
        ket.append('(2) sửa giá sau mốc X: %d dự báo lập trước X giữ nguyên, sau X thay đổi → không nhìn trước' % len(a))
        tk = tom_tat_khung(d[d.khung == '1h'], '1h')
        h90 = tk['chon']['hit90']
        assert 0.75 <= h90 <= 0.99, 'vung 90%% trung %.2f' % h90
        ket.append('(3) khung 1h: trúng 70%% = %.0f%%, 90%% = %.0f%% (mô hình nền 90%% = %.0f%%)' % (
            tk['chon']['hit70'] * 100, h90 * 100, tk['nen']['hit90'] * 100))
        p = Path(td) / 'kq.csv'
        d.to_csv(p, index=False)
        t = tong_hop([p], {})
        assert set(t['ket_qua']['BTCUSDT']) == {'1h', '1d'} and t['ket_qua']['BTCUSDT']['1h']['mau'] in ('xanh', 'vang', 'do', 'xam')
        json.dumps(t, ensure_ascii=False)
        ket.append('(4) tổng hợp JSON: màu 1h = %s, xác suất tăng: %s' % (t['ket_qua']['BTCUSDT']['1h']['mau'], t['ket_qua']['BTCUSDT']['1h']['xs_tang']['ket_luan']))
    print('\n'.join(ket))
    print('TU KIEM DAT')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Kiem dinh lui theo thoi gian (walk-forward) mo hinh vung gia')
    ap.add_argument('--coin', default='')
    ap.add_argument('--khung', default=','.join(HORIZONS))
    ap.add_argument('--ngay', type=int, default=365)
    ap.add_argument('--huan_luyen_lai', type=int, default=30)
    ap.add_argument('--db', default='')
    ap.add_argument('--ra', default=str(GOC / 'reports'))
    ap.add_argument('--chi_tong_hop', action='store_true', help='chi tong hop lai tu cac CSV da co')
    ap.add_argument('--tu_kiem', action='store_true')
    ap.add_argument('--sigma', default='', help="garch | har: thu kieu sigma khac (nho dat --ra thu muc rieng)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', stream=sys.stdout)
    logging.getLogger('btcf').setLevel(logging.WARNING)
    if a.tu_kiem:
        tu_kiem()
        return 0
    cfg = load_config()
    if a.sigma in ('garch', 'har'):
        cfg.sigma_kieu = a.sigma
    khungs = [k for k in a.khung.split(',') if k in HORIZONS]
    coins = [s.strip().upper() for s in a.coin.split(',') if s.strip()] or list(cfg.watchlist)
    ra = Path(a.ra)
    if a.chi_tong_hop:
        old = {}
        try:
            old = json.loads((ra / 'kiem_dinh_lui.json').read_text(encoding='utf-8')).get('cau_hinh', {})
        except Exception:                                       # noqa: BLE001
            pass
        tk = tong_hop(sorted(ra.glob('kiem_dinh_lui_*.csv')), old)
        (ra / 'kiem_dinh_lui.json').write_text(json.dumps(tk, ensure_ascii=False), encoding='utf-8')
    else:
        db = mo_db_chi_doc(a.db or cfg.db_path)
        tk = chay(cfg, db, coins, khungs, a.ngay, a.huan_luyen_lai, ra)
    in_bang(tk)
    print('\nĐã ghi %s' % (ra / 'kiem_dinh_lui.json'))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
