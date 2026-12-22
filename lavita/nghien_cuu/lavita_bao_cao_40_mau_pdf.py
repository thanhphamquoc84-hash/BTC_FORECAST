# -*- coding: utf-8 -*-
r"""
LAVITA - KIEM THU TOAN DIEN 40 MAU HINH NEN NHAT & XUAT BAO CAO CHUYEN KHAO 200 TRANG PDF (A4)
Du lieu that 100% tu data\nen_ngan.sqlite (5m, 15m) va data\btc.sqlite (1h):
  - Phan I   (Trang 1-8)    : Bia, Muc luc, Phuong phap luan, Xep hang 40 mau (5m/15m/1h), Bieu do tong quan, So sanh 2 nua lich su.
  - Phan II  (Trang 9-168)  : Ho so kiem thu chuyen sau 40 mau hinh nen x 4 trang/mau = 160 trang:
      + Trang A: Minh hoa nen chuan, cong thuc, bang 3 khung x 4 moc giu (2/4/8/16 nen), 2 nua lich su.
      + Trang B: Duong cong von tich luy (Equity Curve truoc & sau phi) 3 khung + Phan phoi loi nhuan (Histogram).
      + Trang C: Hieu suat theo tung nam (2019-2026), 4 phien (A/Au/My/Dem), vi tri day/dinh, so sanh Vao ngay vs Cho xac nhan.
      + Trang D: Kiem chung da coin (BTC, ETH, SOL, BNB, XRP khung 15m) + 2 bieu do nen that (1 ca Thang & 1 ca Thua dien hinh) + Khuyen nghi.
  - Phan III (Trang 169-188): Ho so Da Coin chi tiet (5 coin x 4 trang = 20 trang: BTC, ETH, SOL, BNB, XRP).
  - Phan IV  (Trang 189-200): Ma tran Ket hop Bo loc (EMA50, RSI, Volume, Day/Dinh) & Cam nang Thuc chien (12 trang).
TONG CONG: DUNG 200 TRANG A4!
Xuat file: reports\bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf (tu dong hien trong Kho tai PDF tren Web App).
"""
import json
import math
import os
import sqlite3
import sys
import time
from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
import numpy as np

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if GOC not in sys.path:
    sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

import mau_hinh_nen as MH  # noqa: E402

# Cau hinh font tieng Viet & style sach dep
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Segoe UI', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

A4 = (8.27, 11.69)
NAVY = '#13233a'
RED = '#b6342a'
GREEN = '#1f8a56'
ER = '#c0392b'
BLUE = '#2563eb'
GOLD = '#d97706'
GRAY = '#64748b'
LIGHT = '#f1f5f9'
BORDER = '#cbd5e1'

VN_TZ = timezone(timedelta(hours=7))
PHI = MH.PHI  # 0.0012 (0.12% khu hoi)
GIU_LIST = (2, 4, 8, 16)
COINS_5 = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT']
KHUNG_BTC = [('5m', 'nen_ngan.sqlite'), ('15m', 'nen_ngan.sqlite'), ('1h', 'btc.sqlite')]
OUT_PDF = os.path.join(GOC, 'reports', 'bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf')

# Minh hoa nen chuan (cx, yh, yl, yo, yc, dir) tren he toa do 0..100 (y=0 tren, y=100 duoi)
SVG_SPEC = {
    'doji':             [(50, 18, 82, 50, 50, 0)],
    'doji_chuon_chuon': [(50, 24, 84, 26, 26, 1)],
    'doji_bia_mo':      [(50, 16, 76, 74, 74, -1)],
    'doji_chan_dai':    [(50, 10, 90, 50, 50, 0)],
    'con_xoay':         [(50, 16, 84, 44, 56, 0)],
    'marubozu_tang':    [(50, 16, 84, 82, 18, 1)],
    'marubozu_giam':    [(50, 16, 84, 18, 82, -1)],
    'bua':              [(50, 24, 86, 38, 26, 1)],
    'nguoi_treo_co':    [(50, 24, 86, 26, 38, -1)],
    'bua_nguoc':        [(50, 14, 76, 74, 62, 1)],
    'sao_bang':         [(50, 14, 76, 62, 74, -1)],
    'rau_duoi':         [(50, 26, 86, 42, 30, 1)],
    'rau_tren':         [(50, 14, 74, 58, 70, -1)],
    'nhan_chim_tang':   [(36, 34, 70, 40, 64, -1), (64, 18, 82, 74, 22, 1)],
    'nhan_chim_giam':   [(36, 30, 66, 60, 36, 1), (64, 18, 82, 26, 78, -1)],
    'harami_tang':      [(36, 16, 84, 20, 80, -1), (64, 38, 62, 56, 44, 1)],
    'harami_giam':      [(36, 16, 84, 80, 20, 1), (64, 38, 62, 44, 56, -1)],
    'xuyen_tang':       [(36, 16, 82, 22, 78, -1), (64, 34, 86, 82, 42, 1)],
    'may_den':          [(36, 18, 84, 78, 22, 1), (64, 14, 66, 18, 58, -1)],
    'day_nhip':         [(36, 22, 82, 28, 74, -1), (64, 28, 82, 74, 34, 1)],
    'dinh_nhip':        [(36, 18, 78, 72, 26, 1), (64, 18, 72, 26, 66, -1)],
    'sao_mai':          [(24, 18, 72, 22, 66, -1), (50, 66, 86, 74, 78, 0), (76, 26, 76, 70, 32, 1)],
    'sao_hom':          [(24, 28, 82, 78, 34, 1), (50, 14, 34, 26, 22, 0), (76, 24, 74, 30, 68, -1)],
    'ba_linh_trang':    [(24, 54, 84, 80, 58, 1), (50, 36, 68, 64, 40, 1), (76, 16, 48, 44, 20, 1)],
    'ba_qua_den':       [(24, 16, 46, 20, 42, -1), (50, 32, 64, 36, 60, -1), (76, 52, 84, 56, 80, -1)],
    'ba_trong_tang':    [(24, 20, 82, 26, 78, -1), (50, 42, 66, 62, 48, 1), (76, 16, 52, 48, 20, 1)],
    'ba_trong_giam':    [(24, 18, 80, 74, 22, 1), (50, 34, 58, 38, 52, -1), (76, 48, 84, 52, 80, -1)],
    'inside_bar':       [(36, 14, 86, 24, 76, -1), (64, 32, 68, 58, 42, 0)],
    'outside_tang':     [(36, 34, 68, 42, 60, -1), (64, 14, 86, 76, 18, 1)],
    'outside_giam':     [(36, 32, 66, 58, 40, 1), (64, 14, 86, 24, 82, -1)],
    'duong_sat_tang':   [(36, 18, 82, 22, 78, -1), (64, 18, 82, 78, 22, 1)],
    'duong_sat_giam':   [(36, 18, 82, 78, 22, 1), (64, 18, 82, 22, 78, -1)],
    'fakey_tang':       [(24, 20, 76, 26, 70, -1), (50, 36, 64, 44, 56, 0), (76, 22, 90, 62, 28, 1)],
    'fakey_giam':       [(24, 24, 80, 74, 30, 1), (50, 36, 64, 56, 44, 0), (76, 10, 78, 38, 72, -1)],
    'ba_ngoai_tang':    [(24, 38, 72, 44, 66, -1), (50, 26, 80, 72, 30, 1), (76, 14, 42, 36, 18, 1)],
    'ba_ngoai_giam':    [(24, 28, 62, 56, 34, 1), (50, 20, 74, 28, 70, -1), (76, 58, 86, 64, 82, -1)],
    'sao_mai_doji':     [(24, 18, 70, 22, 64, -1), (50, 64, 88, 76, 76, 0), (76, 24, 74, 68, 30, 1)],
    'sao_hom_doji':     [(24, 30, 82, 78, 36, 1), (50, 12, 36, 24, 24, 0), (76, 26, 76, 32, 70, -1)],
    'ba_nhip_tang':     [(14, 24, 84, 80, 28, 1), (32, 34, 54, 38, 48, -1), (50, 44, 64, 48, 58, -1), (68, 52, 72, 56, 66, -1), (86, 12, 72, 66, 16, 1)],
    'ba_nhip_giam':     [(14, 16, 76, 20, 72, -1), (32, 46, 66, 62, 52, 1), (50, 36, 56, 52, 42, 1), (68, 28, 48, 44, 34, 1), (86, 28, 88, 34, 84, -1)],
}


# ==============================================================================
# 1. DOC DU LIEU & TINH CHI BAO / QUET 40 MAU
# ==============================================================================
def doc_nen_db(db_name, khung, sym='BTCUSDT', max_rows=None):
    p = os.path.join(GOC, 'data', db_name)
    if not os.path.isfile(p):
        return []
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
    try:
        if max_rows:
            r = c.execute(
                'SELECT open_time, open, high, low, close, volume FROM klines '
                'WHERE symbol=? AND interval=? ORDER BY open_time DESC LIMIT ?',
                (sym, khung, max_rows),
            ).fetchall()
            r.reverse()
        else:
            r = c.execute(
                'SELECT open_time, open, high, low, close, volume FROM klines '
                'WHERE symbol=? AND interval=? ORDER BY open_time',
                (sym, khung),
            ).fetchall()
    finally:
        c.close()
    return [dict(t=int(a[0]), o=float(a[1]), h=float(a[2]), l=float(a[3]), c=float(a[4]), v=float(a[5])) for a in r]


def _ema_np(x, n):
    out = np.empty_like(x, dtype=float)
    if not len(x):
        return out
    k = 2.0 / (n + 1.0)
    out[0] = x[0]
    for i in range(1, len(x)):
        out[i] = x[i] * k + out[i - 1] * (1.0 - k)
    return out


def _rsi_np(c, n=14):
    m = len(c)
    out = np.full(m, 50.0)
    if m < n + 2:
        return out
    d = np.diff(c)
    up = np.maximum(d, 0.0)
    dn = np.maximum(-d, 0.0)
    au = up[:n].mean()
    ad = dn[:n].mean()
    out[n] = 100.0 if ad <= 1e-12 else 100.0 - 100.0 / (1.0 + au / ad)
    for i in range(n, len(d)):
        au = (au * (n - 1) + up[i]) / n
        ad = (ad * (n - 1) + dn[i]) / n
        out[i + 1] = 100.0 if ad <= 1e-12 else 100.0 - 100.0 / (1.0 + au / ad)
    return out


