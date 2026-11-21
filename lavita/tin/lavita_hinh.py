# -*- coding: utf-8 -*-
"""LAVITA G1 (22/11/2026) - HINH ANH cho Telegram: moi ham tra dict(anh=PNG, chu=loi giai thich cach doc) hoac None neu chua du du lieu.
  anh_toan_canh : cac coin dang theo doi - thay doi 24 gio / 7 ngay + bang xu huong 6 khung
  anh_vung_gia  : 1 coin - gia 7 ngay, bien do dao dong va vung gia dong 70% den 1 tuan toi (da dieu chinh + chua dieu chinh),
                  vung 70% cua mo hinh, cac moc ho tro / khang cu gan nhat kem xac suat cham trong 1 ngay
  anh_day_dinh  : BTC dang o dau giua day va dinh cua 24 gio, 7 ngay, 30 ngay, 90 ngay, 1 nam
Can matplotlib (.venv). Chi doc: data\\btc.sqlite, reports\\moc_gia\\hien_tai.json, reports\\xu_huong_hien_tai.json. Khong goi mang.
Tham khao, khong phai khuyen nghi dau tu.
"""
import datetime as _dt
import io
import json
import os
import sqlite3
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
GIO, NGAY = 3600000, 86400000
XANH, DO, XAM, CAM, LAM, DEN = '#16a34a', '#dc2626', '#9ca3af', '#f59e0b', '#2563eb', '#111827'
KHUNG_XH = [('1h', '1 giờ'), ('4h', '4 giờ'), ('8h', '8 giờ'), ('1d', '1 ngày'), ('1w', '1 tuần'), ('1m', '1 tháng')]
GHI_CHU = 'Tham khảo, không phải khuyến nghị đầu tư.'


def _plt():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    return plt


def _png(fig, plt):
    try:
        b = io.BytesIO()
        fig.savefig(b, format='png')
        return b.getvalue()
    finally:
        plt.close(fig)


def _db(goc):
    p = os.path.join(goc, 'data', 'btc.sqlite')
    return sqlite3.connect('file:%s?mode=ro' % p.replace(chr(92), '/'), uri=True, timeout=30) if os.path.isfile(p) else None


def _json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _gia(v):
    so = 0 if v >= 1000 else 2 if v >= 10 else 4 if v >= 0.1 else 6
    return ('{:,.%df}' % so).format(v).replace(',', ' ').replace('.', ',').replace(' ', '.')


def _pt(v, so=1):
    return '–' if v is None else ('%+.*f%%' % (so, v * 100)).replace('.', ',').replace('-', '−')


def _t(ms):
    return _dt.datetime.fromtimestamp(ms / 1000)


def _ten(s):
    return s[:-4] if s.endswith('USDT') else s


