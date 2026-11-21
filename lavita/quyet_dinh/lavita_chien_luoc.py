# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - CHIEN LUOC DA KIEM THU CHO TUNG COIN (R1, 21/11/2026)

Cau hoi: voi moi coin top 50, co quy tac vao / ra (chi mua, spot) nao GIU DUOC ket qua tren du lieu no chua "thay" khong?
Thu nhieu quy tac tren nhieu coin thi chac chan co quy tac "thang cao" do may -> phai qua du 4 cua:
  1. Bo quy tac CO DINH khai bao truoc (QUY_TAC duoi day: 9 cach vao x 3 cach ra = 27), co phi + truot gia, khop lenh o nen sau
     (dung bo may lavita_mo_phong.py - da kiem khong nhin truoc).
  2. Di toi (walk-forward): moi 90 ngay, chon quy tac tot nhat tren 365 ngay TRUOC do (chi lenh da dong), roi chi tinh lenh cua
     quy tac do trong 90 ngay SAU. Khong quy tac nao lai tren doan chon -> dung ngoai doan do. Moi con so hien thi la NGOAI MAU.
  3. So voi may rui: vao lenh NGAU NHIEN cung tan suat, cung cach ra, cung cac doan -> p = ty le lan ngau nhien >= quy tac.
     Hieu chinh thu nhieu coin: Benjamini-Hochberg (ty le phat hien sai 10%).
  4. Du mau + on dinh: >= 30 lenh ngoai mau, lai trung binh moi lenh > 0, ca 2 nua giai doan ngoai mau deu lai.
