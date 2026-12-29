# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - OI + LONG/SHORT 100 COIN (30/12/2026): 100 hop dong USDT vinh cuu nhieu khoi luong 24 gio nhat tren Binance Futures (gom BTC).

Quy trinh (CLAUDE.md, muc "Quy tac du lieu"): lay so lieu tho 1 lan -> phan mem xep nhom va Google AI doc SONG SONG tu cung bang tho do
(Google AI khong thay ket qua cua phan mem) -> phan mem doi chieu -> Claude kiem lai -> xuat BANG_100_COIN.md cho NotebookLM.
Luu: data/top_100.json (lan moi nhat) + data/top_100.sqlite (lich su, giu 90 ngay). Lich moi gio goi --gio (Google AI cach nhau 4 gio de
con luot mien phi cho nhan dinh tung coin).
Chay: python giao_dien\top_100.py [--ai] [--gio] | --kiem tep.txt
"""
import json, os, re, sqlite3, statistics, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

import manh_hon_btc as M
import nhan_dinh_coin as N

TEP = os.path.join(M.GOC, 'data', 'top_100.json')
DB = os.path.join(M.GOC, 'data', 'top_100.sqlite')
SO_COIN, GIU_NGAY, AI_CACH_GIO = 100, 90, 4
DOI_GIA, DOI_OI = 1.0, 3.0          # % trong 24 gio: duoi muc nay coi la chua ro
NHOM = {'vao_tang': 'Vị thế mới vào, giá tăng', 'vao_giam': 'Vị thế mới vào, giá giảm', 'dong_tang': 'Vị thế đóng bớt, giá tăng',
        'dong_giam': 'Vị thế đóng bớt, giá giảm', 'khong_ro': 'Chưa rõ'}
COT = ('gia', 'gia_24h', 'kl', 'oi_usd', 'oi_1h', 'oi_4h', 'oi_24h', 'ls', 'ls_4h', 'ls_24h', 'top', 'top_24h', 'funding')
_KHOA = threading.Lock()


# ------------------------------------------------------------------ lay so lieu tho
def _chuoi(ds, cot):
    """[{timestamp, cot}] -> (ham lay gia tri cach moc cuoi n gio, lech toi da 10 phut, None neu thieu; moc cuoi)."""
    v = {int(x['timestamp']): float(x[cot]) for x in ds}
    cuoi = max(v)

    def lui(n):
        moc = cuoi - n * 3600000
        t = min(v, key=lambda x: abs(x - moc))
        return v[t] if abs(t - moc) <= 600000 else None
    return lui, cuoi


def mot_coin(sym, tk, fund, get=M._get):
    q = '?symbol=%s&period=5m&limit=290' % sym
    tho = get('/futures/data/openInterestHist' + q)
    oi, t_oi = _chuoi(tho, 'sumOpenInterest')
    ls, t_ls = _chuoi(get('/futures/data/globalLongShortAccountRatio' + q), 'longShortRatio')
    top = _chuoi(get('/futures/data/topLongShortPositionRatio' + q), 'longShortRatio')[0]
    doi = lambda n: (oi(0) / oi(n) - 1) * 100 if oi(n) else None
    return dict(sym=sym, ten=N._goc(sym), t=min(t_oi, t_ls), gia=float(tk['lastPrice']), gia_24h=float(tk['priceChangePercent']), kl=float(tk['quoteVolume']),
                oi_usd=_chuoi(tho, 'sumOpenInterestValue')[0](0), oi_1h=doi(1), oi_4h=doi(4), oi_24h=doi(24), ls=ls(0), ls_4h=ls(4), ls_24h=ls(24),
                top=top(0), top_24h=top(24), funding=fund)


def lay(get=M._get, so=SO_COIN):
    tk = get('/fapi/v1/ticker/24hr')
    ds = [M.BTC] + M.chon_coin(get('/fapi/v1/exchangeInfo'), tk, so - 1)
    tk = {x['symbol']: x for x in tk}
    fund = {x['symbol']: float(x['lastFundingRate']) * 100 for x in get('/fapi/v1/premiumIndex')}

    def mot(s):
        try:
            return mot_coin(s, tk[s], fund.get(s), get)
        except Exception:           # noqa: BLE001 - thieu 1 coin van co bang, ten coin thieu duoc ghi ro
            return s
    with ThreadPoolExecutor(6) as ex:
        kq = list(ex.map(mot, ds))
    coin = [x for x in kq if isinstance(x, dict)]
    if len(coin) < len(ds) * 0.5:
        raise RuntimeError('Chỉ lấy được %d/%d coin từ Binance, không dùng bản này' % (len(coin), len(ds)))
    return dict(luc=int(time.time() * 1000), coin=coin, thieu=[N._goc(x) for x in kq if isinstance(x, str)])


# ------------------------------------------------------------------ phan mem xep nhom
def xep_nhom(x):
    g, o = x['gia_24h'], x['oi_24h']
    if o is None or abs(g) < DOI_GIA or abs(o) < DOI_OI:
        return 'khong_ro'
    return ('vao_' if o > 0 else 'dong_') + ('tang' if g > 0 else 'giam')


def tong_hop(coin):
    ls = [x['ls'] for x in coin if x['ls'] is not None]
    cu = [x['ls_24h'] for x in coin if x['ls_24h'] is not None]
    co = [x for x in coin if x['oi_usd'] and x['oi_24h'] is not None and x['oi_24h'] > -100]
    truoc = sum(x['oi_usd'] / (1 + x['oi_24h'] / 100) for x in co)          # so hop dong 24 gio truoc, tinh theo gia hien tai
    return dict(ls_giua=statistics.median(ls) if ls else None, ls_giua_24h=statistics.median(cu) if cu else None, long_dong=sum(v > 1 for v in ls), short_dong=sum(v < 1 for v in ls),
                oi_usd=sum(x['oi_usd'] or 0 for x in coin), oi_24h=(sum(x['oi_usd'] for x in co) / truoc - 1) * 100 if truoc else None,
                nhom={k: sum(x['nhom'] == k for x in coin) for k in NHOM})


# ------------------------------------------------------------------ Google AI doc song song
PROMPT = '''Bạn là chuyên viên đọc dữ liệu phái sinh crypto, làm việc ĐỘC LẬP. Bên dưới là số liệu thô của %d hợp đồng tương lai trên Binance.
OI là tổng số hợp đồng đang mở tính theo coin. Long/short là tỷ lệ SỐ TÀI KHOẢN long so với short; "top" là tỷ lệ vị thế của nhóm trader lớn.
Hãy tự chọn 10 coin đáng chú ý nhất và xếp mỗi coin vào 1 nhóm theo thay đổi 24 giờ:
- vao_tang: OI tăng rõ, giá tăng. vao_giam: OI tăng rõ, giá giảm. dong_tang: OI giảm rõ, giá tăng. dong_giam: OI giảm rõ, giá giảm. khong_ro: thay đổi nhỏ.
Xem đúng dấu + và − của giá và OI trước khi xếp nhóm. "ly_do" dưới 25 từ, nêu tối đa 3 con số, chép đúng từ dòng của coin đó, không chép lại cả dòng. Không khuyên mua bán.
Trả về đúng 1 JSON, không thêm chữ nào:
{"dam_dong":"long" hoặc "short" hoặc "can_bang","tom_tat":"3-4 câu tiếng Việt về OI và long/short chung","coin":[{"ma":"...","nhom":"...","ly_do":"1 câu tiếng Việt"}]}

SỐ LIỆU:
'''


def dong_tho(x):
    s = lambda v, n=2: 'thiếu' if v is None else N.so(v, n)
    p = lambda v: 'thiếu' if v is None else N.pt(v)
    return '%s: giá 24 giờ %s; OI %s; OI 1 giờ %s, 4 giờ %s, 24 giờ %s; long/short %s (24 giờ trước %s); top %s (24 giờ trước %s); funding %s%%' % (
        x['ten'], p(x['gia_24h']), N.usd(x['oi_usd'] or 0), p(x['oi_1h']), p(x['oi_4h']), p(x['oi_24h']), s(x['ls']), s(x['ls_24h']), s(x['top']), s(x['top_24h']), s(x['funding'], 4))


def _so_sai(ly_do, x):
    """Con so co phan le trong ly_do khong co trong dong so lieu cua coin."""
    so = lambda t: [float(v.replace(',', '.')) for v in re.findall(r'\d+[.,]\d+', t)]
    goc = so(dong_tho(x))
    return [v for v in so(ly_do) if not any(abs(v - g) <= 0.051 for g in goc)]


def _sai_chieu(nhom, x):
    """Nhom Google AI chon trai dau voi so lieu (vd ghi 'gia tang' khi gia giam) - sai ro rang, khong phai khac nguong."""
    if nhom == 'khong_ro' or x['oi_24h'] is None:
        return False
    return (x['gia_24h'] > 0) != nhom.endswith('tang') or (x['oi_24h'] > 0) != nhom.startswith('vao')


def doi_chieu(j, coin):
    """So bai cua Google AI voi phan mem: coin co that, nhom co trung, so co dung."""
    bang, ds = {x['ten']: x for x in coin}, []
    for y in (j.get('coin') or [])[:10]:
        x = bang.get(re.sub('USDT$', '', str(y.get('ma') or '').upper())) if isinstance(y, dict) else None
        if x and y.get('nhom') in NHOM and x['ten'] not in [d['ten'] for d in ds]:
            ly = str(y.get('ly_do') or '')[:300]
            ds.append(dict(ten=x['ten'], nhom=y['nhom'], pm=x['nhom'], khop=y['nhom'] == x['nhom'], ly_do=ly, so_sai=_so_sai(ly, x), sai_chieu=_sai_chieu(y['nhom'], x)))
    return dict(dam_dong=j.get('dam_dong') if j.get('dam_dong') in ('long', 'short', 'can_bang') else None, tom_tat=str(j.get('tom_tat') or '')[:1200],
                coin=ds, khop=sum(d['khop'] for d in ds), so_sai=sum(bool(d['so_sai']) for d in ds), sai_chieu=sum(d['sai_chieu'] for d in ds))


def goi_ai(tho, goi=None):
    """Chi nhan so lieu THO, khong nhan nhom do phan mem xep."""
    if goi is None:
        import trang_nen_truc_tiep as NT
        khoa, _ = NT._lay_key_ai()
        if not khoa:
            raise RuntimeError('Máy chủ chưa có khoá Google Gemini (.env hoặc data/ai_config.json)')
        goi = lambda p: NT._goi_gemini_nguon(khoa, p, models=sorted(NT.GEMINI_MODELS, key=lambda m: 'lite' in m), max_token=8192, timeout=90)
    txt, nguon = goi(PROMPT % len(tho['coin']) + '\n'.join(dong_tho(x) for x in tho['coin']))
    m = re.search(r'\{.*\}', txt or '', re.S)
    try:
        j = json.loads(m.group(0)) if m else None
    except ValueError:
        j = None
    if not isinstance(j, dict):
        raise RuntimeError('Google AI trả lời sai định dạng, hãy thử lại')
    return j, nguon


# ------------------------------------------------------------------ luu
def doc(tep=None):
    try:
        with open(tep or TEP, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _ghi(kq, tep=None):
    tep = tep or TEP
    tam = '%s.%d.tam' % (tep, os.getpid())
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(kq, f, ensure_ascii=False)
    os.replace(tam, tep)


def _mo(db=None):
    c = sqlite3.connect(db or DB, timeout=30)
    c.execute('CREATE TABLE IF NOT EXISTS do(luc INTEGER, sym TEXT, %s, PRIMARY KEY(sym, luc)) WITHOUT ROWID' % ', '.join(x + ' REAL' for x in COT))
    return c


def luu_lich_su(kq, db=None):
    c = _mo(db)
    try:
        with c:
            c.executemany('INSERT OR REPLACE INTO do VALUES(%s)' % ','.join('?' * (len(COT) + 2)), [[kq['luc'], x['sym']] + [x[k] for k in COT] for x in kq['coin']])
            c.execute('DELETE FROM do WHERE luc < ?', (kq['luc'] - GIU_NGAY * 86400000,))
    finally:
        c.close()


def lich_su_ngay(sym, db=None, so=30):
    """[(luc, gia, oi_usd, ls, top, funding)] lan do cuoi moi ngay (gio Viet Nam), cu -> moi."""
    if not os.path.isfile(db or DB):
        return []
    c = _mo(db)
    try:
        return c.execute('SELECT max(luc), gia, oi_usd, ls, top, funding FROM do WHERE sym=? GROUP BY (luc + 25200000) / 86400000 ORDER BY 1 DESC LIMIT ?', (sym, so)).fetchall()[::-1]
    finally:
        c.close()


def lam(ai=False, get=M._get, goi=None, tep=None, db=None):
    """Lay so lieu; ai=True: Google AI doc cung bang tho, chay song song voi phan mem. Loi AI khong lam mat so lieu."""
    with _KHOA:
        tho = lay(get)
        with ThreadPoolExecutor(1) as ex:
            viec = ex.submit(goi_ai, json.loads(json.dumps(tho)), goi) if ai else None      # ban sao: chua co nhom cua phan mem
            for x in tho['coin']:
                x['nhom'] = xep_nhom(x)
            kq = dict(tho, tong=tong_hop(tho['coin']), ai=(doc(tep) or {}).get('ai'), ai_loi=None)
            luu_lich_su(kq, db)
            _ghi(kq, tep)
            if viec:
                try:
                    j, nguon = viec.result()
                    kq['ai'] = dict(doi_chieu(j, kq['coin']), luc=kq['luc'], nguon=nguon, kiem_lai='')
                except Exception as e:      # noqa: BLE001
                    kq['ai_loi'] = str(e)[:300]
                _ghi(kq, tep)
    return kq


def ghi_kiem_lai(chu, tep=None):
    kq = doc(tep)
    if not kq or not kq.get('ai'):
        raise ValueError('Chưa có bản Google AI để kiểm lại')
    kq['ai']['kiem_lai'] = str(chu).strip()[:3000]
    _ghi(kq, tep)
    return kq


# ------------------------------------------------------------------ xuat cho NotebookLM
def van_ban(kq):
    t, a = kq['tong'], kq.get('ai')
    s = lambda v: 'thiếu' if v is None else N.so(v, 2)
    d = ['# OI và long/short %d coin' % len(kq['coin']),
         'Cập nhật %s, giờ Việt Nam. Nguồn: Binance Futures, các hợp đồng USDT có khối lượng 24 giờ lớn nhất. %s' % (N.gio(kq['luc'], '%H:%M %d/%m/%Y'), N.MIEN_TRU),
         'Long/short là tỷ lệ số tài khoản, không phải số tiền. Nhóm do phần mềm xếp: OI phải đổi từ %s%% và giá từ %s%% trong 24 giờ, dưới mức đó ghi "Chưa rõ".' % (N.so(DOI_OI, 0), N.so(DOI_GIA, 0)),
         '## 1. Toàn nhóm', '- Tổng OI %s, 24 giờ %s (tính theo số hợp đồng, giá hiện tại).\n- Long/short trung vị %s, 24 giờ trước %s; %d coin long đông hơn, %d coin short đông hơn.\n%s' % (
             N.usd(t['oi_usd']), 'thiếu' if t['oi_24h'] is None else N.pt(t['oi_24h']), s(t['ls_giua']), s(t['ls_giua_24h']), t['long_dong'], t['short_dong'],
             '\n'.join('- %s: %d coin.' % (NHOM[k], n) for k, n in t['nhom'].items()))]
    if kq['thieu']:
        d.append('Không lấy được số liệu: %s.' % ', '.join(kq['thieu']))
    d.append('## 2. Google AI đọc độc lập')
    if a:
        d += ['%s, đọc số liệu lúc %s. Trùng nhóm với phần mềm %d/%d coin.' % (a['nguon'], N.gio(a['luc'], '%H:%M %d/%m/%Y'), a['khop'], len(a['coin'])), a['tom_tat'].replace('\n', ' '),
              '\n'.join('- %s: Google AI xếp "%s", phần mềm xếp "%s".%s %s' % (c['ten'], NHOM[c['nhom']], NHOM[c['pm']], (' Google AI đọc sai chiều.' if c['sai_chieu'] else '') + (' Có số không khớp dữ liệu gốc.' if c['so_sai'] else ''), c['ly_do'].replace('\n', ' ')) for c in a['coin']),
              'Claude kiểm lại: ' + a['kiem_lai'].replace('\n', ' ') if a['kiem_lai'] else 'Chưa được Claude kiểm lại.']
    else:
        d.append('Chưa có.')
    d += ['## 3. Từng coin', '\n'.join('- %s; nhóm: %s' % (dong_tho(x), NHOM[x['nhom']]) for x in kq['coin'])]
    return '\n\n'.join(x for x in d if x) + '\n'


def xuat(kq):
    """Dua len Google Drive cho NotebookLM; loi khong lam hong lan chay."""
    import ho_so_coin as HS
    return HS.luu_tep('BANG_100_COIN.md', lambda: van_ban(kq))


def moi_gio():
    cu = (doc() or {}).get('ai')
    kq = lam(ai=not cu or time.time() * 1000 - cu['luc'] > (AI_CACH_GIO - 0.5) * 3600000)
    xuat(kq)
    return kq


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--kiem' in sys.argv:
        with open(sys.argv[sys.argv.index('--kiem') + 1], encoding='utf-8') as f:
            r = ghi_kiem_lai(f.read())
        xuat(r)
    elif '--gio' in sys.argv:
        r = moi_gio()
    else:
        r = lam(ai='--ai' in sys.argv)
        xuat(r)
    print(van_ban(r))
    if r.get('ai_loi'):
        print('GOOGLE AI LỖI:', r['ai_loi'])
