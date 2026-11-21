# -*- coding: utf-8 -*-
"""ADX (TANG/GIAM/KHONG RO) x du bao mo hinh (p_up) -> gia thuc te. Dung kiem dinh lui (du bao khong nhin truoc)."""
import sys
import numpy as np
import pandas as pd
WT, GOC = sys.argv[1], sys.argv[2]
sys.path.insert(0, WT)
from lavita.nghien_cuu import lavita_so_xu_huong as SX
from btcf import trend

GIO = 3600 * 1000
H = {'1h': 1, '4h': 4, '8h': 8, '1d': 24, '1w': 168}
for sym in sys.argv[3].split(','):
    d = pd.read_csv('%s/reports/kiem_dinh_lui_%s.csv' % (GOC, sym))
    kl = SX.doc_nen(GOC + '/data/btc.sqlite', sym)
    print('\n=====', sym, '| du bao tu', pd.Timestamp(d.t.min(), unit='ms').date(), 'den', pd.Timestamp(d.t.max(), unit='ms').date(), '| mo_hinh:', dict(d.mo_hinh.value_counts()))
    for key in H:
        x = d[d.khung == key].sort_values('t')
        if x.empty:
            continue
        tf = trend.FRAME_BY_KEY[key]
        b = trend.bars(kl, tf)
        st = pd.Series(SX.adx(b.high.values, b.low.values, b.close.values), index=trend.bar_end(b.index, tf).as_unit('ms').astype('int64'))
        # mau khong chong lan: cach nhau >= do dai khung
        giu, cuoi = [], -1
        for i, t in enumerate(x.t.values):
            if t - cuoi >= H[key] * GIO:
                giu.append(i)
                cuoi = t
        x = x.iloc[giu]
        vt = np.searchsorted(st.index.values, x.t.values, side='right') - 1     # nen khung DA DONG gan nhat <= luc du bao
        a = st.values[np.clip(vt, 0, None)]
        len_ = (x.y.values > x.gia.values)
        r = x.y.values / x.gia.values - 1
        mh = np.where(x.p_up.values > 0.5, 1, -1)
        print('-- %s: %d mau khong chong lan | gia tang %.1f%% so lan | mo hinh du bao tang %.0f%% so lan, dung chieu %.1f%%' % (
            key, len(x), len_.mean() * 100, (mh == 1).mean() * 100, ((mh == 1) == len_).mean() * 100))
        for ta, ten_a in ((1, 'ADX TANG'), (-1, 'ADX GIAM'), (0, 'ADX KHONG RO')):
            dong = '   %-13s' % ten_a
            for tm, ten_m in ((1, 'mo hinh TANG'), (-1, 'mo hinh GIAM'), (None, 'bat ke')):
                m = (a == ta) & (True if tm is None else mh == tm)
                dong += ' | %s: n=%d tang %s tb %s' % (ten_m, m.sum(), '%.0f%%' % (len_[m].mean() * 100) if m.sum() else '-', '%+.2f%%' % (r[m].mean() * 100) if m.sum() else '-')
            print(dong)
