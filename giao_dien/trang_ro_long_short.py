# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - XAY DUNG RO COIN LONG/SHORT TRUNG HOA BETA & TOI UU THEO KHOANG BIEN DONG BTC (chi thu vien chuan)

Chuc nang:
  1. Doc du lieu gia 1h that tu data/btc.sqlite (mode=ro) + reports/rs_vs_btc.csv cho toan bo ~51 coin:
     tinh Beta 30 ngay so voi BTC, tuong quan (Corr), Alpha 7d/30d, bien dong rieng (resid_vol), gia hien tai.
  2. Tu dong de xuat ro Long/Short theo 3 che do:
     - Trung hoa BTC (Beta rong ~ 0): an chenh lech Alpha giua nhom Long manh va nhom Short yeu.
     - Nghieng Long trong khoang (Beta ~ +0.30) / Nghieng Short trong khoang (Beta ~ -0.30).
     Tinh chinh xac so USD va so luong coin tung lenh theo tong von & don bay.
  3. Cho phep tu them/bot coin, dao chieu Long/Short, chinh USD/so luong va bam "Can lai Beta = 0".
  4. Mo phong duong cong Loi/Lo (PnL) khi BTC bien dong tu -15% den +15% (to sang khoang muc tieu)
     + Kiem thu lui (Backtest) chinh gio coin do tren du lieu that 30 ngay / 90 ngay / 2025 / 2026 (tru phi 0.12%).
