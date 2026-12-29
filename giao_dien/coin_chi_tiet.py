# -*- coding: utf-8 -*-
r"""
LAVITA - phan mo rong trang "Du bao coin" (20/11/2026): CHI TIET COIN + BIEU DO NEN + DIEN GIAI + CANH BAO TU DAT.
Trang lavita_trang_du_bao_coin_v1.py ghep HTML_CHI_TIET / HTML_CANH_BAO / JS cua file nay va goi cac ham API (truyen goc = thu muc btc_forecast).
  - nen(goc, q): nen 1 gio / 4 gio / 1 ngay (gop tu nen 1 gio trong data\btc.sqlite, chi doc) + du bao moi nhat 4 khung + manh/yeu so voi BTC.
  - Bieu do nen SVG tu ve (khong thu vien ngoai): quat vung 70/90% ve chong tu luc lap du bao den luc den han, phong to (lan chuot / nut),
    keo de xem lai, re chuot xem gia; nen cuoi cap nhat truc tiep qua WebSocket gia cong khai Binance (trinh duyet, chi doc).
  - Dien giai: van ban tieng Viet giai thich tung chi so theo gia truc tiep, tinh lai moi 5 phut (va tai lai du lieu).
  - Canh bao tu dat: btc_forecast\lavita_canh_bao_rieng.py (luu quy tac, chong lap, Telegram); trinh duyet kiem tra moi 15 giay khi trang mo.
So lieu tham khao, khong phai khuyen nghi dau tu.
"""
import csv
import json
import os
import sqlite3

GIO = 3600000
NEN = {'1h': (1, 240), '4h': (4, 180), '1d': (24, 365)}          # khung -> (so gio moi nen, so nen toi da)


def _db(goc):
    p = os.path.join(goc, 'data', 'btc.sqlite')
    if not os.path.isfile(p):
        return None
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    c.row_factory = sqlite3.Row
    return c


def gop_nen(rows, gio):
    """rows = [(open_time ms, o, h, l, c, quote_volume)] nen 1 gio tang dan -> nen 'gio' gio (moc UTC). Nen cuoi co the chua du."""
    if gio == 1:
        return [list(r) for r in rows]
    out = []
    for t, o, h, l, c, v in rows:
        m = t // (gio * GIO) * gio * GIO
        if out and out[-1][0] == m:
            x = out[-1]
            x[2] = max(x[2], h); x[3] = min(x[3], l); x[4] = c; x[5] += v or 0
        else:
            out.append([m, o, h, l, c, v or 0])
    return out


