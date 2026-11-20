# -*- coding: utf-8 -*-
r"""
P1 (20/11/2026) - THE "XU HUONG & VUNG GIA" + MA TRAN XU HUONG TOP 50 x 6 KHUNG. Module rieng, de cam sang khung nhieu trang (P4).
Chi doc (khong can pandas): reports\xu_huong_hien_tai.json (trang thai hien tai, lich moi gio), reports\xu_huong.json (kiem chung),
reports\kiem_dinh_lui.json (do dung vung) + data\btc.sqlite (du bao moi nhat + do trung 30 ngay, mo che do chi doc).
Ghep vao trang:  gan(goc, watchlist, bat_dau, py, can_venv)  ->  HTML, JS, GET, POST, QUYEN, KHI_MO.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json
import os
import sqlite3
import time

KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
TEN = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}
NEN = {'1h': 'nến 1 giờ', '4h': 'nến 4 giờ', '8h': 'nến 8 giờ', '1d': 'nến ngày', '1w': 'nến tuần', '1m': 'nến tháng'}
TT = {1: 'TĂNG', 0: 'ĐI NGANG', -1: 'GIẢM'}
DONG_THUAN = ('4h', '1d', '1w')
_G = dict(goc=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), watchlist=None, bat_dau=None, py=None, can_venv=None)


def gan(goc=None, watchlist=None, bat_dau=None, py=None, can_venv=None):
    """Trang chu goi 1 lan: thu muc goc du an + ham lay watchlist + ham chay tien trinh nen (de nut 'Chay kiem chung')."""
    for k, v in dict(goc=goc, watchlist=watchlist, bat_dau=bat_dau, py=py, can_venv=can_venv).items():
        if v is not None:
            _G[k] = v


def _gan_mac_dinh():
    """Khung nhieu trang (P4) nap thang module nay: muon ham watchlist / chay viec nen cua trang coin (nap luc goi, tranh vong import)."""
    if _G['watchlist'] and _G['bat_dau']:
        return
    try:
        import trang_coin as C
        gan(C.GOC, C._watchlist, C._bat_dau, C._py, C._can_venv)
    except Exception:
        pass


def _doc_json(ten):
    p = os.path.join(_G['goc'], 'reports', ten)
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        d['_file_luc'] = int(os.path.getmtime(p) * 1000)
        return d
    except (OSError, ValueError):
        return None


def _universe():
    try:
        with open(os.path.join(_G['goc'], 'data', 'universe.json'), encoding='utf-8') as f:
            return {c['symbol']: c for c in json.load(f).get('coins', [])}
    except (OSError, ValueError):
        return {}


# ---------- dinh dang ----------
def gia(v):
    """Gia kieu Viet: 91.234 · 3.215,4 · 0,4521 · 0,00001234."""
    if v is None:
        return '–'
    a = abs(v)
    so = 0 if a >= 10000 else 1 if a >= 1000 else 2 if a >= 10 else 4 if a >= 0.1 else 6 if a >= 0.001 else 8
    s = '{:,.{}f}'.format(v, so)
    return s.replace(',', '§').replace('.', ',').replace('§', '.')


def pt(v, dau=False, so=1):
    if v is None:
        return '–'
    s = ('{:+.%df}' % so if dau else '{:.%df}' % so).format(v * 100)
    return s.replace('.', ',') + '%'


def diem(v):
    """Chenh lech ty le (0.012 -> '+1,2 điểm %')."""
    return '–' if v is None else ('{:+.1f}'.format(v * 100)).replace('.', ',') + ' điểm %'


# ---------- ly do + moc gay ----------
def ly_do(h, key):
    s, m, d = (h.get('parts') or [0, 0, 0])[:3]
    ma = 12 if key == '1m' else 50
    look = max(2, ma // 2)
    out = []
    if h.get('break') == 1:
        out.append((1, 'vừa đóng nến trên đỉnh gần nhất (phá cấu trúc giảm)'))
    elif h.get('break') == -1:
        out.append((-1, 'vừa đóng nến dưới đáy gần nhất (gãy cấu trúc tăng)'))
    else:
        out.append((s, {1: 'đỉnh và đáy cao dần', -1: 'đỉnh và đáy thấp dần', 0: 'đỉnh đáy chưa rõ chiều'}[s]))
    ma_v = gia(h.get('ma'))
    out.append((m, {1: 'giá trên MA%d (%s) và MA dốc lên' % (ma, ma_v), -1: 'giá dưới MA%d (%s) và MA dốc xuống' % (ma, ma_v),
                    0: 'giá và MA%d (%s) chưa cùng chiều' % (ma, ma_v)}[m]))
    mo = h.get('mom')
    mo_t = ('%s trong %d nến' % (pt((2.718281828 ** mo - 1) if mo is not None else None, True), look)) if mo is not None else 'chưa đủ nến'
    out.append((d, {1: 'động lượng dương: ' + mo_t, -1: 'động lượng âm: ' + mo_t, 0: 'động lượng trong vùng nhiễu: ' + mo_t}[d]))
    return [dict(diem=a, chu=b) for a, b in out]


def moc_gay(h, key):
    st, hi, lo, c = h.get('state'), h.get('swing_hi'), h.get('swing_lo'), h.get('close')
    xa = lambda x: (' (cách %s)' % pt(x / c - 1, True)) if x and c else ''  # noqa: E731
    n = NEN[key]
    if st == 1 and lo:
        return dict(loai='gay', gia=lo, chu='Gãy cấu trúc tăng nếu %s đóng dưới %s%s' % (n, gia(lo), xa(lo)))
    if st == -1 and hi:
        return dict(loai='dao', gia=hi, chu='Đảo lên (phá cấu trúc giảm) nếu %s đóng trên %s%s' % (n, gia(hi), xa(hi)))
    if hi and lo:
        return dict(loai='vung', gia=None, chu='Lên nếu %s đóng trên %s%s · xuống nếu dưới %s%s' % (n, gia(hi), xa(hi), gia(lo), xa(lo)))
    return dict(loai='', gia=None, chu='Chưa đủ đỉnh/đáy xác nhận')


def canh_bao(h):
    w = []
    if h.get('div') == -1 and (h.get('state') or 0) >= 0:
        w.append('phân kỳ âm (đỉnh giá cao hơn, RSI thấp hơn)')
    if h.get('div') == 1 and (h.get('state') or 0) <= 0:
        w.append('phân kỳ dương (đáy giá thấp hơn, RSI cao hơn)')
    if h.get('overext'):
        w.append('giá xa MA bất thường')
    return w


# ---------- kiem chung ----------
def ket_luan(st, kc, key, eval_n):
    """Ket luan kiem chung cho trang thai hien tai -> dict(ma, chu, chi_tiet)."""
    if not kc:
        return dict(ma='chua', chu='chưa kiểm chứng', chi_tiet='Bấm "Chạy kiểm chứng" để đo trên lịch sử.')
    ten_st = {1: 'tang', -1: 'giam', 0: 'ngang'}[st]
    dong, ma = [], []
    for nk, nn in (('N1', 1), ('Ne', eval_n)):
        x = kc.get(nk) or {}
        r = x.get(ten_st)
        if not r or not r.get('n'):
            continue
        sau = '%d %s sau' % (nn, 'nến') if nn > 1 else '1 nến sau (= %s tới)' % TEN[key]
        t = 'Sau %s, %s giá tăng %s số lần (nền %s; n=%d), lời/lỗ TB %s' % (
            TT[st], sau, pt(r['ty_le_tang'], so=1), pt(x.get('nen_tang')), r['n'], pt(r.get('loi_tb'), True, 2))
        if st != 0:
            ci = r.get('ci')
            t += '; chênh %s%s' % (diem(r.get('chenh')), (' [CI95 %s … %s]' % (diem(ci[0]), diem(ci[1]))) if ci else '')
            ma.append(r.get('ket_luan'))
        dong.append(t)
    if st == 0:
        return dict(ma='mo_ta', chu='trạng thái mô tả (đi ngang không có chiều)', chi_tiet='. '.join(dong))
    if any(m in ('tang', 'giam') for m in ma):
        chu = 'nghiêng %s – đã kiểm chứng' % ('tăng' if st == 1 else 'giảm')
        m = 'co'
    elif any(m and m.startswith('nguoc') for m in ma):
        chu = 'đảo chiều ngắn hạn: sau %s giá hơi hay %s (chênh nhỏ)' % (TT[st], 'giảm' if st == 1 else 'tăng')
        m = 'nguoc'
    elif ma and all(m == 'it_mau' for m in ma):
        chu, m = 'chưa đủ mẫu để kiểm chứng', 'it'
    else:
        chu, m = 'trạng thái mô tả, chưa có giá trị dự báo', 'khong'
    return dict(ma=m, chu=chu, chi_tiet='. '.join(dong))


# ---------- du bao + do dung ----------
def _du_bao(sym):
    p = os.path.join(_G['goc'], 'data', 'btc.sqlite')
    out = {}
    if not os.path.isfile(p):
        return out
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    try:
        c.row_factory = sqlite3.Row
        moc = int(time.time() * 1000) - 30 * 86400000
        for h in KHUNG:
            r = c.execute('SELECT created_ts, target_ts, price_now, q05, q15, q50, q85, q95 FROM forecasts WHERE symbol=? AND horizon=? '
                          'ORDER BY created_ts DESC LIMIT 1', (sym, h)).fetchone()
            if not r:
                continue
            d = dict(r)
            t = c.execute('SELECT COUNT(*) n, AVG(hit70) h70, AVG(hit90) h90 FROM forecasts WHERE symbol=? AND horizon=? '
                          'AND hit70 IS NOT NULL AND target_ts>=?', (sym, h, moc)).fetchone()
            d['tt'] = dict(n=t['n'], hit70=t['h70'], hit90=t['h90']) if t and t['n'] else None
            out[h] = d
    finally:
        c.close()
    return out


def _do_dung(kd, sym, h, f):
    """Do dung da do cua vung: kiem dinh lui (~1 nam) + thuc te 30 ngay."""
    k = (((kd or {}).get('ket_qua') or {}).get(sym) or {}).get(h) or {}
    ch = k.get('chon') or {}
    out = dict(kd=dict(n=ch.get('n'), hit70=ch.get('hit70'), hit90=ch.get('hit90')) if ch else None, tt=(f or {}).get('tt'))
    p = []
    if ch:
        p.append('kiểm định lùi: 70%% trúng %s, 90%% trúng %s (n=%d)' % (pt(ch.get('hit70'), so=0), pt(ch.get('hit90'), so=0), ch.get('n') or 0))
    t = out['tt']
    if t and t['n']:
        p.append('30 ngày thực tế: %s / %s (n=%d)' % (pt(t['hit70'], so=0), pt(t['hit90'], so=0), t['n']))
    out['chu'] = ' · '.join(p) or 'chưa đo'
    return out


def dong_coin(sym, ht, kc, kd, fc):
    """Moi khung 1 dong: xu huong + ly do + moc gay + vung 70/90 + do dung + ket luan kiem chung + cau dien giai."""
    rows = []
    eval_n = {k['key']: k['eval'] for k in ((kc or {}).get('khung') or [])}
    ten_coin = sym[:-4] if sym.endswith('USDT') else sym
    for key in KHUNG:
        h = ((ht or {}).get('coin') or {}).get(sym, {}).get(key)
        f = fc.get(key)
        k = (((kc or {}).get('ket_qua') or {}).get(sym) or {}).get(key)
        if not h and not f:
            continue
        r = dict(khung=key, ten=TEN[key])
        cau = ['%s khung %s' % (ten_coin, TEN[key])]
        if h:
            st = h['state']
            r.update(state=st, xu_huong=TT[st], score=h['score'], ly_do=ly_do(h, key), moc=moc_gay(h, key), canh_bao=canh_bao(h),
                     doi_tu=TT[h['prev_state']] if h.get('prev_state') != st else None, luc=h.get('time'))
            r['kiem_chung'] = ket_luan(st, k, key, eval_n.get(key, 1))
            ld = [x['chu'] for x in r['ly_do'] if x['diem'] == (1 if st == 1 else -1 if st == -1 else x['diem'])]
            cau[0] += ' đang %s (điểm %+d/3%s)%s' % (TT[st], h['score'], ', vừa đổi từ ' + r['doi_tu'] if r['doi_tu'] else '',
                                                    (': ' + ', '.join(ld)) if ld else '')
            cau.append(r['moc']['chu'])
        else:
            cau[0] += ': chưa tính xu hướng'
        if f:
            r['vung'] = dict(q05=f['q05'], q15=f['q15'], q50=f['q50'], q85=f['q85'], q95=f['q95'], gia=f['price_now'],
                             lap=f['created_ts'], den=f['target_ts'])
            r['do_dung'] = _do_dung(kd, sym, key, f)
            cau.append('Vùng %s tới: 70%% %s – %s, 90%% %s – %s (%s)' % (
                TEN[key], gia(f['q15']), gia(f['q85']), gia(f['q05']), gia(f['q95']), r['do_dung']['chu']))
        if h:
            cau.append('Kiểm chứng xu hướng: ' + r['kiem_chung']['chu'])
            if r['canh_bao']:
                cau.append('Lưu ý: ' + ', '.join(r['canh_bao']))
        r['cau'] = '. '.join(cau) + '.'
        rows.append(r)
    return rows


def tong_ket(kc):
    """Khung nao xu huong co gia tri du bao (gop cac coin da kiem chung)."""
    if not kc:
        return []
    out = []
    for k in kc.get('khung') or []:
        t = (kc.get('tong_hop') or {}).get(k['key']) or {}
        a, b = t.get('N1') or {}, t.get('Ne') or {}
        n = a.get('so_coin') or b.get('so_coin') or 0
        dat = max(a.get('tang_dat', 0), b.get('tang_dat', 0)) + max(a.get('giam_dat', 0), b.get('giam_dat', 0))
        ng = (a.get('nguoc') or 0) + (b.get('nguoc') or 0)
        if not n:
            kl = 'chưa đủ dữ liệu'
            ma = 'it'
        elif dat >= n:                                   # >= nua so phep thu (2 trang thai x n coin)
            kl, ma = 'có giá trị dự báo theo chiều xu hướng', 'co'
        elif ng >= n:
            kl, ma = 'không theo chiều xu hướng – hay đảo chiều nhẹ ngay sau đó', 'nguoc'
        else:
            kl, ma = 'trạng thái mô tả, chưa có giá trị dự báo', 'khong'
        out.append(dict(khung=k['key'], ten=k['ten'], so_coin=n, ma=ma, ket_luan=kl,
                        chi_tiet='1 nến sau: TĂNG→tăng %d/%d coin, GIẢM→giảm %d/%d, đảo chiều %d · %d nến sau: %d/%d, %d/%d, đảo chiều %d · '
                                 'chênh trung vị sau TĂNG %s, sau GIẢM %s' % (
                                     a.get('tang_dat', 0), n, a.get('giam_dat', 0), n, a.get('nguoc', 0), k['eval'],
                                     b.get('tang_dat', 0), n, b.get('giam_dat', 0), n, b.get('nguoc', 0),
                                     diem(a.get('tang_chenh')), diem(a.get('giam_chenh')))))
    return out


def ma_tran(ht):
    uni = _universe()
    w = _G['watchlist']() if _G['watchlist'] else []
    co = ((ht or {}).get('coin') or {})
    ds = [s for s in w if s in co] + sorted((s for s in co if s not in w), key=lambda s: (uni.get(s, {}).get('rank') or 999, s))
    out = []
    for s in ds:
        k = co[s]
        out.append(dict(symbol=s, ten=uni.get(s, {}).get('name', s[:-4]), hang=uni.get(s, {}).get('rank'), theo_doi=s in w,
                        gia=next((v['close'] for v in k.values() if v.get('close')), None),
                        khung={x: [v['state'], v['score']] for x, v in k.items()},
                        dong_thuan=1 if all((k.get(x) or {}).get('state') == 1 for x in DONG_THUAN)
                        else -1 if all((k.get(x) or {}).get('state') == -1 for x in DONG_THUAN) else 0))
    return out


def xu_huong(q=None):
    _gan_mac_dinh()
    q = q or {}
    ht, kc, kd = _doc_json('xu_huong_hien_tai.json'), _doc_json('xu_huong.json'), _doc_json('kiem_dinh_lui.json')
    w = _G['watchlist']() if _G['watchlist'] else ['BTCUSDT']
    co = ((ht or {}).get('coin') or {})
    sym = (q.get('coin') or '').upper()
    if sym not in co and sym not in w:
        sym = next((s for s in w if s in co), w[0] if w else 'BTCUSDT')
    ds = [s for s in w if s in co] or list(w)
    if sym not in ds:
        ds.append(sym)
    return dict(co=bool(ht), coin=sym, ds_coin=ds, ten_khung=TEN, dong_thuan=list(DONG_THUAN),
                hien_tai_luc=(ht or {}).get('tao_luc'), du_lieu_den=(ht or {}).get('du_lieu_den'),
                kiem_chung_luc=(kc or {}).get('tao_luc'), tieu_chi=(kc or {}).get('tieu_chi'),
                kiem_chung_coin=sorted(((kc or {}).get('ket_qua') or {}).keys()),
                dong=dong_coin(sym, ht, kc, kd, _du_bao(sym)), tong_ket=tong_ket(kc), ma_tran=ma_tran(ht))


def xu_huong_chay(d):
    """Nut: chay lavita_xu_huong.py (kiem chung + trang thai) hoac chi trang thai hien tai."""
    _gan_mac_dinh()
    if not _G['bat_dau']:
        raise RuntimeError('Chưa gắn trình chạy việc nền')
    if _G['can_venv']:
        _G['can_venv']()
    argv = [_G['py'](), 'lavita_xu_huong.py']
    if d.get('chi_hien_tai'):
        return _G['bat_dau']('Xu hướng: tính trạng thái hiện tại', [argv + ['--hien-tai']])
    return _G['bat_dau']('Xu hướng: kiểm chứng 6 khung + trạng thái (1–3 phút)', [argv])


GET = dict(xu_huong=xu_huong)
POST = dict(xu_huong_chay=xu_huong_chay)
QUYEN = dict(xu_huong_chay=('SO_HOA', 'GHI'))
KHI_MO = 'xhTai()'

HTML = r'''
  <div class="card" id="xhThe" style="margin-bottom:16px"><h2>Xu hướng &amp; vùng giá<span class="sp"></span>
    <select id="xhCoin" class="sm" style="margin-right:6px"></select>
    <button class="btn sm" id="xhHT" title="Tính lại trạng thái 6 khung từ dữ liệu đã tải">Tính lại trạng thái</button>
    <button class="btn sm" id="xhKC" style="margin-left:6px" title="Kiểm chứng trên toàn bộ lịch sử – 1–3 phút">Chạy kiểm chứng</button></h2>
   <div id="xhLuc" class="sm mu" style="margin-bottom:6px"></div>
   <div id="xhBang" class="sm" style="overflow-x:auto"><span class="mu">…</span></div>
   <div id="xhCau" class="sm" style="margin-top:8px;border-top:1px solid var(--bd);padding-top:6px"></div>
   <details style="margin-top:8px"><summary class="sm"><b>Khung nào xu hướng có giá trị dự báo?</b> (kiểm chứng không nhìn trước)</summary><div id="xhTK" class="sm" style="margin-top:6px"></div></details>
   <h3 style="margin:14px 0 6px;font-size:15px">Ma trận xu hướng top 50 × 6 khung<span id="xhMTDem" class="sm mu" style="margin-left:8px"></span></h3>
   <div class="row sm" style="gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px">
    <label>Lọc: <select id="xhLoc"><option value="">tất cả</option><option value="1">đồng thuận TĂNG 4h + 1 ngày + 1 tuần</option><option value="-1">đồng thuận GIẢM 4h + 1 ngày + 1 tuần</option></select></label>
    <label><input type="checkbox" id="xhChiTD"> chỉ coin theo dõi</label></div>
   <div id="xhMT" class="sm tblwrap" style="max-height:520px"><span class="mu">…</span></div>
   <div class="hint sm">Xu hướng = 3 tiêu chí (cấu trúc đỉnh đáy · giá so với MA · động lượng), mỗi tiêu chí −1/0/+1; tổng ≥ +2 TĂNG, ≤ −2 GIẢM, còn lại ĐI NGANG.
    Khung X dùng nến X đã đóng (khung 1 tháng: MA 12 nến, các khung khác MA 50 nến). Mốc gãy: giá đóng nến qua đỉnh/đáy gần nhất đã xác nhận.
    Đồng thuận hay ma trận chỉ là <b>mô tả</b> – xem dòng "Kiểm chứng xu hướng" để biết trạng thái có báo trước được giá hay không. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
'''

JS = r'''
// ================= XU HUONG & VUNG GIA (giao_dien/xu_huong.py) =================
let xhD=null;const XHM=(typeof XH_MA!='undefined')?XH_MA:'coin';
const xhMau=s=>s==1?'var(--ok)':s==-1?'var(--er)':'var(--mu)',xhNen=s=>s==1?'var(--okbg)':s==-1?'var(--erbg)':'transparent',xhMui=s=>s==1?'▲':s==-1?'▼':'◆';
const xhGia=v=>v==null?'–':(Math.abs(v)>=10000?v.toLocaleString('vi-VN',{maximumFractionDigits:0}):Math.abs(v)>=1000?v.toLocaleString('vi-VN',{maximumFractionDigits:1}):Math.abs(v)>=10?v.toLocaleString('vi-VN',{maximumFractionDigits:2}):v.toLocaleString('vi-VN',{maximumSignificantDigits:4}));
const xhPT=v=>v==null?'–':(v*100).toLocaleString('vi-VN',{maximumFractionDigits:0})+'%';
const xhLuc=ms=>ms?new Date(ms).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'}):'chưa có';
const xhKCMau={co:'ok',nguoc:'wa',khong:'',mo_ta:'',it:'',chua:''};
async function xhTai(c){try{xhD=await api('/api/mr/'+XHM+'?lenh=xu_huong'+(c?'&coin='+encodeURIComponent(c):''));xhVe()}catch(e){$('#xhBang').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function xhVe(){const d=xhD;if(!d)return;
 $('#xhCoin').innerHTML=d.ds_coin.map(s=>`<option value="${esc(s)}"${s==d.coin?' selected':''}>${esc(s.replace(/USDT$/,''))}</option>`).join('');
 $('#xhLuc').innerHTML='Trạng thái tính lúc <b>'+xhLuc(d.hien_tai_luc)+'</b> (nến đến '+xhLuc(d.du_lieu_den)+') · kiểm chứng lúc <b>'+xhLuc(d.kiem_chung_luc)+'</b>'+(d.kiem_chung_coin.length?' ('+d.kiem_chung_coin.length+' coin)':'')+
  (d.co?'':' · <b style="color:var(--wa)">Chưa có dữ liệu xu hướng – bấm "Chạy kiểm chứng" (cần .venv).</b>');
 const r=d.dong;
 $('#xhBang').innerHTML=r.length?'<table><tr><th>Khung</th><th>Xu hướng</th><th>Lý do</th><th>Mốc gãy</th><th>Vùng 70%</th><th>Vùng 90%</th><th>Độ đúng đã đo</th><th>Kiểm chứng xu hướng</th></tr>'+r.map(x=>{
  const v=x.vung,dd=x.do_dung,kc=x.kiem_chung||{};
  const xu=x.state==null?'<span class="mu">–</span>':`<b style="color:${xhMau(x.state)}">${xhMui(x.state)} ${esc(x.xu_huong)}</b><div class="mu">điểm ${x.score>0?'+':''}${x.score}/3${x.doi_tu?' · vừa đổi từ '+esc(x.doi_tu):''}</div>`;
  const ld=(x.ly_do||[]).map(l=>`<div><span style="color:${xhMau(l.diem)}">${xhMui(l.diem)}</span> ${esc(l.chu)}</div>`).join('')+(x.canh_bao||[]).map(w=>`<div style="color:var(--wa)">⚠ ${esc(w)}</div>`).join('');
  const vg=(a,b)=>v?`${xhGia(v[a])} – ${xhGia(v[b])}<div class="mu">${v.gia?'±'+((v[b]-v[a])/2/v.gia*100).toLocaleString('vi-VN',{maximumFractionDigits:1})+'%':''}</div>`:'<span class="mu">–</span>';
  const ddt=dd?((dd.kd?`<div>KĐ lùi: ${xhPT(dd.kd.hit70)} / ${xhPT(dd.kd.hit90)} <span class="mu">n=${dd.kd.n}</span></div>`:'')+(dd.tt&&dd.tt.n?`<div>30 ngày: ${xhPT(dd.tt.hit70)} / ${xhPT(dd.tt.hit90)} <span class="mu">n=${dd.tt.n}</span></div>`:'')||'<span class="mu">chưa đo</span>'):'<span class="mu">–</span>';
  return `<tr><td><b>${esc(x.ten)}</b></td><td style="background:${xhNen(x.state)}">${xu}</td><td>${ld||'–'}</td><td>${esc(x.moc?x.moc.chu:'–')}</td><td class="nowrap">${vg('q15','q85')}</td><td class="nowrap">${vg('q05','q95')}</td><td class="nowrap">${ddt}</td>`+
   `<td><span class="pill ${xhKCMau[kc.ma]||''}" title="${esc(kc.chi_tiet||'')}">${esc(kc.chu||'–')}</span>${kc.chi_tiet?`<details class="mu" style="margin-top:3px"><summary>số liệu</summary>${esc(kc.chi_tiet)}</details>`:''}</td></tr>`}).join('')+'</table>':'<span class="mu">Chưa có dữ liệu cho coin này.</span>';
 $('#xhCau').innerHTML='<b>Diễn giải</b>'+r.map(x=>`<div style="margin-top:4px">• ${esc(x.cau)}</div>`).join('')+'<div class="hint sm">Độ đúng đã đo = tỷ lệ giá thật nằm trong vùng 70% / 90% (đạt khi gần 70% / 90%). Tham khảo, không phải khuyến nghị đầu tư.</div>';
 $('#xhTK').innerHTML=d.tong_ket.length?'<table><tr><th>Khung</th><th>Kết luận</th><th>Chi tiết</th></tr>'+d.tong_ket.map(t=>`<tr><td><b>${esc(t.ten)}</b></td><td><span class="pill ${xhKCMau[t.ma]||''}">${esc(t.ket_luan)}</span></td><td class="mu">${esc(t.chi_tiet)}</td></tr>`).join('')+'</table><div class="hint sm">'+esc(d.tieu_chi||'')+' "Đảo chiều" = có ý nghĩa thống kê nhưng ngược chiều xu hướng (thường chênh 1–3 điểm %, chưa trừ phí).</div>':'<span class="mu">Chưa chạy kiểm chứng.</span>';
 xhVeMT()}
function xhVeMT(){const d=xhD;if(!d)return;const loc=$('#xhLoc').value,td=$('#xhChiTD').checked,K=['1h','4h','8h','1d','1w','1m'];
 const ds=d.ma_tran.filter(c=>(!loc||c.dong_thuan==+loc)&&(!td||c.theo_doi));
 $('#xhMTDem').textContent=ds.length+' / '+d.ma_tran.length+' coin';
 $('#xhMT').innerHTML=ds.length?'<table><tr><th>#</th><th>Coin</th><th>Giá</th>'+K.map(k=>`<th>${esc(d.ten_khung[k])}</th>`).join('')+'<th>Đồng thuận</th></tr>'+ds.map(c=>'<tr><td class="mu">'+(c.hang||'')+'</td>'+
  `<td><a href="#" data-xhc="${esc(c.symbol)}"><b>${esc(c.symbol.replace(/USDT$/,''))}</b></a>${c.theo_doi?' <span class="mu">★</span>':''}<div class="mu">${esc(c.ten||'')}</div></td><td class="nowrap">${xhGia(c.gia)}</td>`+
  K.map(k=>{const v=c.khung[k];return v?`<td style="background:${xhNen(v[0])};color:${xhMau(v[0])};text-align:center" title="${esc(d.ten_khung[k])}: điểm ${v[1]}">${xhMui(v[0])} ${v[1]>0?'+':''}${v[1]}</td>`:'<td class="mu" style="text-align:center">–</td>'}).join('')+
  `<td>${c.dong_thuan==1?'<span class="pill ok">TĂNG</span>':c.dong_thuan==-1?'<span class="pill er">GIẢM</span>':''}</td></tr>`).join('')+'</table>':'<span class="mu">Không có coin khớp bộ lọc.</span>'}
$('#xhCoin').onchange=e=>xhTai(e.target.value);$('#xhLoc').onchange=xhVeMT;$('#xhChiTD').onchange=xhVeMT;
$('#xhMT').addEventListener('click',e=>{const a=e.target.closest('[data-xhc]');if(!a)return;e.preventDefault();xhTai(a.dataset.xhc);$('#xhThe').scrollIntoView({behavior:'smooth'})});
$('#xhHT').onclick=async()=>{try{const r=await api('/api/mr/'+XHM,{lenh:'xu_huong_chay',chi_hien_tai:1});toast(r.thong_bao||'Đã bắt đầu')}catch(x){toast(x.message,1)}};
$('#xhKC').onclick=async()=>{try{const r=await api('/api/mr/'+XHM,{lenh:'xu_huong_chay'});toast(r.thong_bao||'Đã bắt đầu')}catch(x){toast(x.message,1)}};
setInterval(()=>{if(typeof trang=='undefined'||trang==XHM)xhTai(xhD&&xhD.coin)},10*60000);
'''


# ---------- Hop dong module trang cho khung nhieu trang (P4: docs ghi chu P4_HOP_DONG_MODULE_TRANG.md) ----------
# Khung cu (1 trang coin): trang_coin.py ghep HTML/JS/GET/POST o tren, API qua /api/mr/coin.
# Khung moi: nap TRANG duoi day (trang rieng 'xu-huong', API /api/mr/xu-huong) va BO phan ghep XH.* trong trang_coin.py
# (khong ghep ca hai: JS khai bien 2 lan se loi).
ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 17l5-5 4 4 9-9"/>'
        '<path d="M3 21h18"/></svg>')
TRANG = dict(
    ma='xu-huong', ten='Xu hướng', icon=ICON,
    html='<section class="page" id="p-xu-huong"><div class="top"><div><h1>Xu hướng</h1><div class="sub">6 khung 1 giờ → 1 tháng · '
         'kiểm chứng không nhìn trước · <b>tham khảo, không phải khuyến nghị đầu tư</b></div></div></div><div class="wrap">'
         + HTML + '</div></section>',
    js="const XH_MA='xu-huong';\n" + JS, khi_mo=KHI_MO, get=GET, post=POST, quyen=QUYEN)


def bao_cao_tuan_html():
    """Doan HTML cho bao cao tuan PDF (P4): ket luan kiem chung theo khung + dong thuan top 50."""
    import html as H
    d = xu_huong({})
    if not d['co'] and not d['tong_ket']:
        return '<p class="mu">Chưa có dữ liệu xu hướng.</p>'
    lop = {'co': 'ok', 'nguoc': 'wa'}
    out = ['<table><tr><th>Khung</th><th>Kiểm chứng xu hướng</th><th>Chi tiết</th></tr>']
    for t in d['tong_ket']:
        out.append('<tr><td>%s</td><td class="%s">%s</td><td class="mu">%s</td></tr>' % (
            H.escape(t['ten']), lop.get(t['ma'], ''), H.escape(t['ket_luan']), H.escape(t['chi_tiet'])))
    out.append('</table>')
    mt = d['ma_tran']
    tang = [c['symbol'][:-4] for c in mt if c['dong_thuan'] == 1]
    giam = [c['symbol'][:-4] for c in mt if c['dong_thuan'] == -1]
    out.append('<p>Đồng thuận 4 giờ + 1 ngày + 1 tuần (%d coin): <span class="ok">TĂNG %d</span>%s · <span class="er">GIẢM %d</span>%s. '
               'Chỉ là mô tả trạng thái.</p>' % (len(mt), len(tang), (' (' + ', '.join(tang[:15]) + ')') if tang else '',
                                                  len(giam), (' (' + ', '.join(giam[:15]) + ')') if giam else ''))
    out.append('<p class="mu">%s</p>' % H.escape(d.get('tieu_chi') or ''))
    return ''.join(out)