Nhan: DAT (qua ca 4) · CHUA DU BANG CHUNG (it lenh, hoac co dau hieu nhung chua qua hieu chinh) · KHONG DAT.
"Ty le thang cao" khong du: luon kem lai / lo trung binh moi lenh va so voi mua roi giu.
Chi doc data\btc.sqlite. Khong noi san, khong dat lenh. Ket qua kiem thu qua khu, khong phai khuyen nghi dau tu.
Chay: .venv\Scripts\python.exe lavita_chien_luoc.py [--coin BTCUSDT,ETHUSDT] [--ngau_nhien 200]   -> reports\chien_luoc\ket_qua.json
"""
import json, math, os, sys, time

import numpy as np

import lavita_mo_phong as MP

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO = 3600000
NGAY_TOI_DA, NGAY_CHON, NGAY_CHAM = 1460, 365, 90
LENH_TOI_THIEU_CHON, LENH_TOI_THIEU_DAT, FDR = 8, 30, 0.10
VAO_DS = [dict(vao='ngoai_vung_duoi', vung=90, vung_khung=24), dict(vao='ngoai_vung_duoi', vung=70, vung_khung=24),
          dict(vao='ngoai_vung_tren', vung=90, vung_khung=24), dict(vao='pha_dinh', vao_n=24), dict(vao='pha_dinh', vao_n=168),
          dict(vao='giam_manh', vao_n=24, vao_pct=10), dict(vao='giam_manh', vao_n=24, vao_pct=5),
          dict(vao='tren_tb', vao_n=24), dict(vao='tren_tb', vao_n=168)]
RA_DS = [dict(ra_giu=72), dict(ra_giu=168, ra_cat_lo=5, ra_chot_loi=10), dict(ra_giu=24, ra_cat_lo=3)]
QUY_TAC = [dict(a, **b) for a in VAO_DS for b in RA_DS]
GHI_CHU = ('Kết quả kiểm thử trên dữ liệu quá khứ (ngoài mẫu, có phí và trượt giá). Quá khứ không bảo đảm tương lai; quy tắc ĐẠT vẫn có thể thôi hiệu quả. '
           'Tham khảo, không phải khuyến nghị đầu tư.')


def ten_quy_tac(ch):
    vao = MP.VAO[ch['vao']].split(' (')[0].replace('N giờ', '%d giờ' % ch['vao_n']).replace('X%', '%g%%' % ch['vao_pct'])
    if 'vùng' in vao:
        vao += ' %d%% khung %s' % (ch['vung'], MP.KHUNG_VUNG[ch['vung_khung']])
    ra = ['giữ tối đa %d giờ' % ch['ra_giu']]
    if ch['ra_cat_lo']:
        ra.append('cắt lỗ %g%%' % ch['ra_cat_lo'])
    if ch['ra_chot_loi']:
        ra.append('chốt lời %g%%' % ch['ra_chot_loi'])
    return vao + ' → ' + ', '.join(ra)


# ---------- ham thuan ----------
def wilson(thang, n, z=1.96):
    """Khoang tin cay 95% cua ty le thang."""
    if not n:
        return None
    p = thang / n
    a = z * z / n
    giua, rong = (p + a / 2) / (1 + a), z * math.sqrt(p * (1 - p) / n + a / (4 * n)) / (1 + a)
    return [max(0.0, giua - rong), min(1.0, giua + rong)]


def bh(ps, q=FDR):
    """Benjamini-Hochberg: ps = {khoa: p} -> tap khoa qua hieu chinh."""
    xs = sorted(ps.items(), key=lambda t: t[1])
    m, moc = len(xs), 0
    for i, (_, p) in enumerate(xs, 1):
        if p <= q * i / m:
            moc = i
    return {k for k, _ in xs[:moc]}


def chon(lenh_theo_qt, a, tu):
    """Chon quy tac tot nhat tren [tu, a): chi lenh da DONG truoc a. -> chi so quy tac | None (khong cai nao lai / du lenh)."""
    tot, diem_tot = None, 0.0
    for i, ds in enumerate(lenh_theo_qt):
        r = [x['lai'] for x in ds if x['vao'] >= tu and x['ra'] < a]
        if len(r) < LENH_TOI_THIEU_CHON:
            continue
        diem = sum(math.log(1 + v) for v in r)
        if diem > diem_tot:
            tot, diem_tot = i, diem
    return tot


def di_toi(lenh_theo_qt, bd, n, chon_gio=NGAY_CHON * 24, cham_gio=NGAY_CHAM * 24):
    """-> ds doan: dict(a, b, qt (chi so | None), lenh (cac lenh ngoai mau cua doan))."""
    doan, a = [], bd + chon_gio
    while a < n - 24:
        b = min(n, a + cham_gio)
        i = chon(lenh_theo_qt, a, a - chon_gio)
        doan.append(dict(a=a, b=b, qt=i, lenh=[x for x in lenh_theo_qt[i] if a <= x['vao'] < b] if i is not None else []))
        a = b
    return doan


def thong_ke(lai):
    """lai: ds loi suat tung lenh theo thu tu thoi gian."""
    n = len(lai)
    if not n:
        return dict(so_lenh=0, ty_le_thang=None, khoang=None, lai_tb=None, lai=0.0, sut_giam=0.0, thang_tb=None, thua_tb=None)
    r = np.array(lai)
    von = np.cumprod(1 + r)
    thang = int((r > 0).sum())
    return dict(so_lenh=n, ty_le_thang=thang / n, khoang=wilson(thang, n), lai_tb=float(r.mean()), lai=float(von[-1] - 1),
                sut_giam=float(np.min(von / np.maximum.accumulate(np.concatenate(([1.0], von)))[1:] - 1)) if n else 0.0,
                thang_tb=float(r[r > 0].mean()) if thang else None, thua_tb=float(r[r <= 0].mean()) if thang < n else None)


def ngau_nhien(o, h, l, c, doan, qt_tt, so_lan, rng):
    """Vao lenh ngau nhien cung tan suat, cung cach ra, cung doan. -> mang loi suat gop cua tung lan."""
    ra = np.ones(so_lan)
    for d in doan:
        if d['qt'] is None or not d['lenh']:
            continue
        ch, tin_ra = qt_tt[d['qt']]
        a, b = d['a'], d['b']
        giu = sum(x['ra'] - x['vao'] for x in d['lenh'])
        p = len(d['lenh']) / max(1, (b - a) - giu)
        for k in range(so_lan):
            s = np.zeros(b, bool)
            s[a:b] = rng.random(b - a) < p
            ds, _, _ = MP.chay_lenh(o[:b], h[:b], l[:b], c[:b], s, tin_ra[:b], a, ch)
            for x in ds:
                ra[k] *= 1 + x['lai']
    return ra - 1


# ---------- 1 coin ----------
def kiem_coin(df, coin, so_lan=200, seed=0):
    """df: nen 1 gio (t, o, h, l, c) da gom phan khoi dong. -> dict ket qua 1 coin (chua co nhan - nhan gan khi tong hop)."""
    them = MP.CUA_SO_VUNG + 2 * 168 + 48
    n = len(df)
    if n < them + (NGAY_CHON + 2 * NGAY_CHAM) * 24:
        return dict(coin=coin, co=False, ly_do='Chưa đủ lịch sử (cần khoảng %d ngày nến 1 giờ, có %d)' % ((them + (NGAY_CHON + 2 * NGAY_CHAM) * 24) // 24, n // 24))
    o, h, l, c = (df[k].to_numpy(float) for k in ('o', 'h', 'l', 'c'))
    t = df['t'].to_numpy(np.int64)
    bd = them
    lenh_theo_qt, qt_tt = [], []
    for r in QUY_TAC:
        ch = MP.chuan_hoa(dict(r, coin='BTCUSDT', ngau_nhien=0))    # ten coin khong anh huong phep tinh (ma 1 ky tu nhu UUSDT bi bo kiem cu tu choi)
        sig, tin_ra = MP.chi_bao(df, ch)
        ds, _, _ = MP.chay_lenh(o, h, l, c, sig, tin_ra, bd, ch)
        lenh_theo_qt.append([x for x in ds if not x['mo']])
        qt_tt.append((ch, tin_ra, sig))
    doan = di_toi(lenh_theo_qt, bd, n)
    lenh = [x for d in doan for x in d['lenh']]
    tk = thong_ke([x['lai'] for x in lenh])
    a0, b1 = doan[0]['a'], doan[-1]['b']
    giua = (a0 + b1) // 2
    nua = [float(np.prod([1 + x['lai'] for x in lenh if lo <= x['vao'] < hi]) - 1) for lo, hi in ((a0, giua), (giua, b1))]
    p = None
    if lenh:
        rnd = ngau_nhien(o, h, l, c, doan, [(ch, tr) for ch, tr, _ in qt_tt], so_lan, np.random.default_rng(seed))
        p = float((1 + (rnd >= tk['lai']).sum()) / (1 + so_lan))
    dem = {}
    for d in doan:
        if d['qt'] is not None:
            dem[d['qt']] = dem.get(d['qt'], 0) + 1
    nay = chon(lenh_theo_qt, n, n - NGAY_CHON * 24)                  # quy tac se dung cho doan dang dien ra
    return dict(coin=coin, co=True, tu=int(t[a0]), den=int(t[b1 - 1] + GIO), so_doan=len(doan), doan_dung_ngoai=sum(1 for d in doan if d['qt'] is None),
                ngoai_mau=tk, nua=nua, mua_giu=float(c[b1 - 1] / o[a0] - 1), p_ngau_nhien=p,
                hay_chon=[dict(ten=ten_quy_tac(qt_tt[i][0]), so_doan=k) for i, k in sorted(dem.items(), key=lambda x: -x[1])[:3]],
                hien_tai=dict(ten=ten_quy_tac(qt_tt[nay][0]), dieu_kien_vao=bool(qt_tt[nay][2][-1]), nen_cuoi=int(t[-1] + GIO),
                              cau_hinh={k: qt_tt[nay][0][k] for k in ('vao', 'vao_n', 'vao_pct', 'vung', 'vung_khung', 'ra_giu', 'ra_cat_lo', 'ra_chot_loi')})
                if nay is not None else None)


# ---------- gan nhan + tong hop ----------
def gan_nhan(ds):
    """Them nhan / ly_do cho tung coin (BH tren cac coin co lenh ngoai mau)."""
    qua = bh({x['coin']: x['p_ngau_nhien'] for x in ds if x.get('co') and x.get('p_ngau_nhien') is not None})
    for x in ds:
        if not x.get('co'):
            x['nhan'], x['ly_do_nhan'] = 'khong_du_du_lieu', x.get('ly_do', '')
            continue
        tk, ly = x['ngoai_mau'], []
        if tk['so_lenh'] < LENH_TOI_THIEU_DAT:
            ly.append('chỉ %d lệnh ngoài mẫu (cần ≥ %d)' % (tk['so_lenh'], LENH_TOI_THIEU_DAT))
        if tk['so_lenh'] and tk['lai_tb'] <= 0:
            ly.append('lãi trung bình mỗi lệnh không dương')
        if tk['so_lenh'] and min(x['nua']) <= 0:
            ly.append('một trong hai nửa giai đoạn không lãi')
        if x['coin'] not in qua:
            ly.append('chưa hơn được vào lệnh ngẫu nhiên sau khi hiệu chỉnh vì thử nhiều coin' if x['p_ngau_nhien'] is not None else 'không có lệnh ngoài mẫu')
        x['qua_hieu_chinh'] = x['coin'] in qua
        if not ly:
            x['nhan'] = 'dat'
        elif tk['so_lenh'] and tk['lai_tb'] > 0 and (tk['so_lenh'] < LENH_TOI_THIEU_DAT or (min(x['nua']) > 0 and (x['p_ngau_nhien'] or 1) < 0.2)):
            x['nhan'] = 'chua_du'
        else:
            x['nhan'] = 'khong_dat'
        x['ly_do_nhan'] = '; '.join(ly) or 'qua đủ 4 điều kiện'
    return ds


def _file(goc=None):
    return os.path.join(goc or GOC, 'reports', 'chien_luoc', 'ket_qua.json')


def doc(goc=None):
    try:
        with open(_file(goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def luu(ds, goc=None, dang_chay=None, so_lan=200):
    ds = gan_nhan(sorted(ds, key=lambda x: x['coin']))
    dem = {k: sum(1 for x in ds if x['nhan'] == k) for k in ('dat', 'chua_du', 'khong_dat', 'khong_du_du_lieu')}
    kq = dict(tao_luc=int(time.time() * 1000), dang_chay=dang_chay, so_quy_tac=len(QUY_TAC), ngau_nhien=so_lan, dem=dem, ds=ds, ghi_chu=GHI_CHU,
              tham_so=dict(ngay_chon=NGAY_CHON, ngay_cham=NGAY_CHAM, lenh_toi_thieu=LENH_TOI_THIEU_DAT, fdr=FDR))
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False)
    os.replace(p + '.tam', p)
    return kq


def chay(coins, goc=None, db_path=None, so_lan=200, in_ra=print):
    goc = goc or GOC
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    cu = {x['coin']: x for x in ((doc(goc) or {}).get('ds') or [])}
    them = MP.CUA_SO_VUNG + 2 * 168 + 48
    for i, s in enumerate(coins, 1):
        t0 = time.time()
        try:
            df = MP.doc_nen(db_path, s, NGAY_TOI_DA, them)
            cu[s] = kiem_coin(df, s, so_lan, seed=sum(map(ord, s)))
        except ValueError as e:
            cu[s] = dict(coin=s, co=False, ly_do=str(e))
        luu(list(cu.values()), goc, dang_chay='%d/%d' % (i, len(coins)) if i < len(coins) else None, so_lan=so_lan)
        x = cu[s]
        in_ra('%d/%d %s %s (%.0fs)' % (i, len(coins), s, ('%d lenh, lai tb %s, p=%s' % (x['ngoai_mau']['so_lenh'], x['ngoai_mau']['lai_tb'], x['p_ngau_nhien'])) if x.get('co') else x['ly_do'], time.time() - t0))
    return doc(goc)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    if '--coin' in argv:
        coins = [s.strip().upper() for s in argv[argv.index('--coin') + 1].split(',') if s.strip()]
    else:
        with open(os.path.join(GOC, 'data', 'universe.json'), encoding='utf-8') as f:
            coins = [c['symbol'] for c in json.load(f)['coins']]
    kq = chay(coins, so_lan=int(argv[argv.index('--ngau_nhien') + 1]) if '--ngau_nhien' in argv else 200)
    print('XONG', kq['dem'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