def _rs(goc, sym):
    p = os.path.join(goc, 'reports', 'rs_vs_btc.csv')
    try:
        with open(p, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                if r.get('symbol') == sym:
                    so = {}
                    for k in ('price', 'beta', 'corr', 'score', 'rank', 'alpha_1h', 'alpha_1d', 'alpha_1w', 'alpha_1m', 'pct_1d', 'pct_1w'):
                        try:
                            so[k] = float(r[k])
                        except (KeyError, TypeError, ValueError):
                            so[k] = None
                    so['luc'] = int(os.path.getmtime(p) * 1000)
                    return so
    except OSError:
        pass
    return None


def nen(goc, q):
    sym = (q.get('symbol') or 'BTCUSDT').upper()
    if not sym.isalnum() or len(sym) > 24:
        raise ValueError('Mã coin không hợp lệ')
    khung = q.get('khung') or '1h'
    if khung not in NEN:
        raise ValueError('Khung nến: 1h / 4h / 1d')
    gio, n = NEN[khung]
    c = _db(goc)
    if not c:
        return dict(co=False)
    try:
        r = c.execute("SELECT MAX(open_time) m FROM klines WHERE symbol=? AND interval='1h'", (sym,)).fetchone()
        if not r or r['m'] is None:
            return dict(co=False, symbol=sym)
        tu = (r['m'] // (gio * GIO) - n + 1) * gio * GIO
        rows = c.execute("SELECT open_time, open, high, low, close, quote_volume FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? ORDER BY open_time",
                         (sym, tu)).fetchall()
        db = [dict(x) for x in c.execute(
            'SELECT f.horizon, f.created_ts, f.target_ts, f.price_now, f.q05, f.q15, f.q50, f.q85, f.q95, f.p_up, f.model FROM forecasts f '
            'JOIN (SELECT horizon, MAX(created_ts) m FROM forecasts WHERE symbol=? GROUP BY horizon) x ON f.horizon=x.horizon AND f.created_ts=x.m WHERE f.symbol=?',
            (sym, sym))]
    finally:
        c.close()
    ten = sym[:-4]
    hang = None
    try:
        with open(os.path.join(goc, 'data', 'universe.json'), encoding='utf-8') as f:
            u = next((x for x in json.load(f).get('coins', []) if x.get('symbol') == sym), None)
        if u:
            ten, hang = u.get('name') or ten, u.get('rank')
    except (OSError, ValueError):
        pass
    thu_tu = {'1h': 0, '4h': 1, '8h': 2, '1d': 3, '1w': 4, '1m': 5}
    return dict(co=True, symbol=sym, ten=ten, hang=hang, khung=khung, gio=gio, nen=gop_nen([tuple(x) for x in rows], gio),
                du_bao=sorted(db, key=lambda x: thu_tu.get(x['horizon'], 9)), rs=_rs(goc, sym))


HTML_CHI_TIET = r'''
  <div class="card" style="margin-bottom:16px" id="cnCTThe"><h2>Chi tiết coin <select id="cnCTSel" style="margin-left:8px;font-weight:normal"></select>
    <span class="sp"></span><span id="cnCTLive" class="sm"></span></h2>
   <div class="row sm" style="gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:6px">
    <span class="mu">Nến:</span><button class="btn sm" data-ctk="1h">1 giờ</button><button class="btn sm" data-ctk="4h">4 giờ</button><button class="btn sm" data-ctk="1d">1 ngày</button>
    <span class="mu" style="margin-left:10px">Vùng dự báo:</span><span id="cnCTVung"></span>
    <span class="sp"></span><button class="btn sm" data-ctz="-1" title="Thu nhỏ (xem nhiều nến hơn)">−</button><button class="btn sm" data-ctz="1" title="Phóng to">+</button><button class="btn sm" data-ctz="0">Mới nhất</button></div>
   <div id="cnCTNen" style="position:relative"><span class="mu sm">…</span></div>
   <div id="cnCTBang" class="sm" style="margin-top:8px"></div>
   <div id="cnCTDG" class="sm" style="margin-top:10px"></div>
   <div class="hint sm">Nến từ dữ liệu đã tải (mỗi giờ) + nến cuối cập nhật trực tiếp. Quạt màu: vùng 70% (đậm) / 90% (nhạt) từ lúc lập dự báo đến lúc đến hạn, nét đứt = trung vị.
    Lăn chuột trên biểu đồ để phóng to / thu nhỏ, kéo để xem lại quá khứ, rê chuột để xem giá. Diễn giải tính lại mỗi 5 phút theo giá trực tiếp. Tham khảo, không phải khuyến nghị đầu tư.</div></div>'''

HTML_Y_NGHIA = r'''
  <div class="card cn-ct" style="margin-top:16px"><h2>Ý nghĩa các chỉ số<span class="sp"></span><span class="mu sm" style="font-weight:normal">rê chuột lên tiêu đề cột có gạch chấm để xem nhanh</span></h2>
   <div id="cnYN" class="sm"></div></div>'''

HTML_CANH_BAO = r'''
  <div class="card cn-ct" style="margin-top:16px"><h2>8 · Cảnh báo của anh<span class="sp"></span><label class="sm" style="font-weight:normal;cursor:pointer;margin-right:8px"><input type="checkbox" id="cnCBAm"> Âm thanh</label>
    <button class="btn sm" id="cnCBQuyen">Cho phép thông báo Windows</button></h2>
   <div class="row sm" style="gap:6px;flex-wrap:wrap;align-items:center">
    <input id="cnCBCoin" list="cnCBDS" placeholder="Coin (vd BTC)" style="width:110px"><datalist id="cnCBDS"></datalist>
    <select id="cnCBLoai"></select>
    <input id="cnCBNg" placeholder="Ngưỡng" style="width:110px">
    <select id="cnCBKhung" style="display:none"><option value="1h">1 giờ</option><option value="4h">4 giờ</option><option value="8h">8 giờ</option><option value="1d" selected>1 ngày</option><option value="1w">1 tuần</option><option value="1m">1 tháng</option></select>
    <select id="cnCBVung" style="display:none"><option value="70">vùng 70%</option><option value="90" selected>vùng 90%</option></select>
    <span class="mu">nhắc lại sau</span><input id="cnCBNL" value="60" style="width:56px"><span class="mu">phút</span>
    <label style="cursor:pointer"><input type="checkbox" id="cnCBTG"> Telegram</label>
    <button class="btn sm pri" id="cnCBThem">Thêm cảnh báo</button></div>
   <div id="cnCB" class="sm" style="margin-top:8px"><span class="mu">…</span></div>
   <div class="hint sm">Khi trang này đang mở: kiểm tra mỗi 15 giây theo giá trực tiếp → âm thanh + thông báo Windows + Telegram (nếu chọn). Khi đóng trang: lịch tự chạy mỗi giờ vẫn kiểm tra theo giá đóng nến 1 giờ và gửi Telegram (nếu chọn).
    Mỗi cảnh báo báo tối đa 1 lần trong khoảng "nhắc lại". "Ra ngoài vùng" dùng dự báo mới nhất (coin ngoài danh sách theo dõi chỉ có vùng 1 ngày khi trang mở). Tham khảo, không phải khuyến nghị đầu tư.</div></div>'''

JS = r'''
// ================= CHI TIET COIN + NEN + DIEN GIAI + CANH BAO (lavita/giao_dien/coin_chi_tiet.py) =================
let cnCT={sym:null,khung:'1h',dl:null,n:0,lech:0,an:{}},cnCTws=null,cnCTwsKey='',cnCTve=null,cnDGLuc=0,cnDG5=null;
const cnKhGio={'1h':1,'4h':4,'8h':8,'1d':24,'1w':168,'1m':720},cnTenKh={'1h':'1 giờ','4h':'4 giờ','8h':'8 giờ','1d':'1 ngày','1w':'1 tuần','1m':'1 tháng'};
const cnKhNen={'1h':['1h','4h','1d'],'4h':['8h','1d','1w'],'1d':['1w','1m']};
const cnMauKh={'1h':'var(--in)','4h':'#0891b2','8h':'#db2777','1d':'var(--ok)','1w':'var(--wa)','1m':'#a855f7'};
const cnPct=(a,b)=>b?((a/b-1)*100):null,cnSo=(x,d=1)=>x==null?'–':(x>0?'+':'')+x.toFixed(d).replace('.',',')+'%';
function cnDSCoin(){const d=cnDL;if(!d)return ['BTCUSDT'];return [...new Set([...d.watch.map(w=>w.symbol),...d.top.map(t=>t.symbol)])]}
function cnCTChon(s,cuon){if(!s)return;cnCT.sym=s;cnCT.n=0;cnCT.lech=0;const e=$('#cnCTSel');if(e)e.value=s;cnCTTai();if(cuon){if(typeof di=='function'&&trang!='chi-tiet'){di('chi-tiet');history.pushState(null,'','#chi-tiet')}else{const t=$('#cnCTThe');if(t)t.scrollIntoView({behavior:'smooth'})}}}
function cnCTSelVe(){const e=$('#cnCTSel');if(!e)return;const ds=cnDSCoin(),d=cnDL;if(!cnCT.sym||!ds.includes(cnCT.sym))cnCT.sym=ds[0];
 const w=new Set(d?d.watch.map(x=>x.symbol):[]);e.innerHTML=ds.map(s=>`<option value="${s}">${esc(s.replace(/USDT$/,''))}${w.has(s)?' ★':''}</option>`).join('');e.value=cnCT.sym}
async function cnCTTai(){if(!cnCT.sym)cnCTSelVe();const s=cnCT.sym,k=cnCT.khung;
 $$('#cnCTThe [data-ctk]').forEach(b=>b.classList.toggle('pri',b.dataset.ctk==k));
 try{const d=await api('/api/mr/'+CNM+'?lenh=nen&symbol='+s+'&khung='+k);if(s!=cnCT.sym||k!=cnCT.khung)return;cnCT.dl=d;
  if(!d.co){$('#cnCTNen').innerHTML='<span class="mu">Chưa có nến của coin này.</span>';$('#cnCTBang').innerHTML='';$('#cnCTDG').innerHTML='';return}
  cnCTVungNut();cnCTVe();cnCTWs();cnDienGiaiVe(true)}catch(e){$('#cnCTNen').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function cnCTVungNut(){const d=cnCT.dl;if(!d)return;$('#cnCTVung').innerHTML=d.du_bao.map(f=>`<label style="cursor:pointer;margin-right:6px"><input type="checkbox" data-ctv="${f.horizon}"${cnCTHien(f.horizon)?' checked':''}> <span style="color:${cnMauKh[f.horizon]}">■</span> ${cnTenKh[f.horizon]}</label>`).join('')||'<span class="mu">chưa có dự báo</span>'}
function cnCTHien(h){return h in cnCT.an?!cnCT.an[h]:cnKhNen[cnCT.khung].includes(h)}
// ---- nen truc tiep cua coin dang xem (WebSocket cong khai, chi doc) ----
function cnCTWs(){const key=cnCT.sym+'@'+cnCT.khung;if(cnCTws&&cnCTwsKey==key&&cnCTws.readyState<2)return;if(cnCTws){cnCTws.onclose=null;cnCTws.close()}cnCTwsKey=key;
 try{cnCTws=new WebSocket('wss://data-stream.binance.vision/ws/'+cnCT.sym.toLowerCase()+'@kline_'+cnCT.khung)}catch(e){return}
 cnCTws.onclose=()=>{if(cnMo()&&cnCTwsKey==key)setTimeout(cnCTWs,10000)};
 cnCTws.onmessage=ev=>{if(!cnMo()){cnCTws.onclose=null;cnCTws.close();cnCTws=null;return}let m;try{m=JSON.parse(ev.data)}catch(e){return}const k=m.k,d=cnCT.dl;
  if(!k||!d||!d.co||cnCTwsKey!=key)return;const p=[k.t,+k.o,+k.h,+k.l,+k.c,+k.q],a=d.nen;
  if(a.length&&a[a.length-1][0]==p[0])a[a.length-1]=p;else if(!a.length||p[0]>a[a.length-1][0])a.push(p);
  cnLive[cnCT.sym]=Object.assign(cnLive[cnCT.sym]||{},{c:p[4],t:m.E});if(!cnCTve)cnCTve=setTimeout(()=>{cnCTve=null;if(!(nhe()&&document.hidden))cnCTVe()},nhe()?4000:1500)}}
// ---- bieu do nen SVG ----
function cnCTVe(){const d=cnCT.dl,e=$('#cnCTNen');if(!d||!d.co||!e)return;const a=d.nen,span=d.gio*3600000,W=760,H=330,L=64,R=150,T=12,B=26;
 if(!a.length){e.innerHTML='<span class="mu">Chưa có nến.</span>';return}
 const n=Math.max(20,Math.min(a.length,cnCT.n||Math.min(a.length,d.khung=='1h'?120:d.khung=='4h'?120:180)));cnCT.n=n;cnCT.lech=Math.max(0,Math.min(a.length-n,cnCT.lech));
 const vs=a.slice(a.length-n-cnCT.lech,a.length-cnCT.lech),fc=d.du_bao.filter(f=>cnCTHien(f.horizon)),cuoi=vs[vs.length-1][0]+span;
 const t0=vs[0][0],tMax=Math.max(cuoi,...(cnCT.lech?[]:fc.map(f=>f.target_ts))),x=cnTl(t0,tMax+span*0.5,L,W-R),bw=Math.max(1,(x(t0+span)-x(t0))*0.7);
 const ys=[...vs.flatMap(c=>[c[2],c[3]]),...(cnCT.lech?[]:fc.flatMap(f=>[f.q05,f.q95]))],lo=Math.min(...ys),hi=Math.max(...ys),pad=(hi-lo)*0.05||hi*0.01,y=cnTl(lo-pad,hi+pad,H-B,T);
 let s=`<svg id="cnCTSvg" viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;touch-action:none;cursor:crosshair;user-select:none">`+cnTrucY(y,lo-pad,hi+pad,W,L,R);
 const nhan=Math.max(1,Math.ceil(n/8));vs.forEach((c,i)=>{if(i%nhan==0){const t=new Date(c[0]);s+=`<text x="${x(c[0]+span/2)}" y="${H-B+14}" text-anchor="middle" font-size="10" fill="var(--mu)">${d.khung=='1d'?cnNg(c[0]):cnGio(c[0])}</text>`}});
 if(!cnCT.lech)fc.forEach(f=>{const m=cnMauKh[f.horizon],x0=x(f.created_ts),x1=x(f.target_ts),y0=y(f.price_now);
  s+=`<polygon points="${x0},${y0} ${x1},${y(f.q95)} ${x1},${y(f.q05)}" fill="${m}" opacity=".10"/><polygon points="${x0},${y0} ${x1},${y(f.q85)} ${x1},${y(f.q15)}" fill="${m}" opacity=".20"/>`+
   `<line x1="${x0}" y1="${y0}" x2="${x1}" y2="${y(f.q50)}" stroke="${m}" stroke-dasharray="4 3"/><line x1="${x1}" x2="${x1}" y1="${y(f.q95)}" y2="${y(f.q05)}" stroke="${m}"/>`+
   `<text x="${x1+4}" y="${y(f.q85)+3}" font-size="10" fill="${m}">${cnTenKh[f.horizon]} 70%: ${cnG(f.q15)}–${cnG(f.q85)}</text><text x="${x1+4}" y="${y(f.q05)+3}" font-size="9" fill="${m}" opacity=".8">90%: ${cnG(f.q05)}–${cnG(f.q95)}</text>`});
 vs.forEach(c=>{const up=c[4]>=c[1],m=up?'var(--ok)':'var(--er)',xc=x(c[0]+span/2);s+=`<line x1="${xc}" x2="${xc}" y1="${y(c[2])}" y2="${y(c[3])}" stroke="${m}"/><rect x="${xc-bw/2}" y="${y(Math.max(c[1],c[4]))}" width="${bw}" height="${Math.max(1,Math.abs(y(c[1])-y(c[4])))}" fill="${m}"/>`});
 const g=vs[vs.length-1][4];s+=`<line x1="${L}" x2="${W-R}" y1="${y(g)}" y2="${y(g)}" stroke="#f97316" stroke-dasharray="2 2"/><rect x="${W-R+2}" y="${y(g)-8}" width="64" height="16" rx="3" fill="#f97316"/><text x="${W-R+34}" y="${y(g)+4}" text-anchor="middle" font-size="10" fill="#fff">${cnG(g)}</text>`;
 s+=`<line id="cnCTCx" x1="0" x2="0" y1="${T}" y2="${H-B}" stroke="var(--mu)" stroke-dasharray="3 3" style="display:none"/></svg><div id="cnCTTip" class="sm" style="position:absolute;top:4px;left:70px;background:var(--bg,#fff);border:1px solid var(--bd);border-radius:6px;padding:2px 6px;pointer-events:none;display:none"></div>`;
 e.innerHTML=s+(cnCT.lech?`<div class="mu sm">Đang xem lùi ${cnCT.lech} nến – bấm "Mới nhất" để về hiện tại (quạt dự báo chỉ hiện ở hiện tại).</div>`:'');
 cnCT.ve={x,vs,span,W,L,R};cnCTBangVe()}
function cnCTChuot(ev){const v=cnCT.ve,sv=$('#cnCTSvg');if(!v||!sv)return null;const r=sv.getBoundingClientRect(),px=(ev.clientX-r.left)*v.W/r.width;return {px,r}}
document.addEventListener('mousemove',ev=>{const sv=ev.target.closest&&ev.target.closest('#cnCTSvg');const tip=$('#cnCTTip'),cx=$('#cnCTCx');if(!tip)return;
 if(cnCT.keo){const v=cnCT.ve,dx=ev.clientX-cnCT.keo.x,r=$('#cnCTSvg').getBoundingClientRect(),moi=Math.round(dx/(r.width*(v.W-v.L-v.R)/v.W)*cnCT.n);cnCT.lech=Math.max(0,cnCT.keo.lech+moi);cnCTVe();return}
 if(!sv){tip.style.display='none';if(cx)cx.style.display='none';return}const c=cnCTChuot(ev),v=cnCT.ve;if(!c)return;
 let best=null,bd=1e9;v.vs.forEach(k=>{const dd=Math.abs(v.x(k[0]+v.span/2)-c.px);if(dd<bd){bd=dd;best=k}});if(!best)return;
 const xc=v.x(best[0]+v.span/2);cx.setAttribute('x1',xc);cx.setAttribute('x2',xc);cx.style.display='';
 tip.innerHTML=`<b>${cnCT.dl.khung=='1d'?new Date(best[0]).toLocaleDateString('vi-VN'):new Date(best[0]).toLocaleString('vi-VN')}</b> · M ${cnG(best[1])} · C ${cnG(best[2])} · T ${cnG(best[3])} · Đ <b>${cnG(best[4])}</b> <span style="color:${best[4]>=best[1]?'var(--ok)':'var(--er)'}">${cnSo(cnPct(best[4],best[1]),2)}</span>`;tip.style.display=''});
document.addEventListener('mousedown',ev=>{if(ev.target.closest&&ev.target.closest('#cnCTSvg')){cnCT.keo={x:ev.clientX,lech:cnCT.lech};ev.preventDefault()}});
document.addEventListener('mouseup',()=>{cnCT.keo=null});
document.addEventListener('wheel',ev=>{if(!(ev.target.closest&&ev.target.closest('#cnCTSvg')))return;ev.preventDefault();cnCTZoom(ev.deltaY<0?1:-1)},{passive:false});
function cnCTZoom(z){const d=cnCT.dl;if(!d||!d.co)return;if(z==0){cnCT.lech=0;cnCT.n=0}else cnCT.n=Math.round(Math.max(20,Math.min(d.nen.length,cnCT.n*(z>0?0.8:1.25))));cnCTVe()}
// ---- phan vi cua gia trong phan phoi du bao (noi suy theo log gia giua cac phan vi 5/15/50/85/95) ----
function cnPhanVi(g,f){if(g==null||!f)return null;const q=[[.05,f.q05],[.15,f.q15],[.5,f.q50],[.85,f.q85],[.95,f.q95]];if(g<=q[0][1])return .05*Math.min(1,g/q[0][1]);if(g>=q[4][1])return .95+.05*Math.min(1,(g/q[4][1]-1)*10);
 for(let i=0;i<4;i++){const [pa,a]=q[i],[pb,b]=q[i+1];if(g>=a&&g<=b)return pa+(pb-pa)*(Math.log(g/a)/(Math.log(b/a)||1))}return .5}
function cnYNghiaVT(p){return p==null?'':p<.05?'<b style="color:var(--er)">dưới vùng 90%</b> – giá đang thấp hơn 95% kịch bản mô hình tính cho lúc đến hạn: giảm mạnh bất thường, thường do tin bất ngờ; vùng dự báo cũ có thể đã lỗi thời':
 p<.15?'<b style="color:var(--wa)">dưới vùng 70%</b> (trong vùng 90%) – yếu hơn dự kiến nhưng vẫn trong biên độ thường gặp':p>.95?'<b style="color:var(--er)">trên vùng 90%</b> – tăng mạnh bất thường so với mô hình; dễ có biến động lớn tiếp theo (cả hai chiều)':
 p>.85?'<b style="color:var(--wa)">trên vùng 70%</b> (trong vùng 90%) – mạnh hơn dự kiến':p>=.4&&p<=.6?'<b style="color:var(--ok)">quanh giữa vùng</b> – diễn biến đúng như mô hình dự kiến':'<b style="color:var(--ok)">trong vùng 70%</b> – diễn biến bình thường'+(p<.5?', nghiêng về phía dưới':', nghiêng về phía trên')}
function cnDoTin(sym,h){const o=cnSKD&&cnSKD.o&&cnSKD.o[sym]&&cnSKD.o[sym][h];if(!o||!o.kd||!o.kd.chon||!o.kd.chon.n)return {mau:'xam',txt:'chưa kiểm định lùi – chưa biết vùng này trúng thực tế bao nhiêu'};
 const c=o.kd.chon,mau=o.mau,m={xanh:'tin được',vang:'dùng thận trọng',do:'kém – nên huấn luyện lại',xam:'chưa đủ số liệu'}[mau];
 let t=`kiểm định lùi 1 năm: vùng 70% trúng <b>${cnP(c.hit70)}</b>, vùng 90% trúng <b>${cnP(c.hit90)}</b> (mục tiêu 70% / 90%) → <b style="color:${CN_MAU[mau]}">${m}</b>`;
 if(c.hit90<.86)t+=`; thực tế vùng 90% chỉ giống vùng ~${Math.round(c.hit90*100)}% – nên tự nới rộng thêm`;if(o.tt&&o.tt.n30>=20)t+=`; 30 ngày gần nhất thực tế ${cnP(o.tt.hit70_30)} / ${cnP(o.tt.hit90_30)}`;
 return {mau,txt:t}}
function cnDienGiai(sym,ngan){const d=cnDL,w=d&&d.watch.find(x=>x.symbol==sym),t=d&&d.top.find(x=>x.symbol==sym),L=cnLive[sym],ct=cnCT.dl&&cnCT.dl.symbol==sym?cnCT.dl:null;
 const fc=ct?ct.du_bao.map(f=>Object.assign({},(w&&w.khung.find(k=>k.hz==f.horizon))||{},f,{hz:f.horizon})):w?w.khung:t&&t.vung_1d?[Object.assign({hz:'1d',price_now:t.gia,target_ts:null},t.vung_1d)]:[];
 const g=L?L.c:(ct&&ct.nen.length?ct.nen[ct.nen.length-1][4]:t&&t.gia),ten=sym.replace(/USDT$/,''),bay=Date.now();
 if(!fc.length)return ngan?'':`<div class="mu">${esc(ten)}: chưa có dự báo.</div>`;
 const k1=fc.find(f=>f.hz=='1d')||fc[0],vt=cnPhanVi(g,k1),p24=L&&L.o?cnPct(L.c,L.o):null,dt=cnDoTin(sym,k1.hz);
 if(ngan)return `<div style="margin:2px 0"><a href="#" data-ctc="${sym}"><b>${esc(ten)}</b></a> ${cnG(g)} <span style="color:${p24>0?'var(--ok)':p24<0?'var(--er)':'inherit'}">${cnSo(p24)}</span> · ${cnTenKh[k1.hz]}: ${vt==null?'–':'phân vị '+Math.round(vt*100)+'% – '+cnYNghiaVT(vt).split(' – ')[0]}`+
  ` · biên độ 70% ±${cnP((k1.q85-k1.q15)/2/k1.price_now)} · <span style="color:${CN_MAU[dt.mau]}">●</span> độ tin ${({xanh:'tốt',vang:'vừa',do:'kém',xam:'chưa rõ'})[dt.mau]}</div>`;
 let h=`<div style="border-left:3px solid var(--in);padding-left:8px"><b>Diễn giải ${esc(ten)}</b> <span class="mu">– tính lúc ${new Date(bay).toLocaleTimeString('vi-VN')}, tự tính lại sau 5 phút${L?' · giá trực tiếp':' · giá dữ liệu gần nhất'}</span><ul style="margin:4px 0 0 18px;padding:0">`;
 h+=`<li>Giá hiện tại <b>${cnG(g)}</b>${p24!=null?`, 24 giờ qua <b style="color:${p24>0?'var(--ok)':'var(--er)'}">${cnSo(p24)}</b>`:''}; so với lúc lập dự báo (${new Date(k1.created_ts||d.tao_luc).toLocaleString('vi-VN')}, giá ${cnG(k1.price_now)}): <b>${cnSo(cnPct(g,k1.price_now),2)}</b>.</li>`;
 fc.forEach(f=>{const p=cnPhanVi(g,f),b70=(f.q85-f.q15)/2/f.price_now,b90=(f.q95-f.q05)/2/f.price_now,dn=f.target_ts?f.target_ts-bay:null,tin=cnDoTin(sym,f.hz);
  h+=`<li><b>${cnTenKh[f.hz]}</b>${f.target_ts?` (đến ${new Date(f.target_ts).toLocaleString('vi-VN')}${dn<0?' – <span class="mu">đã đến hạn, chờ lần dự báo mới</span>':''})`:''}: mô hình cho <b>70%</b> khả năng giá lúc đến hạn nằm trong <b>${cnG(f.q15)} – ${cnG(f.q85)}</b> (±${cnP(b70)}), <b>90%</b> trong ${cnG(f.q05)} – ${cnG(f.q95)} (±${cnP(b90)}); trung vị ${cnG(f.q50)} (${cnSo(cnPct(f.q50,f.price_now),2)}).`+
   `<br>→ Giá hiện tại ở <b>phân vị ~${p==null?'–':Math.round(p*100)+'%'}</b> của phân phối này: ${cnYNghiaVT(p)}.`+
   `<br>→ Độ tin: ${tin.txt}.`+(f.hien_xs||(f.xs_dat===true)?` Xác suất tăng ${cnP(f.p_up)} (đã kiểm định đạt).`:` Hướng tăng/giảm: <span class="mu">${f.xs_dat===false?'kiểm định cho thấy mô hình không đoán được hướng – chỉ dùng vùng giá':'chưa kiểm định – không dùng để đoán hướng'}</span>.`)+'</li>'});
 const r=ct&&ct.rs;if(r&&sym!='BTCUSDT')h+=`<li><b>So với BTC</b> (báo cáo ${new Date(r.luc).toLocaleDateString('vi-VN')}): điểm mạnh/yếu <b>${r.score==null?'–':Math.round(r.score)}/100</b> (hạng ${r.rank==null?'–':r.rank}; trên 50 = mạnh hơn phần lớn top 50 sau khi trừ ảnh hưởng của BTC).`+
  ` Beta ${r.beta==null?'–':r.beta.toFixed(2).replace('.',',')}: BTC đi 1% thì ${esc(ten)} thường đi ~${r.beta==null?'–':r.beta.toFixed(1).replace('.',',')}%; tương quan ${r.corr==null?'–':r.corr.toFixed(2).replace('.',',')}. Vượt BTC (đã trừ beta) 1 ngày ${cnSo(r.alpha_1d==null?null:r.alpha_1d*100)}, 1 tuần ${cnSo(r.alpha_1w==null?null:r.alpha_1w*100)}.</li>`;
 if(cnHoiDL&&cnHoiDL.co&&cnHoiDL.btc){const b=cnHoiDL.btc;h+=`<li><b>BTC hồi từ đáy 24 giờ</b>: nhịp giảm ${cnP(b.giam)}, đã lấy lại ${cnP(b.lay_lai)} (dấu hiệu sớm ≥ ${cnP(cnHoiDL.nguong.som)}, xác nhận ≥ ${cnP(cnHoiDL.nguong.xac_nhan)})${cnHoiDL.tin_hieu?' – <b>đang có tín hiệu: '+esc(cnHoiDL.tin_hieu.ten)+'</b>':' – chưa có tín hiệu'}.</li>`}
 return h+'</ul><div class="mu" style="margin-top:4px">Phân vị: 50% = đúng trung vị dự báo; dưới 15% / trên 85% = ra ngoài vùng 70%; dưới 5% / trên 95% = ra ngoài vùng 90%. Vùng dự báo tính cho giá lúc đến hạn, nên khi còn xa hạn, giá dao động trong vùng là bình thường. Tham khảo, không phải khuyến nghị đầu tư.</div></div>'}
function cnDienGiaiVe(chiCT){cnDGLuc=Date.now();const e=$('#cnCTDG');if(e&&cnCT.sym)e.innerHTML=cnDienGiai(cnCT.sym,false);
 if(chiCT)return;const n=$('#cnDGN');if(n&&cnDL)n.innerHTML='<div class="mu" style="margin-bottom:2px">Diễn giải nhanh (vùng 1 ngày, '+new Date().toLocaleTimeString('vi-VN')+', tự tính lại mỗi 5 phút – bấm tên coin để xem chi tiết):</div>'+cnDL.watch.map(w=>cnDienGiai(w.symbol,true)).join('')}
function cnDoDung(sym,h){const o=cnSKD&&cnSKD.o&&cnSKD.o[sym]&&cnSKD.o[sym][h];const r={mau:o?o.mau:'xam'};
 if(o&&o.kd&&o.kd.chon&&o.kd.chon.n){const c=o.kd.chon;Object.assign(r,{h70:c.hit70,h90:c.hit90,n:c.n,nguon:'coin'})}
 else if(cnSKD&&cnSKD.o){let n=0,a=0,b=0;Object.values(cnSKD.o).forEach(x=>{const c=x[h]&&x[h].kd&&x[h].kd.chon;if(c&&c.n){n+=c.n;a+=c.hit70*c.n;b+=c.hit90*c.n}});if(n)Object.assign(r,{h70:a/n,h90:b/n,n,nguon:'tb'})}
 if(o&&o.tt&&o.tt.n30)Object.assign(r,{t70:o.tt.hit70_30,t90:o.tt.hit90_30,n30:o.tt.n30});return r}
function cnKetLuan(r){if(r.h70==null)return '<span class="mu">chưa đo được – chưa có kiểm định lùi cho khung này</span>';
 const l70=Math.abs(r.h70-.7),l90=Math.abs(r.h90-.9);
 if(l70<=.05&&l90<=.04)return '<b style="color:var(--ok)">con số 70% / 90% đáng tin</b>';
 if(r.h90<.86||r.h70<.64)return '<b style="color:var(--wa)">vùng hơi hẹp</b> – khả năng thật thấp hơn con số ghi, nên tự nới rộng thêm';
 if(r.h90>.94||r.h70>.76)return '<b style="color:var(--wa)">vùng hơi rộng</b> – khả năng thật cao hơn con số ghi';return '<b style="color:var(--wa)">lệch vừa</b> – dùng thận trọng'}
function cnCTBangVe(){const d=cnCT.dl,e=$('#cnCTBang');if(!d||!e)return;const L=cnLive[d.symbol],g=L?L.c:(d.nen.length?d.nen[d.nen.length-1][4]:null),p24=L&&L.o?cnPct(L.c,L.o):null;
 $('#cnCTLive').innerHTML=`<b>${esc(d.ten)}</b>${d.hang?' #'+d.hang:''} · <b>${cnG(g)}</b> <span style="color:${p24>0?'var(--ok)':p24<0?'var(--er)':'inherit'}">${cnSo(p24)}</span>${L?' <span style="color:var(--ok)">●</span>':''}`;
 if(!d.du_bao.length){e.innerHTML='<span class="mu">Coin này chưa có dự báo.</span>';return}
 const w=cnDL&&cnDL.watch.find(x=>x.symbol==d.symbol),m=w?Object.fromEntries(w.khung.map(k=>[k.hz,k])):{},ten=esc(d.ten||d.symbol.replace(/USDT$/,'')),bay=Date.now();
 let h=`<div style="font-weight:600;margin:4px 0 2px">Dự báo giá ${ten} theo khung thời gian <span class="mu" style="font-weight:normal">– lập lúc ${new Date(d.du_bao[0].created_ts).toLocaleString('vi-VN')}, giá lúc lập ${cnG(d.du_bao[0].price_now)}</span></div>`+
  '<table><thead><tr><th>Khung</th><th>Đến lúc</th><th>Vùng 70%</th><th>Vùng 90%</th><th>Trung vị</th><th>Độ đúng đã đo 70% / 90%</th><th>Thực tế 30 ngày</th><th>Độ tin</th><th>Giá hiện tại ở</th></tr></thead><tbody>';
 const cau=[];
 d.du_bao.forEach(f=>{const p=cnPhanVi(g,f),r=cnDoDung(d.symbol,f.horizon),b70=(f.q85-f.q15)/2/f.price_now,b90=(f.q95-f.q05)/2/f.price_now,qua=f.target_ts<bay;
  h+=`<tr><td class="nowrap"><span style="color:${cnMauKh[f.horizon]}">■</span> <b>${cnTenKh[f.horizon]}</b></td><td class="nowrap mu">${new Date(f.target_ts).toLocaleString('vi-VN')}${qua?' <span style="color:var(--wa)">(đã qua)</span>':''}</td>`+
   `<td class="nowrap"><b>${cnG(f.q15)} – ${cnG(f.q85)}</b> <span class="mu">±${cnP(b70)}</span></td><td class="nowrap">${cnG(f.q05)} – ${cnG(f.q95)} <span class="mu">±${cnP(b90)}</span></td><td class="nowrap">${cnG(f.q50)} <span class="mu">${cnSo(cnPct(f.q50,f.price_now),2)}</span></td>`+
   `<td class="nowrap">${r.h70==null?'<span class="mu">chưa đo</span>':`<b>${cnP(r.h70)}</b> / <b>${cnP(r.h90)}</b> <span class="mu">(${r.n.toLocaleString('vi-VN')} lần${r.nguon=='tb'?', TB các coin':''})</span>`}</td>`+
   `<td class="nowrap">${r.n30?`${cnP(r.t70)} / ${cnP(r.t90)} <span class="mu">(${r.n30})</span>`:'<span class="mu">–</span>'}</td>`+
   `<td class="nowrap"><span style="color:${CN_MAU[r.mau]}">●</span> ${({xanh:'tốt',vang:'vừa',do:'kém',xam:'chưa rõ'})[r.mau]}</td>`+
   `<td>${p==null?'–':'phân vị '+Math.round(p*100)+'%'} <span class="mu">(${cnYNghiaVT(p).replace(/<[^>]+>/g,'').split(' – ')[0]})</span></td></tr>`;
  cau.push(`<li><b>Trong ${cnTenKh[f.horizon]} tới</b> (đến ${new Date(f.target_ts).toLocaleString('vi-VN')}${qua?', <span style="color:var(--wa)">đã qua – chờ lần dự báo mới</span>':''}): `+
   `giá ${ten} lúc đó có <b>70% khả năng</b> nằm trong <b>${cnG(f.q15)} – ${cnG(f.q85)}</b> (±${cnP(b70)} quanh giá lúc lập) và <b>90% khả năng</b> nằm trong <b>${cnG(f.q05)} – ${cnG(f.q95)}</b> (±${cnP(b90)}). `+
   (r.h70==null?'<span class="mu">Chưa đo được độ đúng của khung này (chưa kiểm định lùi).</span>':
    `<br>&nbsp;&nbsp;→ <b>Độ đúng đã đo</b>: chạy thử lùi ${r.nguon=='tb'?'trên các coin đã kiểm chứng (coin này chưa kiểm chứng riêng)':'1 năm qua'} ${r.n.toLocaleString('vi-VN')} lần, giá thật rơi vào vùng 70% <b>${cnP(r.h70)}</b> số lần, vào vùng 90% <b>${cnP(r.h90)}</b> số lần`+
    (r.n30?`; 30 ngày gần nhất (${r.n30} lần đã đến hạn): ${cnP(r.t70)} / ${cnP(r.t90)}`:'')+` → ${cnKetLuan(r)}.`)+
   (m[f.horizon]&&m[f.horizon].hien_xs?` Xác suất tăng ${cnP(m[f.horizon].p_up)} (đã kiểm định đạt).`:` <span class="mu">Hướng tăng/giảm: mô hình không đoán được – chỉ dùng vùng giá.</span>`)+'</li>')});
 h+='</tbody></table><div style="margin-top:8px"><b>Nói gọn</b><ul style="margin:4px 0 0 18px;padding:0">'+cau.join('')+'</ul></div>'+
  '<div class="hint sm">Vùng dự báo là cho <b>giá tại thời điểm đến hạn</b> (giá đóng nến 1 giờ lúc đó), không phải giá cao nhất / thấp nhất trong suốt khoảng thời gian: giữa chừng giá có thể chạm ra ngoài vùng rồi quay lại. '+
  '"Độ đúng đã đo" = tỷ lệ số lần giá thật rơi vào vùng khi chạy thử mô hình trên dữ liệu quá khứ, mỗi lần chỉ dùng dữ liệu có trước thời điểm đó (kiểm định lùi). Gần 70% / 90% là mô hình nói đúng mức tự tin của nó. Tham khảo, không phải khuyến nghị đầu tư.</div>';
 e.innerHTML=h}
// ---- tai lai moi 5 phut ----
function cnDG5Bat(){if(cnDG5)return;cnDG5=setInterval(async()=>{if(!cnMo()){clearInterval(cnDG5);cnDG5=null;return}try{await cnDuBao();await cnSK();await cnCTTai()}catch(e){}cnDienGiaiVe()},300000)}
$('#cnCTSel').onchange=e=>cnCTChon(e.target.value);
$('#cnCTThe').addEventListener('click',e=>{const k=e.target.closest('[data-ctk]'),z=e.target.closest('[data-ctz]'),v=e.target.closest('[data-ctv]');
 if(k){cnCT.khung=k.dataset.ctk;cnCT.n=0;cnCT.lech=0;cnCTTai()}else if(z)cnCTZoom(+z.dataset.ctz);else if(v){cnCT.an[v.dataset.ctv]=!v.checked;cnCTVe()}});
document.addEventListener('click',e=>{const c=e.target.closest('[data-ctc]');if(!c)return;e.preventDefault();cnCTChon(c.dataset.ctc,true)});
// ================= CANH BAO TU DAT =================
let cnCBD=null,cnCBLan={};
function cnCBCoins(){return cnCBD?cnCBD.quy_tac.filter(r=>r.bat).map(r=>r.coin):[]}
async function cnCBTai(){try{cnCBD=await api('/api/mr/'+CNM+'?lenh=canh_bao_ds');cnCBVe()}catch(e){$('#cnCB').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function cnCBVe(){const d=cnCBD;if(!d)return;const l=$('#cnCBLoai');if(!l.options.length){l.innerHTML=Object.entries(d.loai).map(([k,v])=>`<option value="${k}">${esc(v)}</option>`).join('');cnCBLoaiDoi()}
 $('#cnCBTG').disabled=!d.co_telegram;$('#cnCBTG').parentElement.title=d.co_telegram?'':'Chưa có token Telegram (thẻ 1)';
 $('#cnCBDS').innerHTML=cnDSCoin().map(s=>`<option value="${s.replace(/USDT$/,'')}">`).join('');
 $('#cnCB').innerHTML=(d.quy_tac.length?'<table><thead><tr><th>Bật</th><th>Cảnh báo</th><th>Nhắc lại</th><th>Telegram</th><th>Lần báo gần nhất</th><th></th></tr></thead><tbody>'+d.quy_tac.map(r=>`<tr><td><input type="checkbox" data-cbb="${r.id}"${r.bat?' checked':''}></td><td><a href="#" data-ctc="${r.coin}">${esc(r.mo_ta)}</a></td><td class="mu">${r.nhac_lai_phut} phút</td><td>${r.telegram?'có':'<span class="mu">–</span>'}</td><td class="mu">${r.lan_cuoi?new Date(r.lan_cuoi).toLocaleString('vi-VN'):'chưa'}</td><td><button class="btn sm" data-cbx="${r.id}">Xóa</button></td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có cảnh báo nào.</span>')+
  (d.nhat_ky.length?'<details style="margin-top:6px"><summary style="cursor:pointer">Nhật ký đã báo ('+d.nhat_ky.length+')</summary><table><tbody>'+d.nhat_ky.map(x=>`<tr><td class="nowrap mu">${new Date(x.luc).toLocaleString('vi-VN')}</td><td>${esc(x.noi_dung)}</td><td class="mu">${x.nguon=='lich'?'lịch mỗi giờ':'trang'}${x.telegram?' · Telegram':''}</td></tr>`).join('')+'</tbody></table></details>':'')}
function cnCBLoaiDoi(){const v=$('#cnCBLoai').value,vung=v=='ngoai_vung';$('#cnCBKhung').style.display=vung?'':'none';$('#cnCBVung').style.display=vung?'':'none';$('#cnCBNg').style.display=vung?'none':'';
 $('#cnCBNg').placeholder=v=='bien_dong_24h'?'% (vd 5)':v=='btc_hoi'?'1 sớm / 2 xác nhận':'Giá';if(v=='btc_hoi')$('#cnCBCoin').value='BTC'}
$('#cnCBLoai').onchange=cnCBLoaiDoi;
$('#cnCBThem').onclick=async()=>{try{const r=await api('/api/mr/'+CNM,{lenh:'canh_bao_luu',coin:$('#cnCBCoin').value,loai:$('#cnCBLoai').value,nguong:$('#cnCBNg').value,khung:$('#cnCBKhung').value,vung:$('#cnCBVung').value,nhac_lai_phut:$('#cnCBNL').value,telegram:$('#cnCBTG').checked?1:0});
 toast(r.thong_bao);cnCBD=Object.assign(cnCBD||{},r);cnCBVe()}catch(e){toast(e.message,1)}};
$('#cnCB').addEventListener('click',async e=>{const x=e.target.closest('[data-cbx]'),b=e.target.closest('[data-cbb]');if(!x&&!b)return;
 try{const r=await api('/api/mr/'+CNM,x?{lenh:'canh_bao_luu',id:x.dataset.cbx,xoa:1}:{lenh:'canh_bao_luu',id:b.dataset.cbb,bat:b.checked?1:0});toast(r.thong_bao);cnCBD=Object.assign(cnCBD||{},r);cnCBVe()}catch(er){toast(er.message,1)}});
try{$('#cnCBAm').checked=localStorage.getItem('cnCBAm')!='0'}catch(e){$('#cnCBAm').checked=true}
$('#cnCBAm').onchange=e=>{try{localStorage.setItem('cnCBAm',e.target.checked?'1':'0')}catch(x){}};
$('#cnCBQuyen').onclick=async()=>{if(!('Notification' in window))return toast('Trình duyệt không hỗ trợ thông báo',1);const p=await Notification.requestPermission();toast(p=='granted'?'Đã cho phép thông báo':'Chưa được cho phép: '+p,p!='granted')};
function cnBip(){if(!$('#cnCBAm').checked)return;try{const a=new (window.AudioContext||window.webkitAudioContext)();[0,.35].forEach(t=>{const o=a.createOscillator(),g=a.createGain();o.frequency.value=880;g.gain.value=.15;o.connect(g);g.connect(a.destination);o.start(a.currentTime+t);o.stop(a.currentTime+t+.2)});setTimeout(()=>a.close(),1500)}catch(e){}}
function cnCBDieuKien(r){const L=cnLive[r.coin];if(r.loai=='btc_hoi'){const s=cnHoiDL&&cnHoiDL.tin_hieu;return s&&s.cap>=r.nguong?'BTC hồi: '+s.ten:null}
 if(!L)return null;const g=L.c,ten=r.coin.replace(/USDT$/,'');
 if(r.loai=='gia_tren'&&g>=r.nguong)return `${ten} = ${cnG(g)} ≥ ${cnG(r.nguong)}`;if(r.loai=='gia_duoi'&&g<=r.nguong)return `${ten} = ${cnG(g)} ≤ ${cnG(r.nguong)}`;
 if(r.loai=='bien_dong_24h'&&L.o){const p=cnPct(g,L.o);if(Math.abs(p)>=r.nguong)return `${ten} ${cnSo(p)} trong 24 giờ (giá ${cnG(g)})`}
 if(r.loai=='ngoai_vung'&&cnDL){const w=cnDL.watch.find(x=>x.symbol==r.coin),t=cnDL.top.find(x=>x.symbol==r.coin);const f=w?w.khung.find(k=>k.hz==r.khung):(r.khung=='1d'&&t?t.vung_1d:null);if(!f)return null;
  const lo=r.vung=='70'?f.q15:f.q05,hi=r.vung=='70'?f.q85:f.q95;if(g>hi)return `${ten} = ${cnG(g)} TRÊN vùng ${r.vung}% ${cnTenKh[r.khung]} (${cnG(lo)} – ${cnG(hi)})`;if(g<lo)return `${ten} = ${cnG(g)} DƯỚI vùng ${r.vung}% ${cnTenKh[r.khung]} (${cnG(lo)} – ${cnG(hi)})`}
 return null}
async function cnCBKiem(){if(!cnMo()||!cnCBD)return;const bay=Date.now();let co=0;
 for(const r of cnCBD.quy_tac){if(!r.bat)continue;const nd=cnCBDieuKien(r);if(!nd)continue;const cuoi=Math.max(r.lan_cuoi||0,cnCBLan[r.id]||0);if(bay-cuoi<r.nhac_lai_phut*60000)continue;
  cnCBLan[r.id]=bay;try{const x=await api('/api/mr/'+CNM,{lenh:'canh_bao_bao',id:r.id,noi_dung:nd});if(!x.da_bao)continue;r.lan_cuoi=bay;co=1;
   toast('⚠ '+nd);cnBip();try{if('Notification' in window&&Notification.permission=='granted')new Notification('LAVITA – cảnh báo coin',{body:nd,tag:'cn'+r.id})}catch(e){}}catch(e){}}
 if(co)try{cnCBD=Object.assign(cnCBD,await api('/api/mr/'+CNM+'?lenh=canh_bao_ds'));cnCBVe()}catch(e){}}
setInterval(()=>{if(cnMo())cnCBKiem()},15000);
// ================= Y NGHIA CAC CHI SO (the rieng + chu thich khi re chuot len tieu de cot) =================
const CN_YN=[
 ['Khung','Khoảng thời gian dự báo tính từ lúc lập dự báo: 1 giờ, 4 giờ, 8 giờ, 1 ngày, 1 tuần, 1 tháng.'],
 ['Đến lúc','Thời điểm đến hạn của dự báo = lúc lập + độ dài khung. Vùng giá là dự báo cho giá tại đúng thời điểm này.'],
 ['Đến hạn','Thời điểm đến hạn của dự báo = lúc lập + độ dài khung.'],
 ['Vùng 70%','Khoảng giá mà mô hình cho rằng có 70% khả năng giá lúc đến hạn nằm trong (từ phân vị 15% đến 85%). Cứ 10 lần thì khoảng 3 lần giá ra ngoài vùng này là bình thường.'],
 ['Vùng 90%','Khoảng giá rộng hơn, 90% khả năng giá lúc đến hạn nằm trong (phân vị 5% đến 95%). Ra ngoài vùng 90% là hiếm (~1/10 lần) – thường do tin bất ngờ.'],
 ['±%','Nửa độ rộng vùng tính theo % giá lúc lập: ±2% nghĩa là vùng trải từ khoảng −2% đến +2% quanh giá lúc lập.'],
 ['Nửa rộng vùng 70/90','Nửa độ rộng vùng 70% và 90% theo % giá – càng lớn thì coin càng biến động mạnh.'],
 ['±1 ngày','Nửa độ rộng vùng 70% của khung 1 ngày theo % giá – mức dao động thường gặp trong 1 ngày.'],
 ['±1 tuần','Nửa độ rộng vùng 70% của khung 1 tuần theo % giá – mức dao động thường gặp trong 1 tuần.'],
 ['Trung vị','Mức giá ở giữa phân phối dự báo: 50% khả năng giá lúc đến hạn cao hơn, 50% thấp hơn. Không phải "giá mục tiêu".'],
 ['Độ đúng đã đo 70% / 90%','Kiểm định lùi: chạy thử mô hình trên ~1 năm dữ liệu quá khứ (mỗi lần chỉ dùng dữ liệu có trước thời điểm đó), đếm tỷ lệ số lần giá thật rơi vào vùng 70% / 90%. Gần 70% / 90% = mô hình nói đúng mức tự tin; thấp hơn = vùng hẹp quá. "TB các coin" = coin này chưa kiểm định riêng, lấy trung bình các coin đã kiểm định.'],
 ['Thực tế 30 ngày','Trong 30 ngày gần nhất, các dự báo thật đã đến hạn: tỷ lệ giá thật nằm trong vùng 70% / 90% (số trong ngoặc = số lần đã chấm). Dùng để phát hiện mô hình bắt đầu sai.'],
 ['Độ tin','Gộp kiểm định lùi và thực tế 30 ngày: xanh = tốt (trúng gần đúng 70%/90%, không kém mô hình nền), vàng = vừa / ít mẫu, đỏ = kém – nên huấn luyện lại, xám = chưa đủ số liệu.'],
 ['Giá hiện tại ở','Phân vị của giá hiện tại trong phân phối dự báo: 50% = đúng giữa; dưới 15% / trên 85% = ra ngoài vùng 70%; dưới 5% / trên 95% = ra ngoài vùng 90%.'],
 ['Phân vị','Vị trí của một mức giá trong phân phối dự báo, từ 0% (thấp nhất) đến 100% (cao nhất). Phân vị 30% = 30% kịch bản của mô hình thấp hơn mức này.'],
 ['Hướng','Xác suất giá lúc đến hạn cao hơn giá lúc lập. Chỉ hiện khi kiểm định lùi chứng minh mô hình đoán hướng tốt hơn tung đồng xu; "không đoán" = chưa chứng minh được, chỉ dùng vùng giá.'],
 ['↑1 tuần','Xác suất giá sau 1 tuần cao hơn hiện tại – chỉ hiện ở coin × khung đã đạt kiểm định.'],
 ['Trúng vùng 70%','Tỷ lệ số dự báo đã đến hạn có giá thật nằm trong vùng 70%. Mục tiêu ~70%.'],
 ['Trúng vùng 90%','Tỷ lệ số dự báo đã đến hạn có giá thật nằm trong vùng 90%. Mục tiêu ~90%.'],
 ['Trúng 70%','Tỷ lệ giá thật nằm trong vùng 70% (mục tiêu ~70%).'],
 ['Trúng 90%','Tỷ lệ giá thật nằm trong vùng 90% (mục tiêu ~90%).'],
 ['Đoán đúng hướng','Tỷ lệ lần mô hình đoán đúng tăng / giảm. 50% = như tung đồng xu.'],
 ['Đã chấm','Số dự báo đã đến hạn và đã so với giá thật.'],
 ['Chờ đến hạn','Số dự báo chưa đến hạn nên chưa chấm được.'],
 ['Mô hình nền 70/90','Độ trúng của mô hình đơn giản (GARCH, chỉ dựa trên biến động gần đây) dùng làm mốc so sánh. Học máy chỉ được dùng khi tốt hơn mốc này.'],
 ['Giai đoạn','Trạng thái thị trường 30 ngày trước lúc dự báo: tăng (> +10%), giảm (< −10%), đi ngang – để xem mô hình có kém đi ở giai đoạn nào không.'],
 ['n','Số lần dự báo được dùng để tính chỉ số – càng nhiều càng tin được.'],
 ['IS/nền','Interval score của mô hình chia cho của mô hình nền. Interval score phạt vùng rộng và phạt nặng khi giá ra ngoài vùng; < 1 = tốt hơn mô hình nền.'],
 ['Brier','Sai số bình phương của xác suất tăng (0 = hoàn hảo, 0,25 = tung đồng xu). Phải thấp hơn "tỷ lệ gốc" mới có ích.'],
 ['ECE','Sai lệch hiệu chuẩn: khi mô hình nói 60% thì thực tế có tăng ~60% số lần không. Dưới 5% là tốt.'],
 ['Beta','BTC đi 1% thì coin này thường đi bao nhiêu % (beta 1,5 = mạnh gấp rưỡi BTC).'],
 ['Tương quan','Mức đi cùng chiều với BTC, từ −1 đến 1; gần 1 = gần như đi theo BTC.'],
 ['Mạnh/BTC','Điểm mạnh / yếu so với BTC (0–100) sau khi trừ ảnh hưởng của BTC (beta), gộp 4 khung. Trên 50 = mạnh hơn phần lớn top 50.'],
 ['α khi giảm','Phần coin vượt / thua BTC (đã trừ beta) trong các nhịp BTC giảm – dương = chống chịu tốt hơn BTC.'],
 ['24 giờ','Thay đổi giá trong 24 giờ qua theo giá trực tiếp.'],
 ['Giá trực tiếp','Giá khớp mới nhất từ luồng giá công khai Binance (cập nhật liên tục khi trang mở).'],
 ['So với vùng dự báo 1 ngày','Giá trực tiếp đang ở trong / ngoài vùng 70% (viền đậm: ngoài 90%) của dự báo 1 ngày gần nhất.'],
 ['Giảm (nhịp)','BTC hồi: mức giảm từ đỉnh xuống đáy trong 24 giờ.'],
 ['Hồi','BTC hồi: phần đã lấy lại so với nhịp giảm. Dấu hiệu sớm / xác nhận = ngưỡng đã kiểm định.'],
 ['Biên độ','Nửa độ rộng vùng 70% theo % giá – mức dao động thường gặp của khung đó.'],
 ['Biên độ 70%','Bộ lọc: nửa độ rộng vùng 70% của khung đã chọn theo % giá – coin biến động mạnh có biên độ lớn.'],
 ['Vị trí trong vùng','Bộ lọc: giá hiện tại đứng ở đâu trong phân phối dự báo của khung đã chọn – dưới vùng 70% / 90% là đã rơi sâu hơn mức thường gặp, trên vùng là đã tăng vượt.'],
 ['Mạnh/yếu so với BTC','Điểm 0–100 từ "Mạnh / yếu so với BTC": ≥ 60 mạnh hơn phần lớn top 50 sau khi trừ ảnh hưởng của BTC, < 40 yếu hơn.'],
 ['Lãi/lỗ','Mô phỏng: tổng lãi/lỗ cả giai đoạn khi mỗi lệnh dùng toàn bộ vốn (lãi kép), đã trừ phí và trượt giá. Danh mục: giá trị hiện tại trừ vốn bỏ ra.'],
 ['Sụt giảm lớn nhất','Mức tụt lớn nhất của vốn từ đỉnh cũ xuống đáy sau đó trong giai đoạn (tính cả lỗ chưa chốt) – cho biết lúc tệ nhất anh phải chịu lỗ bao nhiêu.'],
 ['Số lệnh','Số lần vào – ra trong mô phỏng. Dưới ~30 lệnh thì kết quả rất dễ do vài lệnh may.'],
 ['Tỷ lệ thắng','Phần trăm số lệnh có lãi sau phí. Tỷ lệ thắng cao chưa chắc lãi nếu lệnh lỗ lớn hơn lệnh lãi.'],
 ['Lãi TB mỗi lệnh','Lãi/lỗ trung bình một lệnh, đã trừ phí + trượt giá.'],
 ['Thời gian cầm coin','Phần thời gian của giai đoạn mà quy tắc đang cầm coin (còn lại để tiền mặt).'],
 ['Mua rồi giữ','Mốc so sánh: mua ở đầu giai đoạn, giữ đến cuối (có phí + trượt giá 2 đầu). Quy tắc không hơn mốc này thì không đáng công.'],
 ['Vào lệnh ngẫu nhiên','Mốc so sánh: vào lệnh ở thời điểm ngẫu nhiên cùng tần suất, ra cùng cách, chạy 200 lần. Quy tắc phải hơn ≥ 95% số lần này mới có dấu hiệu không phải may rủi.'],
 ['Quá khớp','Thử nhiều quy tắc rồi chọn cái đẹp nhất trên quá khứ: cái đẹp nhất thường chỉ hợp với chính quá khứ đó và kém đi khi dùng thật. Nên kiểm lại trên coin / giai đoạn khác.'],
 ['Phí + trượt giá','Phí giao dịch mỗi chiều (mặc định 0,1%) + chênh lệch giá khi khớp (mặc định 0,05%) – trừ cả lúc vào và lúc ra.'],
 ['Giá vốn','Giá trung bình anh đã mua (anh tự nhập).'],
 ['Tỷ trọng','Phần giá trị của coin trong tổng danh mục.'],
 ['Theo vùng dự báo (thận trọng)','Cộng cạnh dưới vùng 90% của từng coin trong khung đó: 90% khả năng giá trị danh mục sau khung không thấp hơn mức này (giả định mọi coin cùng xuống đáy vùng một lúc nên thận trọng).'],
 ['Theo lịch sử 2 năm','Trong 2 năm qua, với tỷ trọng hiện tại, 95% số khoảng cùng độ dài danh mục giảm ít hơn mức này (5% trường hợp xấu nhất). Khung tuần / tháng ít khoảng độc lập nên kém chắc.'],
 ['Xu hướng','Trạng thái TĂNG / ĐI NGANG / GIẢM của khung, chấm từ 3 tiêu chí (cấu trúc đỉnh đáy, giá so với MA, động lượng), mỗi tiêu chí −1/0/+1: tổng ≥ +2 là TĂNG, ≤ −2 là GIẢM. Chỉ dùng nến đã đóng; khung X dùng nến X (khung 4 giờ = nến 4 giờ).'],
 ['Điểm xu hướng','Tổng 3 tiêu chí, từ −3 đến +3. +3 = cả 3 tiêu chí cùng tăng; 0 = lẫn lộn.'],
 ['Lý do','3 tiêu chí tạo nên xu hướng: ▲ ủng hộ tăng, ▼ ủng hộ giảm, ◆ trung tính.'],
 ['Cấu trúc đỉnh đáy','Hai đỉnh và hai đáy gần nhất đã xác nhận (cần vài nến bên phải nên không nhìn trước): đỉnh và đáy cao dần = tăng, thấp dần = giảm.'],
 ['Đường trung bình (MA)','Giá đóng nến trung bình 50 nến gần nhất (khung tháng 12 nến). Giá trên MA và MA dốc lên = ủng hộ tăng.'],
 ['Động lượng','Thay đổi giá trong nửa chiều dài MA (25 nến), chỉ tính khi vượt vùng nhiễu ±0,25 độ lệch chuẩn.'],
 ['Mốc gãy','Mức giá đóng nến làm gãy cấu trúc: đang TĂNG mà nến đóng dưới đáy gần nhất → cấu trúc chuyển xấu; đang GIẢM mà đóng trên đỉnh gần nhất → bắt đầu đảo lên. Tín hiệu luôn đến sau đỉnh / đáy thật.'],
 ['Độ đúng đã đo','Vùng 70% / 90% đã trúng bao nhiêu: KĐ lùi = kiểm định lùi ~1 năm; 30 ngày = dự báo thật đã đến hạn. Đạt khi gần 70% / 90%.'],
 ['Kiểm chứng xu hướng','Đo trên toàn bộ lịch sử (không nhìn trước): sau khi khung ở trạng thái này, 1 nến sau và N nến sau giá tăng bao nhiêu % số lần, so với tỷ lệ nền. Chỉ ghi "nghiêng tăng / giảm" khi chênh lệch có ý nghĩa thống kê (CI 95% không chứa 0, ≥30 mẫu, hai nửa lịch sử cùng chiều).'],
 ['Tỷ lệ nền','Tỷ lệ giá tăng sau N nến tính trên mọi thời điểm (không phân biệt xu hướng) – mức "đoán bừa" để so.'],
 ['Nghiêng tăng / giảm','Kiểm chứng cho thấy sau trạng thái này giá tăng (giảm) nhiều hơn tỷ lệ nền một cách có ý nghĩa thống kê.'],
 ['Đảo chiều','Kiểm chứng có ý nghĩa nhưng NGƯỢC chiều: sau TĂNG giá lại hơi hay giảm (thường gặp ở khung ngắn, chênh 1–3 điểm %, chưa trừ phí).'],
 ['Đồng thuận','Coin có cùng trạng thái TĂNG (hoặc GIẢM) ở cả 3 khung 4 giờ, 1 ngày, 1 tuần. Chỉ là mô tả, xem kiểm chứng trước khi dựa vào.']];
function cnYNVe(){const e=$('#cnYN');if(!e||e.dataset.ok)return;e.dataset.ok=1;
 e.innerHTML='<div style="display:grid;grid-template-columns:minmax(150px,220px) 1fr;gap:4px 14px">'+CN_YN.map(([k,v])=>`<b>${esc(k)}</b><span>${esc(v)}</span>`).join('')+'</div>'+
  '<div class="hint sm">Mọi vùng giá là phân phối xác suất do mô hình tính, đã kiểm chứng trên dữ liệu quá khứ; quá khứ không bảo đảm tương lai. Tham khảo, không phải khuyến nghị đầu tư.</div>'}
const cnYNMap=Object.fromEntries(CN_YN);
function cnYNGan(){$$('main th').forEach(t=>{if(t.dataset.yn)return;const k=t.textContent.trim(),v=cnYNMap[k];t.dataset.yn=1;if(v){t.title=v;t.style.textDecoration='underline dotted';t.style.cursor='help'}})}
cnYNVe();new MutationObserver(()=>cnYNGan()).observe($('main')||document.body,{childList:true,subtree:true});cnYNGan();
'''
