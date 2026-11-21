# -*- coding: utf-8 -*-
"""LAVITA P2 (20/11/2026) - SO CHAMPION / CHALLENGER tren ket qua kiem dinh lui (de xuat chay hang tuan, CHUA gan lich).

So 2 thu muc CSV kiem dinh lui (cung coin x khung, chi tinh cac moc du bao CHUNG):
  --champion reports\\p2\\goc_365d  --challenger reports\\p2\\arc_365d
Hoac challenger = hieu chuan vung thich nghi tinh tren chinh CSV champion:  --hieu_chuan [--cua_so 90] [--rieng_coin]
In bang + ghi reports\\p2\\champion_<ten>.json. Chi ghi so phien ban vao models\\ khi co --ghi_so (mac dinh KHONG).

De xuat lich tuan (anh duyet roi moi gan): Chu nhat 02:00 chay lavita_kiem_dinh_lui.py (champion) +
lavita_p2_thu_nghiem.py (challenger) roi script nay; challenger thang 2 tuan lien tiep moi thay.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))

import pandas as pd         # noqa: E402

from btcf.config import HORIZONS, load_config        # noqa: E402
from btcf.hieu_chuan import hieu_chuan_lui           # noqa: E402
from btcf.phien_ban import ghi_ket_qua, quyet_dinh   # noqa: E402
from lavita_kiem_dinh_lui import COT_Q, chi_so_vung  # noqa: E402

COT_A = ['a05', 'a15', 'a50', 'a85', 'a95']


def doc(thu_muc: Path) -> pd.DataFrame:
    ds = []
    for p in sorted(Path(thu_muc).glob('kiem_dinh_lui_*.csv')):
        try:
            d = pd.read_csv(p)
        except pd.errors.EmptyDataError:
            continue
        if len(d):
            ds.append(d)
    return pd.concat(ds) if ds else pd.DataFrame()


def so_sanh(A: pd.DataFrame, B: pd.DataFrame | None, hc: dict | None = None) -> list[dict]:
    """A = champion; B = challenger (cung cot) hoac None + hc = tham so hieu chuan thich nghi."""
    ra = []
    for hz in HORIZONS:
        a = A[A.khung == hz]
        if a.empty:
            continue
        if hc is not None:
            b = hieu_chuan_lui(a, HORIZONS[hz], **hc)
            a = b
            cot_b = COT_A
        else:
            b = B[B.khung == hz]
            k = ['symbol', 't']
            chung = a[k].merge(b[k], on=k)
            a = a.merge(chung, on=k)
            b = b.merge(chung, on=k)
            cot_b = COT_Q
        for s in sorted(a.symbol.unique()):
            c1 = chi_so_vung(a[a.symbol == s], COT_Q)
            c2 = chi_so_vung(b[b.symbol == s], cot_b)
            ra.append(dict(symbol=s, khung=hz, champion=c1, challenger=c2, **quyet_dinh(c1, c2, hz)))
    return ra


def in_bang(rows):
    print('%-9s %-3s %5s | %-15s %7s | %-15s %7s | %s' % ('coin', 'khung', 'n', 'cũ 70/90', 'IS', 'mới 70/90', 'IS', 'kết luận'))
    for r in rows:
        c, n = r['champion'], r['challenger']
        print('%-9s %-3s %5d | %5.1f / %5.1f %7.4f | %5.1f / %5.1f %7.4f | %s – %s' % (
            r['symbol'].replace('USDT', ''), r['khung'], c['n'], c['hit70'] * 100, c['hit90'] * 100, c['is70'] + c['is90'],
            n['hit70'] * 100, n['hit90'] * 100, n['is70'] + n['is90'], 'THẮNG' if r['thang'] else 'giữ cũ', r['ly_do']))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--champion', default=str(GOC / 'reports'))
    ap.add_argument('--challenger', default='')
    ap.add_argument('--hieu_chuan', action='store_true')
    ap.add_argument('--cua_so', type=float, default=90)
    ap.add_argument('--rieng_coin', action='store_true')
    ap.add_argument('--ten', default='')
    ap.add_argument('--ghi_so', action='store_true', help='ghi ket qua vao models\\<COIN>\\phien_ban.json')
    a = ap.parse_args(argv)
    A = doc(Path(a.champion))
    if a.hieu_chuan:
        ten = a.ten or 'hieu_chuan_%dd_%s' % (a.cua_so, 'rieng' if a.rieng_coin else 'gop')
        rows = so_sanh(A, None, dict(cua_so_ngay=a.cua_so, gop_coin=not a.rieng_coin))
    else:
        ten = a.ten or Path(a.challenger).name
        rows = so_sanh(A, doc(Path(a.challenger)))
    in_bang(rows)
    ra = GOC / 'reports' / 'p2'
    ra.mkdir(parents=True, exist_ok=True)
    (ra / ('champion_%s.json' % ten)).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    if a.ghi_so:
        cfg = load_config()
        for r in rows:
            ghi_ket_qua(cfg.model_dir, r['symbol'], r['khung'], ten, r['champion'], r['challenger'],
                        dict(thang=r['thang'], ly_do=r['ly_do']))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