# ====================== 1. TOAN CANH ======================
def du_lieu_toan_canh(goc, coins):
    c = _db(goc)
    if not c:
        return None
    ra = []
    try:
        for s in coins:
            r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
            if not r:
                continue
            d = {}
            for k, gio in (('d1', 24), ('d7', 168)):
                x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, r[0] - gio * GIO)).fetchone()
                d[k] = (r[1] / x[0] - 1) if x and x[0] else None
            ra.append(dict(coin=s, gia=r[1], luc=r[0] + GIO, **d))
    finally:
        c.close()
    xh = (_json(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json')) or {}).get('coin') or {}
    for x in ra:
        x['xh'] = [(xh.get(x['coin'], {}).get(k) or {}).get('state') for k, _ in KHUNG_XH]
    return ra or None


def anh_toan_canh(goc=None, coins=None, dl=None):
    goc = goc or GOC
    dl = dl or du_lieu_toan_canh(goc, coins or ['BTCUSDT'])
    if not dl:
        return None
    plt = _plt()
    n = len(dl)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 1.6 + 0.42 * n), dpi=110, gridspec_kw=dict(width_ratios=[1.25, 1]))
    y = list(range(n))[::-1]
    v1 = [(x['d1'] or 0) * 100 for x in dl]
    a1.barh(y, v1, color=[XANH if v >= 0 else DO for v in v1], height=0.55, label='24 giờ')
    a1.scatter([(x['d7'] or 0) * 100 for x in dl], y, color=DEN, marker='D', s=26, zorder=3, label='7 ngày')
    a1.axvline(0, color=XAM, lw=0.8)
    a1.set_yticks(y)
    a1.set_yticklabels(['%s  %s' % (_ten(x['coin']), _gia(x['gia'])) for x in dl], fontsize=9)
    for yy, v in zip(y, v1):
        a1.text(v + (0.15 if v >= 0 else -0.15), yy, ('%+.1f%%' % v).replace('.', ','), va='center', ha='left' if v >= 0 else 'right', fontsize=8)
    a1.set_title('Thay đổi giá: cột = 24 giờ, ◆ = 7 ngày (%)', fontsize=10)
    a1.grid(axis='x', alpha=0.25)
    a1.margins(x=0.18)
    mau = {1: XANH, 0: '#d1d5db', -1: DO, None: '#f3f4f6'}
    chu = {1: '▲', 0: '▬', -1: '▼', None: '·'}
    for i, x in enumerate(dl):
        for j, s in enumerate(x['xh']):
            a2.add_patch(plt.Rectangle((j, n - 1 - i), 0.94, 0.9, color=mau.get(s, mau[None])))
            a2.text(j + 0.47, n - 1 - i + 0.45, chu.get(s, '·'), ha='center', va='center', fontsize=10, color='white' if s in (1, -1) else '#374151')
    a2.set_xlim(0, len(KHUNG_XH))
    a2.set_ylim(0, n)
    a2.set_xticks([j + 0.47 for j in range(len(KHUNG_XH))])
    a2.set_xticklabels([t for _, t in KHUNG_XH], fontsize=8)
    a2.set_yticks([n - 1 - i + 0.45 for i in range(n)])
    a2.set_yticklabels([_ten(x['coin']) for x in dl], fontsize=9)
    a2.set_title('Xu hướng theo khung: xanh ▲ tăng · xám ▬ đi ngang · đỏ ▼ giảm', fontsize=10)
    for sp in a2.spines.values():
        sp.set_visible(False)
    a2.tick_params(length=0)
    fig.suptitle('TOÀN CẢNH – %s' % _t(max(x['luc'] for x in dl)).strftime('%H:%M %d/%m/%Y'), fontsize=12, fontweight='bold')
    fig.text(0.99, 0.01, GHI_CHU, ha='right', fontsize=7, color='#6b7280')
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    tang = sum(1 for x in dl if (x['d1'] or 0) > 0)
    giam_xh = sum(1 for x in dl if x['xh'][3] == -1)
    chu_thich = ('TOÀN CẢNH. Bên trái: cột là %% thay đổi giá 24 giờ (xanh tăng, đỏ giảm), hình thoi ◆ là thay đổi 7 ngày – cột và ◆ ngược phía nhau nghĩa là hôm nay đi ngược '
                 'xu thế cả tuần. Bên phải: xu hướng của từng coin ở 6 khung thời gian; cả hàng cùng màu = mọi khung đồng thuận, màu lẫn lộn = đang giằng co.\n'
                 'Lúc này: %d/%d coin tăng trong 24 giờ; %d/%d coin đang ở xu hướng GIẢM trên khung 1 ngày.\n'
                 'Lưu ý: xu hướng mô tả điều ĐANG diễn ra, không đoán được nến kế tiếp (đã đo – xem /giaithich xu hướng). %s' % (tang, n, giam_xh, n, GHI_CHU))
    return dict(anh=_png(fig, plt), chu=chu_thich)


