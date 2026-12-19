# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - ANH BIEU DO VUNG GIA cho Telegram (R2, 21/11/2026). Can matplotlib (moi truong .venv). Chi doc data\btc.sqlite.
ve(goc, 'BTCUSDT') -> bytes PNG: gia dong nen 1 gio 7 ngay gan nhat + quat du bao (vung 70% / 90% den 1 tuan toi) | None neu chua co du lieu.
"""
import datetime as _dt
import io, os, sqlite3

GIO, NGAY = 3600000, 86400000
KHUNG = ['1h', '4h', '8h', '1d', '1w']


def du_lieu(goc, sym, ngay=7):
    """-> dict(gia=[(ts dong nen, close)], vung=[(target_ts, q05, q15, q50, q85, q95)], lap, gia_lap) | None."""
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=15)
    try:
        m = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='1h'", (sym,)).fetchone()[0]
        if m is None:
            return None
        gia = [(t + GIO, v) for t, v in c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? ORDER BY open_time",
                                                   (sym, m - ngay * NGAY))]
        vung, lap, gia_lap = [], None, None
        for h in KHUNG:
            r = c.execute('SELECT created_ts, target_ts, price_now, q05, q15, q50, q85, q95 FROM forecasts WHERE symbol=? AND horizon=? ORDER BY created_ts DESC LIMIT 1',
                          (sym, h)).fetchone()
            if r:
                lap, gia_lap = max(lap or 0, r[0]), r[2]
                vung.append((r[1],) + tuple(r[3:]))
    finally:
        c.close()
    return dict(gia=gia, vung=sorted(vung), lap=lap, gia_lap=gia_lap)


def ket_luan(dl):
    """Nhom C: 1 cau ket luan cho anh / chu thich: vung 70% va 90% xa nhat (1 tuan) + trung vi."""
    if not dl or not dl['vung']:
        return 'Chưa có dự báo; chỉ có giá 7 ngày qua'
    from lavita.tin import lavita_mau as M
    v = dl['vung'][-1]
    ten = {k: n for k, n in zip(KHUNG, ['1 giờ', '4 giờ', '8 giờ', '1 ngày', '1 tuần'])}
    so = len(dl['vung'])
    return 'Đến %s tới: 7/10 lần giá cuối khung trong %s – %s, 9/10 lần trong %s – %s; giá giữa %s' % (
        list(ten.values())[min(so, 5) - 1], M.gia(v[2]), M.gia(v[4]), M.gia(v[1]), M.gia(v[5]), M.gia(v[3]))


def ve(goc, sym, dl=None):
    dl = dl or du_lieu(goc, sym)
    if not dl or len(dl['gia']) < 24:
        return None
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    f = lambda ms: _dt.datetime.fromtimestamp(ms / 1000)          # noqa: E731
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=110)
    try:
        ax.plot([f(t) for t, _ in dl['gia']], [v for _, v in dl['gia']], color='#1f2937', lw=1.3, label='Giá đóng nến 1 giờ')
        if dl['vung'] and dl['lap']:
            x = [f(dl['lap'])] + [f(v[0]) for v in dl['vung']]
            g0 = dl['gia_lap']
            cot = lambda i: [g0] + [v[i] for v in dl['vung']]      # noqa: E731
            ax.fill_between(x, cot(1), cot(5), color='#2563eb', alpha=0.15, lw=0, label='Vùng 90%')
            ax.fill_between(x, cot(2), cot(4), color='#2563eb', alpha=0.30, lw=0, label='Vùng 70%')
            ax.plot(x, cot(3), color='#2563eb', lw=1, ls='--', label='Trung vị')
            ax.axvline(f(dl['lap']), color='#9ca3af', lw=0.8, ls=':')
            from lavita.tin import lavita_mau as M0                 # bo sung 19/12/2026: gia tri tung duong o mep phai + diem 1 ngay + gia hien tai
            ax.set_ylim(*ax.get_ylim())
            M0.nhan_phai(ax, [(cot(5)[-1], '90% trên', '#1e40af'), (cot(1)[-1], '90% dưới', '#1e40af'), (cot(4)[-1], '70% trên', '#1d4ed8'),
                              (cot(2)[-1], '70% dưới', '#1d4ed8'), (cot(3)[-1], 'giá giữa', '#2563eb')], x[-1])
            v1 = next((i for i, v in enumerate(dl['vung'], 1) if v[0] - dl['lap'] >= 23 * GIO), None)
            if v1 and v1 < len(x) - 1:
                M0.diem_gia(ax, x[v1], [(cot(2)[v1], '#1d4ed8'), (cot(4)[v1], '#1d4ed8')])
                ax.annotate('1 ngày tới', xy=(x[v1], ax.get_ylim()[1]), xytext=(0, -10), textcoords='offset points', ha='center', fontsize=7, color='#6b7280')
            ax.annotate('giá %s' % M0.gia(dl['gia'][-1][1]), xy=(f(dl['gia'][-1][0]), dl['gia'][-1][1]), xytext=(-6, 8), textcoords='offset points', ha='right',
                        fontsize=8, fontweight='bold', color='#1f2937', bbox=dict(facecolor='white', edgecolor='none', alpha=0.8, pad=0.5))
        from lavita.tin import lavita_mau as M                     # nhom C (19/12/2026): khung anh theo mau chung
        ax.set_title('Giá 7 ngày qua và vùng dự báo đến 1 tuần tới', fontsize=9.5, loc='left')
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
        ax.grid(alpha=0.25)
        ax.legend(loc='upper left', fontsize=8, frameon=False)
        fig.tight_layout(rect=M.anh_khung(fig, 'DỰ BÁO ' + (sym[:-4] if sym.endswith('USDT') else sym), ket_luan(dl), dl['lap'] or dl['gia'][-1][0],
                                          'Vùng 70% / 90%: khả năng giá cuối khung nằm trong vùng'))
        b = io.BytesIO()
        fig.savefig(b, format='png')
        return b.getvalue()
    finally:
        plt.close(fig)
