# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "ADX" (H2, 22/11/2026): ADX + DI (14) cua 1 coin o 5 khung dat canh ket luan cua cach 3 tieu chi, do thi ADX / +DI / -DI 60 nen,
bang 50 coin x 5 khung, cach doc, ket qua phep so ADX voi cach 3 tieu chi.
Loi: lavita_adx.py (chi doc reports\adx\hien_tai.json + thong_ke\so_xu_huong.json) + reports\xu_huong_hien_tai.json. API /api/mr/adx: GET tt[&coin=].
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_adx as AD          # noqa: E402
import xu_huong as XH            # noqa: E402
import lavita_theo_doi as TD     # noqa: E402


def _xu_huong(goc):
    try:
        with open(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8') as f:
            return json.load(f).get('coin') or {}
    except (OSError, ValueError):
        return {}


def tt(q=None):
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    coin = re.sub(r'[^A-Z0-9]', '', str((q or {}).get('coin') or 'BTCUSDT').upper())[:20] or 'BTCUSDT'
    ht = AD.doc_hien_tai(goc) or {}
    tat = ht.get('coin') or {}
    w = XH._G['watchlist']() if XH._G['watchlist'] else []
    ds = [c for c in w if c in tat] + [c for c in sorted(tat) if c not in w]
    xh = _xu_huong(goc)
    bang = [dict(coin=c, khung={k: dict(adx=round(v['adx'], 1), tt=v['tt']) for k, v in tat[c].items()}) for c in ds]
    return dict(co=coin in tat, coin=coin, ds_coin=ds, tao_luc=ht.get('tao_luc'), du_lieu=tat.get(coin), bang=bang,
                xu_huong={k: v.get('state') for k, v in (xh.get(coin) or {}).items()},
                khung=[dict(ma=k, ten=t) for k, t, _ in AD.KHUNG], n=AD.N, nguong=AD.NGUONG, nguong_yeu=AD.NGUONG_YEU, lui=AD.LUI,
                so_sanh=AD.so_sanh(goc), ghi_chu=AD.GHI_CHU, nhan_dinh=AD.NHAN_DINH, luat=TD.tom_tat_adx(goc), vg=TD.tom_tat_vg(goc))


HTML = r'''<section class="page" id="p-adx">
 <div class="top"><div><h1>ADX – xu hướng mạnh hay yếu</h1><div class="sub">ADX đo xu hướng đang MẠNH hay yếu; hướng tăng hay giảm xem +DI và −DI. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><select id="adCoin" style="width:auto;display:inline-block"></select></div>
 <div class="wrap">
  <div class="card" style="border-left:4px solid var(--in)"><b>Cách hiểu đã chốt (22/11/2026)</b><div id="adChot" style="margin-top:4px"></div>
   <div class="hint sm">Căn cứ: đo trên 46 coin, sau khi ADX báo TĂNG giá chỉ tăng 46–49% số lần, bằng lúc thường; với BTC, ghép thêm dự báo tăng của mô hình cũng chỉ 48–51%.</div></div>
  <div class="card"><h2>ADX theo khung <span class="mu sm" id="adLuc" style="font-weight:normal"></span></h2>
   <div id="adKhung" class="sm" style="overflow-x:auto"><span class="mu">…</span></div>
   <div class="hint sm"><b>ADX</b> từ 0 đến 100: càng cao xu hướng càng mạnh, KHÔNG cho biết hướng. <b>+DI</b> = sức đẩy lên, <b>−DI</b> = sức đẩy xuống; bên nào lớn hơn bên đó đang thắng.
    Kết luận: ADX trên 25 và +DI lớn hơn → TĂNG; ADX trên 25 và −DI lớn hơn → GIẢM; ADX từ 25 trở xuống → KHÔNG RÕ.
    Cột "Cách 3 tiêu chí" là kết luận đang hiện ở trang Xu hướng, để anh thấy hai cách có lệch nhau không. Chỉ dùng nến đã đóng.</div></div>
  <div class="card"><h2>Đồ thị 60 nến gần nhất<span class="sp"></span><select id="adKh" style="width:auto;display:inline-block"></select></h2>
   <div id="adDoThi"></div>
   <div class="hint sm">Trên: giá đóng nến. Dưới: <b style="color:var(--fg)">ADX (đậm)</b>, <b style="color:var(--ok)">+DI</b>, <b style="color:var(--er)">−DI</b>; đường đứt là ngưỡng 25.
    Dải màu dưới cùng là kết luận từng nến: <span style="color:var(--ok)">xanh = TĂNG</span>, <span style="color:var(--er)">đỏ = GIẢM</span>, xám = KHÔNG RÕ.</div></div>
  <div class="card"><h2>Cách đọc</h2>
   <table class="sm"><thead><tr><th>ADX</th><th>Ý nghĩa</th></tr></thead><tbody>
    <tr><td class="nowrap"><b>Dưới 20</b></td><td>Không có xu hướng, giá đi ngang.</td></tr>
    <tr><td class="nowrap"><b>20 – 25</b></td><td>Chưa rõ.</td></tr>
    <tr><td class="nowrap"><b>Trên 25</b></td><td>Có xu hướng rõ. Nhìn +DI / −DI để biết tăng hay giảm.</td></tr>
    <tr><td class="nowrap"><b>Trên 40 – 50</b></td><td>Xu hướng rất mạnh, thường đã chạy được một quãng dài.</td></tr></tbody></table>
   <div class="hint sm">Ba điều dễ hiểu sai: (1) ADX cao KHÔNG có nghĩa giá tăng – giá rơi mạnh cũng cho ADX rất cao. (2) ADX đi chậm (trung bình của trung bình 14 nến) nên báo muộn lúc xu hướng bắt đầu và lúc kết thúc.
    (3) ADX đang giảm từ mức cao nghĩa là xu hướng yếu dần, chưa phải đảo chiều. Cách tính: J. Welles Wilder (1978), số mặc định 14 nến và ngưỡng 25, chưa thử ngưỡng khác.
    <a href="#tu-dien" onclick="adGT('adx');return false">Xem trong Từ điển chỉ số</a></div></div>
  <div class="card"><h2>Đã kiểm chứng: ADX so với cách 3 tiêu chí</h2><div id="adSo" class="sm" style="overflow-x:auto"><span class="mu">…</span></div>
   <div class="hint sm" id="adSoGC"></div></div>
  <div class="card" style="border-left:4px solid var(--wa)"><h2>Luật đang theo dõi: coin đang tăng, vừa lùi mạnh, BTC tăng <span class="pill wa">đang theo dõi</span></h2>
   <div id="adLuatChot"></div><div id="adLuat" class="sm" style="margin-top:8px;overflow-x:auto"><span class="mu">…</span></div>
   <div class="hint sm">Điều kiện đầy đủ (khung ngày, nến đóng 07:00 giờ Việt Nam): BTC có ADX trên 25 và +DI lớn hơn −DI; coin cũng vậy; nến ngày của coin vừa đóng giảm nhiều hơn 1 lần mức dao động thường (50 nến ngày).
    Cách chấm: giá vào = giá đóng nến ngày đó; nếu đỉnh nến ngày kế tiếp cao hơn từ 1% thì coi như bán được ở +1%, không thì tính theo giá đóng nến ngày kế tiếp; trừ phí 0,2%.
    Phần mềm KHÔNG đặt lệnh, chỉ ghi sổ và tự chấm. Cột "Từ khi theo dõi" là số liệu mới, không sửa lại được – đủ 100 lần mới kết luận. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <div class="card" style="border-left:4px solid var(--wa)"><h2>ADX + vùng giá: mua chờ ở cận dưới vùng <span class="pill wa">đang theo dõi</span></h2>
   <div id="adVgChot"></div><div id="adVg" class="sm" style="margin-top:8px;overflow-x:auto"><span class="mu">…</span></div>
   <div class="hint sm">Điều kiện (nến ngày đóng 07:00 giờ Việt Nam): BTC và coin đều có ADX trên 25 với +DI lớn hơn −DI. Giá đặt mua = cận dưới biên độ 70% của ngày tới (trang Vùng giá &amp; mốc), tính tại lúc nến ngày đóng.
    Cách chấm bằng nến 1 giờ: lệnh mua khớp khi giá chạm mức đặt; từ nến giờ sau đó, giá lên lại giá đóng cũ thì tính bán ở đó, không thì bán ở giá đóng cuối ngày; trừ phí 0,2%. Lệnh không khớp thì bỏ.
    Không có cắt lỗ. Phần mềm KHÔNG đặt lệnh, đây là lệnh mô phỏng để chấm. Đủ 100 lần khớp mới kết luận. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <div class="card"><h2>Tất cả coin</h2><div id="adBang" class="sm" style="overflow-x:auto"><span class="mu">…</span></div>
   <div class="hint sm">Số trong ô là ADX. Màu: <span style="color:var(--ok)">xanh = TĂNG</span>, <span style="color:var(--er)">đỏ = GIẢM</span>, không màu = KHÔNG RÕ (ADX từ 25 trở xuống). Bấm tên coin để xem chi tiết ở trên.</div></div>
 </div>
</section>'''

JS = r'''
const adS=(v,d=0)=>v==null?'–':v.toFixed(d).replace('.',','),adPT=(v,d=0)=>v==null?'–':(v>=0?'+':'−')+Math.abs(v*100).toFixed(d).replace('.',',')+'%',adTL=v=>v==null?'–':(v*100).toFixed(0)+'%';
const adTen={'1':'TĂNG','-1':'GIẢM','0':'KHÔNG RÕ'},adXH={'1':'TĂNG','-1':'GIẢM','0':'ĐI NGANG'},adMau={'1':'ok','-1':'er','0':''};
function adG(v){if(v==null)return '–';const s=v>=1000?0:v>=10?2:v>=0.1?4:6;return v.toLocaleString('vi-VN',{minimumFractionDigits:s,maximumFractionDigits:s})}
function adLucF(ms){if(!ms)return '';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function adGT(m){window.tdCho=m;if(typeof di=='function'){di('tu-dien');history.pushState(null,'','#tu-dien')}}
function adMuc(a,d){return a<d.nguong_yeu?'không có xu hướng':a<=d.nguong?'chưa rõ':a<40?'có xu hướng':'rất mạnh'}
let adD=null;
function adVe(){const d=adD,el=$('#adDoThi');if(!d||!d.co){el.innerHTML='';return}
 const k=$('#adKh').value||'1d',x=d.du_lieu[k];if(!x){el.innerHTML='<span class="mu sm">Chưa đủ nến cho khung này.</span>';return}
 const c=x.chuoi,n=c.adx.length,W=720,H1=150,H2=170,L=44,R=8,w=W-L-R,X=i=>L+(n<2?0:i*w/(n-1));
 const gmin=Math.min(...c.gia),gmax=Math.max(...c.gia),Yg=v=>8+(H1-16)*(1-(gmax>gmin?(v-gmin)/(gmax-gmin):.5));
 const top=Math.max(50,Math.ceil(Math.max(...c.adx,...c.pdi,...c.mdi)/10)*10),y0=H1+14,Ya=v=>y0+(H2-8)*(1-v/top);
 const duong=(ds,Y)=>ds.map((v,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)).join('');
 const luoi=[0,25,50,75,100].filter(v=>v<=top).map(v=>`<line x1="${L}" x2="${W-R}" y1="${Ya(v)}" y2="${Ya(v)}" stroke="var(--bd)" stroke-width="1" ${v===25?'stroke-dasharray="5 4" stroke="var(--mu)"':''}/><text x="${L-6}" y="${Ya(v)+4}" text-anchor="end" font-size="11" fill="var(--mu)">${v}</text>`).join('');
 const bw=Math.max(1,w/Math.max(1,n-1)),dai=c.tt.map((t,i)=>`<rect x="${(X(i)-bw/2).toFixed(1)}" y="${y0+H2+2}" width="${(bw+.5).toFixed(1)}" height="7" fill="${t>0?'var(--ok)':t<0?'var(--er)':'var(--bd)'}"/>`).join('');
 el.innerHTML=`<svg viewBox="0 0 ${W} ${y0+H2+14}" style="width:100%;height:auto;display:block" role="img" aria-label="Đồ thị giá, ADX, +DI và −DI">
  <text x="${L-6}" y="${Yg(gmax)+4}" text-anchor="end" font-size="11" fill="var(--mu)">${adG(gmax)}</text><text x="${L-6}" y="${Yg(gmin)+4}" text-anchor="end" font-size="11" fill="var(--mu)">${adG(gmin)}</text>
  <path d="${duong(c.gia,Yg)}" fill="none" stroke="var(--in)" stroke-width="1.6"/>${luoi}
  <path d="${duong(c.pdi,Ya)}" fill="none" stroke="var(--ok)" stroke-width="1.4"/><path d="${duong(c.mdi,Ya)}" fill="none" stroke="var(--er)" stroke-width="1.4"/>
  <path d="${duong(c.adx,Ya)}" fill="none" stroke="var(--fg)" stroke-width="2.4"/>${dai}</svg>`}
async function adTai(){const sel=$('#adCoin');try{const d=await api('/api/mr/adx?lenh=tt&coin='+encodeURIComponent(sel.value||'BTCUSDT'));adD=d;$('#adChot').textContent=d.nhan_dinh||'';
 if(!sel.options.length||sel.options.length!==d.ds_coin.length){sel.innerHTML=d.ds_coin.map(s=>`<option value="${esc(s)}">${esc(s.replace('USDT',''))}</option>`).join('');sel.value=d.coin}
 const kh=$('#adKh');if(!kh.options.length){kh.innerHTML=d.khung.map(k=>`<option value="${k.ma}">${esc(k.ten)}</option>`).join('');kh.value='1d'}
 if(!d.co){$('#adKhung').innerHTML='<span class="mu">Chưa có số liệu ADX cho coin này (tự tính trong lần cập nhật mỗi giờ).</span>';$('#adLuc').textContent='';adVe()}
 else{const x=d.du_lieu,dau=x['1h']||Object.values(x)[0];$('#adLuc').textContent='· '+d.coin.replace('USDT','')+' · giá '+adG(dau.gia)+' · nến đóng gần nhất '+adLucF(dau.luc);
  $('#adKhung').innerHTML='<table><thead><tr><th>Khung</th><th>ADX</th><th>Mức</th><th>'+d.lui+' nến trước</th><th>+DI</th><th>−DI</th><th>Kết luận ADX</th><th>Đã giữ</th><th>Cách 3 tiêu chí</th></tr></thead><tbody>'+
   d.khung.map(k=>{const o=x[k.ma];if(!o)return `<tr><td><b>${esc(k.ten)}</b></td><td colspan="8" class="mu">chưa đủ nến</td></tr>`;
    const ch=o.adx-o.adx_truoc,xu=d.xu_huong[k.ma],lech=xu!=null&&xu!==o.tt;
    return `<tr><td><b>${esc(k.ten)}</b></td><td class="nowrap"><b>${adS(o.adx)}</b> <span style="display:inline-block;vertical-align:middle;width:70px;height:6px;background:var(--bd);border-radius:3px"><span style="display:block;height:6px;border-radius:3px;width:${Math.min(100,o.adx).toFixed(0)}%;background:${o.tt>0?'var(--ok)':o.tt<0?'var(--er)':'var(--mu)'}"></span></span></td>`+
     `<td>${adMuc(o.adx,d)}</td><td class="nowrap">${adS(o.adx_truoc)} <span class="mu">(${Math.abs(ch)<2?'đi ngang':ch>0?'đang mạnh lên':'đang yếu đi'})</span></td>`+
     `<td style="color:var(--ok)">${adS(o.pdi)}</td><td style="color:var(--er)">${adS(o.mdi)}</td><td><span class="pill ${adMau[o.tt]}">${adTen[o.tt]}</span></td><td class="nowrap">${o.tu} nến</td>`+
     `<td>${xu==null?'–':`<span class="pill ${adMau[xu]}">${adXH[xu]}</span>`}${lech?' <span class="mu">lệch</span>':''}</td></tr>`}).join('')+'</tbody></table>';adVe()}
 const s=d.so_sanh;if(!s){$('#adSo').innerHTML='<span class="mu">Chưa có số đo (chạy lavita_so_xu_huong.py).</span>';$('#adSoGC').textContent=''}
 else{const o1=(o,t)=>`<td class="nowrap">${t}</td><td>${o.dat?'<span class="pill ok">có</span>':o.nguoc?'<span class="pill wa">ngược</span>':'không'}</td><td>${adPT(o.theo)}</td><td>${adPT(o.sut_theo==null?null:-o.sut_theo)}</td><td>${adS(o.doi)}</td><td>${adTL(o.hon)}</td>`;
  $('#adSo').innerHTML='<table><thead><tr><th>Khung</th><th>Cách tính</th><th>Dự báo được giá?</th><th>Chỉ giữ khi TĂNG: mỗi năm</th><th>Lần sụt lớn nhất</th><th>Đổi trạng thái / năm</th><th>Coin hơn giữ suốt</th><th>Giữ suốt: mỗi năm / sụt</th></tr></thead><tbody>'+
   d.khung.map(k=>{const o=s.khung[k.ma];if(!o)return '';return `<tr><td rowspan="2"><b>${esc(k.ten)}</b></td>${o1(o.adx,'<b>ADX + DI</b>')}<td rowspan="2" class="nowrap mu">${adPT(o.adx.suot)} / ${adPT(o.adx.sut_suot==null?null:-o.adx.sut_suot)}</td></tr><tr>${o1(o.hien_tai,'3 tiêu chí')}</tr>`}).join('')+'</tbody></table>';
  $('#adSoGC').textContent='Đo trên '+s.so_coin+' coin, từ năm '+s.nam_kiem+' đến nay, số là coin ở giữa, đã trừ phí '+(s.phi*200).toFixed(1).replace('.',',')+'% mỗi vòng mua bán. "Dự báo được giá?" = sau TĂNG giá có đi tốt hơn sau GIẢM một cách đáng tin không. '+
   '"Chỉ giữ khi TĂNG" là phép đo để so hai cách tính, không phải chiến lược đã kiểm chứng đầy đủ: chỉ một giai đoạn, phần lớn coin trong đó giảm giá. Đo lúc '+adLucF(s.tao_luc)+'.'}
 const L=d.luat;if(L){const q=L.qua_khu,pc=v=>v==null?'–':(v*100).toFixed(0)+'%';$('#adLuatChot').textContent=L.chot;
  $('#adLuat').innerHTML='<table><thead><tr><th></th><th>Quá khứ trước 2024</th><th>Quá khứ từ 2024</th><th>Lúc thường (từ 2024)</th><th>Từ khi theo dõi</th></tr></thead><tbody>'+
   `<tr><td><b>Đỉnh nến ngày kế tiếp chạm +1%</b></td><td>${pc(q.cham[0])}</td><td>${pc(q.cham[1])}</td><td class="mu">${pc(q.thuong_cham[1])}</td><td>${L.n?L.cham+' / '+L.n+' lần':'chưa có'}</td></tr>`+
   `<tr><td><b>Đặt sẵn bán +1%: trung bình mỗi lần, sau phí</b></td><td>${adPT(q.lai[0],2)}</td><td>${adPT(q.lai[1],2)}</td><td class="mu">${adPT(q.thuong_lai[1],2)}</td><td>${L.n?adPT(L.lai_tb,2):'chưa có'}</td></tr>`+
   `<tr><td><b>Nến ngày kế tiếp là nến tăng</b></td><td>${pc(q.tang[0])}</td><td>${pc(q.tang[1])}</td><td class="mu">–</td><td>${L.n?L.tang+' / '+L.n+' lần':'chưa có'}</td></tr>`+
   `<tr><td><b>Khi không chạm: giá đóng trung bình</b></td><td>${adPT(q.khong_cham_dong[0],1)}</td><td>${adPT(q.khong_cham_dong[1],1)}</td><td class="mu">–</td><td>–</td></tr>`+
   '</tbody></table>'+`<div style="margin-top:6px">Quá khứ: ${q.so_lan} lần ở ${q.thoi_diem} ngày khác nhau (từ 2024: ${q.thoi_diem_kiem} ngày). `+
   (q.nam_2026?`<b>Riêng năm 2026 yếu hơn:</b> ${q.nam_2026.so_lan} lần trong ${q.nam_2026.so_ngay} ngày, chạm +1% ${pc(q.nam_2026.cham)}, đặt sẵn bán +1% trung bình ${adPT(q.nam_2026.lai,2)} sau phí (hòa vốn); phần lời từ 2024 chủ yếu đến từ năm 2024. `:'')+
   (L.n?`Từ khi theo dõi: ${L.n} lần trong ${L.so_ngay} ngày${L.du?'':' – còn ít, chưa kết luận'}. `:'Từ khi theo dõi: chưa có lần nào được chấm. ')+
   (L.cho.length?'<b>Đang chờ chấm:</b> '+L.cho.map(x=>esc(x.coin.replace('USDT',''))+' (vào '+adG(x.gia)+', '+adLucF(x.luc)+')').join(', ')+'.':'Hiện không có coin nào đang chờ chấm.')+
   (L.kiem_luc?' Lần kiểm gần nhất: nến ngày đóng '+adLucF(L.kiem_luc)+'.':'')+'</div>'}
 const V=d.vg;if(V){const q=V.qua_khu,pc=v=>v==null?'–':(v*100).toFixed(0)+'%';$('#adVgChot').textContent=V.chot;
  $('#adVg').innerHTML='<table><thead><tr><th>Năm (quá khứ)</th>'+Object.keys(q.nam).map(n=>`<th>${n}</th>`).join('')+'<th>Từ khi theo dõi</th></tr></thead><tbody>'+
   '<tr><td><b>Số lần khớp</b></td>'+Object.values(q.nam).map(x=>`<td>${x[0]}</td>`).join('')+`<td>${V.dat?V.khop+' / '+V.dat+' lệnh chờ':'chưa có'}</td></tr>`+
   '<tr><td><b>Tỷ lệ có lời</b></td>'+Object.values(q.nam).map(x=>`<td>${pc(x[1])}</td>`).join('')+`<td>${V.khop?V.thang+' / '+V.khop:'–'}</td></tr>`+
   '<tr><td><b>Trung bình mỗi lần khớp, sau phí</b></td>'+Object.values(q.nam).map(x=>`<td>${adPT(x[2],2)}</td>`).join('')+`<td>${V.khop?adPT(V.lai_tb,2):'–'}</td></tr></tbody></table>`+
   `<div style="margin-top:6px">Quá khứ từ 2024: ${q.so_lan_kiem} lần khớp trong ${q.so_ngay_kiem} ngày, khớp khoảng ${pc(q.khop)} số lệnh chờ; 5% số lần xấu nhất lỗ từ ${adPT(q.te_5,1)}, lần xấu nhất ${adPT(q.te_nhat,1)}, ngày xấu nhất (nhiều coin khớp cùng lúc) trung bình ${adPT(q.ngay_te_nhat,1)}. `+
   (V.khop?`Từ khi theo dõi: ${V.khop} lần khớp trong ${V.so_ngay} ngày${V.du?'':' – còn ít, chưa kết luận'}.`:'Từ khi theo dõi: chưa có lệnh nào khớp.')+'</div>'+
   (V.cho.length?'<table style="margin-top:8px"><thead><tr><th>Lệnh chờ mô phỏng hôm nay</th><th>Giá đóng</th><th>Giá đặt mua</th><th>Cách giá đóng</th><th>Giá bán (giá đóng cũ)</th></tr></thead><tbody>'+
    V.cho.map(x=>`<tr><td><b>${esc(x.coin.replace('USDT',''))}</b></td><td>${adG(x.gia)}</td><td>${adG(x.mua)}</td><td>${adPT(x.mua/x.gia-1,1)}</td><td>${adG(x.ban)}</td></tr>`).join('')+'</tbody></table>'
    :'<div class="mu" style="margin-top:6px">Hôm nay không có lệnh chờ mô phỏng (cần cả BTC và coin báo TĂNG ở nến ngày).</div>')}
 $('#adBang').innerHTML=d.bang.length?'<table><thead><tr><th>Coin</th>'+d.khung.map(k=>`<th>${esc(k.ten)}</th>`).join('')+'</tr></thead><tbody>'+d.bang.map(r=>`<tr><td><a href="#adx" onclick="adChon('${esc(r.coin)}');return false"><b>${esc(r.coin.replace('USDT',''))}</b></a></td>`+
  d.khung.map(k=>{const o=r.khung[k.ma];return o?`<td class="nowrap" title="${adTen[o.tt]}" style="${o.tt>0?'background:var(--okbg);color:var(--ok)':o.tt<0?'background:var(--erbg);color:var(--er)':''}">${adS(o.adx)}</td>`:'<td class="mu">–</td>'}).join('')+'</tr>').join('')+'</tbody></table>':'<span class="mu">Chưa có số liệu.</span>';
 }catch(e){$('#adKhung').innerHTML='<span class="mu">Lỗi tải: '+esc(e.message)+'</span>'}}
function adChon(c){const s=$('#adCoin');s.value=c;adTai();window.scrollTo({top:0,behavior:'smooth'})}
document.addEventListener('change',e=>{if(e.target.id==='adCoin')adTai();if(e.target.id==='adKh')adVe()});
'''

TRANG = dict(
    ma='adx', ten='ADX', thu_tu=31.5, html=HTML, js=JS, khi_mo='adTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M3 20h18"/><path d="M4 16c4 0 5-9 9-9s4 5 7 5"/><path d="M3 11h18" stroke-dasharray="3 3"/></svg>',
    get=dict(tt=tt),
    post={},
)