# ====================== 2. VUNG GIA + MOC ======================
def du_lieu_vung_gia(goc, coin):
    x = ((_json(os.path.join(goc, 'reports', 'moc_gia', 'hien_tai.json')) or {}).get('coin') or {}).get(coin)
    c = _db(goc)
    if not x or not c:
        return None
    try:
        gia = [(t + GIO, v) for t, v in c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? AND open_time<? ORDER BY open_time",
                                                   (coin, x['luc'] - 8 * NGAY, x['luc']))]
        mh = {}
        for hz, t, q15, q85 in c.execute('SELECT horizon, target_ts, q15, q85 FROM forecasts WHERE symbol=? AND created_ts=(SELECT MAX(created_ts) FROM forecasts WHERE symbol=?)',
                                         (coin, coin)):
            mh[hz] = (t, q15, q85)
    except sqlite3.Error:
        mh = {}
    finally:
        c.close()
    return dict(x=x, gia=gia[-168:], mo_hinh=mh) if len(gia) >= 24 else None


def anh_vung_gia(goc=None, coin='BTCUSDT', dl=None):
    goc = goc or GOC
    dl = dl or du_lieu_vung_gia(goc, coin)
    if not dl:
        return None
    import lavita_bien_do as BD
    plt = _plt()
    import matplotlib.dates as mdates
    x, luc = dl['x'], dl['x']['luc']
    g0 = x['gia']
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=110)
    ax.plot([_t(t) for t, _ in dl['gia']], [v for _, v in dl['gia']], color=DEN, lw=1.4, label='Giá đóng nến 1 giờ')
    moc_t = [_t(luc)] + [_t(luc + H * GIO) for _, _, H in BD.KHUNG]

    def cot(bo, k):
        return [g0] + [((bo.get(key) or {}).get('70') or {}).get(k, g0) for key, _, _ in BD.KHUNG]
    b, b0 = x['bien_do'], x.get('bien_do_chua_dc') or {}
    ax.fill_between(moc_t, cot(b, 'duoi'), cot(b, 'tren'), color=CAM, alpha=0.20, lw=0, label='Biên độ dao động 70% (cao / thấp nhất cả khung)')
    ax.fill_between(moc_t, cot(b, 'dong_duoi'), cot(b, 'dong_tren'), color=CAM, alpha=0.42, lw=0, label='Giá đóng 70% (thống kê)')
    if b0:
        ax.plot(moc_t, cot(b0, 'tren'), color=XAM, lw=1, ls='--', label='Biên độ 70% chưa điều chỉnh')
        ax.plot(moc_t, cot(b0, 'duoi'), color=XAM, lw=1, ls='--')
    mh = sorted((v for v in dl['mo_hinh'].values() if luc < v[0] <= luc + 169 * GIO), key=lambda v: v[0])
    if mh:
        ax.plot([_t(luc)] + [_t(v[0]) for v in mh], [g0] + [v[1] for v in mh], color=LAM, lw=1.3, ls=':', label='Giá đóng 70% (mô hình)')
        ax.plot([_t(luc)] + [_t(v[0]) for v in mh], [g0] + [v[2] for v in mh], color=LAM, lw=1.3, ls=':')
    ax.axvline(_t(luc), color=XAM, lw=0.8)
    lo, hi = min(cot(b, 'duoi') + [v for _, v in dl['gia']]), max(cot(b, 'tren') + [v for _, v in dl['gia']])
    bien = (hi - lo) * 0.06
    tren = [m for m in x['moc'] if m['cach'] > 0 and m['gia'] <= hi + bien][-3:]
    duoi = [m for m in x['moc'] if m['cach'] < 0 and m['gia'] >= lo - bien][:3]
    phai = _t(luc + 168 * GIO)
    for m in tren + duoi:
        k = (m['khung'].get('1d') or {}).get('xs')
        mau = DO if m['cach'] > 0 else XANH
        ax.axhline(m['gia'], color=mau, lw=0.9, ls='-', alpha=0.75)
        ax.text(phai, m['gia'], ' %s  %s · chạm 1 ngày %s' % (_gia(m['gia']), m['ten'].split(' = ')[0], '–' if k is None else 'dưới 1%' if k < 0.01 else '%d%%' % round(k * 100)),
                va='bottom', ha='right', fontsize=7.5, color=mau)
    ax.set_ylim(lo - bien, hi + bien)
    ax.set_title('%s – giá 7 ngày qua và vùng giá đến 1 tuần tới (giá %s lúc %s)' % (_ten(coin), _gia(g0), _t(luc).strftime('%H:%M %d/%m')), fontsize=11)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
    ax.grid(alpha=0.25)
    ax.legend(loc='upper left', fontsize=7.5, frameon=True, framealpha=0.85)
    fig.text(0.99, 0.01, 'Đường đỏ = kháng cự, đường xanh = hỗ trợ. Vùng không cho biết hướng. ' + GHI_CHU, ha='right', fontsize=7, color='#6b7280')
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    d1 = (b.get('1d') or {}).get('70') or {}
    cd = x['sigma'] / x['sigma_thuong'] if x.get('sigma_thuong') else None
    gan_t = tren[-1] if tren else None
    gan_d = duoi[0] if duoi else None

    def moc_cau(m, ten):
        if not m:
            return ''
        k = (m['khung'].get('1d') or {}).get('xs')
        return ' %s gần nhất: %s (%s, cách %s), khả năng chạm trong 1 ngày %s.' % (ten, _gia(m['gia']), m['ten'].split(' = ')[0], _pt(m['cach']),
                                                                                   '–' if k is None else 'dưới 1%' if k < 0.01 else '%d%%' % round(k * 100))
    chu = ('VÙNG GIÁ %s. Đường đen: giá 7 ngày qua. Bên phải vạch dọc là tương lai, đến 1 tuần tới.\n'
           '• Vùng cam NHẠT = biên độ dao động 70%%: 7/10 lần, giá cao nhất và thấp nhất của cả khung nằm trọn trong đó.\n'
           '• Vùng cam ĐẬM = giá đóng 70%%: 7/10 lần, giá ở CUỐI khung nằm trong đó.\n'
           '• Nét đứt xám = biên độ chưa điều chỉnh; chấm xanh = vùng 70%% của mô hình.\n'
           'Trong 1 ngày tới: biên độ %s – %s, giá đóng %s – %s.%s%s%s\n%s' % (
               _ten(coin), _gia(d1.get('duoi', g0)), _gia(d1.get('tren', g0)), _gia(d1.get('dong_duoi', g0)), _gia(d1.get('dong_tren', g0)),
               '' if cd is None else ' Mức dao động đang %s (%s lần mức thường).' % ('CAO' if cd >= 1.3 else 'THẤP' if cd < 0.7 else 'bình thường', ('%.1f' % cd).replace('.', ',')),
               moc_cau(gan_t, 'Kháng cự'), moc_cau(gan_d, 'Hỗ trợ'), GHI_CHU))
    return dict(anh=_png(fig, plt), chu=chu)


