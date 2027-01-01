# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - SO BAI HOC (01/01/2027): nhan xet sau moi bao cao / nhan dinh -> theo doi -> quy tac hoac bac bo.

  - Bai do nguoi / Claude ghi bat dau o bac 'nhan_xet'. Len 'quy_tac' hoac 'bac_bo' phai co so lan kiem >= 30 va ly do.
  - Hang cua tung loai bao cao va quy tac da thu duoc dong bo tu dong moi bao cao ngay; chi ghi khi DOI hang.
  - So nay khong tu sua ma, skill hay lenh giao dich nao.
Tep: data/so_bai_hoc.json. Chay:
  _python\python.exe -X utf8 giao_dien\so_bai_hoc.py                                 (xem)
  ... --them "noi dung" "nguon, vd nhat ky #36"
  ... --bac MA theo_doi|quy_tac|bac_bo SO_LAN "ly do"
"""
import json, os, sys, threading, time

import manh_hon_btc as M

TEP = os.path.join(M.GOC, 'data', 'so_bai_hoc.json')
BAC = {'nhan_xet': 'Mới nhận xét', 'theo_doi': 'Đang theo dõi', 'quy_tac': 'Thành quy tắc', 'bac_bo': 'Đã bác bỏ'}
HANG = {'it': 'ít mẫu', 'kem': 'chưa hơn mốc', 'tot': 'dùng được', 'loc': 'dùng để lọc rủi ro', 'dat': 'đạt cả hai giai đoạn', 'khong': 'không đạt'}
CAN = 30
_KHOA = threading.Lock()


def doc(tep=None):
    try:
        with open(tep or TEP, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:                 # tep hong thi bao loi, khong ghi de len
        return dict(bai=[], hang={}, doi=[])


def them(chu, nguon, tep=None, luc=None):
    chu, nguon = str(chu).strip()[:500], str(nguon).strip()[:120]
    if not chu or not nguon:
        raise ValueError('Bài học phải có nội dung và nguồn')
    with _KHOA:
        d = doc(tep)
        cu = next((x for x in d['bai'] if x['chu'].lower() == chu.lower()), None)
        if cu:
            return cu
        x = dict(ma=max([b['ma'] for b in d['bai']] or [0]) + 1, luc=luc or int(time.time() * 1000), chu=chu, nguon=nguon, bac='nhan_xet', n=0, ly_do='')
        d['bai'].append(x)
        M._ghi(tep or TEP, d)
        return x


def doi_bac(ma, bac, n, ly_do, tep=None, luc=None):
    n, ly_do = int(n), str(ly_do).strip()[:500]
    if bac not in BAC or not ly_do:
        raise ValueError('Cần bậc hợp lệ và lý do')
    if bac in ('quy_tac', 'bac_bo') and n < CAN:
        raise ValueError('Cần ít nhất %d lần kiểm, mới có %d' % (CAN, n))
    with _KHOA:
        d = doc(tep)
        x = next((b for b in d['bai'] if b['ma'] == int(ma)), None)
        if not x:
            raise ValueError('Không có bài học %s' % ma)
        if x['bac'] != bac:
            d['doi'].append(dict(luc=luc or int(time.time() * 1000), chu='%s: %s → %s' % (x['chu'], BAC[x['bac']].lower(), BAC[bac].lower())))
        x.update(bac=bac, n=n, ly_do=ly_do)
        M._ghi(tep or TEP, d)
        return x


def dong_bo(ds, cl, luc, tep=None):
    """So hang moi voi hang da ghi -> [cau mo ta tung thay doi]. Lan dau chi ghi, khong bao."""
    moi = {x['ten']: x['muc'] for x in ds}
    moi.update({x['ten']: x['ket'] for x in (cl or {}).get('ds', [])})
    with _KHOA:
        d = doc(tep)
        ra = ['%s: %s → %s.' % (t, HANG[d['hang'][t]], HANG[h]) for t, h in moi.items() if t in d['hang'] and d['hang'][t] != h]
        if moi != d['hang']:
            d['hang'].update(moi)
            d['doi'] = (d['doi'] + [dict(luc=luc, chu=x) for x in ra])[-200:]
            M._ghi(tep or TEP, d)
    return ra


def xem(tep=None):
    d = doc(tep)
    tt = list(BAC)
    return dict(bai=sorted((dict(x, ten_bac=BAC[x['bac']]) for x in d['bai']), key=lambda x: ((2, 1, 0, 3)[tt.index(x['bac'])], -x['luc'])), doi=d['doi'][::-1][:10])


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if not a:
        r = xem()
    elif a[0] == '--them' and len(a) == 3:
        r = them(a[1], a[2])
    elif a[0] == '--bac' and len(a) == 5:
        r = doi_bac(*a[1:])
    else:
        sys.exit(__doc__)
    print(json.dumps(r, ensure_ascii=False, indent=1))
