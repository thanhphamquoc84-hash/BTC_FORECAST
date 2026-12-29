# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG CHI SO BINANCE FUTURES (du lieu cong khai, KHONG can API key; chi thu vien chuan)

Lay truc tiep tu Binance USDS-M Futures:
  - Funding rate (hien tai + 30 ky gan nhat), gia Mark / Index, Basis
  - Open Interest (hien tai + lich su theo khung)
  - Ty le Long/Short: Top trader (theo vi the & theo tai khoan), Toan thi truong (theo tai khoan)
  - Luc mua / ban chu dong (Taker buy/sell volume)
  - Lech so lenh (order book) trong +-1% quanh gia
+ Nhan dinh tu dong bang quy tac don gian (tham khao, khong phai khuyen nghi).
+ Quet nhanh nhieu coin cung luc.
Binance chi giu 30 ngay cho cac chuoi /futures/data -> btcf/sources/binance.py luu dan moi gio de phan tich dai han.
"""
from concurrent.futures import ThreadPoolExecutor
import json, threading, time, urllib.error, urllib.parse, urllib.request

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M4 19V9"/><path d="M10 19V5"/><path d="M16 19v-7"/><path d="M22 19H2"/>'
URL = 'https://fapi.binance.com'
KHUNG = ('5m', '15m', '30m', '1h', '2h', '4h', '6h', '12h', '1d')
COIN_QUET = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT', 'ZECUSDT', 'LINKUSDT',
             'AVAXUSDT', 'SUIUSDT', 'HYPEUSDT', 'ADAUSDT', 'NEARUSDT', 'AAVEUSDT']

_HTTP = None            # kiem thu: ham (path, params) -> json
_CACHE, _LOCK = {}, threading.Lock()


def _get(path, params=None, ttl=30):
    k = path + '?' + urllib.parse.urlencode(params or {})
    now = time.time()
    with _LOCK:
        c = _CACHE.get(k)
        if c and now - c[0] < ttl:
            return c[1]
    if _HTTP is not None:
        j = _HTTP(path, params or {})
    else:
        req = urllib.request.Request(URL + k, headers={'User-Agent': 'BTC_FORECAST/1.0'})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                j = json.loads(r.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            try:
                m = json.loads(e.read().decode('utf-8')).get('msg', '')
            except Exception:
                m = ''
            raise RuntimeError('Binance từ chối (%s %s)' % (e.code, m))
        except Exception as e:
            raise RuntimeError('Không kết nối được Binance Futures (%s)' % type(e).__name__)
    with _LOCK:
        if len(_CACHE) > 500:
            _CACHE.clear()
        _CACHE[k] = (now, j)
    return j


def _sym(s):
    s = str(s or 'BTCUSDT').strip().upper().replace('/', '')
    if not s.endswith('USDT'):
        s += 'USDT'
    if not s[:-4].isalnum():
        raise ValueError('Mã coin không hợp lệ')
    return s


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ nhan dinh (thuan tuy, kiem thu duoc)
def nhan_dinh(s):
    """s: dict cac chi so hien tai -> list {muc: ok|er|wa|in, tieu_de, giai_thich}. Quy tac pho bien, chi de tham khao."""
    ra = []
    fr = s.get('funding')            # % moi 8h
    if fr is not None:
        if fr >= 0.05:
            ra.append(('er', 'Funding cao (+%.4f%%/8h)' % fr, 'Phe Long đang trả phí lớn cho phe Short – đám đông nghiêng Long mạnh, dễ có cú quét Long nếu giá chững lại.'))
        elif fr >= 0.02:
            ra.append(('wa', 'Funding dương vừa (+%.4f%%/8h)' % fr, 'Thị trường nghiêng Long nhẹ, mức bình thường khi giá tăng.'))
        elif fr <= -0.03:
            ra.append(('ok', 'Funding âm sâu (%.4f%%/8h)' % fr, 'Phe Short đông và đang trả phí – nếu giá không giảm tiếp dễ xảy ra ép Short (short squeeze).'))
        elif fr < 0:
            ra.append(('in', 'Funding âm nhẹ (%.4f%%/8h)' % fr, 'Nghiêng Short nhẹ.'))
        else:
            ra.append(('in', 'Funding trung tính (%.4f%%/8h)' % fr, 'Không có bên nào quá đông.'))
    dg, doi = s.get('gia_24h'), s.get('oi_24h')
    if dg is not None and doi is not None:
        if abs(doi) < 1.0:
            ra.append(('in', 'Open Interest gần như đứng yên (%+.1f%% 24h)' % doi, 'Dòng tiền đòn bẩy chưa tham gia rõ – biến động giá chủ yếu từ giao dịch giao ngay.'))
        elif dg >= 0 and doi > 0:
            ra.append(('ok', 'Giá tăng + OI tăng (%+.1f%% / %+.1f%%)' % (dg, doi), 'Có vị thế mới mở theo chiều tăng – xu hướng được dòng tiền ủng hộ.'))
        elif dg >= 0 and doi < 0:
            ra.append(('wa', 'Giá tăng + OI giảm (%+.1f%% / %+.1f%%)' % (dg, doi), 'Tăng chủ yếu do phe Short đóng lệnh (short covering) – lực tăng có thể yếu dần.'))
        elif dg < 0 and doi > 0:
            ra.append(('er', 'Giá giảm + OI tăng (%+.1f%% / %+.1f%%)' % (dg, doi), 'Có vị thế Short mới mở – áp lực bán được dòng tiền đòn bẩy ủng hộ.'))
        else:
            ra.append(('wa', 'Giá giảm + OI giảm (%+.1f%% / %+.1f%%)' % (dg, doi), 'Phe Long thoát lệnh / bị thanh lý – khi OI giảm xong, đà giảm thường chậm lại.'))
    top, glo = s.get('ls_top_vt'), s.get('ls_toan')
    if top is not None and glo is not None:
        if top > 1.0 and glo < 1.0:
            ra.append(('ok', 'Top trader nghiêng Long, đám đông nghiêng Short', 'Top trader L/S %.2f so với toàn thị trường %.2f – "cá mập" và nhỏ lẻ đi ngược nhau, thường nghiêng về phía top trader.' % (top, glo)))
        elif top < 1.0 and glo > 1.0:
            ra.append(('er', 'Top trader nghiêng Short, đám đông nghiêng Long', 'Top trader L/S %.2f so với toàn thị trường %.2f – cẩn trọng với vị thế Long.' % (top, glo)))
        elif glo >= 2.5:
            ra.append(('wa', 'Đám đông Long rất đông (L/S %.2f)' % glo, 'Quá nhiều tài khoản cùng Long – rủi ro quét thanh lý phía dưới.'))
        elif glo <= 0.7:
            ra.append(('wa', 'Đám đông Short rất đông (L/S %.2f)' % glo, 'Quá nhiều tài khoản cùng Short – rủi ro ép Short phía trên.'))
    tk = s.get('taker')
    if tk is not None:
        if tk >= 1.15:
            ra.append(('ok', 'Mua chủ động áp đảo (%.2f)' % tk, 'Lệnh mua thị trường lớn hơn lệnh bán %.0f%% ở khung gần nhất.' % ((tk - 1) * 100)))
        elif tk <= 0.87:
            ra.append(('er', 'Bán chủ động áp đảo (%.2f)' % tk, 'Lệnh bán thị trường lớn hơn lệnh mua %.0f%% ở khung gần nhất.' % ((1 / tk - 1) * 100)))
    ob = s.get('so_lenh')
    if ob is not None and abs(ob) >= 20:
        ra.append(('ok' if ob > 0 else 'er', 'Sổ lệnh lệch về phía %s (%+.0f%%)' % ('mua' if ob > 0 else 'bán', ob),
                   'Trong ±1%% quanh giá, khối lượng chờ %s nhiều hơn rõ rệt (có thể là lệnh ảo, chỉ tham khảo ngắn hạn).' % ('mua' if ob > 0 else 'bán')))
    return [{'muc': m, 'tieu_de': t, 'giai_thich': g} for m, t, g in ra]


# ------------------------------------------------------------------ du lieu
def _lech_so_lenh(depth, gia):
    """% chenh khoi luong cho mua vs ban trong +-1% quanh gia: (mua - ban) / (mua + ban) * 100."""
    if not depth or not gia:
        return None
    mua = sum(float(p) * float(q) for p, q in depth.get('bids', []) if float(p) >= gia * 0.99)
    ban = sum(float(p) * float(q) for p, q in depth.get('asks', []) if float(p) <= gia * 1.01)
    return round((mua - ban) / (mua + ban) * 100, 1) if mua + ban > 0 else None


def _doi_pt(ds, k, n):
    """% thay doi cua truong k giua diem cuoi va diem cach n buoc."""
    if not ds or len(ds) <= n:
        return None
    a, b = _f(ds[-1 - n].get(k)), _f(ds[-1].get(k))
    return round((b / a - 1) * 100, 2) if a and b is not None else None


def chi_tiet(sym, khung='1h', so_diem=48):
    sym = _sym(sym)
    if khung not in KHUNG:
        khung = '1h'
    p = {'symbol': sym, 'period': khung, 'limit': so_diem}
    viec = {
        'pi': ('/fapi/v1/premiumIndex', {'symbol': sym}),
        't24': ('/fapi/v1/ticker/24hr', {'symbol': sym}),
        'oi': ('/fapi/v1/openInterest', {'symbol': sym}),
        'oih': ('/futures/data/openInterestHist', p),
        'oi24': ('/futures/data/openInterestHist', {'symbol': sym, 'period': '1h', 'limit': 25}),
        'top_vt': ('/futures/data/topLongShortPositionRatio', p),
        'top_tk': ('/futures/data/topLongShortAccountRatio', p),
        'toan': ('/futures/data/globalLongShortAccountRatio', p),
        'taker': ('/futures/data/takerlongshortRatio', p),
        'fr': ('/fapi/v1/fundingRate', {'symbol': sym, 'limit': 30}),
        'basis': ('/futures/data/basis', {'pair': sym, 'contractType': 'PERPETUAL', 'period': khung, 'limit': so_diem}),
        'depth': ('/fapi/v1/depth', {'symbol': sym, 'limit': 500}),
    }
    kq, loi = {}, {}

    def _1(k):
        try:
            kq[k] = _get(*viec[k], ttl=10 if k in ('pi', 'depth', 't24', 'oi') else 60)
        except Exception as e:
            loi[k] = str(e)

    with ThreadPoolExecutor(max_workers=6) as ex:
        list(ex.map(_1, viec))
    if 'pi' in loi and 't24' in loi:
        raise RuntimeError(loi['pi'])
    pi, t24 = kq.get('pi') or {}, kq.get('t24') or {}
    gia = _f(pi.get('markPrice')) or _f(t24.get('lastPrice'))
    fr = _f(pi.get('lastFundingRate'))

    def _cuoi(k, f):
        ds = kq.get(k) or []
        return _f(ds[-1].get(f)) if ds else None

    snap = {
        'sym': sym, 'khung': khung, 'gia': gia, 'gia_index': _f(pi.get('indexPrice')),
        'gia_24h': _f(t24.get('priceChangePercent')), 'kl_24h_usd': _f(t24.get('quoteVolume')),
        'funding': round(fr * 100, 4) if fr is not None else None,
        'funding_nam': round(fr * 3 * 365 * 100, 1) if fr is not None else None,
        'funding_ke_tiep': pi.get('nextFundingTime'),
        'oi': _f((kq.get('oi') or {}).get('openInterest')),
        'oi_usd': _cuoi('oi24', 'sumOpenInterestValue'),
        'oi_24h': _doi_pt(kq.get('oi24'), 'sumOpenInterestValue', 24),
        'ls_top_vt': _cuoi('top_vt', 'longShortRatio'), 'ls_top_tk': _cuoi('top_tk', 'longShortRatio'),
        'ls_toan': _cuoi('toan', 'longShortRatio'), 'long_pt_toan': _cuoi('toan', 'longAccount'),
        'taker': _cuoi('taker', 'buySellRatio'), 'basis_pt': _cuoi('basis', 'basisRate'),
        'so_lenh': _lech_so_lenh(kq.get('depth'), gia),
    }
    if snap['basis_pt'] is not None:
        snap['basis_pt'] = round(snap['basis_pt'] * 100, 4)
    if snap['long_pt_toan'] is not None:
        snap['long_pt_toan'] = round(snap['long_pt_toan'] * 100, 1)

    def _chuoi(k, f, nhan=1.0):
        return [[int(x.get('timestamp') or x.get('fundingTime')), round(float(x[f]) * nhan, 6)] for x in (kq.get(k) or []) if x.get(f) is not None]

    chuoi = {
        'oi_usd': _chuoi('oih', 'sumOpenInterestValue'),
        'ls_top_vt': _chuoi('top_vt', 'longShortRatio'), 'ls_top_tk': _chuoi('top_tk', 'longShortRatio'),
        'ls_toan': _chuoi('toan', 'longShortRatio'), 'taker': _chuoi('taker', 'buySellRatio'),
        'funding': [[int(x['fundingTime']), round(float(x['fundingRate']) * 100, 5)] for x in (kq.get('fr') or [])],
        'basis_pt': _chuoi('basis', 'basisRate', 100.0),
    }
    return {'chi_so': snap, 'chuoi': chuoi, 'nhan_dinh': nhan_dinh(snap), 'loi': loi, 'gio': time.strftime('%H:%M:%S')}


def quet(ds=None):
    ds = [_sym(s) for s in (ds or COIN_QUET)][:30]

    def _1(sym):
        r = {'sym': sym}
        try:
            pi = _get('/fapi/v1/premiumIndex', {'symbol': sym}, ttl=30)
            t24 = _get('/fapi/v1/ticker/24hr', {'symbol': sym}, ttl=30)
            oi = _get('/futures/data/openInterestHist', {'symbol': sym, 'period': '1h', 'limit': 25}, ttl=120)
            ls = _get('/futures/data/globalLongShortAccountRatio', {'symbol': sym, 'period': '1h', 'limit': 1}, ttl=120)
            tk = _get('/futures/data/takerlongshortRatio', {'symbol': sym, 'period': '1h', 'limit': 1}, ttl=120)
            fr = _f(pi.get('lastFundingRate'))
            r.update(gia=_f(pi.get('markPrice')), gia_24h=_f(t24.get('priceChangePercent')), kl_24h_usd=_f(t24.get('quoteVolume')),
                     funding=round(fr * 100, 4) if fr is not None else None, oi_usd=_f(oi[-1]['sumOpenInterestValue']) if oi else None,
                     oi_24h=_doi_pt(oi, 'sumOpenInterestValue', 24), ls_toan=_f(ls[-1]['longShortRatio']) if ls else None,
                     taker=_f(tk[-1]['buySellRatio']) if tk else None)
            r['nhan'] = [x['tieu_de'] for x in nhan_dinh(r) if x['muc'] in ('ok', 'er', 'wa')][:2]
        except Exception as e:
            r['loi'] = str(e)
        return r

    with ThreadPoolExecutor(max_workers=6) as ex:
        return {'ds': list(ex.map(_1, ds)), 'gio': time.strftime('%H:%M:%S')}


def api_chi_tiet(q):
    return chi_tiet(q.get('sym'), q.get('khung', '1h'))


def api_quet(q):
    ds = [x for x in str(q.get('ds') or '').split(',') if x.strip()]
    return quet(ds or None)


HTML = r'''
<section class="page" id="p-chi-so-binance">
  <style>
    .csb-kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
    .csb-kpi>div{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:11px 12px}
    .csb-kpi b{display:block;font-size:19px;margin:2px 0}.csb-kpi small{color:var(--mu);font-size:11.5px}
    .csb-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:12px}
    .csb-ch{background:var(--bg);border-radius:10px;padding:8px 10px}.csb-ch h4{margin:0 0 4px;font-size:13px;display:flex;gap:6px}
    .csb-ch h4 span{margin-left:auto;font-weight:500;color:var(--mu)}
    .csb-nd{display:grid;gap:8px}.csb-nd>div{border-left:3px solid var(--bd);background:var(--bg);border-radius:8px;padding:8px 11px}
    .csb-nd .ok{border-color:var(--ok)}.csb-nd .er{border-color:var(--er)}.csb-nd .wa{border-color:var(--wa)}.csb-nd .in{border-color:var(--in)}
    .csb-nd b{display:block}.csb-nd span{font-size:12.5px;color:var(--mu)}
    .csb-tb td,.csb-tb th{white-space:nowrap}.csb-tb tr{cursor:pointer}
    .csb-up{color:var(--ok)}.csb-dn{color:var(--er)}
  </style>
  <div class="top">
    <div><h1>Chỉ số Binance Futures</h1><span class="sub">Funding · Open Interest · Tỷ lệ Long/Short · Mua/bán chủ động · Basis · Sổ lệnh – dữ liệu công khai, không cần key</span></div>
    <span class="sp"></span><span class="sm mu" id="csbGio"></span><button class="btn pri sm" onclick="csbTai()">Làm mới</button>
  </div>
  <div class="wrap">
    <div class="card"><div class="row">
      <input id="csbSym" value="BTC" style="width:120px" placeholder="BTC, ETH…" autocomplete="off">
      <div class="seg" id="csbKhung"><button data-k="15m">15m</button><button data-k="1h" class="on">1h</button><button data-k="4h">4h</button><button data-k="1d">1d</button></div>
    </div></div>
    <div class="csb-kpi" id="csbKpi" style="margin-bottom:14px"><div class="empty" style="grid-column:1/-1">Đang tải từ Binance…</div></div>
    <div class="card"><h2>Nhận định tự động <span class="sp"></span><span class="sm mu">Quy tắc phổ biến – chỉ tham khảo</span></h2><div class="csb-nd" id="csbNd"></div></div>
    <div class="card"><h2>Diễn biến <span class="sp"></span><span class="sm mu" id="csbSoDiem"></span></h2><div class="csb-g" id="csbCh"></div></div>
    <div class="card"><h2>Quét nhiều coin <span class="sp"></span><button class="btn sm" onclick="csbQuet()">Quét</button></h2>
      <div class="tblwrap"><table class="csb-tb"><thead><tr><th>Coin</th><th>Giá 24h</th><th>Funding/8h</th><th>OI (USD)</th><th>OI 24h</th><th>L/S toàn TT</th><th>Mua/Bán 1h</th><th>Đáng chú ý</th></tr></thead>
      <tbody id="csbQuetDs"><tr><td colspan="8" class="mu">Bấm Quét để xem.</td></tr></tbody></table></div></div>
  </div>
</section>
'''

JS = r'''
let csbK='1h',csbDaQuet=false;
const csbSo=(x,n=2)=>x==null?'—':Number(x).toLocaleString('vi-VN',{maximumFractionDigits:n});
const csbTien=x=>x==null?'—':x>=1e9?csbSo(x/1e9,2)+' tỷ $':x>=1e6?csbSo(x/1e6,1)+' tr $':csbSo(x,0)+' $';
const csbPt=(x,n=2)=>x==null?'—':'<span class="'+(x>=0?'csb-up':'csb-dn')+'">'+(x>0?'+':'')+csbSo(x,n)+'%</span>';
function csbVe(ds,mau,moc){
  if(!ds||ds.length<2)return '<div class="mu sm">Chưa có dữ liệu</div>';
  const W=320,H=90,v=ds.map(x=>x[1]),lo=Math.min(...v,moc??Infinity),hi=Math.max(...v,moc??-Infinity),r=(hi-lo)||1;
  const X=i=>i/(ds.length-1)*W,Y=y=>H-4-(y-lo)/r*(H-8);
  const d=ds.map((x,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(x[1]).toFixed(1)).join(' ');
  return '<svg viewBox="0 0 '+W+' '+H+'" style="width:100%;height:90px">'+(moc!=null&&moc>=lo&&moc<=hi?'<line x1="0" x2="'+W+'" y1="'+Y(moc)+'" y2="'+Y(moc)+'" stroke="var(--bd)" stroke-dasharray="4 3"/>':'')+
    '<path d="'+d+' L'+W+' '+H+' L0 '+H+'Z" fill="'+mau+'" opacity=".09"/><path d="'+d+'" fill="none" stroke="'+mau+'" stroke-width="1.8"/></svg>';
}
async function csbTai(){
  const sym=($('#csbSym').value||'BTC').trim();
  let d;try{d=await api('/api/mr/chi-so-binance?lenh=chi_tiet&sym='+encodeURIComponent(sym)+'&khung='+csbK)}catch(e){$('#csbKpi').innerHTML='<div class="empty" style="grid-column:1/-1"><b>Lỗi</b>'+esc(e.message)+'</div>';return}
  const c=d.chi_so,ch=d.chuoi;$('#csbGio').textContent=c.sym+' · '+d.gio;
  const o=[['Giá Mark',csbSo(c.gia,c.gia>=100?2:5),'24h: '+csbPt(c.gia_24h)],
    ['Funding / 8h',csbPt(c.funding,4),'≈ '+csbSo(c.funding_nam,1)+'%/năm'+(c.funding_ke_tiep?' · kỳ tới '+new Date(c.funding_ke_tiep).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'}):'')],
    ['Open Interest',csbTien(c.oi_usd),'24h: '+csbPt(c.oi_24h)],
    ['L/S Top trader (vị thế)',csbSo(c.ls_top_vt),'theo tài khoản: '+csbSo(c.ls_top_tk)],
    ['L/S toàn thị trường',csbSo(c.ls_toan),c.long_pt_toan!=null?csbSo(c.long_pt_toan,1)+'% tài khoản Long':''],
    ['Mua / Bán chủ động',csbSo(c.taker),'khung '+c.khung+' gần nhất'],
    ['Basis',csbPt(c.basis_pt,3),'chênh Futures – Index'],
    ['Sổ lệnh ±1%',csbPt(c.so_lenh,0),'dương = chờ mua nhiều hơn']];
  $('#csbKpi').innerHTML=o.map(x=>'<div><small>'+x[0]+'</small><b>'+x[1]+'</b><small>'+x[2]+'</small></div>').join('');
  $('#csbNd').innerHTML=d.nhan_dinh.length?d.nhan_dinh.map(n=>'<div class="'+n.muc+'"><b>'+esc(n.tieu_de)+'</b><span>'+esc(n.giai_thich)+'</span></div>').join(''):'<div class="mu sm">Chưa đủ dữ liệu.</div>';
  const cuoi=a=>a&&a.length?a[a.length-1][1]:null;
  const bd=[['Open Interest (USD)',ch.oi_usd,'#2563eb',null,csbTien(cuoi(ch.oi_usd))],['Funding rate (%/8h, 30 kỳ)',ch.funding,'#b7791f',0,csbSo(cuoi(ch.funding),4)+'%'],
    ['L/S Top trader – vị thế',ch.ls_top_vt,'#1f8a56',1,csbSo(cuoi(ch.ls_top_vt))],['L/S toàn thị trường',ch.ls_toan,'#7c3aed',1,csbSo(cuoi(ch.ls_toan))],
    ['Mua / Bán chủ động',ch.taker,'#0e7490',1,csbSo(cuoi(ch.taker))],['Basis (%)',ch.basis_pt,'#c0392b',0,csbSo(cuoi(ch.basis_pt),3)+'%']];
  $('#csbCh').innerHTML=bd.map(b=>'<div class="csb-ch"><h4>'+b[0]+'<span>'+b[4]+'</span></h4>'+csbVe(b[1],b[2],b[3])+'</div>').join('');
  $('#csbSoDiem').textContent=(ch.oi_usd||[]).length+' điểm · khung '+c.khung+(Object.keys(d.loi||{}).length?' · thiếu: '+Object.keys(d.loi).join(', '):'');
  if(!csbDaQuet){csbDaQuet=true;csbQuet()}
}
async function csbQuet(){
  $('#csbQuetDs').innerHTML='<tr><td colspan="8" class="mu">Đang quét…</td></tr>';
  try{const d=await api('/api/mr/chi-so-binance?lenh=quet');
    $('#csbQuetDs').innerHTML=d.ds.map(r=>r.loi?'<tr><td><b>'+esc(r.sym.replace('USDT',''))+'</b></td><td colspan="7" class="mu sm">'+esc(r.loi)+'</td></tr>':
      '<tr data-s="'+r.sym+'"><td><b>'+esc(r.sym.replace('USDT',''))+'</b></td><td>'+csbPt(r.gia_24h)+'</td><td>'+csbPt(r.funding,4)+'</td><td>'+csbTien(r.oi_usd)+'</td><td>'+csbPt(r.oi_24h,1)+
      '</td><td>'+csbSo(r.ls_toan)+'</td><td>'+csbSo(r.taker)+'</td><td class="sm">'+esc((r.nhan||[]).join(' · '))+'</td></tr>').join('')}
  catch(e){$('#csbQuetDs').innerHTML='<tr><td colspan="8" style="color:var(--er)">'+esc(e.message)+'</td></tr>'}
}
$('#csbKhung').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;csbK=b.dataset.k;$$('#csbKhung button').forEach(x=>x.classList.toggle('on',x===b));csbTai()});
$('#csbSym').addEventListener('keydown',e=>{if(e.key==='Enter')csbTai()});
$('#csbQuetDs').addEventListener('click',e=>{const tr=e.target.closest('tr[data-s]');if(!tr)return;$('#csbSym').value=tr.dataset.s.replace('USDT','');csbTai();$('main').scrollTop=0});
'''

TRANG = dict(
    ma='chi-so-binance',
    ten='Chỉ số Binance',
    icon=ICON,
    thu_tu=16,
    html=HTML,
    js=JS,
    khi_mo='csbTai()',
    get={'chi_tiet': api_chi_tiet, 'quet': api_quet},
)