# ====================== 3. BTC GIUA DAY VA DINH ======================
def anh_day_dinh(goc=None, ht=None):
    goc = goc or GOC
    if ht is None:
        import lavita_btc_day_dinh as DD
        p = os.path.join(goc, 'data', 'btc.sqlite')
        if not os.path.isfile(p):
            return None
        ht = DD.hien_tai(DD._doc_dong(p, DD.MUC[-1][0] + 50))
    if not ht or not ht.get('muc'):
        return None
    plt = _plt()
    ms = ht['muc']
    n = len(ms)
    fig, ax = plt.subplots(figsize=(10, 1.5 + 0.62 * n), dpi=110)
    for i, m in enumerate(ms):
        y = n - 1 - i
        vt = (ht['gia'] - m['day']) / (m['dinh'] - m['day']) if m['dinh'] > m['day'] else 0.5
        ax.barh(y, 1, color='#e5e7eb', height=0.42)
        ax.barh(y, vt, color=LAM, height=0.42, alpha=0.55)
        ax.scatter([vt], [y], color=DEN, s=70, zorder=3)
        ax.text(-0.01, y, '%s\nđáy %s' % (m['ten'], _gia(m['day'])), ha='right', va='center', fontsize=8.5)
        ax.text(1.01, y, 'đỉnh %s' % _gia(m['dinh']), ha='left', va='center', fontsize=8.5)
        ax.text(min(max(vt, 0.08), 0.92), y + 0.33, 'cao hơn đáy %s · thấp hơn đỉnh %s' % (_pt(m['cach_day']).lstrip('+'), _pt(-m['cach_dinh']).lstrip('+')),
                ha='center', va='bottom', fontsize=7.5, color='#374151')
    ax.set_xlim(-0.24, 1.2)
    ax.set_ylim(-0.6, n - 0.2)
    ax.axis('off')
    ax.set_title('BTC đang ở đâu giữa đáy và đỉnh của từng khung – giá %s (%s)' % (_gia(ht['gia']), _t(ht['luc']).strftime('%H:%M %d/%m')), fontsize=11)
    fig.text(0.99, 0.01, 'Chấm đen = giá hiện tại. ' + GHI_CHU, ha='right', fontsize=7, color='#6b7280')
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    gan = min(ms, key=lambda m: m['cach_day'])
    chu = ('BTC GIỮA ĐÁY VÀ ĐỈNH. Mỗi thanh là một khung thời gian: đầu trái là giá thấp nhất, đầu phải là giá cao nhất của khung đó; chấm đen là giá hiện tại. '
           'Chấm sát bên trái = giá đang gần đáy của khung, sát bên phải = gần đỉnh.\n'
           'Lúc này BTC cao hơn đáy %s là %s và thấp hơn đỉnh 1 năm %s.\n'
           'Cách hiểu đúng (đã đo trên 7 năm): giá chạm đáy KHÔNG có nghĩa sẽ bật lại – sau khi thủng đáy 30 ngày, một tuần sau giá thường thấp hơn nữa; '
           'ngược lại, vượt đỉnh 1 năm thì một tháng sau giá thường cao hơn. Chi tiết: /daydinh. %s' % (
               gan['ten'], _pt(gan['cach_day']).lstrip('+'), _pt(-ms[-1]['cach_dinh']).lstrip('+'), GHI_CHU))
    return dict(anh=_png(fig, plt), chu=chu)


