# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - THE "MANH HON BTC THEO 11 KHUNG" (01/01/2027): 15 phut -> 1 nam. Moi coin co 2 so: tu than tang / giam bao nhieu trong khung
va hon BTC bao nhieu. Dung chung anh chup voi trang Manh hon BTC (manh_hon_btc.py), moi gio bao cao gio lam moi 1 lan.
"""
import time
from html import escape as e

import manh_hon_btc as M
import trang_manh_hon as TM

MA = [k for k, _, _, _ in M.KHUNG_11]
CSS_BANG = '''.m11x{overflow:auto;max-height:75vh}.m11x table{border-collapse:separate;border-spacing:0;font-variant-numeric:tabular-nums;font-size:13px;width:100%}
.m11x th,.m11x td{padding:7px 9px;text-align:right;white-space:nowrap;border-bottom:1px solid rgba(128,128,128,.22)}.m11x th{position:sticky;top:0;z-index:2;background:var(--m11n,#fff)}
.m11x th:first-child,.m11x td:first-child{text-align:left;position:sticky;left:0;z-index:1;background:var(--m11n,#fff);font-weight:700}.m11x th:first-child{z-index:3}
.m11x td.t{background:#bfe8cf;color:#0b4a26;font-weight:600}.m11x td.a{opacity:.6}.m11x tr.b td{font-weight:600;border-bottom-width:2px}'''


def api_xem(q=None):
    x = (M.doc_bang_tin() or {}).get('x') or {}
    D = x.get('k11')
    if not D:
        return dict(luc=None)
    r = M.xep_11(D)
    du = [k for k, _, _, _ in M.KHUNG_11]
    so = []
    for s, d in D.items():
        co = [k for k in du if d.get(k) is not None and r[k]['btc'] is not None] if s != M.BTC else []
        n = sum(d[k] > r[k]['btc'] and d[k] > 0 for k in co)
        if n:
            so.append(dict(ma=s[:-4], dat=n, co=len(co)))
    return dict(luc=x['luc'] * 1000, so_coin=len(D) - 1, khung=[dict(ma=k, ten=t, btc=r[k]['btc'], co=r[k]['co'], hon=r[k]['hon'], tang=r[k]['tang'], ds=[[s[:-4], a, b] for s, a, b in r[k]['ds']]) for k, t, _, _ in M.KHUNG_11],
                ben=sorted(so, key=lambda z: (-z['dat'], z['co'], z['ma']))[:15])


def _so(v):
    return '{:+,.1f}'.format(v).replace(',', '_').replace('.', ',').replace('_', '.').replace('-', '−')


def bang(D, sx='24h', nut=False):
    """Bang HTML: moi hang 1 coin, moi cot 1 khung; o = hon BTC bao nhieu diem %. Lop 't' (to mau): vua hon BTC vua tang so voi chinh no; 'a': kem BTC."""
    sx, b = sx if sx in MA else '24h', D[M.BTC]
    hon = lambda s, k: None if D[s].get(k) is None or b.get(k) is None else D[s][k] - b[k]
    ds = sorted((s for s in D if s != M.BTC), key=lambda s: (hon(s, sx) is None, -(hon(s, sx) or 0), s))

    def o(s, k):
        v = hon(s, k)
        if v is None:
            return '<td class="a" title="Chưa đủ lịch sử">–</td>'
        return '<td%s title="So với chính nó %s%%">%s</td>' % (' class="t"' if v > 0 and D[s][k] > 0 else ' class="a"' if v <= 0 else '', _so(D[s][k]), _so(v))
    dau = ''.join('<th%s>%s</th>' % (' aria-sort="descending"' if k == sx else '', ('<button class="btn sm%s" onclick="m11Bang(\'%s\')">%s</button>' % (' pri' if k == sx else '', k, t)) if nut else t + (' ▼' if k == sx else '')) for k, t, _, _ in M.KHUNG_11)
    return '<div class="m11x"><table><thead><tr><th>Coin</th>%s</tr></thead><tbody><tr class="b"><td>BTC (tự nó, %%)</td>%s</tr>%s</tbody></table></div>' % (
        dau, ''.join('<td>%s</td>' % ('–' if b.get(k) is None else _so(b[k])) for k in MA), ''.join('<tr><td>%s</td>%s</tr>' % (e(s[:-4]), ''.join(o(s, k) for k in MA)) for s in ds))


CHU_THICH = 'Số trong ô: coin hơn (+) hoặc kém (−) BTC bao nhiêu điểm %. Ô tô xanh: coin hơn BTC và giá cũng tăng so với chính nó lúc đầu khung. Số dương không tô: coin chỉ giảm ít hơn BTC. Dấu –: chưa đủ lịch sử.'


def _x():
    x = (M.doc_bang_tin() or {}).get('x') or {}
    if not x.get('k11'):
        raise ValueError('Chưa có số liệu – bấm Cập nhật trước.')
    return x


def api_bang(q):
    return dict(html=bang(_x()['k11'], q.get('sx'), True))


def tep(x, sx='24h'):
    luc = time.strftime('%H:%M %d/%m/%Y', time.localtime(x['luc']))
    return ('<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Coin so với BTC theo 11 khung</title>'
            '<style>body{font-family:"Segoe UI",Arial,sans-serif;margin:16px;color:#182230;background:#fff;line-height:1.5}h1{font-size:21px;margin:0 0 4px}p{color:#526071;font-size:14px;margin:6px 0 12px;max-width:75ch}%s</style></head><body>'
            '<h1>Coin so với BTC theo 11 khung thời gian</h1><p>%s giờ Việt Nam. %d hợp đồng có khối lượng 24 giờ lớn nhất trên Binance Futures, xếp theo cột %s. Khung 3 tháng trở lên tính theo nến ngày.</p><p>%s</p>%s'
            '<p>Bảng tả việc đã qua. Số liệu tham khảo, không phải khuyến nghị đầu tư.</p></body></html>') % (CSS_BANG, luc, len(x['k11']) - 1, dict((k, t) for k, t, _, _ in M.KHUNG_11).get(sx, '1 ngày'), CHU_THICH, bang(x['k11'], sx))


def api_tai(q=None):
    return {'_tep': (tep(_x(), (q or {}).get('sx') or '24h').encode('utf-8'), 'text/html; charset=utf-8', 'coin_so_btc_11_khung.html')}


def api_chay(d=None):
    TM.api_chay()
    return api_xem()


HTML = r'''
<section class="page" id="p-manh-11-khung">
  <div class="top"><div><h1>Mạnh hơn BTC theo 11 khung</h1><span class="sub">Từ 15 phút đến 1 năm</span></div><span class="sp"></span>
    <span class="mu sm" id="m11TT" role="status"></span><button class="btn pri sm" id="m11Nut" onclick="m11Chay()">Cập nhật</button></div>
  <style>'''+CSS_BANG+r'''#p-manh-11-khung{--m11n:var(--card,#fff)}</style>
  <div class="wrap nh-wrap" style="max-width:1160px">
    <div class="card"><div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap"><h3 style="margin:0">Bảng tất cả coin</h3><button class="btn sm" onclick="m11Tai()">Tải bảng</button></div>
      <div class="mu sm" style="margin:8px 0">'''+CHU_THICH+r''' Bấm tên khung để xếp lại.</div><div id="m11Lon"></div></div>
    <div class="card"><h3>Xem kỹ một khung</h3>
      <div id="m11Khung" class="row" style="gap:6px;flex-wrap:wrap"></div>
      <label class="sm" style="display:flex;gap:6px;align-items:center;margin-top:12px"><input type="checkbox" id="m11Tang" checked onchange="m11Ve()"> Chỉ coin có giá tăng so với chính nó</label>
      <div id="m11Tom" class="sm" style="margin:12px 0"></div>
      <div id="m11Bang"><div class="empty">Đang tải…</div></div>
    </div>
    <div class="card"><h3>Đạt nhiều khung nhất</h3><div class="mu sm">Số khung mà coin vừa hơn BTC vừa tự tăng giá, trên số khung có đủ lịch sử.</div><div id="m11Ben"></div></div>
    <div class="mu sm">So các hợp đồng có khối lượng 24 giờ lớn nhất trên Binance Futures. Khung 3 tháng trở lên tính theo nến ngày. Bảng tả việc đã qua, chưa có bằng chứng coin mạnh sẽ mạnh tiếp. Số liệu tham khảo, không phải khuyến nghị đầu tư.</div>
  </div>
</section>
'''

JS = r'''
let _m11=null,_m11k='24h';
const m11P=v=>v==null?'–':(v>0?'+':v<0?'−':'')+Math.abs(v).toLocaleString('vi-VN',{minimumFractionDigits:1,maximumFractionDigits:1})+'%',m11M=v=>v>0?'var(--ok)':v<0?'var(--er)':'inherit';
function m11Ve(){const d=_m11;if(!d||!d.luc){$('#m11Bang').innerHTML='<div class="empty"><b>Chưa có số liệu</b>Bấm Cập nhật để lấy.</div>';return}
 $('#m11Khung').innerHTML=d.khung.map(k=>`<button class="btn sm${k.ma==_m11k?' pri':''}" aria-pressed="${k.ma==_m11k}" onclick="_m11k='${k.ma}';m11Ve()">${k.ten}</button>`).join('');
 const k=d.khung.find(x=>x.ma==_m11k),t=$('#m11Tang').checked,ds=k.ds.filter(x=>!t||x[1]>0);
 $('#m11Tom').innerHTML=`Trong <b>${k.ten}</b>, BTC <b style="color:${m11M(k.btc)}">${m11P(k.btc)}</b>. ${k.hon}/${k.co} coin hơn BTC, trong đó ${k.tang} coin tự tăng giá.${k.co<d.so_coin?' '+(d.so_coin-k.co)+' coin chưa đủ lịch sử.':''}`;
 $('#m11Bang').innerHTML=ds.length?`<table style="width:100%;font-variant-numeric:tabular-nums"><thead><tr><th style="text-align:left">Coin</th><th style="text-align:right">So với chính nó</th><th style="text-align:right">Hơn BTC (điểm %)</th></tr></thead><tbody>${ds.map(x=>`<tr><td><b>${esc(x[0])}</b></td><td style="text-align:right;color:${m11M(x[1])}">${m11P(x[1])}</td><td style="text-align:right">${m11P(x[2]).replace('%','')}</td></tr>`).join('')}</tbody></table>`:'<div class="empty">Không có coin nào thỏa điều kiện ở khung này.</div>';
 $('#m11Ben').innerHTML=d.ben.map(x=>`<div class="nh-row" style="cursor:default;justify-content:space-between"><b>${esc(x.ma)}</b><span>${x.dat}/${x.co} khung</span></div>`).join('');
 $('#m11TT').textContent=new Date(d.luc).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})}
let _m11s='24h';
async function m11Bang(k){_m11s=k||_m11s;try{const cu=$('#m11Lon .m11x'),x=cu?cu.scrollLeft:0;$('#m11Lon').innerHTML=(await api('/api/mr/manh-11-khung?lenh=bang&sx='+_m11s)).html;$('#m11Lon .m11x').scrollLeft=x}catch(e){$('#m11Lon').innerHTML='<div class="empty">'+esc(e.message)+'</div>'}}
async function m11Tai(){try{await taiTep('/api/mr/manh-11-khung?lenh=tai&sx='+_m11s,'coin_so_btc_11_khung.html')}catch(e){toast(e.message,1)}}
async function m11Mo(){m11Bang();try{_m11=await api('/api/mr/manh-11-khung?lenh=xem');m11Ve()}catch(e){toast(e.message,1)}}
async function m11Chay(){const n=$('#m11Nut');if(n.disabled)return;n.disabled=true;$('#m11TT').textContent='Đang so 60 coin…';
 try{_m11=await api('/api/mr/manh-11-khung',{lenh:'chay'});m11Ve();m11Bang()}catch(e){$('#m11TT').textContent='';toast(e.message,1)}finally{n.disabled=false}}
'''

TRANG = dict(ma='manh-11-khung', ten='Mạnh hơn BTC theo 11 khung', thu_tu=13, html=HTML, js=JS, khi_mo='m11Mo()',
             get={'xem': api_xem, 'bang': api_bang, 'tai': api_tai}, post={'chay': api_chay}, post_admin=True)
