# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "NHAN DINH COIN" (30/12/2026): bam 1 nut -> nhan dinh 1 coin (nhan_dinh_coin.py) va ghi nhat ky.
"""
import threading, time

import doan_nen_4h as D4
import ho_so_coin as HS
import mau_infographic as MI
import nen_cap_btc as NC
import nguyen_nhan as NN
import nhan_dinh_coin as N

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M4 5h16M4 10h10M4 15h7"/><circle cx="16.5" cy="15.5" r="3.5"/><path d="M19 18l2.5 2.5"/>'
_KHOA = threading.Lock()
_DS = dict(luc=0, ds=[])


def api_chay(d):
    if not _KHOA.acquire(blocking=False):
        raise RuntimeError('Đang nhận định một coin khác – đợi vài giây rồi bấm lại.')
    try:
        return N.chay((d or {}).get('coin'))
    finally:
        _KHOA.release()


_AI = {}                    # id -> 'dang' | loi (Google AI chay nen: 10 - 90 giay)


def _chay_ai(khoa, viec):
    try:
        viec(khoa[1])
        _AI.pop(khoa, None)
        HS.tu_luu(khoa[1])
    except Exception as e:      # noqa: BLE001 - bao loi ra giao dien
        _AI[khoa] = 'Google AI lỗi: %s' % e


def api_ai(d, ten='ai', viec=None):
    i = int(d.get('id') or 0)
    khoa = (ten, i)
    N.xem(i)
    with _KHOA:
        if 'dang' in _AI.values():
            raise RuntimeError('Google AI đang viết một bản khác – đợi xong rồi thử lại.')
        _AI[khoa] = 'dang'
    threading.Thread(target=_chay_ai, args=(khoa, viec or N.lam_ai), daemon=True).start()
    return dict(ok=True)


def api_nguyen_nhan(d):
    return api_ai(d, 'nn', NN.lam)


def api_ai_tt(q):
    i = int(q.get('id') or 0)
    v = _AI.get(('nn' if q.get('viec') == 'nn' else 'ai', i))
    if v:
        return dict(dang=v == 'dang', loi='' if v == 'dang' else v)
    k = N.xem(i)
    return dict(dang=False, loi='', ai=k['ai'], doi_chieu=k['doi_chieu'], nguyen_nhan=k['nguyen_nhan'])


def api_ds_coin(q=None):
    if time.time() - _DS['luc'] > 3600:
        _DS.update(ds=sorted({N._goc(s) for s in N.ds_ma()}), luc=time.time())
    return dict(ds=_DS['ds'])


def api_nhat_ky(q):
    N.cham_ket_qua()
    c = (q.get('coin') or '').strip().upper()
    kq = N.nhat_ky()
    if c:
        ma = next((x['sym'] for x in kq['ds'] if x['ten'] == c), c + 'USDT')
        kq = dict(N.nhat_ky(ma), coin=kq['coin'])
    return kq


def api_drive(d):
    r = HS.luu(N.xem(d.get('id') or 0)['sym'])
    return dict(ten=r['ten'], thu_muc=r['thu_muc'])


def api_infographic(q):
    ten, h = MI.lap(q.get('id') or 0)
    return {'_tep': (h.encode('utf-8'), 'text/html; charset=utf-8', ten)}


def api_ghi_chu(d):
    N.sua_ghi_chu(d.get('id'), d.get('ghi_chu'))
    return dict(ok=True)


def api_xoa(d):
    N.xoa(d.get('id'))
    return dict(ok=True)


HTML = r'''
<section class="page" id="p-nhan-dinh">
<style>
.nd-wrap{max-width:980px;margin:0 auto}
.nd-kl{font-size:17px;font-weight:650;line-height:1.4;margin:0 0 8px}
.nd-ds{margin:0;padding-left:18px}.nd-ds li{margin:4px 0}
.nd-o{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px 16px}
.nd-o span{display:block;color:var(--mu);font-size:12.5px}.nd-o b{font-size:15px;font-weight:600}
.nd-b{overflow-x:auto;margin:0 -4px}.nd-b table{width:100%;border-collapse:collapse;font-size:13.5px}
.nd-b th,.nd-b td{padding:8px;text-align:right;border-bottom:1px solid var(--bd);vertical-align:top;white-space:nowrap}
.nd-b th{color:var(--mu);font-weight:550;font-size:12.5px;background:none}
.nd-b th:first-child,.nd-b td:first-child,.nd-b .tr{text-align:left}.nd-b tr:last-child td{border-bottom:0}
.nd-chu th,.nd-nkb th:last-child{text-align:left}.nd-b .xd{white-space:normal;min-width:150px;text-align:left}
.nd-h3{font-size:13.5px;font-weight:650;margin:18px 0 6px}h2+.nd-h3{margin-top:4px}
.nd-n{padding:10px 0;border-bottom:1px solid var(--bd)}.nd-n:last-child{border-bottom:0;padding-bottom:0}
.nd-n p{margin:3px 0 0;line-height:1.5}
.nd-p{margin:0 0 8px;line-height:1.55}#ndAi summary{cursor:pointer;color:var(--mu);font-size:13px;margin:6px 0}
.nd-tl{display:flex;height:8px;width:90px;border-radius:4px;overflow:hidden;background:var(--er);margin:6px 0 0 auto}.nd-tl i{background:var(--ok);display:block}
.nd-nk{cursor:pointer}.nd-nk:hover td{background:var(--bg)}.nd-nk.on td{background:var(--acbg)}
.nd-cap text{font-size:11px;fill:var(--mu)}.nd-cap svg{display:block;width:100%;touch-action:pan-y}#ndCapTT{min-height:38px;margin:8px 0 4px;font-variant-numeric:tabular-nums}
.nd-px{display:flex;height:12px;border-radius:6px;overflow:hidden;background:var(--er);margin:8px 0 6px}.nd-px i{background:var(--ok);border-right:2px solid var(--card)}
.nd-seg{display:flex;flex-wrap:wrap;gap:8px}.nd-seg .seg button:disabled{opacity:.4}
#ndMa{width:150px;text-transform:uppercase}#ndMa::placeholder{text-transform:none}
@media(max-width:760px){.nd-b th,.nd-b td{padding:8px 6px}#ndMa{flex:1;width:auto;min-width:0}}
</style>
  <div class="top"><div><h1>Nhận định coin</h1><span class="sub">Xu hướng, sức mạnh so với BTC, nến, sự kiện. Mỗi lần nhận định được lưu vào nhật ký.</span></div></div>
  <div class="wrap nd-wrap">
    <div class="card">
      <form class="row" onsubmit="ndChay();return false">
        <input id="ndMa" list="ndDs" placeholder="Mã coin" aria-label="Mã coin" autocomplete="off" maxlength="20" value="BTC"><datalist id="ndDs"></datalist>
        <button class="btn pri" id="ndNut" type="submit">Nhận định</button>
        <button class="btn" type="button" onclick="ndCap($('#ndMa').value)">Xem nến</button>
        <button class="btn" type="button" onclick="$('#ndTheNk').scrollIntoView()">Xem nhật ký</button>
        <span class="mu sm" id="ndTT"></span>
      </form>
      <div class="chips" id="ndNhanh" style="margin-top:10px"></div>
    </div>
    <div class="card">
      <h2 id="ndCapTen">Nến coin so với BTC</h2>
      <div class="nd-seg">
        <div class="seg" id="ndCapLo"><button type="button" data-k="btc" class="on" onclick="ndCapL='btc';ndCapVe()">So với BTC</button><button type="button" data-k="usdt" onclick="ndCapL='usdt';ndCapVe()">USDT</button></div>
        <div class="seg" id="ndCapKh"><button type="button" data-k="1h" onclick="ndCapK='1h';ndCap()">1 giờ</button><button type="button" data-k="4h" onclick="ndCapK='4h';ndCap()">4 giờ</button><button type="button" data-k="12h" class="on" onclick="ndCapK='12h';ndCap()">12 giờ</button><button type="button" data-k="1d" onclick="ndCapK='1d';ndCap()">Ngày</button><button type="button" data-k="1w" onclick="ndCapK='1w';ndCap()">Tuần</button></div>
      </div>
      <div class="mu sm" id="ndCapTT">Đang tải nến…</div>
      <div class="nd-cap" id="ndCapSvg"></div>
      <div class="mu sm" style="margin-top:6px">Rỗng là tăng, đặc là giảm, đường vàng là trung bình 25 nến; nến cuối chưa đóng. Giá so với BTC = giá coin chia giá BTC trên Binance Futures; râu nến là gần đúng, không nên dùng làm mốc giá.</div>
    </div>
    <div class="card"><h2 id="ndD4Ten">Nến 4 giờ đang chạy</h2><div id="ndD4"><div class="mu sm">Đang tính…</div></div></div>
    <div id="ndKq"></div>
    <div class="card" id="ndTheNk" style="scroll-margin-top:90px">
      <h2>Nhật ký nhận định<span class="sp"></span><select id="ndLoc" aria-label="Lọc theo coin" onchange="ndNhatKy()" style="width:auto"><option value="">Tất cả coin</option></select></h2>
      <div id="ndTk" class="mu sm" style="margin-bottom:8px"></div>
      <div id="ndNk" class="nd-nkb"><div class="empty">Đang tải nhật ký…</div></div>
    </div>
  </div>
</section>
'''

JS = r'''
let ndCur=null,ndDaMo=false;
const ndSo=(v,n=2)=>v==null?'–':v.toLocaleString('vi-VN',{minimumFractionDigits:n,maximumFractionDigits:n}).replace('-','−');
const ndGia=v=>{if(v==null)return'–';const a=Math.abs(v);return ndSo(v,a>=1e4?0:a>=10?2:a>=.1?4:a>=.001?6:9)};
const ndPt=(v,n=1)=>v==null?'–':(v>0?'+':'')+ndSo(v,n)+'%';
const ndMau=v=>v==null||v==0?'':v>0?'ok':'er';
const ndPtM=(v,n=1)=>'<span class="'+ndMau(v)+'">'+ndPt(v,n)+'</span>';
const ndUsd=v=>v==null?'–':v>=1e9?ndSo(v/1e9,2)+' tỷ':v>=1e5?ndSo(v/1e6,1)+' triệu':ndSo(v/1e3,0)+' nghìn';
const ndGio=(t,ngay)=>{const d=new Date(t),p=x=>String(x).padStart(2,'0');return (ngay?'':p(d.getHours())+':'+p(d.getMinutes())+' ')+p(d.getDate())+'/'+p(d.getMonth()+1)};
const ndHuong=h=>h>0?'<span class="ok">Tăng</span>':h<0?'<span class="er">Giảm</span>':'<span class="mu">Trung tính</span>';
const ND_NG={tang:['ok','Nghiêng tăng'],giam:['er','Nghiêng giảm'],lan:['mu','Lẫn lộn']};
const ndNg=n=>'<b class="'+ND_NG[n][0]+'">'+ND_NG[n][1]+'</b>';
const ndO=(l,v)=>'<div><span>'+l+'</span><b>'+v+'</b></div>';
const ndBang=(hd,ds)=>'<div class="nd-b"><table><thead><tr>'+hd.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+ds.join('')+'</tbody></table></div>';
const ndThe=(t,b)=>'<div class="card"><h2>'+t+'</h2>'+b+'</div>';
const ndDoan=t=>t.split(/\n+/).filter(x=>x.trim()).map(x=>x.length<45&&!/[.:;]$/.test(x.trim())?ndH3(esc(x)):'<p class="nd-p">'+esc(x)+'</p>').join('');
function ndVeAi(k){const e=$('#ndAi');if(!e)return;const a=k.ai;
 if(!a){e.innerHTML='<div class="row"><span class="mu sm" id="ndAiTT">'+esc(k.ai_loi||'Chưa có bản của Google AI.')+'</span><button class="btn sm" onclick="ndGoiAi('+k.id+')">Nhờ Google AI viết</button></div>';return}
 const r=a.ra;e.innerHTML='<p class="nd-p"><b>'+esc(k.doi_chieu)+'</b></p>'+(k.tong_hop?ndH3('Tổng hợp của Claude')+ndDoan(k.tong_hop):'')+'<details'+(k.tong_hop?'':' open')+'><summary>Bản viết độc lập của '+esc(a.nguon)+'</summary>'+ndDoan(a.text)+'<div class="mu sm">Phần mềm rà giá và tỷ lệ %: '+r.khop+' số khớp'+(r.khong_khop.length?', <span class="er">'+r.khong_khop.length+' số không có trong số liệu gốc: '+esc(r.khong_khop.join('; '))+'</span>':', không có số lạ')+'.</div></details>'}
async function ndGoiAi(i){
 const tt=x=>{const e=$('#ndAi');if(e&&ndCur==i)e.innerHTML=x};
 try{await api('/api/mr/nhan-dinh',{lenh:'ai',id:i})}catch(e){if(ndCur==i)ndVeAi({id:i,ai_loi:e.message});return}
 for(let g=0;g<400;g+=3){tt('<span class="mu sm">Google AI đang viết bản độc lập… '+g+' giây</span>');await new Promise(r=>setTimeout(r,3000));
  let v;try{v=await api('/api/mr/nhan-dinh?lenh=ai_tt&id='+i)}catch(e){continue}
  if(v.dang)continue;if(ndCur==i)ndVeAi({id:i,ai:v.ai,doi_chieu:v.doi_chieu,ai_loi:v.loi});ndNhatKy();if(!v.nguyen_nhan)ndTraNn(i);return}
 if(ndCur==i)ndVeAi({id:i,ai_loi:'Google AI chưa trả lời, hãy thử lại.'})}
const ndNnTT=(i,t)=>{const e=$('#ndNn');if(e&&ndCur==i)e.innerHTML='<div class="row"><span class="mu sm" style="flex:1">'+esc(t)+'</span><button class="btn sm" onclick="ndTraNn('+i+')">Nhờ Google AI tra</button></div>'};
function ndVeNn(i,n){const e=$('#ndNn');if(!e||ndCur!=i)return;if(!n){ndNnTT(i,'Chưa tra nguyên nhân.');return}
 e.innerHTML='<p class="nd-p"><b>'+(n.ket_luan=='co'?'Có nguyên nhân được báo nêu ('+n.so_nguon+' nguồn)':'Chưa rõ nguyên nhân')+'.</b> '+esc(n.tom_tat)+'</p>'
 +(n.kiem_lai?ndH3('Claude kiểm lại')+ndDoan(n.kiem_lai):'<p class="nd-p er sm">Chưa được kiểm lại, chỉ nên coi là gợi ý.</p>')
 +(n.ha_bac?'<p class="nd-p er sm">Google AI nói có nguyên nhân, nhưng không có sự kiện gần đây nào có câu trích khớp bài gốc nên phần mềm hạ xuống "chưa rõ".</p>':'')
 +(n.y.length?'<ul class="nd-ds">'+n.y.map(y=>'<li>'+(y.loai=='su_kien'?'<b>Sự kiện:</b> ':'Mô tả: ')+esc(y.noi_dung)+(y.cu?' <span class="er sm">(sự kiện cũ, không tính)</span>':'')+' <span class="'+(y.khop?'mu':'er')+' sm">('+(y.bai?'bài '+y.bai+', ':'')+(y.khop?'câu trích khớp bài gốc':'câu trích KHÔNG khớp')+')</span></li>').join('')+'</ul>':'')
 +(n.bai.length?'<ol class="nd-ds sm">'+n.bai.map(b=>'<li><a href="'+esc(/^https:/.test(b.url)?b.url:'#')+'" target="_blank" rel="noopener noreferrer">'+esc(b.tieu_de)+'</a> <span class="mu">('+esc(b.nguon)+', '+ndGio(b.t)+')</span></li>').join('')+'</ol>':'')
 +'<div class="row"><span class="mu sm" style="flex:1">'+esc(n.nguon||'Không gọi Google AI')+' · tra lúc '+ndGio(n.luc)+'</span><button class="btn sm" onclick="ndTraNn('+i+')">Tra lại</button></div>'}
async function ndTraNn(i){
 try{await api('/api/mr/nhan-dinh',{lenh:'nguyen_nhan',id:i})}catch(e){ndNnTT(i,e.message);return}
 for(let g=0;g<300;g+=3){const e=$('#ndNn');if(e&&ndCur==i)e.innerHTML='<span class="mu sm">Đang tìm bài báo và nhờ Google AI đọc… '+g+' giây</span>';await new Promise(r=>setTimeout(r,3000));
  let v;try{v=await api('/api/mr/nhan-dinh?lenh=ai_tt&viec=nn&id='+i)}catch(e){continue}
  if(v.dang)continue;if(v.loi)ndNnTT(i,v.loi);else ndVeNn(i,v.nguyen_nhan);return}
 ndNnTT(i,'Google AI chưa trả lời, hãy thử lại.')}
const ndH3=t=>'<div class="nd-h3">'+t+'</div>';
const ndKhong=t=>'<div class="mu sm">'+t+'</div>';
const ND_K=[['1d','Ngày'],['12h','12 giờ'],['4h','4 giờ'],['1h','1 giờ'],['15m','15 phút']],ND_D=[['1h','1 giờ'],['4h','4 giờ'],['24h','24 giờ'],['7d','7 ngày'],['30d','30 ngày']];
let ndCapC='',ndCapK='12h',ndCapL='btc',ndCapD=null,ndCapL0=0,ndCapHen=null;
const ND_CK=[['1h','1 giờ'],['4h','4 giờ'],['12h','12 giờ'],['1d','Ngày'],['1w','Tuần']];
const ndTi=v=>v==null?'–':ndSo(v,Math.max(2,Math.min(10,3-Math.floor(Math.log10(v)))));
async function ndCap(c,im){
 if(c)ndCapC=c.trim().toUpperCase();if(!ndCapC)return;const l=++ndCapL0;
 $$('#ndCapKh button').forEach(b=>b.classList.toggle('on',b.dataset.k==ndCapK));
 if(!im)$('#ndCapTT').textContent='Đang lấy nến '+ndCapC+'…';
 if(c||im)ndD4(ndCapC,im);
 try{const d=await api('/api/mr/nhan-dinh?lenh=nen_cap&coin='+encodeURIComponent(ndCapC)+'&khung='+ndCapK);if(l!=ndCapL0)return;ndCapD=d;ndCapVe()}
 catch(e){if(l!=ndCapL0)return;if(!im){ndCapD=null;$('#ndCapSvg').innerHTML='';$('#ndCapTen').textContent='Nến '+ndCapC}$('#ndCapTT').innerHTML='<span class="er">'+esc(e.message)+'</span>'}
 if(!ndCapHen)ndCapHen=setInterval(()=>{if(!document.hidden&&trang==='nhan-dinh'&&!$('#ndCapSvg').matches(':hover'))ndCap('',1)},60000)}
async function ndD4(c,im){
 const e=$('#ndD4');if(!im){$('#ndD4Ten').textContent='Nến 4 giờ đang chạy: '+c;e.innerHTML='<div class="mu sm">Đang tính…</div>'}
 let r;try{r=await api('/api/mr/nhan-dinh?lenh=doan_4h&coin='+encodeURIComponent(c))}catch(x){if(c==ndCapC&&!im)e.innerHTML='<div class="er sm">'+esc(x.message)+'</div>';return}
 if(c!=ndCapC)return;const p=r.p*100,x=p>=50,q=x?p:100-p,t=r.tt,co=t.n>0,mo=e.querySelector('details')&&e.querySelector('details').open;
 $('#ndD4Ten').textContent='Nến 4 giờ đang chạy: '+r.ten;
 e.innerHTML='<p class="nd-kl">'+(q<55?'Gần như 50 – 50, chưa đoán được':'Khả năng đóng <span class="'+(x?'ok':'er')+'">'+(x?'xanh':'đỏ')+' '+ndSo(q,0)+'%</span>')+'</p>'
 +'<div class="nd-px" role="img" aria-label="Xanh '+ndSo(p,0)+'%, đỏ '+ndSo(100-p,0)+'%"><i style="width:'+p+'%"></i></div><div class="row sm" style="justify-content:space-between"><span>Xanh '+ndSo(p,0)+'%</span><span>Đỏ '+ndSo(100-p,0)+'%</span></div>'
 +'<div class="nd-o" style="margin-top:10px">'+ndO('Mở lúc '+ndGio(r.mo),ndGia(r.gia_mo))+ndO('Giá hiện tại',ndGia(r.gia))+ndO('So với giá mở','<b class="'+ndMau(r.doi)+'">'+ndPt(r.doi,2)+'</b>')+ndO('Còn lại',(r.con_phut>=60?Math.floor(r.con_phut/60)+' giờ ':'')+r.con_phut%60+' phút')+ndO('Khoảng giá đóng (70%)',ndGia(r.tu)+' – '+ndGia(r.den))+'</div>'
 +'<p class="mu sm">Ước lượng từ khoảng cách tới giá mở, biên độ gần đây và thời gian còn lại. Nến mới chạy thì chưa đoán được nhiều: trên dữ liệu cũ đoán đúng '+r.cu.map(y=>ndSo(y[1],0)+'% sau '+y[0]+' giờ').join(', ')+'. Đoán đúng màu nến không có nghĩa là vào lệnh lúc này có lãi.</p>'
 +'<details'+(mo?' open':'')+'><summary class="mu sm" style="cursor:pointer">RSI, động lượng, mẫu nến và thành tích tự chấm</summary>'
 +ndH3('Các yếu tố đang theo dõi')+ndBang(['Yếu tố','Nghiêng','Tự chấm'],r.ten_yt.map(([m,n])=>{const y=r.yeu_to[m],z=t.yeu_to[m];return'<tr><td class="xd">'+esc(n)+'<div class="mu">'+esc(y[1])+'</div></td><td>'+ndHuong(y[0])+'</td><td>'+(z&&z.n?ndSo(z.dung,0)+'% / '+z.n+' lần':'<span class="mu">chưa có</span>')+'</td></tr>'}))
 +'<p class="mu sm">Các yếu tố này chưa được tính vào xác suất, vì đo trên dữ liệu cũ chúng không làm đoán đúng hơn. Phần mềm ghi lại và chấm xem phần còn lại của nến có đi đúng hướng không; khoảng 50% là không có tác dụng.</p>'
 +ndH3('Thành tích thật (tất cả coin đang ghi)')+(co?ndBang(['Phần mềm nói','Số lần','Trung bình nói','Thực tế đúng'],t.bac.map(b=>'<tr><td>'+b.tu+' – '+b.den+'%</td><td>'+b.n+'</td><td>'+ndSo(b.noi,0)+'%</td><td><b>'+ndSo(b.that,0)+'%</b></td></tr>')):ndKhong('Chưa có nến nào được chấm. Phần mềm ghi mỗi giờ và chấm khi nến đóng.'))
 +'<p class="mu sm">'+(r.sua.n<r.sua.can?'Tự sửa độ tin cậy sẽ bật khi đủ '+r.sua.can+' lần chấm (hiện có '+r.sua.n+').':'Đã tự sửa độ tin cậy theo '+ndSo(r.sua.n,0)+' lần chấm: hệ số '+ndSo(r.sua.s,2)+' (dưới 1 là bớt tự tin, trên 1 là tự tin hơn).')+'</p></details>'}
function ndCapVe(){
 const d=ndCapD;if(!d)return;const L=d.btc?ndCapL:'usdt',v=d[L],n=v.length,g=L=='btc'?ndTi:ndGia,e=$('#ndCapSvg'),t=$('#ndCapTT');
 $$('#ndCapLo button').forEach(b=>{b.classList.toggle('on',b.dataset.k==L);b.disabled=b.dataset.k=='btc'&&!d.btc});
 $('#ndCapTen').textContent='Nến '+d.ten+'/'+(L=='btc'?'BTC':'USDT');
 if(n<2){e.innerHTML='';t.textContent='Chưa đủ lịch sử ở khung này.';return}
 const W=Math.max(280,e.clientWidth||320),H=W>600?320:250,R=L=='btc'?86:62,B=20,T=6,b=(W-R)/n,ng=d.khung=='1d'||d.khung=='1w';
 let hi=Math.max(...v.map(x=>Math.max(x[2],x[5]||0))),lo=Math.min(...v.map(x=>Math.min(x[3],x[5]||x[3])));const le=(hi-lo)*.04||hi*.01;hi+=le;lo-=le;
 const y=q=>T+(hi-q)/(hi-lo)*(H-T-B),X=i=>(i+.5)*b,nam=x=>ng?ndGio(x,1)+'/'+String(new Date(x).getFullYear()).slice(2):ndGio(x);let s='';
 for(let i=0;i<4;i++){const q=lo+(hi-lo)*(i+.5)/4;s+='<line x1="0" x2="'+(W-R)+'" y1="'+y(q)+'" y2="'+y(q)+'" style="stroke:var(--bd)"/><text x="'+(W-R+6)+'" y="'+(y(q)+4)+'">'+g(q)+'</text>'}
 v.forEach((x,i)=>{const tg=x[4]>=x[1],m='var(--'+(tg?'ok':'er')+')',a=y(Math.max(x[1],x[4])),z=y(Math.min(x[1],x[4])),w=Math.max(1.5,b-1.5);
  s+='<g style="stroke:'+m+';fill:'+(tg?'none':m)+'"'+(i==n-1?' opacity=".6"':'')+'><path d="M'+X(i)+' '+y(x[2])+'V'+a+'M'+X(i)+' '+z+'V'+y(x[3])+'"/><rect x="'+(X(i)-w/2)+'" y="'+a+'" width="'+w+'" height="'+Math.max(1,z-a)+'"/></g>'});
 s+='<polyline fill="none" style="stroke:var(--wa)" stroke-width="1.5" points="'+v.map((x,i)=>x[5]?X(i)+','+y(x[5]):'').filter(Boolean).join(' ')+'"/>';
 [0,n>>1,n-1].forEach((i,j)=>{if(j!=1||n>20)s+='<text x="'+(j==0?0:j==1?X(i):W-R)+'" y="'+(H-4)+'" text-anchor="'+['start','middle','end'][j]+'">'+nam(v[i][0])+'</text>'});
 e.innerHTML='<svg viewBox="0 0 '+W+' '+H+'" height="'+H+'" role="img" aria-label="'+esc($('#ndCapTen').textContent)+'">'+s+'<line class="kc" y1="0" y2="'+(H-B)+'" visibility="hidden" style="stroke:var(--mu)" stroke-dasharray="3 3"/></svg>';
 const da=v.slice(0,-1),c=v[n-1],tm=ndPtM((c[4]/v[0][1]-1)*100)+' qua '+n+' nến · '+da.filter(x=>x[4]>x[1]).length+' nến xanh, '+da.filter(x=>x[4]<x[1]).length+' nến đỏ'+(c[5]?' · đang '+(c[4]>=c[5]?'trên':'dưới')+' trung bình 25 nến':'')+' · cập nhật '+ndGio(d.luc);
 t.innerHTML=tm;const sv=e.firstChild,kc=sv.querySelector('.kc');
 sv.onpointermove=sv.onpointerdown=ev=>{const i=Math.floor((ev.clientX-sv.getBoundingClientRect().left)/b);if(i<0||i>=n)return;const x=v[i];kc.setAttribute('x1',X(i));kc.setAttribute('x2',X(i));kc.setAttribute('visibility','visible');
  t.innerHTML=nam(x[0])+' · '+ndPtM((x[4]/x[1]-1)*100,2)+' · mở '+g(x[1])+' · cao '+g(x[2])+' · thấp '+g(x[3])+' · đóng '+g(x[4])+(i==n-1?' (chưa đóng)':'')};
 sv.onpointerleave=()=>{kc.setAttribute('visibility','hidden');t.innerHTML=tm}}
addEventListener('resize',()=>{if(ndCapD&&trang==='nhan-dinh')ndCapVe()});
async function ndMo(){
 if(!ndDaMo){ndDaMo=true;api('/api/mr/nhan-dinh?lenh=ds_coin').then(d=>{$('#ndDs').innerHTML=d.ds.map(x=>'<option value="'+esc(x)+'">').join('')}).catch(()=>{ndDaMo=false})}
 const d=await ndNhatKy();
 if(!ndCur&&d&&d.ds.length)ndXem(d.ds[0].id,true);
 else if(ndCur)ndCap('',1);
 else{ndCap('BTC');$('#ndKq').innerHTML='<div class="card"><div class="empty"><b>Chưa có nhận định nào</b>Nhập mã coin rồi bấm Nhận định.</div></div>'}}
async function ndChay(ma){
 if(ma)$('#ndMa').value=ma;const c=$('#ndMa').value.trim();if(!c){$('#ndMa').focus();return}
 const n=$('#ndNut'),t=$('#ndTT');if(n.disabled)return;n.disabled=true;t.textContent='Đang lấy số liệu '+c.toUpperCase()+'…';
 try{const k=await api('/api/mr/nhan-dinh',{lenh:'chay',coin:c});ndVe(k);t.textContent='Đã lưu vào nhật ký lúc '+ndGio(k.luc);ndNhatKy();ndGoiAi(k.id)}
 catch(e){t.innerHTML='<span class="er">'+esc(e.message)+'</span>'}finally{n.disabled=false}}
async function ndXem(i,im){try{const k=await api('/api/mr/nhan-dinh?lenh=xem&id='+i);ndVe(k);$('#ndTT').textContent='Bản lưu lúc '+ndGio(k.luc);if(!im)$('main').scrollTop=0}catch(e){toast(e.message,1)}}
function ndDo(d){if(!d)return'';if(!d.n)return'Chưa từng gặp trong lịch sử coin này.';
 return 'Lịch sử coin này: '+d.n+' lần, đi đúng hướng sau 4 nến '+ndSo(d.dung,0)+'% (bình thường '+ndSo(d.moc,0)+'%): <b>'+esc(d.chu)+'</b>.'}
function ndMauNen(x,m){
 return'<div class="nd-n"><b>'+esc(x.ten)+'</b> · '+ndHuong(x.huong)+' <span class="mu sm">'+ndGio(x.t,m=='1d')+' · '+esc(x.xu_huong)+(x.vi_tri?' · '+esc(x.vi_tri):'')+'</span><p class="sm">'+esc(x.y_nghia)+(x.huong?' Trạng thái: '+esc(x.ten_tt)+'.':'')+'</p>'
  +(x.huong?'<p class="sm mu">Xác nhận khi nến đóng '+(x.huong>0?'trên ':'dưới ')+ndGia(x.xac_nhan)+', bị phủ định khi đóng '+(x.huong>0?'dưới ':'trên ')+ndGia(x.phu_dinh)+'. '+ndDo(x.do)+'</p>':'')+'</div>'}
function ndNen(k){
 return ND_K.slice(0,4).filter(x=>x[0] in k.nen).map(([m,t])=>{const n=k.nen[m];let s=ndH3('Nến '+t.toLowerCase());if(!n)return s+ndKhong('Chưa đủ lịch sử.');
  const h=n.hinh_thanh,q=n.ke_tiep;
  s+=n.mau.length?n.mau.map(x=>ndMauNen(x,m)).join(''):'<div class="nd-n sm">3 nến đã đóng gần nhất không tạo mẫu nào.</div>';
  if(h)s+='<div class="nd-n sm"><b>Đang hình thành</b> <span class="mu">còn '+(h.con_phut>=60?Math.floor(h.con_phut/60)+' giờ '+h.con_phut%60+' phút':h.con_phut+' phút')+' mới đóng</span><p>Nến đang chạy '+ndPtM(h.doi,2)+'. '+(h.mau.length?'Nếu đóng ở giá này sẽ thành '+h.mau.map(x=>'<b>'+esc(x.ten)+'</b>'+(x.huong?' ('+(x.huong>0?'tăng':'giảm')+')':'')).join(', ')+'; hình dạng còn đổi tới khi đóng.':'Chưa thành mẫu nào.')+'</p></div>';
  if(q)s+='<div class="nd-n sm"><b>Dự báo nến kế tiếp</b><p>Sau '+Math.abs(q.chuoi)+' nến '+(q.chuoi>0?'xanh':'đỏ')+(Math.abs(q.chuoi)>1?' liên tiếp':'')+(Math.abs(q.chuoi)>=4?' (tính chung nhóm từ 4 nến trở lên)':'')+', nến sau xanh '+ndSo(q.p,0)+'% ('+q.n+' lần; bình thường '+ndSo(q.p0,0)+'%): <b>'+esc(q.chu)+'</b>. Biên độ thường gặp: '+ndGia(q.thap)+' – '+ndGia(q.cao)+' <span class="mu">(mỗi phía 90% số nến không vượt)</span>.</p></div>';
  return s}).join('')}
function ndDem(k){
 return ndBang(['Khung','10 nến','30 nến','100 nến','Tỷ lệ xanh','Đang có','Dài nhất xanh / đỏ','Thân TB xanh / đỏ'],[['1M','Tháng'],['1w','Tuần'],['1d','Ngày'],['12h','12 giờ'],['4h','4 giờ'],['1h','1 giờ']].filter(x=>x[0] in k.dem).map(([m,n])=>{
  const x=k.dem[m];if(!x)return'<tr><td>'+n+'</td><td colspan="7" class="tr mu">Chưa đủ lịch sử</td></tr>';
  const o=v=>{const y=x.dem.find(z=>z.n==v);return y?'<span class="ok">'+y.xanh+'</span> / <span class="er">'+y.do+'</span>':'–'},c=x.dem[x.dem.length-1]||x.ca,tl=c.xanh/Math.max(1,c.xanh+c.do)*100;
  return'<tr><td>'+n+'</td><td>'+o(10)+'</td><td>'+o(30)+'</td><td>'+o(100)+'</td><td>'+ndSo(tl,0)+'%<div class="nd-tl"><i style="width:'+tl+'%"></i></div></td><td class="'+ndMau(x.chuoi)+'">'+(x.chuoi?Math.abs(x.chuoi)+(x.chuoi>0?' xanh':' đỏ'):'–')+'</td><td>'+x.dai_xanh+' / '+x.dai_do+'</td><td>'+ndSo(x.than_xanh,1)+'% / '+ndSo(x.than_do,1)+'%</td></tr>'}))}
function ndSuKien(k){const sk=k.su_kien,b=!!k.hon;
 return ndH3('Biến động lớn trên biểu đồ')+(sk.bien_co.length?ndBang(['Lúc','Khung',esc(k.ten)].concat(b?['BTC']:[],['Khối lượng','']),sk.bien_co.map(x=>'<tr><td>'+ndGio(x.t,x.khung=='Ngày')+'</td><td>'+esc(x.khung)+'</td><td>'+ndPtM(x.doi)+'</td>'+(b?'<td>'+ndPtM(x.btc)+'</td>':'')+'<td>'+ndSo(x.kl,1)+' lần TB</td><td class="tr sm mu">'+(x.rieng?'Biến động riêng của coin':'')+(x.dang_chay?' (nến đang chạy)':'')+'</td></tr>')):ndKhong('Không có nến bất thường trong 30 ngày.'))
  +ndH3('Tin gần đây')+(sk.tin.length?sk.tin.map(x=>'<div class="nd-n sm"><a href="'+esc(x.link)+'" target="_blank" rel="noopener noreferrer">'+esc(x.tieu_de)+'</a> <span class="mu">'+esc(x.nguon)+' · '+ndGio(x.t)+'</span></div>').join('')+'<div class="mu sm" style="margin-top:6px">Tiêu đề lấy tự động từ Google News, kênh Telegram công khai, trang phân tích, blog cá nhân và tin báo thuật lại lời người nổi tiếng; so giờ đăng với giờ nến trước khi coi là nguyên nhân. Phần mềm không chấm tốt hay xấu và không đưa vào điểm.</div>':ndKhong('Không thấy tin trong 7 ngày.'))
  +ndH3('Sắp tới')+sk.sap_toi.map(x=>'<div class="nd-n sm"><b>'+esc(x.ten)+'</b> <span class="mu">'+ndGio(x.t)+' · còn '+(x.con_gio>=48?Math.floor(x.con_gio/24)+' ngày':ndSo(x.con_gio,1)+' giờ')+'</span></div>').join('')}
function ndVe(k){ndCur=k.id;const t=k.thong_tin,p=k.phai_sinh,tq=k.tq,sl=k.so_lenh&&k.so_lenh.length?k.so_lenh[k.so_lenh.length-1]:null,nho=x=>' <small class="mu">'+x+'</small>';
 $('#ndMa').value=k.ten;if(ndCapC!=k.ten||!ndCapD)ndCap(k.ten);
 let h='<div class="card"><div class="row" style="justify-content:space-between;margin-bottom:6px"><span class="mu sm">'+esc(k.sym)+' · '+ndGio(k.luc)+'</span>'+ndNg(k.nghieng)+'</div><p class="nd-kl">'+esc(k.ket_luan[0])+'</p><ul class="nd-ds">'+k.ket_luan.slice(1).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul></div>';
 if((k.canh_bao||[]).length)h+='<div class="card" style="border-left:4px solid var(--wa)"><b>Cần thận trọng</b><ul class="nd-ds">'+k.canh_bao.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul></div>';
 h+='<div class="card"><div class="row"><b>Infographic</b><span class="mu sm" style="flex:1;min-width:140px">Một trang gọn để xem hoặc gửi trên điện thoại.</span><button class="btn sm" onclick="ndInfo('+k.id+')">Xem</button><button class="btn sm" onclick="ndInfo('+k.id+',\''+esc(k.ten)+'\')">Tải về</button></div></div>';
 h+='<div class="card"><div class="row"><b>NotebookLM</b><span class="mu sm" id="ndDrTT" style="flex:1;min-width:140px">Lưu hồ sơ '+esc(k.ten)+' lên Google Drive để NotebookLM đọc.</span><button class="btn sm" id="ndDrNut" onclick="ndDrive('+k.id+')">Lưu lên Drive</button></div></div>';
 h+=ndThe('Google AI và tổng hợp','<div id="ndAi"></div>');
 h+=ndThe('Nguyên nhân biến động','<div id="ndNn"></div>');
 h+=ndThe('1. Thông tin','<div class="nd-o">'+ndO('Giá (USD)',ndGia(t.gia))+ndO('Cao / thấp 24 giờ',ndGia(t.cao24)+' / '+ndGia(t.thap24))+ndO('Khối lượng 24 giờ (USD)',ndUsd(t.kl24))+ndO('Cao nhất '+(t.so_ngay>=1500?'4 năm':t.so_ngay+' ngày'),ndGia(t.dinh)+nho(new Date(t.dinh_t).toLocaleDateString('vi-VN')+' · '+ndPt((t.gia/t.dinh-1)*100,0)))+ndO('Thấp nhất 90 ngày',ndGia(t.day90)+nho(ndGio(t.day90_t,1)))+ndO('Giá trị OI (USD)',ndUsd(t.oi_usd))+ndO('Funding',t.funding==null?'–':ndSo(t.funding,4)+'%')+'</div>');
 h+=ndThe('2. Xu hướng',ndBang(['Khung','SuperTrend','Mốc đổi chiều','Từ lúc','RSI6 / RSI14','MA25','Biên độ 1 nến'],ND_K.filter(x=>x[0] in k.xu_huong).map(([m,n])=>{const x=k.xu_huong[m];return x?'<tr><td>'+n+'</td><td><b>'+ndHuong(x.huong)+'</b></td><td>'+ndGia(x.st)+'</td><td>'+(x.doi?ndGio(x.doi,m=='1d'):'–')+'</td><td>'+ndSo(x.rsi6,0)+' / '+ndSo(x.rsi14,0)+'</td><td>'+ndGia(x.ma25)+'</td><td>'+ndSo(x.atr_pt,1)+'%</td></tr>':'<tr><td>'+n+'</td><td colspan="6" class="tr mu">Chưa đủ lịch sử</td></tr>'}))
  +ndH3('Cách tính điểm: '+(k.diem>0?'+':'')+ndSo(k.diem,1)+' trên thang ±'+ndSo(k.toi_da,1))+'<div class="sm">'+k.yeu_to.map(y=>esc(y.ten)+' <b class="'+ndMau(y.huong)+'">'+(y.huong>0?'+':'')+ndSo(y.huong*y.w,1)+'</b>').join(' · ')+'</div>');
 h+=ndThe('3. Sức mạnh so với BTC',k.hon?ndBang(['Khung',esc(k.ten),'BTC','Hơn / kém BTC'],ND_D.map(([m,n])=>'<tr><td>'+n+'</td><td>'+ndPtM(k.doi[m])+'</td><td>'+ndPtM(k.btc[m])+'</td><td><b>'+ndPtM(k.hon[m])+'</b></td></tr>'))
  +(tq&&tq['30']?'<div class="sm mu" style="margin-top:8px">30 ngày qua: tương quan với BTC '+ndSo(tq['30'].r)+'; BTC đổi 1% thì '+esc(k.ten)+' thường đổi khoảng '+ndSo(tq['30'].beta,1)+'%.'+(tq['90']?' 90 ngày: '+ndSo(tq['90'].r)+' và '+ndSo(tq['90'].beta,1)+'%.':'')+'</div>':'')
  :ndBang(['Khung','BTC'],ND_D.map(([m,n])=>'<tr><td>'+n+'</td><td>'+ndPtM(k.doi[m])+'</td></tr>')));
 h+=ndThe('4. Dòng tiền',p?'<div class="nd-o">'+ndO('OI 1 / 4 / 24 giờ',[1,4,24].map(n=>ndPt(p.oi_doi[n])).join(' / '))+ndO('Long/short đám đông',ndSo(p.ls)+nho('24 giờ trước '+ndSo(p.ls_cu[24])))+ndO('Long/short top trader',ndSo(p.top)+nho('24 giờ trước '+ndSo(p.top_cu[24])))+ndO('Mua / bán chủ động 4 / 24 giờ',ndSo(p.taker[4])+' / '+ndSo(p.taker[24]))
  +(sl?ndO('Sổ lệnh ±'+ndSo(sl[0],1)+'%: mua / bán (USD)',ndUsd(sl[1])+' / '+ndUsd(sl[2])):'')+'</div>':ndKhong('Không lấy được OI và long/short.'));
 h+=ndThe('5. Phân tích nến',ndNen(k)+ndH3('Đếm nến xanh / đỏ (nến đã đóng)')+ndDem(k));
 const vg=z=>'<div><b>'+(z.tu==z.den?ndGia(z.tu):ndGia(z.tu)+' – '+ndGia(z.den))+'</b> <span class="mu sm">'+esc(z.nguon.join(', '))+'</span></div>';
 h+=ndThe('6. Mốc giá và kịch bản',ndH3('Kháng cự')+(k.moc.kc.map(vg).join('')||ndKhong('Chưa có mốc phía trên'))+ndH3('Hỗ trợ')+(k.moc.ht.map(vg).join('')||ndKhong('Chưa có mốc phía dưới'))
  +(k.kich_ban.length?ndH3('Kịch bản')+'<div class="nd-chu">'+ndBang(['Kịch bản','Điều kiện','Vùng kế tiếp','Hết hiệu lực'],k.kich_ban.map(x=>'<tr><td><b class="'+(x.ma=='tang'?'ok':x.ma=='giam'?'er':'')+'">'+esc(x.ten)+'</b></td><td class="xd">'+esc(x.dk)+'</td><td class="xd">'+esc(x.toi)+'</td><td class="xd">'+esc(x.huy)+'</td></tr>'))+'</div>':''));
 h+=ndThe('7. Sự kiện trọng yếu',ndSuKien(k));
 h+='<div class="card"><h2>Ghi chú của bạn</h2><textarea id="ndGc" rows="2" maxlength="1000" aria-label="Ghi chú" style="width:100%;box-sizing:border-box" placeholder="Ví dụ: lý do theo dõi coin này"></textarea><div class="row" style="margin-top:8px"><button class="btn sm" onclick="ndLuuGc('+k.id+')">Lưu ghi chú</button><button class="btn sm" onclick="ndXoa('+k.id+')">Xóa bản này</button></div><div class="mu sm" style="margin-top:10px">'+esc(k.mien_tru)+'</div></div>';
 $('#ndKq').innerHTML=h;ndVeAi(k);ndVeNn(k.id,k.nguyen_nhan);$('#ndGc').value=k.ghi_chu||'';$$('.nd-nk').forEach(r=>r.classList.toggle('on',r.dataset.i==k.id))}
async function ndDrive(i){const n=$('#ndDrNut'),t=$('#ndDrTT');n.disabled=true;t.textContent='Đang lưu…';
 try{const r=await api('/api/mr/nhan-dinh',{lenh:'drive',id:i});t.textContent='Đã lưu '+r.ten+' vào '+r.thu_muc}catch(e){t.textContent=e.message}finally{n.disabled=false}}
async function ndInfo(i,tai){const u='/api/mr/nhan-dinh?lenh=infographic&id='+i,w=tai?null:window.open('','_blank');
 try{if(tai)return await taiTep(u,'nhan_dinh_'+tai.toLowerCase()+'_'+i+'.html');
  const r=await fetch(u,{headers:{'X-Lavita':'1'}});if(!r.ok)throw new Error((await r.json()).loi||'Lỗi '+r.status);
  const b=URL.createObjectURL(await r.blob());if(w)w.location=b;else location.href=b;setTimeout(()=>URL.revokeObjectURL(b),60000)}
 catch(e){if(w)w.close();toast(e.message,1)}}
const ndSau=x=>!x?'<span class="mu">chưa tới</span>':ndPtM(x.doi)+(x.dung==null?'':x.dung?' <span class="ok">đúng</span>':' <span class="er">sai</span>');
async function ndNhatKy(){
 try{const c=$('#ndLoc').value,d=await api('/api/mr/nhan-dinh?lenh=nhat_ky&coin='+encodeURIComponent(c));
  $('#ndLoc').innerHTML='<option value="">Tất cả coin</option>'+d.coin.map(x=>'<option'+(x==c?' selected':'')+'>'+esc(x)+'</option>').join('');
  $('#ndNhanh').innerHTML=[...new Set(['BTC','ETH'].concat(d.coin))].slice(0,12).map(x=>'<button type="button" class="chip" data-c="'+esc(x)+'" onclick="ndChay(this.dataset.c)">'+esc(x)+'</button>').join('');
  const tk=(x,t)=>x.n?t+' đúng '+x.dung+'/'+x.n+(x.n<30?' (ít mẫu)':' ('+ndSo(x.dung/x.n*100,0)+'%)'):t+' chưa có kết quả';
  $('#ndTk').textContent='Phần mềm: '+tk(d.tk_24h,'sau 24 giờ')+', '+tk(d.tk_7d,'sau 7 ngày')+'. Google AI: '+tk(d.tk_ai_24h,'sau 24 giờ')+'. Mỗi coin tính tối đa 1 lần trong mỗi khoảng.';
  $('#ndNk').innerHTML=d.ds.length?ndBang(['Lúc','Coin','Giá','Phần mềm','Điểm','Google AI','Sau 24 giờ','Sau 7 ngày','Ghi chú'],d.ds.map(x=>'<tr class="nd-nk'+(x.id==ndCur?' on':'')+'" data-i="'+x.id+'" tabindex="0" onclick="ndXem('+x.id+')" onkeydown="if(event.key==\'Enter\')ndXem('+x.id+')"><td>'+ndGio(x.luc)+'</td><td><b>'+esc(x.ten)+'</b></td><td>'+ndGia(x.gia)+'</td><td>'+ndNg(x.nghieng)+'</td><td>'+(x.diem>0?'+':'')+ndSo(x.diem,1)+'</td><td>'+(x.ai?ndNg(x.ai):'<span class="mu">–</span>')+'</td><td>'+ndSau(x.sau_24h)+'</td><td>'+ndSau(x.sau_7d)+'</td><td class="xd sm">'+esc(x.ghi_chu)+'</td></tr>')):'<div class="empty">Chưa có dòng nào.</div>';
  return d}catch(e){$('#ndNk').innerHTML='<div class="empty er">'+esc(e.message)+'</div>'}}
async function ndLuuGc(i){try{await api('/api/mr/nhan-dinh',{lenh:'ghi_chu',id:i,ghi_chu:$('#ndGc').value});toast('Đã lưu ghi chú');ndNhatKy()}catch(e){toast(e.message,1)}}
function ndXoa(i){hoi('Xóa bản nhận định?','Dòng này sẽ mất khỏi nhật ký và không khôi phục được.',async()=>{try{await api('/api/mr/nhan-dinh',{lenh:'xoa',id:i});ndCur=null;$('#ndKq').innerHTML='';ndMo()}catch(e){toast(e.message,1)}})}
'''

TRANG = dict(ma='nhan-dinh', ten='Nhận định coin', icon=ICON, thu_tu=12, html=HTML, js=JS, khi_mo='ndMo()',
             get={'ds_coin': api_ds_coin, 'nhat_ky': api_nhat_ky, 'xem': lambda q: N.xem(q.get('id') or 0), 'ai_tt': api_ai_tt, 'doan_4h': lambda q: D4.xem(q.get('coin')), 'nen_cap': lambda q: NC.lay(q.get('coin'), q.get('khung') or '12h'), 'infographic': api_infographic},
             post={'chay': api_chay, 'ai': lambda d: api_ai(d), 'nguyen_nhan': api_nguyen_nhan, 'drive': api_drive, 'ghi_chu': api_ghi_chu, 'xoa': api_xoa}, post_admin=True)