def bo_anh(goc=None, coins=None, coin_chinh='BTCUSDT'):
    """Bo hinh cua ban tin: toan canh, vung gia cua coin chinh, BTC giua day va dinh. Hinh nao loi / thieu du lieu thi bo qua."""
    goc = goc or GOC
    ra = []
    for ham in (lambda: anh_toan_canh(goc, coins or [coin_chinh]), lambda: anh_vung_gia(goc, coin_chinh), lambda: anh_day_dinh(goc)):
        try:
            x = ham()
        except Exception:
            x = None
        if x:
            ra.append(x)
    return ra


if __name__ == '__main__':
    tm = os.path.join(GOC, 'reports', 'hinh')
    os.makedirs(tm, exist_ok=True)
    try:
        import lavita_canh_bao_tm as CB
        ds = CB._watchlist(GOC)
    except Exception:
        ds = ['BTCUSDT']
    for i, x in enumerate(bo_anh(GOC, ds), 1):
        with open(os.path.join(tm, 'hinh_%d.png' % i), 'wb') as f:
            f.write(x['anh'])
        with open(os.path.join(tm, 'hinh_%d.txt' % i), 'w', encoding='utf-8') as f:
            f.write(x['chu'])
        print('hinh_%d.png' % i, len(x['anh']), 'byte,', len(x['chu']), 'ky tu')