def quet_su_kien(nen, keep_samples=False):
    """Quet toan bo 40 mau hinh tren chuoi nen (khong nhin truoc).
    Tra dict ma -> dict(r2, r4, r8, r16, t, yr, phien, vi_tri, xac_nhan, ema50_ok, rsi, vol_x, idx, ...)"""
    n = len(nen)
    if n < 60:
        return {}
    atr = MH._atr_ds(nen)
    c_arr = np.array([x['c'] for x in nen], dtype=float)
    o_arr = np.array([x['o'] for x in nen], dtype=float)
    h_arr = np.array([x['h'] for x in nen], dtype=float)
    l_arr = np.array([x['l'] for x in nen], dtype=float)
    v_arr = np.array([x['v'] for x in nen], dtype=float)
    t_arr = np.array([x['t'] for x in nen], dtype=np.int64)

    e50 = _ema_np(c_arr, 50)
    rsi = _rsi_np(c_arr, 14)
    # Vol TB20 bang cumsum
    vc = np.r_[0.0, np.cumsum(v_arr)]
    vtb20 = np.ones(n)
    if n > 20:
        vtb20[20:] = np.maximum((vc[20:n] - vc[:n - 20]) / 20.0, 1e-9)

    # Khoi tao bucket cho 40 mau
    raw = {ma: {'idx': [], 't': [], 'r2': [], 'r4': [], 'r8': [], 'r16': [],
                'yr': [], 'phien': [], 'vi': [], 'xn': [], 'ema': [], 'rsi': [], 'volx': []}
           for ma in MH.MAU}

    max_g = max(GIU_LIST)
    for i in range(50, n - max_g - 1):
        ds = MH.mau_tai(nen, i, atr)
        if not ds:
            continue
        vao = o_arr[i + 1]
        if vao <= 0:
            continue
        ts_i = int(t_arr[i])
        dt_vn = datetime.fromtimestamp(ts_i / 1000.0, tz=VN_TZ)
        yr = dt_vn.year
        h_utc = (ts_i // 3600000) % 24
        ph = 0 if h_utc < 7 else (1 if h_utc < 13 else (2 if h_utc < 21 else 3))

        r2_raw = c_arr[i + 2] / vao - 1.0
        r4_raw = c_arr[i + 4] / vao - 1.0
        r8_raw = c_arr[i + 8] / vao - 1.0
        r16_raw = c_arr[i + 16] / vao - 1.0

        lo24 = float(l_arr[i - 24:i].min())
        hi24 = float(h_arr[i - 24:i].max())
        ai = atr[i - 1]
        vx = float(v_arr[i] / vtb20[i]) if vtb20[i] > 0 else 1.0
        rs_i = float(rsi[i])

        for ma in ds:
            huong = MH.MAU[ma][2]
            so_nen = MH.MAU[ma][3]
            sign = huong if huong != 0 else 1  # mau trung tinh do theo chieu tang lam moc + bien do tuyet doi
            b = raw[ma]
            b['idx'].append(i)
            b['t'].append(ts_i)
            b['r2'].append(sign * r2_raw)
            b['r4'].append(sign * r4_raw)
            b['r8'].append(sign * r8_raw)
            b['r16'].append(sign * r16_raw)
            b['yr'].append(yr)
            b['phien'].append(ph)
            # Vi tri: -1 sat day, +1 sat dinh, 0 giua
            dau = max(0, i - so_nen + 1)
            lo_m = float(l_arr[dau:i + 1].min())
            hi_m = float(h_arr[dau:i + 1].max())
            vi = -1 if lo_m <= lo24 + 0.5 * ai else (1 if hi_m >= hi24 - 0.5 * ai else 0)
            b['vi'].append(vi)
            # Xac nhan nen i+1 dong dung huong
            if huong > 0:
                xn = 1 if c_arr[i + 1] > c_arr[i] else (-1 if c_arr[i + 1] < lo_m else 0)
            elif huong < 0:
                xn = 1 if c_arr[i + 1] < c_arr[i] else (-1 if c_arr[i + 1] > hi_m else 0)
            else:
                xn = 0
            b['xn'].append(xn)
            b['ema'].append(1 if (sign > 0 and c_arr[i] > e50[i]) or (sign < 0 and c_arr[i] < e50[i]) else 0)
            b['rsi'].append(rs_i)
            b['volx'].append(vx)

    # Chuyen sang numpy array cho tinh toan sieu nhanh
    out = {}
    for ma, b in raw.items():
        d = {k: np.array(v) for k, v in b.items()}
        out[ma] = d
    return out


def thong_ke_arr(r, phi=PHI):
    n = len(r)
    if n == 0:
        return dict(n=0, dung=0.0, thang_sau=0.0, tb_truoc=0.0, tb_sau=0.0, tong_sau=0.0, pf=0.0, med=0.0, std=0.0)
    sau = r - phi
    pos = sau[sau > 0].sum()
    neg = -sau[sau < 0].sum()
    pf = float(pos / neg) if neg > 1e-12 else (9.99 if pos > 0 else 0.0)
    return dict(
        n=int(n),
        dung=float((r > 0).mean() * 100.0),
        thang_sau=float((sau > 0).mean() * 100.0),
        tb_truoc=float(r.mean() * 100.0),
        tb_sau=float(sau.mean() * 100.0),
        tong_sau=float(sau.sum() * 100.0),
        pf=min(pf, 9.99),
        med=float(np.median(sau) * 100.0),
        std=float(sau.std() * 100.0),
    )


def danh_gia_ngan(tk, huong):
    if huong == 0:
        return 'Trung tính (do dự)'
    if tk['n'] < 30:
        return 'Ít mẫu (<30)'
    if tk['tb_sau'] > 0.02:
        return 'Có lợi thế sau phí'
    if tk['tb_sau'] > 0:
        return 'Dương nhẹ sau phí'
    if tk['tb_truoc'] > 0.03:
        return 'Dương trước phí, lỗ phí'
    return 'Không có lợi thế'


def fmt_pt(v, dec=2):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return '—'
    s = ('%+.*f%%' % (dec, v)).replace('.', ',').replace('-', '−')
    return s


# ==============================================================================
# 2. TIEN ICH VE TRANG A4 CHUYEN NGHIEP
# ==============================================================================
def new_page(title='', subtitle='', page_num=1, total_pages=200, section=''):
    fig = plt.figure(figsize=A4, dpi=110)
    fig.patch.set_facecolor('white')
    # Header bar
    axh = fig.add_axes([0.0, 0.945, 1.0, 0.055])
    axh.set_axis_off()
    axh.add_patch(Rectangle((0, 0), 1, 1, facecolor=NAVY, transform=axh.transAxes))
    axh.text(0.04, 0.58, title, color='white', fontsize=11.5, fontweight='bold', va='center', transform=axh.transAxes)
    if subtitle:
        axh.text(0.04, 0.22, subtitle, color='#cbd5e1', fontsize=8.0, va='center', transform=axh.transAxes)
    if section:
        axh.text(0.96, 0.52, section, color='#93c5fd', fontsize=8.2, fontweight='bold', ha='right', va='center', transform=axh.transAxes)
    # Footer
    axf = fig.add_axes([0.0, 0.0, 1.0, 0.035])
    axf.set_axis_off()
    axf.plot([0.04, 0.96], [0.85, 0.85], color=BORDER, lw=0.7, transform=axf.transAxes)
    axf.text(0.04, 0.35, 'LAVITA / BTC_FORECAST · Báo cáo Kiểm thử 40 Mẫu hình Nến Nhật (2019–2026) · Số liệu tham khảo, không phải khuyến nghị đầu tư',
             color=GRAY, fontsize=7.0, va='center', transform=axf.transAxes)
    axf.text(0.96, 0.35, 'Trang %d / %d' % (page_num, total_pages), color=NAVY, fontsize=7.8, fontweight='bold', ha='right', va='center', transform=axf.transAxes)
    return fig


def draw_pattern_diagram(ax, ma):
    ax.set_xlim(0, 100)
    ax.set_ylim(100, 0)
    ax.set_facecolor('#f8fafc')
    for sp in ax.spines.values():
        sp.set_color(BORDER)
        sp.set_linewidth(0.8)
    ax.set_xticks([])
    ax.set_yticks([])
    specs = SVG_SPEC.get(ma, [(50, 20, 80, 45, 55, 0)])
    w = 16 if len(specs) == 1 else (14 if len(specs) == 2 else (12 if len(specs) == 3 else 9))
    for cx, yh, yl, yo, yc, d in specs:
        col = GREEN if d > 0 else (ER if d < 0 else GRAY)
        ax.plot([cx, cx], [yh, yl], color=col, lw=2.2, solid_capstyle='round')
        top = min(yo, yc)
        h = max(2.5, abs(yc - yo))
        ax.add_patch(Rectangle((cx - w / 2.0, top), w, h, facecolor=col, edgecolor=col, lw=0.8))


def draw_table(ax, headers, rows, col_widths=None, font_size=7.6, highlight_col=None):
    ax.set_axis_off()
    tbl = ax.table(
        cellText=rows,
        colLabels=headers,
        colWidths=col_widths,
        loc='center',
        cellLoc='center',
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(font_size)
    tbl.scale(1.0, 1.38)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor('#e2e8f0')
        cell.set_linewidth(0.5)
        if r == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color='white', fontweight='bold')
        else:
            cell.set_facecolor('#f8fafc' if r % 2 == 0 else 'white')
            if c == 0:
                cell.set_text_props(ha='left', fontweight='bold', color=NAVY)
            if highlight_col is not None and c == highlight_col:
                txt = cell.get_text().get_text()
                if txt.startswith('+'):
                    cell.set_text_props(color=GREEN, fontweight='bold')
                elif txt.startswith('−') or txt.startswith('-'):
                    cell.set_text_props(color=ER, fontweight='bold')
    return tbl


def draw_real_candles(ax, nen, center_i, so_nen, giu, huong, title_txt):
    a = max(0, center_i - so_nen - 7)
    b = min(len(nen) - 1, center_i + giu + 5)
    sub = nen[a:b + 1]
    if not sub:
        ax.set_axis_off()
        ax.text(0.5, 0.5, 'Chưa có mẫu ví dụ', ha='center', va='center', color=GRAY)
        return
    xs = np.arange(len(sub))
    lo = min(x['l'] for x in sub)
    hi = max(x['h'] for x in sub)
    pad = max((hi - lo) * 0.12, 1e-6)
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-0.8, len(sub) - 0.2)
    ax.set_facecolor('#fafbfc')
    ax.grid(axis='y', color='#e2e8f0', lw=0.6)

    # To sang cum nen mau
    m_start = (center_i - so_nen + 1) - a
    m_end = center_i - a
    ax.axvspan(m_start - 0.45, m_end + 0.45, color='#fef08a', alpha=0.55, zorder=1)
    # Diem vao (center_i + 1) va diem ra (center_i + giu)
    i_vao = (center_i + 1) - a
    i_ra = (center_i + giu) - a
    if 0 <= i_vao < len(sub):
        ax.axvline(i_vao, color=BLUE, ls='--', lw=1.0, alpha=0.8)
    if 0 <= i_ra < len(sub):
        ax.axvline(i_ra, color=GOLD, ls='--', lw=1.0, alpha=0.8)

    for j, x in enumerate(sub):
        up = x['c'] >= x['o']
        col = GREEN if up else ER
        ax.plot([j, j], [x['l'], x['h']], color=col, lw=1.1, zorder=2)
        bot = min(x['o'], x['c'])
        h = max(abs(x['c'] - x['o']), (hi - lo) * 0.004)
        ax.add_patch(Rectangle((j - 0.32, bot), 0.64, h, facecolor=col, edgecolor=col, lw=0.5, zorder=3))
    ax.set_title(title_txt, fontsize=8.5, fontweight='bold', color=NAVY, pad=4)
    ax.tick_params(axis='both', labelsize=6.8)
    ax.set_xticks([])