"""
import csv, datetime, json, math, os, sqlite3, threading, time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7l-2 6h4l-2-6z"/><path d="M19 7l-2 6h4l-2-6z"/><path d="M8 21h8"/>'

PHI_VAO_RA = 0.0012   # phi + truot gia khu hoi 0.12%
_LOCK = threading.Lock()
_CACHE = {'mtime': 0.0, 'panel': None, 'stats': None}


def _db_ro(goc=None):
    p = os.path.join(goc or GOC, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return None, 0.0
    try:
        mt = os.path.getmtime(p)
    except OSError:
        mt = 0.0
    uri = 'file:%s?mode=ro' % p.replace('\\', '/')
    c = sqlite3.connect(uri, uri=True, timeout=5)
    return c, mt


def _doc_rs_csv(goc=None):
    out = {}
    p = os.path.join(goc or GOC, 'reports', 'rs_vs_btc.csv')
    try:
        with open(p, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                sym = (r.get('symbol') or '').strip().upper()
                if not sym:
                    continue
                def _f(k):
                    try:
                        v = float(r.get(k, ''))
                        return v if math.isfinite(v) else None
                    except (TypeError, ValueError):
                        return None
                out[sym] = {'score': _f('score'), 'rank': _f('rank'), 'alpha_1d': _f('alpha_1d'), 'alpha_1w': _f('alpha_1w'), 'beta': _f('beta')}
    except OSError:
        pass
    return out


def _nap_du_lieu(goc=None):
    """Tai gia dong 1h (tu 2024-12-01 den hien tai) + tinh Beta, Corr, Alpha 7d/30d, Vol cho toan bo coin. Cache theo mtime."""
    g = goc or GOC
    c, mt = _db_ro(g)
    if c is None:
        return {}, {}
    if g == GOC:
        with _LOCK:
            if _CACHE['mtime'] == mt and _CACHE['stats'] is not None:
                c.close()
                return _CACHE['panel'], _CACHE['stats']

    # Tai tu 2024-12-01 de du cho backtest 2025, 2026, 90d, 30d
    t_tu = int(datetime.datetime(2024, 12, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    try:
        rows = c.execute(
            "SELECT symbol, open_time, close, quote_volume FROM klines WHERE interval='1h' AND open_time>=? ORDER BY symbol, open_time",
            (t_tu,),
        ).fetchall()
    finally:
        c.close()

    panel = {}   # sym -> {ts: close}
    for sym, ts, cl, qv in rows:
        panel.setdefault(sym, {})[int(ts)] = float(cl)
    btc_map = panel.get('BTCUSDT') or {}
    if len(btc_map) < 100:
        return panel, {}
    ts_all = sorted(btc_map.keys())
    stats = tinh_chi_so(panel, ts_all, len(ts_all) - 1, _doc_rs_csv(g))

    if g == GOC:
        with _LOCK:
            _CACHE['mtime'] = mt
            _CACHE['panel'] = panel
            _CACHE['stats'] = stats
    return panel, stats


def tinh_chi_so(panel, ts_all, e, rs_csv=None):
    """Beta / Corr / Alpha 7d-30d / Vol / RS cua moi coin, CHI dung gia den moc ts_all[e] (khong nhin tuong lai).
    rs_csv (diem RS tinh san, chi dung cho moc hien tai); None -> dung diem z tu Alpha (dung cho walk-forward)."""
    btc_map = panel.get('BTCUSDT') or {}
    if e < 120:
        return {}
    ts_30d = ts_all[max(0, e - 720):e + 1]
    btc_r = []
    for i in range(1, len(ts_30d)):
        p0, p1 = btc_map[ts_30d[i - 1]], btc_map[ts_30d[i]]
        btc_r.append(math.log(p1 / p0) if p0 > 0 and p1 > 0 else 0.0)
    n_r = len(btc_r)
    mb = sum(btc_r) / n_r if n_r else 0.0
    vb = sum((x - mb) ** 2 for x in btc_r) / n_r if n_r else 1e-12
    sb = math.sqrt(max(vb, 1e-12))
    t_now = ts_all[e]
    t_24h = ts_all[max(0, e - 24)]
    t_7d = ts_all[max(0, e - 168)]
    t_30d = ts_all[max(0, e - 720)]
    btc_ret_7d = (btc_map[t_now] / btc_map[t_7d] - 1.0) if btc_map.get(t_7d) else 0.0
    btc_ret_30d = (btc_map[t_now] / btc_map[t_30d] - 1.0) if btc_map.get(t_30d) else 0.0
    stats = {}
    for sym, cmap in panel.items():
        gia = cmap.get(t_now)
        if not gia or gia <= 0:
            continue
        if sym == 'BTCUSDT':
            beta, corr, resid_sd_h, vol_h, a7, a30, so_gio = 1.0, 1.0, 0.0, sb, 0.0, 0.0, len(ts_30d)
        else:
            cr, br = [], []
            for i in range(1, len(ts_30d)):
                p0, p1 = cmap.get(ts_30d[i - 1]), cmap.get(ts_30d[i])
                if p0 and p1 and p0 > 0 and p1 > 0:
                    cr.append(math.log(p1 / p0))
                    br.append(btc_r[i - 1])
            if len(cr) < 100:
                continue
            so_gio = len(cr) + 1
            m_c = sum(cr) / len(cr)
            m_b = sum(br) / len(br)
            v_b = sum((x - m_b) ** 2 for x in br) / len(br)
            v_c = sum((x - m_c) ** 2 for x in cr) / len(cr)
            cov = sum((cr[j] - m_c) * (br[j] - m_b) for j in range(len(cr))) / len(cr)
            beta = cov / v_b if v_b > 1e-12 else 1.0
            corr = cov / math.sqrt(max(v_b * v_c, 1e-12))
            resid_sd_h = math.sqrt(max(v_c - beta * beta * v_b, 1e-12))
            vol_h = math.sqrt(max(v_c, 1e-12))
            r7 = (gia / cmap[t_7d] - 1.0) if cmap.get(t_7d) else 0.0
            r30 = (gia / cmap[t_30d] - 1.0) if cmap.get(t_30d) else 0.0
            a7 = r7 - beta * btc_ret_7d
            a30 = r30 - beta * btc_ret_30d
        r24 = (gia / cmap[t_24h] - 1.0) if cmap.get(t_24h) else 0.0
        r7_raw = (gia / cmap[t_7d] - 1.0) if cmap.get(t_7d) else 0.0
        r30_raw = (gia / cmap[t_30d] - 1.0) if cmap.get(t_30d) else 0.0
        vol_7d = vol_h * math.sqrt(168.0)
        resid_7d = resid_sd_h * math.sqrt(168.0)
        z_calc = (0.5 * a7 / max(resid_7d, 0.01) + 0.5 * a30 / max(resid_sd_h * math.sqrt(720.0), 0.02)) if sym != 'BTCUSDT' else 0.0
        rs_info = (rs_csv or {}).get(sym) or {}
        rs_score = rs_info.get('score') if rs_info.get('score') is not None else z_calc
        stats[sym] = {
            'symbol': sym, 'gia': gia, 'beta': round(beta, 3), 'corr': round(corr, 3),
            'ret_24h': round(r24 * 100.0, 2), 'ret_7d': round(r7_raw * 100.0, 2), 'ret_30d': round(r30_raw * 100.0, 2),
            'alpha_7d': round(a7 * 100.0, 2), 'alpha_30d': round(a30 * 100.0, 2),
            'vol_7d': round(vol_7d * 100.0, 2), 'resid_7d': round(resid_7d * 100.0, 2),
            'rs_score': round(float(rs_score), 3), 'so_gio': so_gio,
        }
    return stats


_CACHE_FR = {'mtime': None, 'data': None}


def _nap_funding(goc=None):
    """{sym: {gio_ms: ty_le}} tu bang series '<SYM>:funding' (thoi diem lam tron ve dau gio). Cache theo mtime."""
    g = goc or GOC
    c, mt = _db_ro(g)
    if c is None:
        return {}
    if g == GOC and _CACHE_FR['mtime'] == mt and _CACHE_FR['data'] is not None:
        c.close()
        return _CACHE_FR['data']
    t_tu = int(datetime.datetime(2024, 12, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    fr = {}
    try:
        for name, ts, v in c.execute("SELECT name, ts, value FROM series WHERE name LIKE '%:funding' AND ts>=?", (t_tu,)):
            fr.setdefault(name.split(':')[0], {})[int(ts) // 3600000 * 3600000] = float(v)
    except Exception:
        fr = {}
    finally:
        c.close()
    if g == GOC:
        _CACHE_FR['mtime'], _CACHE_FR['data'] = mt, fr
    return fr


def _giu_co_dinh(vi_the, panel, funding, ts, von_dau):
    """Mo phong GIU NGUYEN so luong (khong can lai ty trong) tu ts[0] den ts[-1].
    vi_the: [(sym, huong +1/-1, usd)]. Funding: Long tra / Short nhan khi ty le duong, tinh tai moc gio co funding.
    -> (ds von theo tung moc, tong funding da tra USD)"""
    qty = []
    for sym, h, usd in vi_the:
        p0 = panel[sym][ts[0]]
        if p0 > 0:
            qty.append((sym, h, usd / p0, p0))
    eq = [von_dau]
    fr_cong = 0.0
    for i in range(1, len(ts)):
        t1 = ts[i]
        lai = 0.0
        for sym, h, q, p0 in qty:
            p1 = panel[sym][t1]
            lai += h * q * (p1 - p0)
            r = (funding.get(sym) or {}).get(t1)
            if r:
                fr_cong += h * q * p1 * r
        eq.append(max(0.0, von_dau + lai - fr_cong))
    return eq, fr_cong


def _tong_hop_duong_von(eq, ts, von, btc_map, nhan_ve=160):
    """Lai, Max DD, ty le ngay lai, tuong quan & Sharpe (theo gio), duong cong rut gon de ve."""
    r_ro, r_btc = [], []
    peak, max_dd = eq[0], 0.0
    ngay_thang = tong_ngay = 0
    eq_ngay = eq[0]
    buoc = max(1, len(ts) // nhan_ve)
    btc0 = btc_map[ts[0]]
    curve = []
    for i in range(1, len(ts)):
        r_ro.append((eq[i] - eq[i - 1]) / eq[i - 1] if eq[i - 1] > 0 else 0.0)
        b0, b1 = btc_map[ts[i - 1]], btc_map[ts[i]]
        r_btc.append((b1 - b0) / b0 if b0 > 0 else 0.0)
        peak = max(peak, eq[i])
        if peak > 0:
            max_dd = min(max_dd, (eq[i] - peak) / peak)
        if i % 24 == 0:
            tong_ngay += 1
            ngay_thang += eq[i] > eq_ngay
            eq_ngay = eq[i]
        if i == 1 or i % buoc == 0 or i == len(ts) - 1:
            curve.append({'t': time.strftime('%d/%m/%y', time.localtime(ts[i] / 1000.0)),
                          'ro_pt': round((eq[i] / von - 1.0) * 100.0, 2), 'btc_pt': round((b1 / btc0 - 1.0) * 100.0, 2)})
    n = len(r_ro)
    mr, mb = sum(r_ro) / n, sum(r_btc) / n
    vr = sum((x - mr) ** 2 for x in r_ro) / n
    vb = sum((x - mb) ** 2 for x in r_btc) / n
    cov = sum((r_ro[j] - mr) * (r_btc[j] - mb) for j in range(n)) / n
    return {
        'du': True,
        'tu': time.strftime('%d/%m/%Y', time.localtime(ts[0] / 1000.0)),
        'den': time.strftime('%d/%m/%Y', time.localtime(ts[-1] / 1000.0)),
        'so_gio': len(ts),
        'lai_pt': round((eq[-1] / von - 1.0) * 100.0, 2), 'lai_usd': round(eq[-1] - von, 2),
        'btc_pt': round((btc_map[ts[-1]] / btc0 - 1.0) * 100.0, 2),
        'max_dd_pt': round(max_dd * 100.0, 2),
        'win_ngay_pt': round(ngay_thang / tong_ngay * 100.0, 1) if tong_ngay else 0.0,
        'corr_btc': round(cov / math.sqrt(vr * vb), 3) if vr > 1e-12 and vb > 1e-12 else 0.0,
        'sharpe': round(mr / math.sqrt(vr) * math.sqrt(24.0 * 365.0), 2) if vr > 1e-12 else 0.0,
        'curve': curve,
    }


def _ts_ky(ts_all, ky_bt):
    t25 = int(datetime.datetime(2025, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    t26 = int(datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    if ky_bt == '90d':
        return ts_all[-2160:]
    if ky_bt == '2025':
        return [t for t in ts_all if t25 <= t < t26]
    if ky_bt == '2026':
        return [t for t in ts_all if t >= t26]
    return ts_all[-720:]


def walk_forward(panel, funding=None, che_do='trung_hoa', von=1000.0, don_bay=1.0, so_moi_chan=3, dung_btc_hedge=False,
                 ky_bt='90d', buoc_gio=168):
    """Kiem tra NGOAI MAU: moi `buoc_gio` gio chon lai ro bang de_xuat_ro tren chi so tinh tu du lieu TRUOC moc do,
    giu nguyen so luong den moc sau. Tru phi vao/ra moi lan doi ro + funding. Lai don bay tren von hien tai (lai kep)."""
    funding = funding or {}
    btc_map = panel.get('BTCUSDT') or {}
    ts_all = sorted(btc_map.keys())
    ts_bt = _ts_ky(ts_all, ky_bt)
    if len(ts_bt) < buoc_gio + 2:
        return {'du': False, 'ly_do': 'Giai đoạn quá ngắn để kiểm tra ngoài mẫu'}
    vi_tri = {t: i for i, t in enumerate(ts_all)}
    e0 = max(vi_tri[ts_bt[0]], 720)                 # can >= 30 ngay du lieu truoc moc dau tien
    e_cuoi = vi_tri[ts_bt[-1]]
    if e_cuoi - e0 < buoc_gio:
        return {'du': False, 'ly_do': 'Chưa đủ 30 ngày dữ liệu trước giai đoạn này để chọn rổ ngoài mẫu'}
    von = max(50.0, float(von))
    eq_ds, ts_ds, so_ky, fr_tong, phi_tong, so_ky_long = [von], [ts_all[e0]], 0, 0.0, 0.0, []
    eq = von
    e = e0
    while e < e_cuoi:
        e2 = min(e + buoc_gio, e_cuoi)
        stats = tinh_chi_so(panel, ts_all, e, None)
        ro = de_xuat_ro(stats, che_do=che_do, von=eq, don_bay=don_bay, so_moi_chan=so_moi_chan, dung_btc_hedge=dung_btc_hedge) if eq > 50 else []
        seg = ts_all[e:e2 + 1]
        vt = [(x['symbol'], 1 if x['chieu'] == 'LONG' else -1, x['usd']) for x in ro
              if all(t in panel.get(x['symbol'], {}) for t in (seg[0], seg[-1]))]
        seg = [t for t in seg if all(t in panel[v[0]] for v in vt)] if vt else seg
        if len(seg) < 2:
            e = e2
            continue
        gross = sum(v[2] for v in vt)
        phi = gross * PHI_VAO_RA                    # dong ro cu + mo ro moi (gia dinh doi toan bo)
        eq_seg, fr = _giu_co_dinh(vt, panel, funding, seg, eq - phi) if vt else ([eq] * len(seg), 0.0)
        phi_tong += phi
        fr_tong += fr
        so_ky += 1
        so_ky_long.append(', '.join(('+' if v[1] > 0 else '−') + v[0].replace('USDT', '') for v in vt))
        eq_ds.extend(eq_seg[1:])
        ts_ds.extend(seg[1:])
        eq = eq_seg[-1]
        e = e2
    if len(ts_ds) < 48:
        return {'du': False, 'ly_do': 'Không đủ dữ liệu chung để kiểm tra ngoài mẫu'}
    kq = _tong_hop_duong_von(eq_ds, ts_ds, von, btc_map)
    kq.update(so_ky=so_ky, buoc_ngay=round(buoc_gio / 24.0, 1), phi_pt=round(phi_tong / von * 100.0, 2),
              funding_pt=round(fr_tong / von * 100.0, 2), ro_gan_nhat=so_ky_long[-3:],
              mo_ta='Mỗi %d ngày chọn lại rổ chỉ bằng dữ liệu trước thời điểm đó (không nhìn tương lai), giữ đến kỳ sau; đã trừ phí đổi rổ và funding.' % round(buoc_gio / 24))
    return kq



def _du_bao_btc_vung(goc=None):
    """Doc vung du bao 70% khung 1w cua BTC (neu co) de goi y khoang bien dong."""
    c, _ = _db_ro(goc)
    if c is None:
        return {'tu': -5.0, 'den': 5.0, 'ghi_chu': 'Mặc định -5% đến +5%'}
    try:
        r = c.execute(
            "SELECT price_now, q15, q85 FROM forecasts WHERE symbol='BTCUSDT' AND horizon='1w' ORDER BY created_ts DESC LIMIT 1"
        ).fetchone()
        c.close()
        if r and r[0] and r[1] and r[2] and r[0] > 0:
            tu = round((r[1] / r[0] - 1.0) * 100.0, 1)
            den = round((r[2] / r[0] - 1.0) * 100.0, 1)
            return {'tu': max(-15.0, min(-1.0, tu)), 'den': min(15.0, max(1.0, den)), 'ghi_chu': 'Theo vùng dự báo 70% khung 1 tuần của BTC'}
    except Exception:
        try:
            c.close()
        except Exception:
            pass
    return {'tu': -5.0, 'den': 5.0, 'ghi_chu': 'Mặc định -5% đến +5%'}


def de_xuat_ro(stats, che_do='trung_hoa', von=1000.0, don_bay=1.0, so_moi_chan=3, dung_btc_hedge=False):
    """Tu dong chon nhom Long (RS/Alpha cao) va nhom Short (RS/Alpha thap) va can ty trong theo Beta muc tieu."""
    von = max(50.0, float(von))
    don_bay = max(1.0, min(10.0, float(don_bay)))
    so_moi_chan = max(1, min(6, int(so_moi_chan)))
    tong_gia_tri = von * don_bay

    beta_muc_tieu = {'trung_hoa': 0.0, 'nghieng_long': 0.30, 'nghieng_short': -0.30}.get(che_do, 0.0)

    # Loc altcoin du lich su va co beta hop ly (tranh stablecoin / coin rac beta <= 0.15)
    alts = [v for s, v in stats.items() if s != 'BTCUSDT' and v['beta'] >= 0.25 and v['vol_7d'] > 1.0 and v['so_gio'] >= 300]
    alts.sort(key=lambda x: x['rs_score'], reverse=True)
    if len(alts) < 2:
        return []

    k = min(so_moi_chan, len(alts) // 2)
    longs = alts[:k]
    if dung_btc_hedge and 'BTCUSDT' in stats:
        shorts = [stats['BTCUSDT']]
    else:
        shorts = list(reversed(alts[-k:]))

    def _trong_so_chan(ds):
        # Inverse volatility weighting trong tung chan
        inv = [1.0 / max(x['vol_7d'], 2.0) for x in ds]
        s = sum(inv) or 1.0
        w = [v / s for v in inv]
        b_tb = sum(w[i] * ds[i]['beta'] for i in range(len(ds)))
        return w, b_tb

    wl_sub, b_l = _trong_so_chan(longs)
    ws_sub, b_s = _trong_so_chan(shorts)

    # Giai: W_L + W_S = 1, W_L * b_l - W_S * b_s = beta_muc_tieu
    # => W_L = (beta_muc_tieu + b_s) / (b_l + b_s)
    denom = b_l + b_s
    w_long = (beta_muc_tieu + b_s) / denom if denom > 0.1 else 0.5
    w_long = max(0.20, min(0.80, w_long))
    w_short = 1.0 - w_long

    ro = []
    for i, x in enumerate(longs):
        usd = round(tong_gia_tri * w_long * wl_sub[i], 2)
        ro.append({
            'symbol': x['symbol'],
            'chieu': 'LONG',
            'usd': usd,
            'so_luong': round(usd / x['gia'], 6),
        })
    for i, x in enumerate(shorts):
        usd = round(tong_gia_tri * w_short * ws_sub[i], 2)
        ro.append({
            'symbol': x['symbol'],
            'chieu': 'SHORT',
            'usd': usd,
            'so_luong': round(usd / x['gia'], 6),
        })
    return ro


def can_bang_beta(ro, stats, beta_muc_tieu=0.0):
    """Giu nguyen danh sach coin va tong gia tri danh muc, dieu chinh ty le 2 chan Long/Short sao cho Net Beta dat muc tieu."""
    longs = [x for x in ro if x.get('chieu') == 'LONG' and x.get('symbol') in stats and float(x.get('usd', 0)) > 0]
    shorts = [x for x in ro if x.get('chieu') == 'SHORT' and x.get('symbol') in stats and float(x.get('usd', 0)) > 0]
    if not longs or not shorts:
        return ro
    tot_l = sum(float(x['usd']) for x in longs)
    tot_s = sum(float(x['usd']) for x in shorts)
    tong = tot_l + tot_s
    b_l = sum(float(x['usd']) / tot_l * stats[x['symbol']]['beta'] for x in longs)
    b_s = sum(float(x['usd']) / tot_s * stats[x['symbol']]['beta'] for x in shorts)
    denom = b_l + b_s
    w_l = (beta_muc_tieu + b_s) / denom if denom > 0.1 else 0.5
    w_l = max(0.15, min(0.85, w_l))
    w_s = 1.0 - w_l
    moi = []
    for x in longs:
        usd = round(tong * w_l * (float(x['usd']) / tot_l), 2)
        moi.append({'symbol': x['symbol'], 'chieu': 'LONG', 'usd': usd, 'so_luong': round(usd / stats[x['symbol']]['gia'], 6)})
    for x in shorts:
        usd = round(tong * w_s * (float(x['usd']) / tot_s), 2)
        moi.append({'symbol': x['symbol'], 'chieu': 'SHORT', 'usd': usd, 'so_luong': round(usd / stats[x['symbol']]['gia'], 6)})
    return moi


def mo_phong_va_backtest(ro, panel, stats, von=1000.0, btc_tu=-5.0, btc_den=5.0, ky_bt='30d', funding=None):
    """Tinh:
      1. Tong hop rui ro (Net Beta, Net USD, Long/Short USD, Alpha ky vong 7d).
      2. Duong cong PnL khi BTC chay -15% -> +15% (kem dai +-1 sigma tu bien dong rieng).
      3. Backtest tren du lieu 1h that trong data/btc.sqlite (30d / 90d / 2025 / 2026) so sanh voi giu BTC thuan.
    """
    von = max(50.0, float(von))
    items = []
    tong_long, tong_short = 0.0, 0.0
    for x in (ro or []):
        sym = str(x.get('symbol') or '').strip().upper()
        if sym not in stats:
            continue
        chieu = 'SHORT' if str(x.get('chieu') or '').upper() == 'SHORT' else 'LONG'
        usd = max(0.0, float(x.get('usd') or 0.0))
        if usd <= 0:
            continue
        st = stats[sym]
        if chieu == 'LONG':
            tong_long += usd
        else:
            tong_short += usd
        items.append({
            'symbol': sym, 'chieu': chieu, 'dir': 1.0 if chieu == 'LONG' else -1.0,
            'usd': round(usd, 2), 'so_luong': round(usd / st['gia'], 6),
            'gia': st['gia'], 'beta': st['beta'], 'corr': st['corr'],
            'alpha_7d': st['alpha_7d'], 'alpha_30d': st['alpha_30d'],
            'rs_score': st['rs_score'], 'vol_7d': st['vol_7d'], 'resid_7d': st['resid_7d'],
        })

    tong_gross = tong_long + tong_short
    if not items or tong_gross <= 0:
        return {'loi': 'Rổ chưa có coin hợp lệ'}

    don_bay_thuc = tong_gross / von
    # Net Beta quy theo von goc (von) va theo tong quy mo (gross)
    net_beta_gross = sum(it['dir'] * (it['usd'] / tong_gross) * it['beta'] for it in items)
    net_beta_von = sum(it['dir'] * (it['usd'] / von) * it['beta'] for it in items)
    # Alpha 7 ngay ky vong (co bao thu 50% de tranh overfit lich su)
    alpha_7d_raw = sum(it['dir'] * (it['usd'] / von) * (it['alpha_7d'] / 100.0) for it in items)
    alpha_7d_bao_thu = 0.5 * alpha_7d_raw
    # Bien dong rieng 7 ngay cua ro (gia dinh doc lap giua cac phan du)
    resid_sd_von = math.sqrt(sum(((it['usd'] / von) * (it['resid_7d'] / 100.0)) ** 2 for it in items))
    phi_von = (tong_gross / von) * PHI_VAO_RA

    # 1. Duong cong PnL theo bien dong BTC tu -15% den +15% (1 tuan)
    duong_pnl = []
    for pct in range(-15, 16):
        dbtc = pct / 100.0
        pnl_pt = (alpha_7d_bao_thu + net_beta_von * dbtc - phi_von) * 100.0
        pnl_usd = von * pnl_pt / 100.0
        sd_pt = resid_sd_von * 100.0
        duong_pnl.append({
            'btc_pt': pct,
            'pnl_pt': round(pnl_pt, 2),
            'pnl_usd': round(pnl_usd, 2),
            'lo_pt': round(pnl_pt - sd_pt, 2),
            'hi_pt': round(pnl_pt + sd_pt, 2),
            'trong_khoang': (btc_tu <= pct <= btc_den),
        })

    def _tai_btc(p):
        dbtc = p / 100.0
        pt = (alpha_7d_bao_thu + net_beta_von * dbtc - phi_von) * 100.0
        return {'btc_pt': p, 'pnl_pt': round(pt, 2), 'pnl_usd': round(von * pt / 100.0, 2)}

    # 2. Backtest tren du lieu that 1h: GIU NGUYEN so luong (khong can lai), tru phi vao/ra 1 lan + funding that
    btc_map = panel.get('BTCUSDT') or {}
    ts_all = sorted(btc_map.keys())
    ts_bt = _ts_ky(ts_all, ky_bt)
    ts_chung = [t for t in ts_bt if all(t in (panel.get(it['symbol']) or {}) for it in items)]
    bt_out = {'du': False, 'ly_do': 'Không đủ dữ liệu lịch sử chung cho các coin đã chọn ở giai đoạn này'}
    if len(ts_chung) >= 48:
        vt = [(it['symbol'], it['dir'], it['usd']) for it in items]
        eq, fr = _giu_co_dinh(vt, panel, funding or {}, ts_chung, von * (1.0 - phi_von))
        bt_out = _tong_hop_duong_von(eq, ts_chung, von, btc_map)
        bt_out['funding_pt'] = round(fr / von * 100.0, 2)
        bt_out['co_funding'] = sum(1 for it in items if (funding or {}).get(it['symbol']))
        # Ro duoc chon theo Alpha/RS 7-30 ngay gan nhat -> do tren chinh giai doan do la TRONG MAU (lac quan)
        moc_chon = ts_all[max(0, len(ts_all) - 721)] if ts_all else 0
        bt_out['trong_mau'] = bool(ts_chung and ts_chung[-1] > moc_chon)
        if bt_out['trong_mau']:
            bt_out['canh_bao'] = ('Rổ được chọn dựa trên hiệu suất 7–30 ngày gần nhất, nên kiểm thử trên giai đoạn này là TRONG MẪU '
                                  '– kết quả thường đẹp hơn thực tế. Xem "Kiểm tra ngoài mẫu" để đánh giá trung thực.')

    return {
        'items': items,
        'tong_hop': {
            'von': round(von, 2),
            'tong_long': round(tong_long, 2),
            'tong_short': round(tong_short, 2),
            'tong_gross': round(tong_gross, 2),
            'net_usd': round(tong_long - tong_short, 2),
            'don_bay_thuc': round(don_bay_thuc, 2),
            'net_beta_gross': round(net_beta_gross, 3),
            'net_beta_von': round(net_beta_von, 3),
            'alpha_7d_pt': round(alpha_7d_bao_thu * 100.0, 2),
            'resid_sd_7d_pt': round(resid_sd_von * 100.0, 2),
            'phi_pt': round(phi_von * 100.0, 2),
            'tai_duoi': _tai_btc(btc_tu),
            'tai_giua': _tai_btc(0.0),
            'tai_tren': _tai_btc(btc_den),
            'tai_am15': _tai_btc(-15.0),
            'tai_duong15': _tai_btc(15.0),
            'btc_tu': btc_tu,
            'btc_den': btc_den,
        },
        'duong_pnl': duong_pnl,
        'backtest': bt_out,
    }


def api_khoi_tao(q):
    panel, stats = _nap_du_lieu()
    vung = _du_bao_btc_vung()
    che_do = (q.get('che_do') or 'trung_hoa').strip()
    von = float(q.get('von') or 1000)
    don_bay = float(q.get('don_bay') or 1)
    so_moi_chan = int(q.get('so_moi_chan') or 3)
    dung_btc = str(q.get('dung_btc') or '0') == '1'
    btc_tu = float(q.get('btc_tu') if q.get('btc_tu') not in (None, '') else vung['tu'])
    btc_den = float(q.get('btc_den') if q.get('btc_den') not in (None, '') else vung['den'])
    ky_bt = (q.get('ky_bt') or '30d').strip()

    ro = de_xuat_ro(stats, che_do=che_do, von=von, don_bay=don_bay, so_moi_chan=so_moi_chan, dung_btc_hedge=dung_btc)
    mp = mo_phong_va_backtest(ro, panel, stats, von=von, btc_tu=btc_tu, btc_den=btc_den, ky_bt=ky_bt, funding=_nap_funding())
    ds_coin = sorted(stats.values(), key=lambda x: x['rs_score'], reverse=True)
    return {
        'vung_btc': vung,
        'ds_coin': ds_coin,
        'mo_phong': mp,
    }


def api_ngoai_mau(q):
    """GET /api/mr/ro-long-short?lenh=ngoai_mau&che_do=&von=&don_bay=&so_moi_chan=&dung_btc=&ky_bt="""
    panel, _ = _nap_du_lieu()
    return walk_forward(panel, _nap_funding(), che_do=(q.get('che_do') or 'trung_hoa').strip(), von=float(q.get('von') or 1000),
                        don_bay=float(q.get('don_bay') or 1), so_moi_chan=int(q.get('so_moi_chan') or 3),
                        dung_btc_hedge=str(q.get('dung_btc') or '0') == '1', ky_bt=(q.get('ky_bt') or '90d').strip())


def api_mo_phong(q):
    """GET /api/mr/ro-long-short?lenh=mo_phong&ro=<json>&von=...&btc_tu=...&btc_den=...&ky_bt=...&can_beta=0|1"""
    panel, stats = _nap_du_lieu()
    try:
        ro = json.loads(q.get('ro') or '[]')
    except ValueError:
        raise ValueError('Danh sách rổ coin không hợp lệ')
    von = float(q.get('von') or 1000)
    btc_tu = float(q.get('btc_tu') or -5)
    btc_den = float(q.get('btc_den') or 5)
    ky_bt = (q.get('ky_bt') or '30d').strip()
    if str(q.get('can_beta') or '0') == '1':
        beta_mt = float(q.get('beta_mt') or 0.0)
        ro = can_bang_beta(ro, stats, beta_muc_tieu=beta_mt)
    return mo_phong_va_backtest(ro, panel, stats, von=von, btc_tu=btc_tu, btc_den=btc_den, ky_bt=ky_bt, funding=_nap_funding())


HTML = r'''
<section class="page" id="p-ro-long-short">
  <style>
    .rls-ctrl{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;align-items:end}
    .rls-ok{color:var(--ok)}.rls-er{color:var(--er)}.rls-wa{color:var(--wa)}
    .rls-tag-l{display:inline-block;padding:2px 9px;border-radius:99px;font-size:12px;font-weight:700;background:var(--okbg);color:var(--ok);cursor:pointer;border:1px solid transparent}
    .rls-tag-s{display:inline-block;padding:2px 9px;border-radius:99px;font-size:12px;font-weight:700;background:var(--erbg);color:var(--er);cursor:pointer;border:1px solid transparent}
    .rls-charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:14px;margin-bottom:16px}
    .rls-svgbox{background:var(--bg);border:1px solid var(--bd);border-radius:10px;padding:8px;overflow:hidden}
    .rls-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;margin-top:10px}
    .rls-kpi{background:var(--bg);border:1px solid var(--bd);border-radius:9px;padding:8px 10px}
    .rls-kpi .k{font-size:11px;color:var(--mu)}.rls-kpi .v{font-size:16px;font-weight:700;margin-top:2px}
    .rls-tbl input[type=number]{width:105px;padding:5px 7px;font-size:13px}
  </style>

  <div class="top">
    <div>
      <h1>Rổ coin Long / Short (Trung hòa Beta)</h1>
      <span class="sub">Xây dựng giỏ coin Long mạnh – Short yếu với tỷ trọng tối ưu để hưởng lợi khi BTC biến động trong khoảng mục tiêu</span>
    </div>
    <span class="sp"></span>
    <button class="btn pri sm" onclick="rlsDeXuat()">Đề xuất rổ tối ưu</button>
  </div>

  <div class="wrap">
    <!-- Cau hinh de xuat ro -->
    <div class="card">
      <h2>Thiết lập mục tiêu &amp; tự động đề xuất rổ coin</h2>
      <div class="rls-ctrl">
        <div>
          <label class="f">Chế độ tối ưu</label>
          <select id="rlsCheDo">
            <option value="trung_hoa">Trung hòa BTC (Beta ≈ 0)</option>
            <option value="nghieng_long">Nghiêng Long nhẹ (Beta ≈ +0,30)</option>
            <option value="nghieng_short">Nghiêng Short nhẹ (Beta ≈ -0,30)</option>
          </select>
        </div>
        <div>
          <label class="f">Tổng vốn (USDT)</label>
          <input id="rlsVon" type="number" min="50" step="100" value="1000">
        </div>
        <div>
          <label class="f">Đòn bẩy (1x – 5x)</label>
          <input id="rlsDonBay" type="number" min="1" max="5" step="0.5" value="1">
        </div>
        <div>
          <label class="f">Số coin mỗi chân</label>
          <select id="rlsSoChan">
            <option value="2">2 Long + 2 Short</option>
            <option value="3" selected>3 Long + 3 Short</option>
            <option value="4">4 Long + 4 Short</option>
            <option value="5">5 Long + 5 Short</option>
          </select>
        </div>
        <div>
          <label class="f">BTC biến động từ (%)</label>
          <input id="rlsBtcTu" type="number" min="-15" max="0" step="0.5" value="-5">
        </div>
        <div>
          <label class="f">đến (%)</label>
          <input id="rlsBtcDen" type="number" min="0" max="15" step="0.5" value="5">
        </div>
      </div>
      <div class="row" style="margin-top:12px">
        <label style="display:inline-flex;align-items:center;gap:6px;font-size:13px;cursor:pointer">
          <input id="rlsDungBtc" type="checkbox" style="width:auto"> Dùng chính <b>BTCUSDT</b> làm chân Short hedge
        </label>
        <span class="sp"></span>
        <span class="sm mu" id="rlsGoiYVung"></span>
        <button class="btn pri sm" onclick="rlsDeXuat()">Tạo rổ đề xuất</button>
      </div>
    </div>

    <!-- 4 the tong quan rui ro -->
    <div class="grid g4" style="margin-bottom:16px">
      <div class="stat"><div class="l">Net Beta (theo vốn)</div><div class="n" id="rlsStBeta">—</div><div class="sm mu" id="rlsStBetaSub">0 = trung hòa BTC</div></div>
      <div class="stat"><div class="l">Phân bổ Long / Short</div><div class="n" id="rlsStLS">—</div><div class="sm mu" id="rlsStLSSub">—</div></div>
      <div class="stat"><div class="l">Kỳ vọng 7 ngày trong khoảng</div><div class="n" id="rlsStExp">—</div><div class="sm mu" id="rlsStExpSub">Đã trừ phí 0,12%</div></div>
      <div class="stat"><div class="l">Backtest dữ liệu thật</div><div class="n" id="rlsStBt">—</div><div class="sm mu" id="rlsStBtSub">—</div></div>
    </div>

    <!-- 2 bieu do: Duong cong PnL theo BTC & Backtest thuc te -->
    <div class="rls-charts">
      <div class="card" style="margin-bottom:0">
        <h2>
          <span>Đường cong Lời/Lỗ khi BTC biến động (-15% → +15%)</span>
          <span class="sp"></span>
          <span class="sm mu" id="rlsKhoangTxt"></span>
        </h2>
        <div class="rls-svgbox" id="rlsSvgPnl"><div class="empty">Đang tính đường cong PnL…</div></div>
        <div class="rls-kpis" id="rlsPnlKpis"></div>
      </div>

      <div class="card" style="margin-bottom:0">
        <h2>
          <span>Kiểm thử lùi trên dữ liệu thật (giữ nguyên số lượng · trừ phí 0,12% + funding)</span>
          <span class="sp"></span>
          <div class="seg" id="rlsBtKy">
            <button data-ky="30d" class="on">30 ngày</button>
            <button data-ky="90d">90 ngày</button>
            <button data-ky="2025">2025</button>
            <button data-ky="2026">2026</button>
          </div>
        </h2>
        <div id="rlsBtCanhBao"></div>
        <div class="rls-svgbox" id="rlsSvgBt"><div class="empty">Đang chạy backtest…</div></div>
        <div class="rls-kpis" id="rlsBtKpis"></div>
        <div style="margin-top:14px;border-top:1px dashed var(--bd);padding-top:12px">
          <div class="row"><b>Kiểm tra ngoài mẫu (walk-forward)</b><span class="sp"></span><button class="btn sm pri" id="rlsNmNut" onclick="rlsNgoaiMau()">Chạy kiểm tra</button></div>
          <div class="sm mu" style="margin:4px 0 8px">Mỗi tuần chọn lại rổ theo đúng quy tắc trên, chỉ dùng dữ liệu đã có tại thời điểm đó, rồi đo tuần kế tiếp. Đây là cách đánh giá trung thực hơn kiểm thử ở trên.</div>
          <div id="rlsNm"></div>
        </div>
      </div>
    </div>

    <!-- Bang chi tiet ro coin (tu chinh tay duoc) -->
    <div class="card">
      <h2>
        <span>Danh sách coin &amp; số lượng từng lệnh (tùy chỉnh trực tiếp)</span>
        <span class="sp"></span>
        <button class="btn sm" onclick="rlsCanBeta()">Cân lại Beta = 0</button>
        <button class="btn pri sm" onclick="rlsChayMoPhong(false)">Tính lại mô phỏng</button>
      </h2>
      <div class="row" style="margin-bottom:10px">
        <select id="rlsThemCoin" style="width:190px"></select>
        <select id="rlsThemChieu" style="width:110px">
          <option value="LONG">LONG</option>
          <option value="SHORT">SHORT</option>
        </select>
        <input id="rlsThemUsd" type="number" min="10" step="50" value="200" style="width:120px" placeholder="USD">
        <button class="btn sm" onclick="rlsThem()">+ Thêm vào rổ</button>
        <span class="sm mu">Bấm vào nhãn <b>LONG / SHORT</b> để đổi chiều, sửa ô <b>USD</b> rồi bấm Tính lại.</span>
      </div>
      <div class="tblwrap">
        <table class="rls-tbl">
          <thead>
            <tr>
              <th>Coin</th>
              <th>Trạng thái</th>
              <th>Giá hiện tại</th>
              <th>Phân bổ (USDT)</th>
              <th>Số lượng coin</th>
              <th>Beta 30d</th>
              <th>Alpha 7d</th>
              <th>Điểm RS</th>
              <th>Biến động 7d</th>
              <th></th>
            </tr>
          </thead>
          <tbody id="rlsBang"></tbody>
        </table>
      </div>
      <div class="hint" style="margin-top:10px">
        Lưu ý: Công cụ tính toán định lượng dựa trên dữ liệu lịch sử 30 ngày (Beta, Alpha, tương quan) để tham khảo xây dựng danh mục, <b>không phải khuyến nghị đầu tư</b>. Trong thực tế thị trường biến động cực đoan, tương quan &amp; Beta giữa các coin có thể thay đổi đột ngột; luôn kiểm soát đòn bẩy và phí funding.
      </div>
    </div>
  </div>
</section>
'''

JS = r'''
let rlsDsCoin = [];
let rlsRo = [];
let rlsKyBt = '30d';

function rlsFmtPt(v){
  if(v === null || v === undefined) return '—';
  return (v > 0 ? '+' : '') + Number(v).toFixed(2) + '%';
}

function rlsFmtUsd(v){
  if(v === null || v === undefined) return '—';
  return (v >= 0 ? '+$' : '-$') + Math.abs(Number(v)).toFixed(2);
}

async function rlsTai(){
  if(rlsRo.length){
    rlsChayMoPhong(false);
    return;
  }
  await rlsDeXuat();
}

async function rlsDeXuat(){
  const cd = $('#rlsCheDo').value;
  const von = $('#rlsVon').value || 1000;
  const db = $('#rlsDonBay').value || 1;
  const sc = $('#rlsSoChan').value || 3;
  const btcH = $('#rlsDungBtc').checked ? '1' : '0';
  const tu = $('#rlsBtcTu').value;
  const den = $('#rlsBtcDen').value;
  try{
    const d = await api(`/api/mr/ro-long-short?lenh=khoi_tao&che_do=${encodeURIComponent(cd)}&von=${von}&don_bay=${db}&so_moi_chan=${sc}&dung_btc=${btcH}&btc_tu=${tu}&btc_den=${den}&ky_bt=${encodeURIComponent(rlsKyBt)}`);
    rlsDsCoin = d.ds_coin || [];
    if(d.vung_btc){
      $('#rlsGoiYVung').textContent = `${d.vung_btc.ghi_chu}: ${d.vung_btc.tu}% → +${d.vung_btc.den}%`;
    }
    const sel = $('#rlsThemCoin');
    if(!sel.options.length && rlsDsCoin.length){
      sel.innerHTML = rlsDsCoin.map(c => `<option value="${esc(c.symbol)}">${esc(c.symbol.replace('USDT',''))} · β=${c.beta} · RS=${c.rs_score}</option>`).join('');
    }
    rlsCapNhatGiaoDien(d.mo_phong);
  }catch(e){
    toast('Lỗi tải rổ coin: ' + e.message, 1);
  }
}

async function rlsChayMoPhong(canBeta){
  if(!rlsRo.length){
    toast('Rổ đang trống – hãy thêm coin hoặc bấm Đề xuất rổ tối ưu', 1);
    return;
  }
  const von = $('#rlsVon').value || 1000;
  const tu = $('#rlsBtcTu').value || -5;
  const den = $('#rlsBtcDen').value || 5;
  const betaMt = $('#rlsCheDo').value === 'nghieng_long' ? 0.30 : ($('#rlsCheDo').value === 'nghieng_short' ? -0.30 : 0.0);
  const payload = JSON.stringify(rlsRo.map(x => ({symbol: x.symbol, chieu: x.chieu, usd: Number(x.usd) || 0})));
  try{
    const d = await api(`/api/mr/ro-long-short?lenh=mo_phong&ro=${encodeURIComponent(payload)}&von=${von}&btc_tu=${tu}&btc_den=${den}&ky_bt=${encodeURIComponent(rlsKyBt)}&can_beta=${canBeta ? 1 : 0}&beta_mt=${canBeta ? 0 : betaMt}`);
    rlsCapNhatGiaoDien(d);
    if(canBeta) toast('Đã cân lại tỷ trọng để Net Beta ≈ 0');
  }catch(e){
    toast(e.message, 1);
  }
}

function rlsCanBeta(){ rlsChayMoPhong(true); }

function rlsCapNhatGiaoDien(mp){
  if(!mp || mp.loi){
    toast((mp && mp.loi) || 'Không tính được mô phỏng', 1);
    return;
  }
  rlsRo = mp.items || [];
  const th = mp.tong_hop;
  const bt = mp.backtest || {};

  // 4 the tong quan
  const bEl = $('#rlsStBeta');
  bEl.textContent = (th.net_beta_von >= 0 ? '+' : '') + th.net_beta_von.toFixed(3);
  bEl.className = 'n ' + (Math.abs(th.net_beta_von) <= 0.12 ? 'rls-ok' : 'rls-wa');
  $('#rlsStBetaSub').textContent = Math.abs(th.net_beta_von) <= 0.12 ? 'Trung hòa BTC rất tốt' : (th.net_beta_von > 0 ? 'Đang nghiêng Long theo BTC' : 'Đang nghiêng Short theo BTC');

  $('#rlsStLS').textContent = `$${th.tong_long.toFixed(0)} / $${th.tong_short.toFixed(0)}`;
  $('#rlsStLSSub').textContent = `Tổng quy mô $${th.tong_gross.toFixed(0)} (${th.don_bay_thuc}x vốn) · Net ${rlsFmtUsd(th.net_usd)}`;

  const expEl = $('#rlsStExp');
  expEl.textContent = rlsFmtPt(th.tai_giua.pnl_pt);
  expEl.className = 'n ' + (th.tai_giua.pnl_pt >= 0 ? 'rls-ok' : 'rls-er');
  $('#rlsStExpSub').textContent = `Tại BTC ${th.btc_tu}%: ${rlsFmtPt(th.tai_duoi.pnl_pt)} · BTC +${th.btc_den}%: ${rlsFmtPt(th.tai_tren.pnl_pt)}`;

  const btEl = $('#rlsStBt');
  if(bt.du){
    btEl.textContent = rlsFmtPt(bt.lai_pt);
    btEl.className = 'n ' + (bt.lai_pt >= 0 ? 'rls-ok' : 'rls-er');
    $('#rlsStBtSub').textContent = `${rlsFmtUsd(bt.lai_usd)} (BTC cùng kỳ ${rlsFmtPt(bt.btc_pt)}) · DD ${bt.max_dd_pt}%`;
  }else{
    btEl.textContent = '—';
    btEl.className = 'n';
    $('#rlsStBtSub').textContent = bt.ly_do || 'Chưa đủ dữ liệu';
  }

  $('#rlsKhoangTxt').textContent = `Khoảng mục tiêu BTC: ${th.btc_tu}% → +${th.btc_den}%`;
  rlsVePnlSvg(mp.duong_pnl, th);
  rlsVeBtSvg(bt);
  rlsVeBang();
}

function rlsVePnlSvg(ds, th){
  if(!ds || !ds.length) return;
  const W = 460, H = 195, pL = 44, pR = 14, pT = 16, pB = 24;
  const cw = W - pL - pR, ch = H - pT - pB;
  let lo = 0, hi = 0;
  ds.forEach(d => { lo = Math.min(lo, d.lo_pt, d.pnl_pt); hi = Math.max(hi, d.hi_pt, d.pnl_pt); });
  const pad = Math.max((hi - lo) * 0.12, 1.5);
  lo -= pad; hi += pad;
  const xOf = pct => pL + ((pct + 15) / 30) * cw;
  const yOf = v => pT + (hi - v) / (hi - lo) * ch;

  let s = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:${H}px;display:block" xmlns="http://www.w3.org/2000/svg">`;
  // To sang khoang BTC muc tieu
  const x1 = xOf(th.btc_tu), x2 = xOf(th.btc_den);
  s += `<rect x="${x1.toFixed(1)}" y="${pT}" width="${Math.max(2, x2 - x1).toFixed(1)}" height="${ch}" fill="rgba(31,138,86,0.12)" stroke="#1f8a56" stroke-dasharray="3,2" stroke-width="1"/>`;
  // Duong 0%
  const y0 = yOf(0);
  s += `<line x1="${pL}" y1="${y0.toFixed(1)}" x2="${W - pR}" y2="${y0.toFixed(1)}" stroke="var(--mu)" stroke-dasharray="3,3" stroke-width="1"/>`;
  s += `<text x="${pL - 5}" y="${(y0 + 3.5).toFixed(1)}" text-anchor="end" fill="var(--mu)" font-size="10">0%</text>`;
  s += `<text x="${pL - 5}" y="${pT + 6}" text-anchor="end" fill="var(--mu)" font-size="10">${hi.toFixed(1)}%</text>`;
  s += `<text x="${pL - 5}" y="${pT + ch}" text-anchor="end" fill="var(--mu)" font-size="10">${lo.toFixed(1)}%</text>`;

  // Dai +-1 sigma
  const topPts = ds.map(d => `${xOf(d.btc_pt).toFixed(1)},${yOf(d.hi_pt).toFixed(1)}`).join(' ');
  const botPts = [...ds].reverse().map(d => `${xOf(d.btc_pt).toFixed(1)},${yOf(d.lo_pt).toFixed(1)}`).join(' ');
  s += `<polygon points="${topPts} ${botPts}" fill="rgba(37,99,235,0.12)"/>`;

  // Duong PnL chinh
  const linePts = ds.map(d => `${xOf(d.btc_pt).toFixed(1)},${yOf(d.pnl_pt).toFixed(1)}`).join(' ');
  s += `<polyline points="${linePts}" fill="none" stroke="#2563eb" stroke-width="2.4"/>`;

  // Cac moc truc X
  for(const p of [-15, -10, -5, 0, 5, 10, 15]){
    const x = xOf(p);
    s += `<text x="${x.toFixed(1)}" y="${H - 6}" text-anchor="middle" fill="var(--mu)" font-size="10">${p > 0 ? '+' + p : p}%</text>`;
  }
  s += '</svg>';
  $('#rlsSvgPnl').innerHTML = s;

  $('#rlsPnlKpis').innerHTML = [
    ['BTC ' + th.btc_tu + '%', th.tai_duoi],
    ['BTC đứng yên (0%)', th.tai_giua],
    ['BTC +' + th.btc_den + '%', th.tai_tren],
    ['Sốc BTC -15%', th.tai_am15],
  ].map(([k, v]) => `<div class="rls-kpi"><div class="k">${esc(k)}</div><div class="v ${v.pnl_pt>=0?'rls-ok':'rls-er'}">${rlsFmtPt(v.pnl_pt)}</div><div class="sm mu">${rlsFmtUsd(v.pnl_usd)}</div></div>`).join('');
}

function rlsVeBtSvg(bt){
  $('#rlsBtCanhBao').innerHTML = bt && bt.canh_bao ? `<div class="sm" style="background:var(--wabg);color:var(--wa);border-radius:8px;padding:8px 10px;margin-bottom:8px"><b>⚠ Trong mẫu:</b> ${esc(bt.canh_bao)}</div>` : '';
  if(!bt || !bt.du || !bt.curve || !bt.curve.length){
    $('#rlsSvgBt').innerHTML = `<div class="empty">${esc((bt && bt.ly_do) || 'Không đủ dữ liệu backtest')}</div>`;
    $('#rlsBtKpis').innerHTML = '';
    return;
  }
  const ds = bt.curve;
  const W = 460, H = 195, pL = 44, pR = 14, pT = 18, pB = 24;
  const cw = W - pL - pR, ch = H - pT - pB;
  let lo = 0, hi = 0;
  ds.forEach(d => { lo = Math.min(lo, d.ro_pt, d.btc_pt); hi = Math.max(hi, d.ro_pt, d.btc_pt); });
  const pad = Math.max((hi - lo) * 0.12, 1.5);
  lo -= pad; hi += pad;
  const xOf = i => pL + (i / Math.max(1, ds.length - 1)) * cw;
  const yOf = v => pT + (hi - v) / (hi - lo) * ch;

  let s = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:${H}px;display:block" xmlns="http://www.w3.org/2000/svg">`;
  const y0 = yOf(0);
  s += `<line x1="${pL}" y1="${y0.toFixed(1)}" x2="${W - pR}" y2="${y0.toFixed(1)}" stroke="var(--mu)" stroke-dasharray="3,3" stroke-width="1"/>`;
  s += `<text x="${pL - 5}" y="${(y0 + 3.5).toFixed(1)}" text-anchor="end" fill="var(--mu)" font-size="10">0%</text>`;
  s += `<text x="${pL - 5}" y="${pT + 6}" text-anchor="end" fill="var(--mu)" font-size="10">${hi.toFixed(1)}%</text>`;
  s += `<text x="${pL - 5}" y="${pT + ch}" text-anchor="end" fill="var(--mu)" font-size="10">${lo.toFixed(1)}%</text>`;

  // Duong BTC (xam net dut)
  const btcPts = ds.map((d, i) => `${xOf(i).toFixed(1)},${yOf(d.btc_pt).toFixed(1)}`).join(' ');
  s += `<polyline points="${btcPts}" fill="none" stroke="var(--mu)" stroke-dasharray="4,3" stroke-width="1.5"/>`;

  // Duong Ro Long/Short
  const roCol = bt.lai_pt >= 0 ? '#1f8a56' : '#c0392b';
  const roPts = ds.map((d, i) => `${xOf(i).toFixed(1)},${yOf(d.ro_pt).toFixed(1)}`).join(' ');
  s += `<polyline points="${roPts}" fill="none" stroke="${roCol}" stroke-width="2.4"/>`;

  // Chu thich goc tren
  s += `<text x="${pL + 4}" y="12" fill="${roCol}" font-size="10" font-weight="700">━ Rổ Long/Short (${rlsFmtPt(bt.lai_pt)})</text>`;
  s += `<text x="${pL + 175}" y="12" fill="var(--mu)" font-size="10">┄ Giữ BTC thuần (${rlsFmtPt(bt.btc_pt)})</text>`;
  s += `<text x="${pL}" y="${H - 6}" fill="var(--mu)" font-size="10">${esc(bt.tu)}</text>`;
  s += `<text x="${W - pR}" y="${H - 6}" text-anchor="end" fill="var(--mu)" font-size="10">${esc(bt.den)}</text>`;
  s += '</svg>';
  $('#rlsSvgBt').innerHTML = s;

  $('#rlsBtKpis').innerHTML = `
    <div class="rls-kpi"><div class="k">Lãi/Lỗ rổ (${esc(bt.tu)}–${esc(bt.den)})</div><div class="v ${bt.lai_pt>=0?'rls-ok':'rls-er'}">${rlsFmtPt(bt.lai_pt)}</div><div class="sm mu">${rlsFmtUsd(bt.lai_usd)}</div></div>
    <div class="rls-kpi"><div class="k">Sụt giảm tối đa (Max DD)</div><div class="v rls-er">${bt.max_dd_pt}%</div><div class="sm mu">Ngày lãi: ${bt.win_ngay_pt}%</div></div>
    <div class="rls-kpi"><div class="k">Tương quan thực với BTC</div><div class="v ${Math.abs(bt.corr_btc)<=0.25?'rls-ok':'rls-wa'}">${bt.corr_btc}</div><div class="sm mu">Gần 0 = ít phụ thuộc BTC</div></div>
    <div class="rls-kpi"><div class="k">Sharpe (năm hóa)</div><div class="v ${bt.sharpe>=1?'rls-ok':''}">${bt.sharpe}</div><div class="sm mu">${bt.so_gio} giờ đo thật</div></div>
    <div class="rls-kpi"><div class="k">Funding đã trả</div><div class="v ${bt.funding_pt>0?'rls-er':'rls-ok'}">${bt.funding_pt==null?'—':rlsFmtPt(bt.funding_pt)}</div><div class="sm mu">âm = được nhận · có dữ liệu ${bt.co_funding??0}/${rlsRo.length} coin</div></div>
  `;
}

function rlsVeDuongNho(curve){
  const W = 460, H = 160, pL = 40, pR = 10, pT = 12, pB = 20, cw = W - pL - pR, ch = H - pT - pB;
  let lo = 0, hi = 0;
  curve.forEach(d => { lo = Math.min(lo, d.ro_pt, d.btc_pt); hi = Math.max(hi, d.ro_pt, d.btc_pt); });
  const pad = Math.max((hi - lo) * 0.1, 1); lo -= pad; hi += pad;
  const x = i => pL + i / Math.max(1, curve.length - 1) * cw, y = v => pT + (hi - v) / (hi - lo) * ch;
  const ln = k => curve.map((d, i) => x(i).toFixed(1) + ',' + y(d[k]).toFixed(1)).join(' ');
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:${H}px;display:block"><line x1="${pL}" x2="${W-pR}" y1="${y(0)}" y2="${y(0)}" stroke="var(--mu)" stroke-dasharray="3,3"/>`+
    `<text x="${pL-4}" y="${y(0)+3}" text-anchor="end" font-size="10" fill="var(--mu)">0%</text><text x="${pL-4}" y="${pT+6}" text-anchor="end" font-size="10" fill="var(--mu)">${hi.toFixed(0)}%</text><text x="${pL-4}" y="${pT+ch}" text-anchor="end" font-size="10" fill="var(--mu)">${lo.toFixed(0)}%</text>`+
    `<polyline points="${ln('btc_pt')}" fill="none" stroke="var(--mu)" stroke-dasharray="4,3" stroke-width="1.4"/><polyline points="${ln('ro_pt')}" fill="none" stroke="#7c3aed" stroke-width="2.2"/>`+
    `<text x="${W-pR}" y="${H-5}" text-anchor="end" font-size="10" fill="var(--mu)">${esc(curve[0].t)} → ${esc(curve[curve.length-1].t)} · tím = chiến lược · xám = BTC</text></svg>`;
}
async function rlsNgoaiMau(){
  const nut = $('#rlsNmNut'); nut.disabled = true;
  $('#rlsNm').innerHTML = '<div class="mu sm">Đang chạy (có thể mất vài giây)…</div>';
  const q = `che_do=${encodeURIComponent($('#rlsCheDo').value)}&von=${$('#rlsVon').value||1000}&don_bay=${$('#rlsDonBay').value||1}&so_moi_chan=${$('#rlsSoChan').value||3}&dung_btc=${$('#rlsDungBtc').checked?1:0}&ky_bt=${encodeURIComponent(rlsKyBt)}`;
  try{
    const w = await api('/api/mr/ro-long-short?lenh=ngoai_mau&' + q);
    if(!w.du){ $('#rlsNm').innerHTML = `<div class="empty">${esc(w.ly_do || 'Không đủ dữ liệu')}</div>`; }
    else{
      $('#rlsNm').innerHTML = `<div class="rls-svgbox">${rlsVeDuongNho(w.curve)}</div><div class="rls-kpis">
        <div class="rls-kpi"><div class="k">Chiến lược (${esc(w.tu)}–${esc(w.den)})</div><div class="v ${w.lai_pt>=0?'rls-ok':'rls-er'}">${rlsFmtPt(w.lai_pt)}</div><div class="sm mu">BTC cùng kỳ ${rlsFmtPt(w.btc_pt)}</div></div>
        <div class="rls-kpi"><div class="k">Sụt giảm tối đa</div><div class="v rls-er">${w.max_dd_pt}%</div><div class="sm mu">Sharpe ${w.sharpe} · tương quan BTC ${w.corr_btc}</div></div>
        <div class="rls-kpi"><div class="k">Số lần đổi rổ</div><div class="v">${w.so_ky}</div><div class="sm mu">mỗi ${w.buoc_ngay} ngày · phí ${w.phi_pt}%</div></div>
        <div class="rls-kpi"><div class="k">Funding đã trả</div><div class="v ${w.funding_pt>0?'rls-er':'rls-ok'}">${rlsFmtPt(w.funding_pt)}</div><div class="sm mu">âm = được nhận</div></div>
      </div><div class="sm mu" style="margin-top:6px">${esc(w.mo_ta)}${w.ro_gan_nhat && w.ro_gan_nhat.length ? ' Rổ các kỳ gần nhất: ' + w.ro_gan_nhat.map(esc).join(' | ') : ''}</div>`;
    }
  }catch(e){ $('#rlsNm').innerHTML = `<div class="empty" style="color:var(--er)">${esc(e.message)}</div>`; }
  nut.disabled = false;
}

function rlsVeBang(){
  $('#rlsBang').innerHTML = rlsRo.map((x, idx) => `<tr>
    <td><b>${esc(x.symbol.replace('USDT',''))}</b><span class="sm mu">/USDT</span></td>
    <td><span class="${x.chieu==='LONG'?'rls-tag-l':'rls-tag-s'}" title="Bấm để đổi LONG ↔ SHORT" onclick="rlsDoiChieu(${idx})">${x.chieu}</span></td>
    <td>${x.gia >= 100 ? x.gia.toFixed(2) : (x.gia >= 1 ? x.gia.toFixed(4) : x.gia.toFixed(6))}</td>
    <td><input type="number" min="10" step="10" value="${x.usd}" onchange="rlsSuaUsd(${idx}, this.value)"></td>
    <td><b>${x.so_luong}</b></td>
    <td>${x.beta}</td>
    <td class="${x.alpha_7d>=0?'rls-ok':'rls-er'}">${rlsFmtPt(x.alpha_7d)}</td>
    <td><b>${x.rs_score}</b></td>
    <td>${x.vol_7d}%</td>
    <td><button class="btn ghost sm" style="color:var(--er)" onclick="rlsXoa(${idx})">✕</button></td>
  </tr>`).join('');
}

function rlsDoiChieu(idx){
  rlsRo[idx].chieu = rlsRo[idx].chieu === 'LONG' ? 'SHORT' : 'LONG';
  rlsChayMoPhong(false);
}
function rlsSuaUsd(idx, val){
  rlsRo[idx].usd = Math.max(10, Number(val) || 10);
  rlsChayMoPhong(false);
}
function rlsXoa(idx){
  rlsRo.splice(idx, 1);
  if(rlsRo.length) rlsChayMoPhong(false);
  else rlsVeBang();
}
function rlsThem(){
  const sym = $('#rlsThemCoin').value;
  if(!sym) return;
  const chieu = $('#rlsThemChieu').value;
  const usd = Math.max(10, Number($('#rlsThemUsd').value) || 200);
  const cu = rlsRo.find(x => x.symbol === sym);
  if(cu){ cu.chieu = chieu; cu.usd = usd; }
  else rlsRo.push({symbol: sym, chieu, usd});
  rlsChayMoPhong(false);
}

$('#rlsBtKy').addEventListener('click', e => {
  const b = e.target.closest('button[data-ky]');
  if(!b) return;
  rlsKyBt = b.dataset.ky;
  $$('#rlsBtKy button').forEach(x => x.classList.toggle('on', x === b));
  $('#rlsNm').innerHTML = '';
  rlsChayMoPhong(false);
});
'''

TRANG = dict(
    ma='ro-long-short',
    ten='Rổ Long / Short',
    icon=ICON,
    thu_tu=14,
    html=HTML,
    js=JS,
    khi_mo='rlsTai()',
    get={'khoi_tao': api_khoi_tao, 'mo_phong': api_mo_phong, 'ngoai_mau': api_ngoai_mau},
)
