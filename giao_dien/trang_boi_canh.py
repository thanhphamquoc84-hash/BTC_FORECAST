# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "BOI CANH" (R3, 21/11/2026): cac chi so boi canh thi truong + dien giai. Loi: lavita_boi_canh.py.
API /api/mr/boi-canh: GET tt[&coin=ETHUSDT]. Chi doc; viec tai 2 chi so ngoai do lich cap nhat lam (toi da 6 gio 1 lan).
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_boi_canh as BC   # noqa: E402
import xu_huong as XH          # noqa: E402


def tt(q=None):
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    w = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
    coin = re.sub(r'[^A-Z0-9]', '', str((q or {}).get('coin') or 'BTCUSDT').upper())[:20] or 'BTCUSDT'
    th = BC.tong_hop(goc, coin, universe=sorted(XH._universe()) or w)
    th['ds_coin'] = w
    return th


HTML = r'''<section class="page" id="p-boi-canh">
 <div class="top"><div><h1>Bối cảnh thị trường</h1><div class="sub">Tâm lý, đòn bẩy, dòng tiền, coin mạnh / yếu so với BTC – để đọc cùng dự báo. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><span class="sm mu">Funding / OI / long-short của</span> <select id="bcCoin" style="width:auto;display:inline-block"></select></div>
 <div class="wrap">
  <div id="bcThe" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px"><span class="mu">…</span></div>
  <div class="card" style="margin-top:14px"><h2>Mạnh / yếu so với BTC trong 7 ngày <span class="mu sm" id="bcBtc" style="font-weight:normal"></span></h2><div id="bcMY" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">"Hơn BTC" = lợi suất của coin trừ lợi suất của BTC cùng kỳ. Mạnh hơn trong quá khứ không có nghĩa sẽ tiếp tục mạnh.</div></div>
  <div class="hint sm" id="bcGhiChu"></div>
 </div>
</section>'''

JS = r'''
const bcPt=(v,d=1)=>v==null?'–':(v>=0?'+':'')+(v*100).toFixed(d).replace('.',',')+'%';
function bcLuc(ms){if(!ms)return '–';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function bcThanh(pv){if(pv==null)return '';const x=Math.round(pv*100);return `<div title="vị trí so với lịch sử" style="position:relative;height:6px;border-radius:3px;background:var(--bd);margin:8px 0 4px"><div style="position:absolute;left:calc(${x}% - 5px);top:-3px;width:10px;height:12px;border-radius:3px;background:var(--ac)"></div></div><div class="mu" style="display:flex;justify-content:space-between;font-size:11px"><span>thấp</span><span>cao</span></div>`}
async function bcTai(){const sel=$('#bcCoin');try{const d=await api('/api/mr/boi-canh?lenh=tt&coin='+encodeURIComponent(sel.value||'BTCUSDT'));
 if(!sel.options.length){sel.innerHTML=d.ds_coin.map(s=>`<option value="${esc(s)}">${esc(s.replace('USDT',''))}</option>`).join('');sel.value=d.coin}
 $('#bcThe').innerHTML=d.the.length?d.the.map(x=>`<div class="card" style="margin:0"><div class="mu sm">${esc(x.ten)}${x.cu?' <span style="color:var(--wa)">· số cũ</span>':''}</div><div style="font-size:20px;font-weight:700;margin:4px 0">${esc(x.gia_tri)}</div><div class="sm">${esc(x.so_voi)}</div>${bcThanh(x.phan_vi)}<div class="sm" style="margin-top:6px">${esc(x.dien_giai)}</div><div class="sm mu" style="margin-top:6px">${esc(x.y_nghia)}</div><div class="mu" style="font-size:11px;margin-top:6px">Số liệu lúc ${bcLuc(x.luc)}</div></div>`).join(''):'<span class="mu">Chưa có số liệu bối cảnh. Phần mềm tải sau lần cập nhật theo lịch kế tiếp.</span>';
 const dong=x=>`<tr><td>${esc(x.coin.replace('USDT',''))}</td><td>${bcPt(x.r7)}</td><td style="color:${x.hon7>=0?'var(--ok)':'var(--er)'}">${bcPt(x.hon7)}</td><td>${bcPt(x.hon30)}</td></tr>`,dau='<table><thead><tr><th>Coin</th><th>7 ngày</th><th>Hơn BTC 7 ngày</th><th>Hơn BTC 30 ngày</th></tr></thead><tbody>';
 $('#bcBtc').textContent=d.btc_7_ngay==null?'':'· BTC 7 ngày: '+bcPt(d.btc_7_ngay)+' · '+d.so_coin+' coin';
 $('#bcMY').innerHTML=d.manh.length?'<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px"><div><b>Mạnh nhất</b>'+dau+d.manh.map(dong).join('')+'</tbody></table></div><div><b>Yếu nhất</b>'+dau+d.yeu.map(dong).join('')+'</tbody></table></div></div>':'<span class="mu">Chưa đủ dữ liệu giá.</span>';
 $('#bcGhiChu').innerHTML=esc(d.ghi_chu)+(d.tai_luc?' Hai chỉ số ngoài tải lúc '+bcLuc(d.tai_luc)+'.':'')+(d.loi_tai.length?' <span style="color:var(--wa)">Lần tải gần nhất lỗi: '+esc(d.loi_tai.join('; '))+'.</span>':'')}
 catch(e){$('#bcThe').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#bcCoin').addEventListener('change',bcTai);
'''

TRANG = dict(
    ma='boi-canh', ten='Bối cảnh', thu_tu=32, html=HTML, js=JS, khi_mo='bcTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>',
    get=dict(tt=tt),
    post={},
)