# ==============================================================================
# 3. CHAY KIEM THU & XUAT DUNG 200 TRANG PDF
# ==============================================================================
def tao_bao_cao_200_trang():
    t0 = time.time()
    print('[1/4] Doc du lieu nen that tu SQLite (BTC 5m/15m/1h + 4 Altcoin 15m)...')
    btc_nen = {}
    btc_ev = {}
    for kf, db in KHUNG_BTC:
        nen = doc_nen_db(db, kf, 'BTCUSDT')
        btc_nen[kf] = nen
        btc_ev[kf] = quet_su_kien(nen)
        print('  BTC %s: %d nen' % (kf, len(nen)))

    coin_ev = {'BTCUSDT': btc_ev['15m']}
    coin_len = {'BTCUSDT': len(btc_nen['15m'])}
    for sym in COINS_5[1:]:
        nen_c = doc_nen_db('nen_ngan.sqlite', '15m', sym, max_rows=70000)  # ~2 nam gan nhat (70k nen 15m)
        coin_ev[sym] = quet_su_kien(nen_c)
        coin_len[sym] = len(nen_c)
        print('  %s 15m: %d nen' % (sym, len(nen_c)))

    ds_ma = list(MH.MAU.keys())
    assert len(ds_ma) == 40, 'Ky vong 40 mau hinh nen, hien co %d' % len(ds_ma)

    # Bang tom tat BTC (giu 4 nen) de xep hang
    tong_hop = []
    for ma in ds_ma:
        ten, en, huong, so_nen, y_nghia, can_xh = MH.MAU[ma]
        t5 = thong_ke_arr(btc_ev['5m'][ma]['r4'])
        t15 = thong_ke_arr(btc_ev['15m'][ma]['r4'])
        t1h = thong_ke_arr(btc_ev['1h'][ma]['r4'])
        tong_hop.append(dict(ma=ma, ten=ten, en=en, huong=huong, so_nen=so_nen, t5=t5, t15=t15, t1h=t1h))

    os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)
    tmp_pdf = OUT_PDF + '.tmp'
    page_no = 0
    TOTAL = 200

    print('[2/4] Bat dau render 200 trang A4 PDF -> %s ...' % OUT_PDF)
    with PdfPages(tmp_pdf) as pdf:
        # ======================== PHAN I: TRANG 1 - 8 ========================
        # TRANG 1: BIA CHUYEN KHAO
        page_no += 1
        fig = plt.figure(figsize=A4, dpi=110)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0), 1, 1, facecolor=NAVY))
        ax.add_patch(Rectangle((0, 0), 0.035, 1, facecolor=RED))
        ax.add_patch(Rectangle((0.08, 0.72), 0.18, 0.008, facecolor=RED))
        ax.text(0.08, 0.80, 'LAVITA QUANTITATIVE RESEARCH · BTC_FORECAST', color='#93c5fd', fontsize=11, fontweight='bold')
        ax.text(0.08, 0.65, 'BÁO CÁO KIỂM THỬ THỐNG KÊ\n40 MẪU HÌNH NẾN NHẬT', color='white', fontsize=26, fontweight='bold', linespacing=1.25)
        ax.text(0.08, 0.54, 'Đánh giá thực nghiệm trên dữ liệu nến thật 2019–2026\nĐa khung thời gian (5m · 15m · 1h) · Đa coin (BTC, ETH, SOL, BNB, XRP)\nKiểm định sau phí giao dịch 0,12% & Ma trận bộ lọc kỹ thuật',
                color='#cbd5e1', fontsize=11.5, linespacing=1.55)
        # Hop thong so bia
        ax.add_patch(Rectangle((0.08, 0.22), 0.84, 0.24, facecolor='#1c3150', edgecolor='#334155', lw=1.2))
        info_lines = [
            ('Số mẫu hình kiểm thử:', '40 mẫu hình nến (1 nến, 2 nến, 3 nến, 5 nến — Đảo chiều, Tiếp diễn & Price Action)'),
            ('Dữ liệu BTC thực nghiệm:', '5m: %s nến · 15m: %s nến · 1h: %s nến' % (
                f"{len(btc_nen['5m']):,}", f"{len(btc_nen['15m']):,}", f"{len(btc_nen['1h']):,}")),
            ('Kiểm chứng đa coin (15m):', 'BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT'),
            ('Chi phí & chuẩn đo:', 'Phí + trượt giá 0,12% khứ hồi · 4 mốc giữ (2, 4, 8, 16 nến) · Không nhìn trước'),
            ('Quy mô báo cáo:', '200 trang A4 · Ngày xuất: %s' % datetime.now(VN_TZ).strftime('%d/%m/%Y %H:%M')),
        ]
        for idx_l, (k, v) in enumerate(info_lines):
            yy = 0.415 - idx_l * 0.042
            ax.text(0.105, yy, k, color='#93c5fd', fontsize=9.2, fontweight='bold')
            ax.text(0.35, yy, v, color='white', fontsize=9.0)
        ax.text(0.08, 0.08, 'TUYÊN BỐ MIỄN TRỪ: Toàn bộ số liệu trong báo cáo được đo tự động trên dữ liệu giá lịch sử.\nKết quả quá khứ không đảm bảo lợi nhuận tương lai. Đây là tài liệu nghiên cứu, không phải khuyến nghị đầu tư.',
                color='#94a3b8', fontsize=8.3, linespacing=1.5)
        pdf.savefig(fig)
        plt.close(fig)

        # TRANG 2 - 3: MUC LUC 40 MAU HINH
        for p_idx in range(2):
            page_no += 1
            fig = new_page('MỤC LỤC BÁO CÁO (%d/2)' % (p_idx + 1), 'Danh mục đầy đủ 4 phần & 40 hồ sơ kiểm thử mẫu hình nến', page_no, TOTAL, 'PHẦN I · TỔNG QUAN')
            ax = fig.add_axes([0.05, 0.06, 0.90, 0.86])
            ax.set_axis_off()
            y = 0.97
            if p_idx == 0:
                ax.text(0.0, y, 'PHẦN I. TỔNG QUAN & PHƯƠNG PHÁP LUẬN', fontsize=10.5, fontweight='bold', color=NAVY)
                y -= 0.028
                for ten_m, tr_m in [
                    ('1. Phương pháp kiểm định chống nhìn trước & quy tắc đo', 'Trang 4'),
                    ('2. Bảng xếp hạng tổng hợp 40 mẫu hình trên BTC (5m · 15m · 1h)', 'Trang 5–6'),
                    ('3. Biểu đồ so sánh Top mẫu hiệu quả nhất & kém nhất', 'Trang 7'),
                    ('4. Kiểm chứng độ bền vững 2 nửa lịch sử & 5 coin lớn', 'Trang 8'),
                ]:
                    ax.text(0.02, y, ten_m, fontsize=8.8, color='#1e293b')
                    ax.text(0.98, y, tr_m, fontsize=8.8, fontweight='bold', color=BLUE, ha='right')
                    y -= 0.024
                y -= 0.015
                ax.text(0.0, y, 'PHẦN II. HỒ SƠ KIỂM THỬ 40 MẪU HÌNH NẾN (MẪU 01 – 20)', fontsize=10.5, fontweight='bold', color=NAVY)
                y -= 0.030
                slice_m = ds_ma[:20]
                offset_m = 0
            else:
                ax.text(0.0, y, 'PHẦN II (TIẾP). HỒ SƠ KIỂM THỬ 40 MẪU HÌNH NẾN (MẪU 21 – 40)', fontsize=10.5, fontweight='bold', color=NAVY)
                y -= 0.030
                slice_m = ds_ma[20:]
                offset_m = 20

            for k_i, ma in enumerate(slice_m):
                stt = offset_m + k_i + 1
                ten, en, huong, so_nen, _, _ = MH.MAU[ma]
                tr_bd = 9 + (stt - 1) * 4
                tr_kt = tr_bd + 3
                ic = '▲' if huong > 0 else ('▼' if huong < 0 else '◆')
                col = GREEN if huong > 0 else (ER if huong < 0 else GRAY)
                ax.text(0.01, y, '%02d. %s %s (%s · %d nến)' % (stt, ic, ten, en, so_nen), fontsize=8.6, color=col if huong else '#334155', fontweight='bold' if stt % 5 == 1 else 'normal')
                ax.text(0.98, y, 'Trang %d–%d' % (tr_bd, tr_kt), fontsize=8.4, color=NAVY, ha='right')
                ax.plot([0.01, 0.98], [y - 0.008, y - 0.008], color='#f1f5f9', lw=0.6)
                y -= 0.031

            if p_idx == 1:
                y -= 0.018
                ax.text(0.0, y, 'PHẦN III. KIỂM CHỨNG ĐA COIN (BTC · ETH · SOL · BNB · XRP)', fontsize=10.5, fontweight='bold', color=NAVY)
                y -= 0.028
                for c_idx, sym in enumerate(COINS_5):
                    ax.text(0.02, y, '%d. Hồ sơ chi tiết %s (khung 15m)' % (c_idx + 1, sym), fontsize=8.6, color='#1e293b')
                    ax.text(0.98, y, 'Trang %d–%d' % (169 + c_idx * 4, 172 + c_idx * 4), fontsize=8.5, fontweight='bold', color=BLUE, ha='right')
                    y -= 0.025
                y -= 0.015
                ax.text(0.0, y, 'PHẦN IV. MA TRẬN BỘ LỌC KỸ THUẬT & CẨM NANG THỰC CHIẾN', fontsize=10.5, fontweight='bold', color=NAVY)
                y -= 0.028
                ax.text(0.02, y, 'Kết hợp EMA50, RSI(14), Volume > 1,5x, Vị trí đáy/đỉnh & Khuyến nghị cuối', fontsize=8.6, color='#1e293b')
                ax.text(0.98, y, 'Trang 189–200', fontsize=8.5, fontweight='bold', color=BLUE, ha='right')
            pdf.savefig(fig)
            plt.close(fig)

        # TRANG 4: PHUONG PHAP LUAN
        page_no += 1
        fig = new_page('PHƯƠNG PHÁP KIỂM ĐỊNH KHOA HỌC & QUY TẮC ĐO', 'Đảm bảo chống nhìn trước tương lai (Look-ahead free) và phản ánh đúng chi phí thật', page_no, TOTAL, 'PHẦN I · TỔNG QUAN')
        ax = fig.add_axes([0.06, 0.07, 0.88, 0.84])
        ax.set_axis_off()
        blocks = [
            ('1. Nguyên tắc chống nhìn trước tương lai (Strict No Look-Ahead)',
             '• Mọi mẫu hình chỉ được xác nhận sau khi cây nến cuối cùng (nến i) ĐÓNG CỬA hoàn toàn.\n'
             '• ATR(14), EMA(50), RSI(14), xu hướng 5 nến trước và vùng đáy/đỉnh 24 nến đều chỉ dùng dữ liệu từ nến i trở về trước.\n'
             '• Điểm vào lệnh mô phỏng là giá MỞ CỬA của cây nến kế tiếp (nến i+1) — loại bỏ hoàn toàn ảo giác khớp ở giá đóng nến tín hiệu.'),
            ('2. Chi phí giao dịch thực tế & 4 mốc nắm giữ',
             '• Chi phí khứ hồi áp dụng: 0,12% / lệnh (gồm ~0,05% phí taker mỗi chiều + ~0,01% trượt giá mỗi chiều).\n'
             '• Mỗi tín hiệu được đo đồng thời ở 4 mốc giữ: 2 nến, 4 nến (mốc chuẩn), 8 nến và 16 nến để kiểm tra độ trễ và độ bền động lượng.\n'
             '• Với mẫu trung tính (Doji, Con xoay, Inside Bar), lợi nhuận được đo theo chiều tăng để làm mốc tham chiếu độ biến động.'),
            ('3. Kiểm định độ bền vững (Out-of-Sample & Đa tài sản)',
             '• Tách lịch sử thành 2 giai đoạn độc lập: Giai đoạn 1 (2019–2023) và Giai đoạn 2 (2024–2026) để phát hiện mẫu hình bị thoái hóa.\n'
             '• Kiểm chứng chéo trên 5 đồng coin vốn hóa lớn nhất khung 15 phút: BTCUSDT, ETHUSDT, SOLUSDT, BNBUSDT, XRPUSDT.\n'
             '• Đánh giá công tâm: Một mẫu hình chỉ được xếp "Có lợi thế sau phí" khi có đủ mẫu (≥ 30 lệnh) và lợi nhuận TB sau phí > +0,02%/lệnh.'),
            ('4. Các tiêu chí phân rã chuyên sâu cho từng mẫu hình',
             '• Theo 4 phiên giao dịch (giờ VN): Á (07–14h), Âu (14–20h), Mỹ (20–04h), Đêm (04–07h).\n'
             '• Theo vị trí cấu trúc: Sát đáy 24 nến, Giữa vùng, Sát đỉnh 24 nến.\n'
             '• So sánh Vào ngay sau khi đóng mẫu vs Chờ nến sau xác nhận (đóng vượt giá đóng nến mẫu theo đúng hướng).'),
        ]
        yy = 0.96
        for hd, bd in blocks:
            ax.add_patch(Rectangle((0, yy - 0.19), 1, 0.195, facecolor='#f8fafc', edgecolor=BORDER, lw=0.8))
            ax.text(0.02, yy - 0.025, hd, fontsize=10, fontweight='bold', color=NAVY, va='top')
            ax.text(0.02, yy - 0.062, bd, fontsize=8.6, color='#334155', va='top', linespacing=1.55)
            yy -= 0.225
        pdf.savefig(fig)
        plt.close(fig)

        # TRANG 5 - 6: BANG XEP HANG TONG HOP 40 MAU (BTC 5m, 15m, 1h - GIU 4 NEN)
        th_sorted = sorted(tong_hop, key=lambda x: x['t1h']['tb_sau'], reverse=True)
        for p_idx in range(2):
            page_no += 1
            sub = th_sorted[p_idx * 20:(p_idx + 1) * 20]
            fig = new_page('BẢNG XẾP HẠNG 40 MẪU HÌNH NẾN TRÊN BTC (%d/2)' % (p_idx + 1),
                           'Sắp xếp theo lợi nhuận TB sau phí (khung 1h, giữ 4 nến, phí 0,12%)', page_no, TOTAL, 'PHẦN I · TỔNG QUAN')
            ax = fig.add_axes([0.03, 0.06, 0.94, 0.86])
            headers = ['# · Mẫu hình', 'Hướng', '5m: Lần', '5m: Sau phí', '15m: Lần', '15m: Sau phí', '1h: Lần', '1h: Đúng', '1h: Sau phí', 'Đánh giá (1h)']
            rows = []
            for k_i, x in enumerate(sub):
                rk = p_idx * 20 + k_i + 1
                h_txt = 'Tăng ▲' if x['huong'] > 0 else ('Giảm ▼' if x['huong'] < 0 else 'Do dự')
                rows.append([
                    '%02d. %s' % (rk, x['ten']),
                    h_txt,
                    str(x['t5']['n']), fmt_pt(x['t5']['tb_sau'], 3),
                    str(x['t15']['n']), fmt_pt(x['t15']['tb_sau'], 3),
                    str(x['t1h']['n']), '%.0f%%' % x['t1h']['dung'], fmt_pt(x['t1h']['tb_sau'], 3),
                    danh_gia_ngan(x['t1h'], x['huong']),
                ])
            draw_table(ax, headers, rows, col_widths=[0.20, 0.07, 0.06, 0.09, 0.06, 0.09, 0.06, 0.06, 0.09, 0.16], font_size=6.8, highlight_col=8)
            pdf.savefig(fig)
            plt.close(fig)

        # TRANG 7: BIEU DO TONG QUAN TOP 12 VS BOTTOM 12 + HEATMAP
        page_no += 1
        fig = new_page('BIỂU ĐỒ SO SÁNH HIỆU QUẢ 40 MẪU HÌNH TRÊN BTC', 'Top 12 mẫu hiệu quả cao nhất vs 12 mẫu kém nhất (khung 1h, giữ 4 nến, sau phí)', page_no, TOTAL, 'PHẦN I · TỔNG QUAN')
        co_huong = [x for x in th_sorted if x['huong'] != 0]
        top12 = co_huong[:12][::-1]
        bot12 = co_huong[-12:]
        ax1 = fig.add_axes([0.26, 0.53, 0.68, 0.36])
        vals_t = [x['t1h']['tb_sau'] for x in top12]
        ax1.barh([x['ten'] for x in top12], vals_t, color=[GREEN if v > 0 else GOLD for v in vals_t], height=0.68)
        ax1.axvline(0, color=NAVY, lw=0.8)
        ax1.set_title('Top 12 mẫu hình có lợi nhuận TB sau phí cao nhất (BTC 1h)', fontsize=9.5, fontweight='bold', color=NAVY)
        ax1.set_xlabel('Lợi nhuận TB / lệnh sau phí (%)', fontsize=8)
        ax1.tick_params(labelsize=7.5)
        ax1.grid(axis='x', color='#e2e8f0', lw=0.6)

        ax2 = fig.add_axes([0.26, 0.09, 0.68, 0.36])
        vals_b = [x['t1h']['tb_sau'] for x in bot12]
        ax2.barh([x['ten'] for x in bot12], vals_b, color=ER, height=0.68)
        ax2.axvline(0, color=NAVY, lw=0.8)
        ax2.set_title('12 mẫu hình có lợi nhuận TB sau phí thấp nhất (Bẫy thị trường · BTC 1h)', fontsize=9.5, fontweight='bold', color=ER)
        ax2.set_xlabel('Lợi nhuận TB / lệnh sau phí (%)', fontsize=8)
        ax2.tick_params(labelsize=7.5)
        ax2.grid(axis='x', color='#e2e8f0', lw=0.6)
        pdf.savefig(fig)
        plt.close(fig)

        # TRANG 8: SO SANH DA COIN & DO BEN VUNG 2 NUA LICH SU
        page_no += 1
        fig = new_page('ĐỘ BỀN VỮNG QUA 2 NỬA LỊCH SỬ & SO SÁNH 5 COIN LỚN', 'Đối chiếu hiệu quả 2019–2023 vs 2024–2026 trên BTC 1h và trung bình 5 coin khung 15m', page_no, TOTAL, 'PHẦN I · TỔNG QUAN')
        # Scatter 2019-2023 vs 2024-2026
        ax1 = fig.add_axes([0.08, 0.54, 0.86, 0.35])
        xs_s, ys_s, lbs_s = [], [], []
        for x in co_huong:
            ev = btc_ev['1h'][x['ma']]
            m1 = ev['yr'] < 2024
            m2 = ev['yr'] >= 2024
            if m1.sum() >= 10 and m2.sum() >= 5:
                v1 = float((ev['r4'][m1] - PHI).mean() * 100.0)
                v2 = float((ev['r4'][m2] - PHI).mean() * 100.0)
                xs_s.append(v1)
                ys_s.append(v2)
                lbs_s.append(x['ten'])
        ax1.axhline(0, color=GRAY, lw=0.8, ls='--')
        ax1.axvline(0, color=GRAY, lw=0.8, ls='--')
        ax1.scatter(xs_s, ys_s, c=[GREEN if (a > 0 and b > 0) else (ER if (a < 0 and b < 0) else GOLD) for a, b in zip(xs_s, ys_s)], s=42, alpha=0.85)
        for a, b, lb in zip(xs_s, ys_s, lbs_s):
            if a > 0.02 or b > 0.05 or a < -0.25:
                ax1.annotate(lb, (a, b), fontsize=6.5, xytext=(4, 2), textcoords='offset points', color=NAVY)
        ax1.set_title('Tính ổn định của 40 mẫu hình: Lãi sau phí 2019–2023 (trục X) vs 2024–2026 (trục Y)', fontsize=9.2, fontweight='bold', color=NAVY)
        ax1.set_xlabel('TB sau phí 2019–2023 (%)', fontsize=8)
        ax1.set_ylabel('TB sau phí 2024–2026 (%)', fontsize=8)
        ax1.grid(color='#e2e8f0', lw=0.5)

        # Bang Top 10 mau tot nhat tren trung binh 5 coin (15m)
        ax2 = fig.add_axes([0.04, 0.07, 0.92, 0.40])
        rows5 = []
        for x in co_huong:
            vals = [thong_ke_arr(coin_ev[s][x['ma']]['r4'])['tb_sau'] for s in COINS_5]
            ns = [thong_ke_arr(coin_ev[s][x['ma']]['r4'])['n'] for s in COINS_5]
            tb5 = float(np.mean(vals))
            rows5.append((tb5, x['ten'], sum(ns), vals))
        rows5.sort(key=lambda z: -z[0])
        tbl_rows = [[r[1], str(r[2])] + [fmt_pt(v, 2) for v in r[3]] + [fmt_pt(r[0], 2)] for r in rows5[:12]]
        draw_table(ax2, ['Top 12 mẫu (15m · 5 coin)', 'Tổng lệnh', 'BTC', 'ETH', 'SOL', 'BNB', 'XRP', 'TB 5 coin'],
                   tbl_rows, col_widths=[0.24, 0.09, 0.11, 0.11, 0.11, 0.11, 0.11, 0.12], font_size=7.2, highlight_col=7)
        pdf.savefig(fig)
        plt.close(fig)

        # ======================== PHAN II: 40 MAU x 4 TRANG = 160 TRANG (TRANG 9 - 168) ========================
        print('[3/4] Render 160 trang Ho so chi tiet cho tung mau hinh (40 mau x 4 trang)...')
        for idx_m, ma in enumerate(ds_ma):
            stt = idx_m + 1
            ten, en, huong, so_nen, y_nghia, can_xh = MH.MAU[ma]
            huong_str = 'TĂNG ▲' if huong > 0 else ('GIẢM ▼' if huong < 0 else 'TRUNG TÍNH ◆')
            ev5, ev15, ev1h = btc_ev['5m'][ma], btc_ev['15m'][ma], btc_ev['1h'][ma]
            t1h4 = thong_ke_arr(ev1h['r4'])
            sec_lbl = 'PHẦN II · MẪU %02d/40' % stt

            # --- TRANG A: HO SO KY THUAT + MINH HOA + BANG 3 KHUNG x 4 MOC GIU ---
            page_no += 1
            fig = new_page('MẪU %02d: %s (%s)' % (stt, ten.upper(), en),
                           'Hướng: %s · Cấu tạo: %d nến · Bối cảnh yêu cầu: %s' % (huong_str, so_nen, 'sau nhịp ' + can_xh if can_xh else 'mọi xu hướng'),
                           page_no, TOTAL, sec_lbl)
            ax_d = fig.add_axes([0.05, 0.72, 0.22, 0.19])
            draw_pattern_diagram(ax_d, ma)

            ax_tx = fig.add_axes([0.29, 0.72, 0.66, 0.19])
            ax_tx.set_axis_off()
            ax_tx.add_patch(Rectangle((0, 0), 1, 1, facecolor='#f8fafc', edgecolor=BORDER, lw=0.8))
            ax_tx.text(0.03, 0.88, 'Ý nghĩa hành động giá:', fontsize=8.8, fontweight='bold', color=NAVY, va='top')
            ax_tx.text(0.03, 0.70, y_nghia, fontsize=8.4, color='#334155', va='top', wrap=True)
            ax_tx.text(0.03, 0.42, 'Đánh giá nhanh (BTC 1h · giữ 4 nến):', fontsize=8.6, fontweight='bold', color=NAVY, va='top')
            dg_txt = '%s — %d lần | Đúng hướng: %.1f%% | TB sau phí: %s | Profit Factor: %.2f' % (
                danh_gia_ngan(t1h4, huong), t1h4['n'], t1h4['dung'], fmt_pt(t1h4['tb_sau'], 3), t1h4['pf'])
            ax_tx.text(0.03, 0.24, dg_txt, fontsize=8.3, fontweight='bold', color=GREEN if t1h4['tb_sau'] > 0 else ER, va='top')

            # Bang 3 khung x 4 moc giu (12 dong)
            ax_t1 = fig.add_axes([0.04, 0.30, 0.92, 0.39])
            rows_a = []
            for kf_lbl, evk in [('5m', ev5), ('15m', ev15), ('1h', ev1h)]:
                for g in GIU_LIST:
                    tk = thong_ke_arr(evk['r%d' % g])
                    rows_a.append([
                        'BTC %s · giữ %d nến' % (kf_lbl, g),
                        str(tk['n']),
                        '%.1f%%' % tk['dung'],
                        '%.1f%%' % tk['thang_sau'],
                        fmt_pt(tk['tb_truoc'], 3),
                        fmt_pt(tk['tb_sau'], 3),
                        fmt_pt(tk['tong_sau'], 1),
                        '%.2f' % tk['pf'],
                    ])
            draw_table(ax_t1, ['Khung & Mốc giữ', 'Số lần', 'Đúng hướng', 'Thắng sau phí', 'TB trước phí', 'TB sau phí', 'Tổng cộng dồn', 'PF'],
                       rows_a, col_widths=[0.22, 0.08, 0.11, 0.12, 0.12, 0.12, 0.14, 0.09], font_size=7.1, highlight_col=5)

            # Bang kiem dinh 2 nua lich su (2019-2023 vs 2024-2026)
            ax_t2 = fig.add_axes([0.04, 0.07, 0.92, 0.20])
            rows_2n = []
            for kf_lbl, evk in [('BTC 5m', ev5), ('BTC 15m', ev15), ('BTC 1h', ev1h)]:
                m1 = evk['yr'] < 2024
                m2 = evk['yr'] >= 2024
                tk1 = thong_ke_arr(evk['r4'][m1])
                tk2 = thong_ke_arr(evk['r4'][m2])
                cung_dau = 'Cùng dương ✓' if (tk1['tb_sau'] > 0 and tk2['tb_sau'] > 0) else ('Cùng âm ✗' if (tk1['tb_sau'] < 0 and tk2['tb_sau'] < 0) else 'Đổi chiều')
                rows_2n.append([
                    kf_lbl + ' (giữ 4 nến)',
                    '%d · %s' % (tk1['n'], fmt_pt(tk1['tb_sau'], 3)),
                    '%.1f%%' % tk1['dung'],
                    '%d · %s' % (tk2['n'], fmt_pt(tk2['tb_sau'], 3)),
                    '%.1f%%' % tk2['dung'],
                    cung_dau,
                ])
            draw_table(ax_t2, ['Kiểm định 2 nửa lịch sử', '2019–2023 (lần · sau phí)', 'Đúng 19–23', '2024–2026 (lần · sau phí)', 'Đúng 24–26', 'Độ bền'],
                       rows_2n, col_widths=[0.19, 0.21, 0.11, 0.21, 0.11, 0.17], font_size=7.3)
            pdf.savefig(fig)
            plt.close(fig)

            # --- TRANG B: EQUITY CURVE 3 KHUNG + HISTOGRAM PHAN PHOI ---
            page_no += 1
            fig = new_page('MẪU %02d: %s — ĐƯỜNG CONG VỐN & PHÂN PHỐI LỢI NHUẬN' % (stt, ten.upper()),
                           'Lợi nhuận cộng dồn trước phí (nét đứt) vs sau phí 0,12% (nét liền) khi giữ 4 nến trên BTC',
                           page_no, TOTAL, sec_lbl)
            for idx_k, (kf_lbl, evk) in enumerate([('BTC 5m', ev5), ('BTC 15m', ev15), ('BTC 1h', ev1h)]):
                axk = fig.add_axes([0.08, 0.69 - idx_k * 0.22, 0.86, 0.17])
                r = evk['r4']
                if len(r):
                    eq_tr = np.cumsum(r * 100.0)
                    eq_sau = np.cumsum((r - PHI) * 100.0)
                    x_ax = np.arange(1, len(r) + 1)
                    axk.plot(x_ax, eq_tr, color=BLUE, ls='--', lw=1.0, alpha=0.75, label='Trước phí (%s)' % fmt_pt(eq_tr[-1], 1))
                    axk.plot(x_ax, eq_sau, color=GREEN if eq_sau[-1] >= 0 else ER, lw=1.5, label='Sau phí 0,12%% (%s)' % fmt_pt(eq_sau[-1], 1))
                    axk.axhline(0, color=GRAY, lw=0.6)
                    axk.legend(loc='upper left', fontsize=7.2, frameon=True)
                else:
                    axk.text(0.5, 0.5, 'Chưa đủ mẫu', ha='center', va='center', color=GRAY, transform=axk.transAxes)
                axk.set_title('%s · %d lệnh' % (kf_lbl, len(r)), fontsize=8.6, fontweight='bold', color=NAVY, pad=3)
                axk.grid(color='#e2e8f0', lw=0.5)
                axk.tick_params(labelsize=7.0)

            # Histogram phan phoi loi nhuan khung 1h (hoac 15m neu 1h it)
            axh = fig.add_axes([0.08, 0.07, 0.86, 0.15])
            r_hist = (ev1h['r4'] if len(ev1h['r4']) >= 20 else ev15['r4']) - PHI
            if len(r_hist) >= 5:
                vals_h = np.clip(r_hist * 100.0, -5.0, 5.0)
                axh.hist(vals_h, bins=28, color=BLUE, alpha=0.65, edgecolor='white', lw=0.4)
                axh.axvline(0, color=ER, lw=1.0, ls='--')
                axh.axvline(float(vals_h.mean()), color=GREEN, lw=1.2)
                axh.set_title('Phân phối lợi nhuận sau phí từng lệnh (cắt biên ±5%% · TB = %s)' % fmt_pt(float(r_hist.mean() * 100.0), 3),
                              fontsize=8.5, fontweight='bold', color=NAVY, pad=3)
            else:
                axh.text(0.5, 0.5, 'Ít mẫu (<5 lệnh)', ha='center', va='center', color=GRAY, transform=axh.transAxes)
            axh.tick_params(labelsize=7.0)
            axh.grid(axis='y', color='#e2e8f0', lw=0.5)
            pdf.savefig(fig)
            plt.close(fig)

            # --- TRANG C: THEO NAM + PHIEN + VI TRI + VAO NGAY VS XAC NHAN ---
            page_no += 1
            fig = new_page('MẪU %02d: %s — PHÂN TÍCH THEO NĂM, PHIÊN & XÁC NHẬN' % (stt, ten.upper()),
                           'Đo trên BTC khung 15m (mẫu lớn) và 1h để thấy rõ điều kiện thị trường thuận lợi nhất',
                           page_no, TOTAL, sec_lbl)
            ev_ref = ev15 if len(ev15['r4']) >= 50 else ev1h
            ref_lbl = 'BTC 15m' if ev_ref is ev15 else 'BTC 1h'

            # Bieu do theo nam
            ax_y = fig.add_axes([0.08, 0.65, 0.86, 0.25])
            yrs = sorted(set(int(y) for y in ev_ref['yr'])) if len(ev_ref['yr']) else []
            if yrs:
                y_vals = [thong_ke_arr(ev_ref['r4'][ev_ref['yr'] == y])['tb_sau'] for y in yrs]
                y_ns = [int((ev_ref['yr'] == y).sum()) for y in yrs]
                bars = ax_y.bar([str(y) for y in yrs], y_vals, color=[GREEN if v > 0 else ER for v in y_vals], width=0.55)
                ax_y.axhline(0, color=NAVY, lw=0.8)
                for b_bar, n_y in zip(bars, y_ns):
                    hh = b_bar.get_height()
                    ax_y.text(b_bar.get_x() + b_bar.get_width() / 2.0, hh + (0.01 if hh >= 0 else -0.015), 'n=%d' % n_y,
                              ha='center', va='bottom' if hh >= 0 else 'top', fontsize=6.8, color=NAVY)
                ax_y.set_title('Lợi nhuận TB sau phí theo từng năm (%s · giữ 4 nến)' % ref_lbl, fontsize=9.0, fontweight='bold', color=NAVY)
            else:
                ax_y.text(0.5, 0.5, 'Chưa có dữ liệu năm', ha='center', va='center', color=GRAY, transform=ax_y.transAxes)
            ax_y.grid(axis='y', color='#e2e8f0', lw=0.5)
            ax_y.tick_params(labelsize=7.5)

            # Bang theo 4 phien
            ax_p = fig.add_axes([0.04, 0.39, 0.92, 0.21])
            ten_ph = ['Á (07–14h VN)', 'Âu (14–20h VN)', 'Mỹ (20–04h VN)', 'Đêm (04–07h VN)']
            rows_p = []
            for p_i, p_ten in enumerate(ten_ph):
                tkp = thong_ke_arr(ev_ref['r4'][ev_ref['phien'] == p_i])
                rows_p.append([p_ten, str(tkp['n']), '%.1f%%' % tkp['dung'], fmt_pt(tkp['tb_truoc'], 3), fmt_pt(tkp['tb_sau'], 3), '%.2f' % tkp['pf']])
            draw_table(ax_p, ['Phiên giao dịch (%s)' % ref_lbl, 'Số lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'Profit Factor'],
                       rows_p, col_widths=[0.28, 0.12, 0.14, 0.16, 0.16, 0.14], font_size=7.4, highlight_col=4)

            # Bang Vi tri & Xac nhan nen sau
            ax_v = fig.add_axes([0.04, 0.08, 0.92, 0.27])
            rows_v = []
            for lbl_v, mask in [
                ('Vị trí: Sát đáy 24 nến', ev_ref['vi'] == -1),
                ('Vị trí: Giữa vùng giá', ev_ref['vi'] == 0),
                ('Vị trí: Sát đỉnh 24 nến', ev_ref['vi'] == 1),
                ('Xác nhận: Nến sau đi đúng hướng', ev_ref['xn'] == 1),
                ('Xác nhận: Nến sau chưa rõ / đi ngang', ev_ref['xn'] == 0),
                ('Xác nhận: Nến sau phủ định ngược lại', ev_ref['xn'] == -1),
            ]:
                tkv = thong_ke_arr(ev_ref['r4'][mask])
                rows_v.append([lbl_v, str(tkv['n']), '%.1f%%' % tkv['dung'], fmt_pt(tkv['tb_truoc'], 3), fmt_pt(tkv['tb_sau'], 3), '%.2f' % tkv['pf']])
            draw_table(ax_v, ['Điều kiện cấu trúc & Xác nhận (%s)' % ref_lbl, 'Số lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF'],
                       rows_v, col_widths=[0.36, 0.10, 0.13, 0.14, 0.14, 0.13], font_size=7.3, highlight_col=4)
            pdf.savefig(fig)
            plt.close(fig)

            # --- TRANG D: DA COIN (5 COIN) + 2 BIEU DO NEN THAT THANG/THUA + KHUYEN NGHI ---
            page_no += 1
            fig = new_page('MẪU %02d: %s — KIỂM CHỨNG 5 COIN & VÍ DỤ THỰC TẾ' % (stt, ten.upper()),
                           'So sánh BTC, ETH, SOL, BNB, XRP (khung 15m) và 2 trường hợp Thắng / Thua thật trên biểu đồ BTC',
                           page_no, TOTAL, sec_lbl)
            # Bang 5 coin
            ax_5c = fig.add_axes([0.04, 0.67, 0.92, 0.24])
            rows_5c = []
            for sym in COINS_5:
                tkc = thong_ke_arr(coin_ev[sym][ma]['r4'])
                rows_5c.append([sym, str(tkc['n']), '%.1f%%' % tkc['dung'], '%.1f%%' % tkc['thang_sau'], fmt_pt(tkc['tb_truoc'], 3), fmt_pt(tkc['tb_sau'], 3), '%.2f' % tkc['pf']])
            draw_table(ax_5c, ['Coin (15m · giữ 4 nến)', 'Số lệnh', 'Đúng hướng', 'Thắng sau phí', 'TB trước phí', 'TB sau phí', 'PF'],
                       rows_5c, col_widths=[0.18, 0.11, 0.13, 0.14, 0.15, 0.15, 0.14], font_size=7.4, highlight_col=5)

            # 2 Bieu do nen that: 1 ca thang & 1 ca thua dien hinh tren BTC 1h (hoac 15m)
            nen_src = btc_nen['1h'] if len(ev1h['r4']) >= 4 else btc_nen['15m']
            ev_src = ev1h if len(ev1h['r4']) >= 4 else ev15
            src_lbl = 'BTC 1h' if ev_src is ev1h else 'BTC 15m'
            r_s = ev_src['r4'] - PHI
            ax_w = fig.add_axes([0.06, 0.30, 0.41, 0.31])
            ax_l = fig.add_axes([0.53, 0.30, 0.41, 0.31])
            if len(r_s):
                # Chon ca thang gan q90 va ca thua gan q10 (dien hinh, khong qua cuc doan)
                ord_i = np.argsort(r_s)
                iw_k = int(ord_i[min(len(ord_i) - 1, int(len(ord_i) * 0.88))])
                il_k = int(ord_i[max(0, int(len(ord_i) * 0.12))])
                iw_idx, il_idx = int(ev_src['idx'][iw_k]), int(ev_src['idx'][il_k])
                dt_w = datetime.fromtimestamp(int(ev_src['t'][iw_k]) / 1000.0, tz=VN_TZ).strftime('%d/%m/%Y %H:%M')
                dt_l = datetime.fromtimestamp(int(ev_src['t'][il_k]) / 1000.0, tz=VN_TZ).strftime('%d/%m/%Y %H:%M')
                draw_real_candles(ax_w, nen_src, iw_idx, so_nen, 4, huong, 'Ví dụ THẮNG (%s · %s · %s)' % (src_lbl, dt_w, fmt_pt(float(r_s[iw_k] * 100.0), 2)))
                draw_real_candles(ax_l, nen_src, il_idx, so_nen, 4, huong, 'Ví dụ THUA (%s · %s · %s)' % (src_lbl, dt_l, fmt_pt(float(r_s[il_k] * 100.0), 2)))
            else:
                ax_w.set_axis_off()
                ax_l.set_axis_off()

            # Hop ket luan & khuyen nghi thuc chien
            ax_kl = fig.add_axes([0.04, 0.06, 0.92, 0.19])
            ax_kl.set_axis_off()
            ax_kl.add_patch(Rectangle((0, 0), 1, 1, facecolor='#f8fafc', edgecolor=NAVY, lw=0.9))
            ax_kl.text(0.02, 0.86, 'KẾT LUẬN THỰC CHIẾN CHO MẪU "%s"' % ten.upper(), fontsize=9.0, fontweight='bold', color=NAVY, va='top')
            ph_best = max(range(4), key=lambda k: thong_ke_arr(ev_ref['r4'][ev_ref['phien'] == k])['tb_sau']) if len(ev_ref['r4']) else 0
            tb_ema = thong_ke_arr(ev_ref['r4'][ev_ref['ema'] == 1])['tb_sau']
            tb_all = thong_ke_arr(ev_ref['r4'])['tb_sau']
            rec_lines = (
                '• Hiệu quả tổng thể (BTC 1h): %s (đúng hướng %.1f%%, TB sau phí %s/lệnh).\n'
                '• Phiên giao dịch tốt nhất trên %s: %s.\n'
                '• Ảnh hưởng lọc thuận EMA50: %s so với không lọc (%s) → %s.\n'
                '• Khuyến nghị: %s'
            ) % (
                danh_gia_ngan(t1h4, huong), t1h4['dung'], fmt_pt(t1h4['tb_sau'], 3),
                ref_lbl, ten_ph[ph_best],
                fmt_pt(tb_ema, 3), fmt_pt(tb_all, 3), 'Cải thiện rõ' if tb_ema > tb_all else 'Không cải thiện thêm',
                'Có thể đưa vào danh sách theo dõi kết hợp vùng hỗ trợ/kháng cự & quản trị SL chặt.' if t1h4['tb_sau'] > 0
                else 'Không nên giao dịch độc lập vì chi phí 0,12% bào mòn lợi nhuận; chỉ dùng làm tín hiệu phụ xác nhận bối cảnh.'
            )
            ax_kl.text(0.02, 0.65, rec_lines, fontsize=8.0, color='#334155', va='top', linespacing=1.5)
            pdf.savefig(fig)
            plt.close(fig)

        # ======================== PHAN III: HO SO 5 COIN x 4 TRANG = 20 TRANG (TRANG 169 - 188) ========================
        print('[4/4] Render Phan III (20 trang Da Coin) va Phan IV (12 trang Ma tran Bo loc)...')
        for sym in COINS_5:
            cev = coin_ev[sym]
            c_stats = []
            for ma in ds_ma:
                ten, en, huong, so_nen, _, _ = MH.MAU[ma]
                tk = thong_ke_arr(cev[ma]['r4'])
                c_stats.append(dict(ma=ma, ten=ten, huong=huong, so_nen=so_nen, tk=tk))
            c_ch = sorted([x for x in c_stats if x['huong'] != 0], key=lambda z: z['tk']['tb_sau'], reverse=True)
            sec_c = 'PHẦN III · HỒ SƠ %s' % sym

            # Coin Trang 1: Top 15 mau tot nhat
            page_no += 1
            fig = new_page('HỒ SƠ ĐA COIN: %s — TOP 15 MẪU HIỆU QUẢ NHẤT' % sym,
                           'Kiểm thử khung 15m (%s nến) · Giữ 4 nến · Phí 0,12%% khứ hồi' % f"{coin_len[sym]:,}", page_no, TOTAL, sec_c)
            ax = fig.add_axes([0.04, 0.08, 0.92, 0.83])
            rows = [[('%02d. %s' % (i + 1, x['ten'])), ('Tăng ▲' if x['huong'] > 0 else 'Giảm ▼'), str(x['tk']['n']),
                     '%.1f%%' % x['tk']['dung'], fmt_pt(x['tk']['tb_truoc'], 3), fmt_pt(x['tk']['tb_sau'], 3), '%.2f' % x['tk']['pf'],
                     danh_gia_ngan(x['tk'], x['huong'])] for i, x in enumerate(c_ch[:15])]
            draw_table(ax, ['Mẫu hình', 'Hướng', 'Số lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF', 'Đánh giá'],
                       rows, col_widths=[0.24, 0.09, 0.08, 0.11, 0.12, 0.12, 0.08, 0.16], font_size=7.4, highlight_col=5)
            pdf.savefig(fig)
            plt.close(fig)

            # Coin Trang 2: 15 mau kem nhat (Bay thi truong tren coin nay)
            page_no += 1
            fig = new_page('HỒ SƠ ĐA COIN: %s — 15 MẪU KÉM HIỆU QUẢ NHẤT' % sym,
                           'Các mẫu hình thường gây thua lỗ sau phí trên %s (khung 15m)' % sym, page_no, TOTAL, sec_c)
            ax = fig.add_axes([0.04, 0.08, 0.92, 0.83])
            bot15 = c_ch[-15:][::-1]
            rows = [[('%02d. %s' % (i + 1, x['ten'])), ('Tăng ▲' if x['huong'] > 0 else 'Giảm ▼'), str(x['tk']['n']),
                     '%.1f%%' % x['tk']['dung'], fmt_pt(x['tk']['tb_truoc'], 3), fmt_pt(x['tk']['tb_sau'], 3), '%.2f' % x['tk']['pf'],
                     danh_gia_ngan(x['tk'], x['huong'])] for i, x in enumerate(bot15)]
            draw_table(ax, ['Mẫu hình cần tránh', 'Hướng', 'Số lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF', 'Đánh giá'],
                       rows, col_widths=[0.24, 0.09, 0.08, 0.11, 0.12, 0.12, 0.08, 0.16], font_size=7.4, highlight_col=5)
            pdf.savefig(fig)
            plt.close(fig)

            # Coin Trang 3: Bieu do Top 8 vs Bottom 8 tren coin
            page_no += 1
            fig = new_page('HỒ SƠ ĐA COIN: %s — BIỂU ĐỒ PHÂN HÓA MẪU HÌNH' % sym,
                           'So sánh trực quan lợi nhuận TB sau phí (%%) giữa nhóm dẫn đầu và nhóm đội sổ trên %s' % sym, page_no, TOTAL, sec_c)
            ax1 = fig.add_axes([0.27, 0.53, 0.67, 0.36])
            t8 = c_ch[:8][::-1]
            ax1.barh([x['ten'] for x in t8], [x['tk']['tb_sau'] for x in t8], color=[GREEN if x['tk']['tb_sau'] > 0 else GOLD for x in t8], height=0.62)
            ax1.axvline(0, color=NAVY, lw=0.8)
            ax1.set_title('Top 8 mẫu tốt nhất trên %s (15m)' % sym, fontsize=9.5, fontweight='bold', color=NAVY)
            ax1.tick_params(labelsize=8)
            ax1.grid(axis='x', color='#e2e8f0', lw=0.5)

            ax2 = fig.add_axes([0.27, 0.09, 0.67, 0.36])
            b8 = c_ch[-8:]
            ax2.barh([x['ten'] for x in b8], [x['tk']['tb_sau'] for x in b8], color=ER, height=0.62)
            ax2.axvline(0, color=NAVY, lw=0.8)
            ax2.set_title('8 mẫu kém nhất trên %s (15m)' % sym, fontsize=9.5, fontweight='bold', color=ER)
            ax2.tick_params(labelsize=8)
            ax2.grid(axis='x', color='#e2e8f0', lw=0.5)
            pdf.savefig(fig)
            plt.close(fig)

            # Coin Trang 4: Tong hop theo Phien & Chieu Tang/Giam tren coin
            page_no += 1
            fig = new_page('HỒ SƠ ĐA COIN: %s — PHÂN TÍCH PHIÊN & CHIỀU GIAO DỊCH' % sym,
                           'Tổng hợp toàn bộ tín hiệu có hướng của 40 mẫu hình trên %s (khung 15m)' % sym, page_no, TOTAL, sec_c)
            all_r = np.concatenate([cev[x['ma']]['r4'] for x in c_ch if len(cev[x['ma']]['r4'])])
            all_ph = np.concatenate([cev[x['ma']]['phien'] for x in c_ch if len(cev[x['ma']]['r4'])])
            all_h = np.concatenate([np.full(len(cev[x['ma']]['r4']), x['huong']) for x in c_ch if len(cev[x['ma']]['r4'])])
            ax1 = fig.add_axes([0.08, 0.54, 0.86, 0.35])
            p_vals = [thong_ke_arr(all_r[all_ph == k])['tb_sau'] for k in range(4)]
            ax1.bar(['Á (07–14h)', 'Âu (14–20h)', 'Mỹ (20–04h)', 'Đêm (04–07h)'], p_vals, color=[GREEN if v > 0 else ER for v in p_vals], width=0.5)
            ax1.axhline(0, color=NAVY, lw=0.8)
            ax1.set_title('Lợi nhuận TB sau phí gộp tất cả mẫu hình theo 4 phiên (%s 15m)' % sym, fontsize=9.2, fontweight='bold', color=NAVY)
            ax1.grid(axis='y', color='#e2e8f0', lw=0.5)

            ax2 = fig.add_axes([0.04, 0.12, 0.92, 0.34])
            rows_s = []
            for lb, msk in [('Toàn bộ mẫu TĂNG ▲', all_h > 0), ('Toàn bộ mẫu GIẢM ▼', all_h < 0),
                            ('Phiên Á (07–14h)', all_ph == 0), ('Phiên Âu (14–20h)', all_ph == 1),
                            ('Phiên Mỹ (20–04h)', all_ph == 2), ('Phiên Đêm (04–07h)', all_ph == 3)]:
                tk = thong_ke_arr(all_r[msk])
                rows_s.append([lb, str(tk['n']), '%.1f%%' % tk['dung'], fmt_pt(tk['tb_truoc'], 3), fmt_pt(tk['tb_sau'], 3), '%.2f' % tk['pf']])
            draw_table(ax2, ['Nhóm tín hiệu (%s)' % sym, 'Tổng lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF'],
                       rows_s, col_widths=[0.30, 0.14, 0.14, 0.14, 0.14, 0.14], font_size=7.6, highlight_col=4)
            pdf.savefig(fig)
            plt.close(fig)

        # ======================== PHAN IV: MA TRAN BO LOC & CAM NANG (12 TRANG: TRANG 189 - 200) ========================
        sec4 = 'PHẦN IV · BỘ LỌC & THỰC CHIẾN'
        filters = [
            ('Không lọc (gốc)', lambda e, h: np.ones(len(e['r4']), dtype=bool)),
            ('Thuận xu hướng EMA50', lambda e, h: e['ema'] == 1),
            ('Khối lượng > 1,5x TB20', lambda e, h: e['volx'] >= 1.5),
            ('RSI vùng cực trị (<35 Long / >65 Short)', lambda e, h: (e['rsi'] <= 35) if h > 0 else (e['rsi'] >= 65)),
            ('Sát đáy/đỉnh 24 nến đúng chiều', lambda e, h: (e['vi'] == -1) if h > 0 else (e['vi'] == 1)),
            ('Chờ nến sau xác nhận đúng hướng', lambda e, h: e['xn'] == 1),
        ]

        # 6 trang (189 - 194): Moi bo loc 1 trang bang xep hang Top 18 mau tren BTC 1h & 15m
        for f_name, f_fn in filters:
            page_no += 1
            fig = new_page('MA TRẬN BỘ LỌC: %s' % f_name.upper(),
                           'Đo tác động của bộ lọc lên 40 mẫu hình trên BTC 1h và 15m (giữ 4 nến, sau phí 0,12%)', page_no, TOTAL, sec4)
            rows_f = []
            for x in co_huong:
                e1 = btc_ev['1h'][x['ma']]
                e15 = btc_ev['15m'][x['ma']]
                tk1 = thong_ke_arr(e1['r4'][f_fn(e1, x['huong'])])
                tk15 = thong_ke_arr(e15['r4'][f_fn(e15, x['huong'])])
                goc1 = thong_ke_arr(e1['r4'])['tb_sau']
                rows_f.append((tk1['tb_sau'], x['ten'], tk1['n'], tk1['dung'], tk1['tb_sau'], tk1['tb_sau'] - goc1, tk15['n'], tk15['tb_sau']))
            rows_f.sort(key=lambda z: -z[0] if z[2] >= 15 else -999)
            ax = fig.add_axes([0.04, 0.08, 0.92, 0.83])
            tbl_r = [[r[1], str(r[2]), '%.1f%%' % r[3], fmt_pt(r[4], 3), fmt_pt(r[5], 3), str(r[6]), fmt_pt(r[7], 3)] for r in rows_f[:18]]
            draw_table(ax, ['Top 18 mẫu với bộ lọc (≥15 lệnh)', '1h: Lần', '1h: Đúng', '1h: Sau phí', 'Chênh vs gốc', '15m: Lần', '15m: Sau phí'],
                       tbl_r, col_widths=[0.28, 0.09, 0.11, 0.14, 0.14, 0.10, 0.14], font_size=7.3, highlight_col=3)
            pdf.savefig(fig)
            plt.close(fig)

        # Trang 195: So sanh hieu qua 6 bo loc tong the (BTC 1h vs 15m)
        page_no += 1
        fig = new_page('SO SÁNH TỔNG THỂ 6 BỘ LỌC KỸ THUẬT', 'Bộ lọc nào giúp cải thiện rõ rệt nhất lợi nhuận sau phí của mẫu hình nến?', page_no, TOTAL, sec4)
        ax1 = fig.add_axes([0.30, 0.52, 0.64, 0.37])
        f_lbls, f_1h, f_15m = [], [], []
        for f_name, f_fn in filters:
            r1 = np.concatenate([btc_ev['1h'][x['ma']]['r4'][f_fn(btc_ev['1h'][x['ma']], x['huong'])] for x in co_huong])
            r15 = np.concatenate([btc_ev['15m'][x['ma']]['r4'][f_fn(btc_ev['15m'][x['ma']], x['huong'])] for x in co_huong])
            f_lbls.append(f_name)
            f_1h.append(thong_ke_arr(r1)['tb_sau'])
            f_15m.append(thong_ke_arr(r15)['tb_sau'])
        yy = np.arange(len(f_lbls))
        ax1.barh(yy - 0.18, f_1h, height=0.34, color=BLUE, label='BTC 1h')
        ax1.barh(yy + 0.18, f_15m, height=0.34, color=GOLD, label='BTC 15m')
        ax1.set_yticks(yy)
        ax1.set_yticklabels(f_lbls, fontsize=7.8)
        ax1.axvline(0, color=NAVY, lw=0.8)
        ax1.legend(fontsize=8)
        ax1.set_title('Lợi nhuận TB sau phí (%) gộp toàn bộ mẫu có hướng theo từng bộ lọc', fontsize=9.2, fontweight='bold', color=NAVY)
        ax1.grid(axis='x', color='#e2e8f0', lw=0.5)

        ax2 = fig.add_axes([0.04, 0.08, 0.92, 0.38])
        rows_cmp = []
        for idx_f, (f_name, f_fn) in enumerate(filters):
            r1 = np.concatenate([btc_ev['1h'][x['ma']]['r4'][f_fn(btc_ev['1h'][x['ma']], x['huong'])] for x in co_huong])
            tk = thong_ke_arr(r1)
            rows_cmp.append([f_name, str(tk['n']), '%.1f%%' % tk['dung'], fmt_pt(tk['tb_truoc'], 3), fmt_pt(tk['tb_sau'], 3), '%.2f' % tk['pf']])
        draw_table(ax2, ['Bộ lọc (BTC 1h · giữ 4 nến)', 'Tổng lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF'],
                   rows_cmp, col_widths=[0.36, 0.12, 0.12, 0.14, 0.14, 0.12], font_size=7.6, highlight_col=4)
        pdf.savefig(fig)
        plt.close(fig)

        # Trang 196: Anh huong cua thoi gian nam giu (2, 4, 8, 16 nen)
        page_no += 1
        fig = new_page('PHÂN TÍCH ĐỘ TRỄ & THỜI GIAN NẮM GIỮ (2 · 4 · 8 · 16 NẾN)', 'Giữ bao lâu thì mẫu hình nến đạt hiệu suất tối ưu nhất sau phí?', page_no, TOTAL, sec4)
        ax1 = fig.add_axes([0.08, 0.54, 0.86, 0.35])
        for kf_lbl, ev_map, col in [('BTC 5m', btc_ev['5m'], GRAY), ('BTC 15m', btc_ev['15m'], GOLD), ('BTC 1h', btc_ev['1h'], BLUE)]:
            ys = [thong_ke_arr(np.concatenate([ev_map[x['ma']]['r%d' % g] for x in co_huong]))['tb_sau'] for g in GIU_LIST]
            ax1.plot([str(g) + ' nến' for g in GIU_LIST], ys, marker='o', lw=2, color=col, label=kf_lbl)
        ax1.axhline(0, color=NAVY, lw=0.8, ls='--')
        ax1.legend(fontsize=8.5)
        ax1.set_title('Lợi nhuận TB sau phí (%) theo số nến nắm giữ', fontsize=9.5, fontweight='bold', color=NAVY)
        ax1.grid(color='#e2e8f0', lw=0.5)

        ax2 = fig.add_axes([0.04, 0.09, 0.92, 0.38])
        rows_g = []
        for kf_lbl, ev_map in [('BTC 5m', btc_ev['5m']), ('BTC 15m', btc_ev['15m']), ('BTC 1h', btc_ev['1h'])]:
            for g in GIU_LIST:
                r = np.concatenate([ev_map[x['ma']]['r%d' % g] for x in co_huong])
                tk = thong_ke_arr(r)
                rows_g.append(['%s · giữ %d nến' % (kf_lbl, g), str(tk['n']), '%.1f%%' % tk['dung'], fmt_pt(tk['tb_truoc'], 3), fmt_pt(tk['tb_sau'], 3), '%.2f' % tk['pf']])
        draw_table(ax2, ['Khung & Mốc giữ', 'Tổng tín hiệu', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF'],
                   rows_g, col_widths=[0.26, 0.14, 0.14, 0.16, 0.16, 0.14], font_size=7.4, highlight_col=4)
        pdf.savefig(fig)
        plt.close(fig)

        # Trang 197: Phan nhom 1 nen vs 2 nen vs 3 nen vs 5 nen
        page_no += 1
        fig = new_page('SO SÁNH MẪU 1 NẾN · 2 NẾN · 3 NẾN · 5 NẾN', 'Mẫu nhiều nến có thực sự đáng tin cậy hơn mẫu 1 nến trên Crypto?', page_no, TOTAL, sec4)
        ax1 = fig.add_axes([0.08, 0.54, 0.86, 0.35])
        nhom_s = [1, 2, 3, 5]
        v_1h, v_15 = [], []
        for sn in nhom_s:
            ms = [x['ma'] for x in co_huong if x['so_nen'] == sn]
            r1 = np.concatenate([btc_ev['1h'][m]['r4'] for m in ms if len(btc_ev['1h'][m]['r4'])])
            r15 = np.concatenate([btc_ev['15m'][m]['r4'] for m in ms if len(btc_ev['15m'][m]['r4'])])
            v_1h.append(thong_ke_arr(r1)['tb_sau'])
            v_15.append(thong_ke_arr(r15)['tb_sau'])
        xx = np.arange(len(nhom_s))
        ax1.bar(xx - 0.18, v_1h, width=0.34, color=BLUE, label='BTC 1h')
        ax1.bar(xx + 0.18, v_15, width=0.34, color=GOLD, label='BTC 15m')
        ax1.set_xticks(xx)
        ax1.set_xticklabels(['%d nến' % s for s in nhom_s], fontsize=8.5)
        ax1.axhline(0, color=NAVY, lw=0.8)
        ax1.legend(fontsize=8.5)
        ax1.set_title('Hiệu quả sau phí (%) theo độ phức tạp mẫu hình (giữ 4 nến)', fontsize=9.5, fontweight='bold', color=NAVY)
        ax1.grid(axis='y', color='#e2e8f0', lw=0.5)

        ax2 = fig.add_axes([0.04, 0.10, 0.92, 0.36])
        rows_sn = []
        for sn in nhom_s:
            ms = [x['ma'] for x in co_huong if x['so_nen'] == sn]
            r1 = np.concatenate([btc_ev['1h'][m]['r4'] for m in ms if len(btc_ev['1h'][m]['r4'])])
            tk = thong_ke_arr(r1)
            rows_sn.append(['Nhóm %d nến (%d mẫu)' % (sn, len(ms)), str(tk['n']), '%.1f%%' % tk['dung'], fmt_pt(tk['tb_truoc'], 3), fmt_pt(tk['tb_sau'], 3), '%.2f' % tk['pf']])
        draw_table(ax2, ['Nhóm cấu tạo (BTC 1h)', 'Tổng lệnh', 'Đúng hướng', 'TB trước phí', 'TB sau phí', 'PF'],
                   rows_sn, col_widths=[0.28, 0.14, 0.14, 0.15, 0.15, 0.14], font_size=7.8, highlight_col=4)
        pdf.savefig(fig)
        plt.close(fig)

        # Trang 198: Danh sach "NEN UU TIEN" vs "BAY CAN TRANH"
        page_no += 1
        fig = new_page('TỔNG KẾT THỰC CHIẾN: MẪU NÊN ƯU TIÊN VS BẪY CẦN TRÁNH', 'Rút ra trực tiếp từ kiểm thử toàn lịch sử 2019–2026 sau phí 0,12%', page_no, TOTAL, sec4)
        ax = fig.add_axes([0.05, 0.07, 0.90, 0.84])
        ax.set_axis_off()
        top5 = co_huong[:6]
        bot5 = co_huong[-6:][::-1]
        ax.add_patch(Rectangle((0, 0.52), 1, 0.45, facecolor='#ecfdf5', edgecolor=GREEN, lw=1.0))
        ax.text(0.025, 0.94, 'NHÓM MẪU HÌNH KHẢ QUAN NHẤT TRÊN BTC 1H (SAU PHÍ 0,12%)', fontsize=10, fontweight='bold', color=GREEN, va='top')
        yy = 0.87
        for x in top5:
            ax.text(0.03, yy, '• %s (%s · %d nến): %d lần | Đúng %.1f%% | Sau phí %s/lệnh | PF %.2f' % (
                x['ten'], x['en'], x['so_nen'], x['t1h']['n'], x['t1h']['dung'], fmt_pt(x['t1h']['tb_sau'], 3), x['t1h']['pf']),
                fontsize=8.4, color='#064e3b')
            yy -= 0.056

        ax.add_patch(Rectangle((0, 0.03), 1, 0.45, facecolor='#fef2f2', edgecolor=ER, lw=1.0))
        ax.text(0.025, 0.45, 'NHÓM MẪU HÌNH "BẪY" THUA LỖ NHIỀU NHẤT (KHÔNG ĐÁNH ĐỘC LẬP)', fontsize=10, fontweight='bold', color=ER, va='top')
        yy = 0.38
        for x in bot5:
            ax.text(0.03, yy, '• %s (%s · %d nến): %d lần | Đúng %.1f%% | Sau phí %s/lệnh | PF %.2f' % (
                x['ten'], x['en'], x['so_nen'], x['t1h']['n'], x['t1h']['dung'], fmt_pt(x['t1h']['tb_sau'], 3), x['t1h']['pf']),
                fontsize=8.4, color='#7f1d1d')
            yy -= 0.056
        pdf.savefig(fig)
        plt.close(fig)

        # Trang 199: Cam nang quy tac giao dich voi mau hinh nen
        page_no += 1
        fig = new_page('CẨM NANG ỨNG DỤNG MẪU HÌNH NẾN TRÊN CRYPTO', '5 nguyên tắc sống còn rút ra từ hàng trăm nghìn cây nến thực tế', page_no, TOTAL, sec4)
        ax = fig.add_axes([0.05, 0.07, 0.90, 0.84])
        ax.set_axis_off()
        rules = [
            ('Nguyên tắc 1 — Khung nhỏ (5m) bị phí giao dịch ăn mòn cực mạnh',
             'Biên độ trung bình 4 nến 5m quá nhỏ so với phí 0,12% khứ hồi. Muốn dùng mẫu hình nến hiệu quả, hãy ưu tiên khung từ 15m–1h trở lên hoặc chỉ vào lệnh Maker (phí thấp hơn).'),
            ('Nguyên tắc 2 — Không bao giờ vào lệnh chỉ vì thấy 1 cây nến đẹp',
             'Thống kê 7 năm chứng minh phần lớn mẫu hình 1 nến (Búa, Sao băng, Nhấn chìm) đứng riêng lẻ có kỳ vọng sau phí âm. Bắt buộc kết hợp với vùng Hỗ trợ/Kháng cự, EMA50 hoặc RSI cực trị.'),
            ('Nguyên tắc 3 — Mẫu hình ở khung lớn làm la bàn, khung nhỏ tìm điểm vào',
             'Dùng tab "Quét 5 khung" trên Web App: chỉ tìm mẫu hình tăng ở 15m khi khung 1h/4h không nằm dưới áp lực xả mạnh (Marubozu giảm / Ba con quạ đen).'),
            ('Nguyên tắc 4 — Cảnh giác với "ít mẫu" (dưới 50 lần xuất hiện)',
             'Một số mẫu 3–5 nến (Đường sắt, Sao mai Doji, Ba nhịp nghỉ) cho lãi TB đẹp trên 1h nhưng chỉ xuất hiện 18–40 lần trong 7 năm — cần theo dõi thêm và quản trị khối lượng nhỏ.'),
            ('Nguyên tắc 5 — Luôn đặt cắt lỗ (SL) sau cực trị của cụm nến mẫu',
             'Nếu nến kế tiếp đóng cửa xuyên qua đáy (với mẫu tăng) hoặc đỉnh (với mẫu giảm) của mẫu hình → mẫu hình đã bị PHỦ ĐỊNH, cần thoát ngay thay vì gồng lỗ.'),
        ]
        yy = 0.96
        for hd, bd in rules:
            ax.add_patch(Rectangle((0, yy - 0.16), 1, 0.165, facecolor='#f8fafc', edgecolor=BORDER, lw=0.8))
            ax.text(0.025, yy - 0.022, hd, fontsize=9.5, fontweight='bold', color=NAVY, va='top')
            ax.text(0.025, yy - 0.062, bd, fontsize=8.4, color='#334155', va='top', wrap=True, linespacing=1.48)
            yy -= 0.19
        pdf.savefig(fig)
        plt.close(fig)

        # Trang 200: Phu luc ky thuat & ket thuc bao cao
        page_no += 1
        fig = new_page('PHỤ LỤC KỸ THUẬT & THÔNG TIN BÁO CÁO', 'Tóm tắt cấu hình đo lường và hướng dẫn tái lập báo cáo', page_no, TOTAL, sec4)
        ax = fig.add_axes([0.06, 0.10, 0.88, 0.80])
        ax.set_axis_off()
        ax.add_patch(Rectangle((0, 0.42), 1, 0.52, facecolor='#f8fafc', edgecolor=NAVY, lw=1.0))
        ax.text(0.03, 0.90, 'THÔNG SỐ TÁI LẬP KIỂM THỬ (REPRODUCIBILITY)', fontsize=10.5, fontweight='bold', color=NAVY, va='top')
        spec_txt = (
            '• Hệ thống: LAVITA / BTC_FORECAST (Web App Public & Quant Research Engine)\n'
            '• Module nhận diện: giao_dien/mau_hinh_nen.py (40 mẫu hình nến Nhật & Price Action)\n'
            '• Script sinh báo cáo: lavita/nghien_cuu/lavita_bao_cao_40_mau_pdf.py\n'
            '• Nguồn dữ liệu: data/nen_ngan.sqlite (5m, 15m) và data/btc.sqlite (1h)\n'
            '• Tổng số mẫu kiểm định: 40 mẫu × 3 khung BTC + 5 coin lớn (15m) + 6 bộ lọc kỹ thuật\n'
            '• Thời gian hoàn thành đo & xuất PDF: %.1f giây\n'
            '• Tổng số trang chính xác: %d trang A4\n'
            '• File lưu tại: reports/bao_cao_kiem_thu_40_mau_hinh_nen_200_trang.pdf'
        ) % (time.time() - t0, page_no)
        ax.text(0.03, 0.82, spec_txt, fontsize=8.8, color='#334155', va='top', linespacing=1.7)

        ax.add_patch(Rectangle((0, 0.08), 1, 0.28, facecolor=NAVY, edgecolor=NAVY))
        ax.text(0.5, 0.25, 'KẾT THÚC BÁO CÁO CHUYÊN KHẢO 200 TRANG', color='white', fontsize=13, fontweight='bold', ha='center')
        ax.text(0.5, 0.16, 'Bạn có thể tải lại báo cáo này bất cứ lúc nào tại mục "Báo cáo PDF" trên điện thoại hoặc máy tính.', color='#93c5fd', fontsize=9.0, ha='center')
        pdf.savefig(fig)
        plt.close(fig)

    os.replace(tmp_pdf, OUT_PDF)
    sz_mb = os.path.getsize(OUT_PDF) / (1024 * 1024)
    print('HOAN TAT! %d trang -> %s (%.1f MB) trong %.1fs' % (page_no, OUT_PDF, sz_mb, time.time() - t0))


if __name__ == '__main__':
    tao_bao_cao_200_trang()
