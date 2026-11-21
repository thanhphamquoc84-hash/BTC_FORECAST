# -*- coding: utf-8 -*-
"""P2 "huong 3" - THEO DOI hang tuan ung vien khung 1 tuan: sigma tron IV 75% (thay vi 50%) cho BTC / ETH.

So tren CUNG moc voi DU BAO THAT da den han (bang forecasts cua CSDL chinh, mo CHI DOC): champion = vung da phat hanh,
challenger = vung IV 75% dung lai dung tai moc do, chi tu du lieu da biet (walk-forward, hoc lai moi 30 ngay).
Day la so sanh thuan tuong lai (du bao phat hanh SAU khi de xuat) -> khong bi chon loc sau khi xem ket qua.
Moi lan chay ghi 1 dong vao reports/p2/theo_doi_iv_1w.json. Quy tac de xuat thay: challenger THANG (btcf.phien_ban.quyet_dinh)
o ca 2 coin trong >= 4 lan ghi hang tuan lien tiep VA da co >= 8 tuan du bao den han. Khong ghi CSDL, khong goi mang, khong doi mo hinh.

  .venv/Scripts/python.exe lavita_p2_iv_theo_doi.py            (chay moi tuan 1 lan, vd Chu nhat)
"""
import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

GOC = Path(__file__).resolve().parents[2]      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, str(GOC))
from btcf.phien_ban import quyet_dinh                                   # noqa: E402
from lavita_kiem_dinh_lui import chi_so_vung, mo_db_chi_doc             # noqa: E402
from lavita_p2_iv import COT_Q, MS, du_lieu, kiem_iv                    # noqa: E402

KHUNG, UNG_VIEN, H = '1w', 'w75', 168
BAT_DAU = '2026-11-19'          # du bao that phat hanh tu ngay nay moi tinh
CAN_TUAN, CAN_LIEN_TIEP = 8, 4


def du_bao_that(db_path, symbol, tu_ms):
    with sqlite3.connect('file:%s?mode=ro' % Path(db_path).as_posix(), uri=True) as c:
        return pd.read_sql_query(
            'SELECT created_ts AS t, price_now, q05, q15, q50, q85, q95, model FROM forecasts '
            'WHERE symbol=? AND horizon=? AND created_ts>=? ORDER BY created_ts', c, params=(symbol, KHUNG, tu_ms))


def so_sanh(that: pd.DataFrame, moi: pd.DataFrame) -> dict:
    """that: du bao da phat hanh (t, price_now, q..); moi: bang kiem_iv 1 bien the (t, gia, y, q..). Chi moc trung nhau, da den han."""
    m = moi.merge(that, on='t', suffixes=('', '_ch'))
    lech_gia = int((np.abs(m['price_now'] / m['gia'] - 1) > 1e-4).sum()) if len(m) else 0
    m = m[np.abs(m['price_now'] / m['gia'] - 1) <= 1e-4]
    if m.empty:
        return dict(n=0, lech_gia=lech_gia)
    mc = m.drop(columns=COT_Q).rename(columns={q + '_ch': q for q in COT_Q})
    c_ch, c_moi = chi_so_vung(mc, COT_Q), chi_so_vung(m, COT_Q)
    kq = quyet_dinh(c_ch, c_moi, KHUNG)
    return dict(n=len(m), lech_gia=lech_gia, tuan=round((m.t.max() - m.t.min()) / (H * MS), 1), champion=c_ch, moi=c_moi,
                ty_le_is=round((c_moi['is70'] + c_moi['is90']) / max(1e-12, c_ch['is70'] + c_ch['is90']), 4), **kq)


def ket_luan(so: list) -> str:
    def thang_ca_hai(d):
        return all(x.get('thang') for x in d['coin'].values()) and len(d['coin']) >= 2
    lt = 0
    for d in reversed(so):
        if not thang_ca_hai(d):
            break
        lt += 1
    tuan = min([x.get('tuan', 0) for x in so[-1]['coin'].values()] or [0]) if so else 0
    if lt >= CAN_LIEN_TIEP and tuan >= CAN_TUAN:
        return 'DE XUAT THAY (thang %d lan lien tiep, %.1f tuan) - cho anh duyet' % (lt, tuan)
    return 'giu mo hinh hien tai (thang lien tiep %d/%d lan, da co %.1f/%d tuan du bao den han)' % (lt, CAN_LIEN_TIEP, tuan, CAN_TUAN)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Theo doi ung vien IV 75% khung 1 tuan')
    ap.add_argument('--coin', default='BTCUSDT,ETHUSDT')
    ap.add_argument('--db', default=str(GOC / 'data' / 'btc.sqlite'), help='CSDL co bang forecasts + nen + DVOL moi nhat (mo chi doc)')
    ap.add_argument('--so', default=str(GOC / 'reports' / 'p2' / 'theo_doi_iv_1w.json'))
    ap.add_argument('--khong_ghi', action='store_true')
    a = ap.parse_args(argv)
    tu = pd.Timestamp(BAT_DAU, tz='UTC')
    tu_ms = int(tu.value // 1_000_000)
    dong = dict(ngay=time.strftime('%Y-%m-%d'), ung_vien=UNG_VIEN, coin={})
    for sym in a.coin.split(','):
        that = du_bao_that(a.db, sym, tu_ms)
        c, r1, dvol = du_lieu(mo_db_chi_doc(a.db), sym)
        ngay = int((c.index[-1] - tu).days) + 2
        d = kiem_iv(c, r1, dvol, [KHUNG], ngay, 30, sym, buoc_gio={KHUNG: 1})
        d = d[d.bien_the == UNG_VIEN] if len(d) else d
        kq = so_sanh(that, d) if len(d) else dict(n=0)
        kq['da_phat_hanh'] = int(len(that))
        dong['coin'][sym] = kq
        print('%s: phat hanh %d, den han va so duoc %d' % (sym, len(that), kq['n']), end='')
        if kq.get('champion'):
            print(' | champion trung %.1f/%.1f, IV75 trung %.1f/%.1f, IS %.3f lan -> %s' % (
                kq['champion']['hit70'] * 100, kq['champion']['hit90'] * 100, kq['moi']['hit70'] * 100, kq['moi']['hit90'] * 100,
                kq['ty_le_is'], 'THANG' if kq['thang'] else 'thua (%s)' % kq['ly_do']))
        else:
            print(' | chua co du bao den han')
    p = Path(a.so)
    try:
        so = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        so = []
    so = [x for x in so if x.get('ngay') != dong['ngay']] + [dong]
    dong['ket_luan'] = ket_luan(so)
    print('Ket luan:', dong['ket_luan'])
    if not a.khong_ghi:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())
