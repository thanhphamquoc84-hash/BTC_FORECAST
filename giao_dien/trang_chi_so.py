# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "CHI SO & XAC SUAT DUNG" (D0, 21/11/2026): moi chi so ky thuat bao tang / giam thi dung bao nhieu %, nhom chi so nao
doan duoc xu huong trong tung giai doan. Loi: lavita_chi_so.py (pandas, chay bang .venv). Trang chi DOC reports\chi_so\*.json; nut "Do lai" chay nen.
API /api/mr/chi-so: GET tt (coin, khung, tam) · POST chay.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import xu_huong as XH       # noqa: E402
import lavita_chi_so as CS  # noqa: E402  (phan doc ket qua chi dung thu vien chuan)

TAM = ('N1', 'Ne')


def tt(q=None):
    q = q or {}
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    th = CS.doc_tong_hop(goc)
    if not th or not th.get('coin'):
        return dict(co=False)
    uni = XH._universe()
    w = list(XH._G['watchlist']() if XH._G['watchlist'] else [])
    ds = [dict(coin=c['coin'], ten=uni.get(c['coin'], {}).get('name', ''), hang=uni.get(c['coin'], {}).get('rank'), co_gia_tri=c['co_gia_tri'],
               theo_doi=c['coin'] in w) for c in th['coin']]
    ds.sort(key=lambda x: (not x['theo_doi'], x['coin'] != 'BTCUSDT', x['hang'] or 999))
    coin = (q.get('coin') or '').upper()
    if coin not in {x['coin'] for x in ds}:
        coin = ds[0]['coin']
    key = q.get('khung') if q.get('khung') in CS.KHUNG else '1d'
    tam = q.get('tam') if q.get('tam') in TAM else 'N1'
    d = CS.doc_coin(goc, coin) or {}
    ht_all = CS.doc_hien_tai(goc) or {}
    ht = (ht_all.get('coin') or {}).get(coin) or {}
    t = ((d.get('khung') or {}).get(key) or {}).get(tam)
    ra = dict(co=True, ds_coin=ds, coin=coin, khung=key, tam=tam, khung_ds=[dict(ma=k, ten=CS.KHUNG_TEN[k], co=k in (d.get('khung') or {})) for k in CS.KHUNG],
              tao_luc=th['tao_luc'], dang_chay=th.get('dang_chay'), dem=th['dem'], so_phep_thu=th['so_phep_thu'], tham_so=th['tham_so'], ghi_chu=th['ghi_chu'],
              nhan=CS.NHAN, nhom_ten=CS.NHOM_TEN, giai_doan=[dict(ma='tat_ca', ten='Cả giai đoạn')] + [dict(ma=g, ten=CS.CHE_DO_TEN.get(g, g)) for g in th['giai_doan']],
              hien_tai_luc=(ht.get(key) or {}).get('luc'), nhan_dinh_chung=th.get('nhan_dinh') if tam == 'N1' else CS.nhan_dinh_chung(th, tam))
    if not t:
        ra.update(co_khung=False)
        return ra
    sig = (ht.get(key) or {}).get('cs') or {}
    bang = []
    for ma, nhm, ten, mt, mg in CS.CHI_SO:
        x = t['cs'].get(ma)
        if not x or not x.get('n'):
            continue
        bang.append(dict(ma=ma, nhom=nhm, ten=ten, bao_tang=mt, bao_giam=mg, nhan=CS.nhan(x, th['nguong_p']), n=x['n'], nt=x['nt'], ng=x['ng'], dung=x['dung'], kv=x['kv'],
                         hon=x['hon'], lo=x['lo'], hi=x['hi'], dt=x['dt'], dg=x['dg'], lt=x['lt'], lg=x['lg'], nua=x['nua'], dang=sig.get(ma, 0), gd=x.get('gd') or {}))
    chung = ((th.get('bang') or {}).get(key) or {}).get(tam) or {}
    ra.update(co_khung=True, N=t['N'], n_mau=t['n_mau'], nen_tang=t['nen_tang'], nen_giam=t['nen_giam'], tu=(d['khung'][key]).get('tu'), den=(d['khung'][key]).get('den'),
              bang=bang, nhom=t['nhom'], nhan_dinh=CS.nhan_dinh_coin(d, key, tam, th['nguong_p'], ht),
              chung=[dict(ma=ma, ten=CS.CS[ma]['ten'], nhom=CS.CS[ma]['nhom'], **chung[ma]) for ma, *_ in CS.CHI_SO if ma in chung],
              nhom_chung=((th.get('nhom_gd') or {}).get(key) or {}).get(tam) or {})
    return ra


def theo_doi(q=None):
    """D1: so theo doi tin hieu ve sau (data\\tin_hieu_theo_doi.json)."""
    import lavita_theo_doi as TD
    XH._gan_mac_dinh()
    return TD.tom_tat(XH._G['goc'])


def chay(d=None):
    XH._gan_mac_dinh()
    if not XH._G['bat_dau']:
        raise RuntimeError('Chưa gắn trình chạy việc nền')
    if XH._G['can_venv']:
        XH._G['can_venv']()
    return XH._G['bat_dau']('Chỉ số: đo xác suất đúng top 50 (vài phút)', [[XH._G['py'](), 'lavita_chi_so.py']])


HTML = r'''<section class="page" id="p-chi-so">
 <div class="top"><div><h1>Chỉ số &amp; xác suất đúng</h1><div class="sub">Mỗi chỉ số báo tăng / giảm thì quá khứ đúng bao nhiêu %, so với đoán mò. Kết quả quá khứ, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><button class="btn sm" id="csChay">Đo lại</button></div>
 <div class="wrap">
  <div class="card"><div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
    <label class="sm">Coin <select id="csCoin"></select></label>
    <label class="sm">Khung <select id="csKhung"></select></label>
    <label class="sm">Tầm <select id="csTam"><option value="N1">1 nến tới</option><option value="Ne">dài hơn</option></select></label>
    <span class="mu sm" id="csLuc"></span></div></div>
  <div class="card"><h2>Nhận định <span class="mu sm" id="csNen" style="font-weight:normal"></span></h2><div class="sm" id="csNd"><span class="mu">…</span></div></div>
  <div class="card"><h2>Từng chỉ số</h2><div id="csBang" class="sm" style="overflow-x:auto"></div>
   <div class="hint sm" id="csCach"></div></div>
  <div class="card"><h2>Nhóm chỉ số theo giai đoạn <span class="mu sm" style="font-weight:normal">· điểm % hơn (+) / kém (−) đoán mò, trung bình các chỉ số trong nhóm</span></h2>
   <div id="csNhom" class="sm" style="overflow-x:auto"></div>
   <div class="hint sm">Ô đậm: khác đoán mò rõ ràng (z trung bình của nhóm ≥ 2). Ô nhạt: chênh lệch có thể chỉ do may rủi. Ô trống: quá ít lần báo trong giai đoạn đó.
    "BTC tăng mạnh / giảm mạnh" = lợi nhuận 90 ngày của BTC lúc đó trên +20% / dưới −20%.</div></div>
  <div class="card"><h2>Toàn thị trường <span class="mu sm" id="csDem" style="font-weight:normal"></span></h2>
   <div class="sm" id="csChungNd"></div><div id="csChung" class="sm" style="overflow-x:auto;margin-top:8px"></div>
   <div id="csNhomChung" class="sm" style="overflow-x:auto;margin-top:8px"></div></div>
  <div class="card"><h2>Theo dõi về sau <span class="mu sm" id="csTdLuc" style="font-weight:normal"></span></h2>
   <div class="sm" id="csTd"><span class="mu">…</span></div></div>
 </div>
</section>'''

JS = r'''
const csP=(v,d=1)=>v==null?'–':(v*100).toFixed(d).replace('.',','),csD=(v,d=1)=>v==null?'–':(v>=0?'+':'−')+Math.abs(v*100).toFixed(d).replace('.',',');
const csMau={co_gia_tri:'var(--ok)',nguoc:'var(--er)',chua_du:'var(--wa)',khong:'var(--mu)',it_mau:'var(--mu)'};
function csLucF(ms){if(!ms)return '–';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function csNg(ms){const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getDate())+'/'+p(d.getMonth()+1)+'/'+d.getFullYear()}
function csO(v,ro){if(!v)return '<td class="mu" style="text-align:center">·</td>';const h=v[1],c=h>0?'var(--ok)':'var(--er)';
 return `<td style="text-align:right;color:${ro?c:'var(--mu)'};font-weight:${ro?700:400}" class="nowrap">${csD(h)}</td>`}
let csDangTai=false;
async function csTai(){if(csDangTai)return;csDangTai=true;try{
 const c=$('#csCoin').value||'',k=$('#csKhung').value||'',t=$('#csTam').value||'N1';
 const d=await api('/api/mr/chi-so?lenh=tt&coin='+encodeURIComponent(c)+'&khung='+encodeURIComponent(k)+'&tam='+t);
 if(!d.co){$('#csNd').innerHTML='<span class="mu">Chưa có kết quả. Bấm "Đo lại" (vài phút, chạy nền, không gọi mạng).</span>';['#csBang','#csNhom','#csChung','#csNhomChung','#csChungNd'].forEach(i=>$(i).innerHTML='');return}
 $('#csCoin').innerHTML=d.ds_coin.map(x=>`<option value="${esc(x.coin)}"${x.coin===d.coin?' selected':''}>${x.theo_doi?'★ ':''}${esc(x.coin.replace('USDT',''))}${x.co_gia_tri?' ('+x.co_gia_tri+')':''}</option>`).join('');
 $('#csKhung').innerHTML=d.khung_ds.map(x=>`<option value="${x.ma}"${x.ma===d.khung?' selected':''}${x.co?'':' disabled'}>${esc(x.ten)}</option>`).join('');
 $('#csTam').value=d.tam;
 $('#csLuc').textContent='đo lúc '+csLucF(d.tao_luc)+(d.dang_chay?' · ĐANG ĐO '+d.dang_chay:'')+(d.hien_tai_luc?' · tín hiệu tính tới nến đóng '+csLucF(d.hien_tai_luc):'');
 $('#csDem').textContent='· '+d.ds_coin.length+' coin, '+d.so_phep_thu+' phép thử · có giá trị '+d.dem.co_gia_tri+' · ngược '+d.dem.nguoc+' · chưa đủ bằng chứng '+d.dem.chua_du+' · không hơn may rủi '+d.dem.khong;
 $('#csChungNd').innerHTML=(d.nhan_dinh_chung||[]).filter(x=>x.khung===d.khung).map(x=>'<b>Khung '+esc(x.ten)+' – mọi coin:</b><ul style="margin:4px 0 4px 18px;padding:0">'+x.cau.map(c=>'<li>'+esc(c)+'</li>').join('')+'</ul>').join('')||'<span class="mu">Chưa có nhận định chung cho khung này.</span>';
 if(!d.co_khung){$('#csNd').innerHTML='<span class="mu">Coin này chưa đủ lịch sử cho khung / tầm đã chọn.</span>';['#csBang','#csNhom','#csChung','#csNhomChung'].forEach(i=>$(i).innerHTML='');return}
 $('#csNen').textContent='· '+csNg(d.tu)+' – '+csNg(d.den)+' · '+d.n_mau+' mẫu · tầm '+d.N+' nến';
 $('#csNd').innerHTML='<ul style="margin:4px 0 4px 18px;padding:0">'+d.nhan_dinh.map(c=>'<li>'+esc(c)+'</li>').join('')+'</ul>';
 let nh='';$('#csBang').innerHTML='<table><thead><tr><th>Chỉ số</th><th>Nhãn</th><th>Đang báo</th><th>Số lần báo</th><th>Đúng (khoảng 95%)</th><th>Đoán mò</th><th>Hơn / kém</th><th>Báo tăng → giá tăng</th><th>Báo giảm → giá giảm</th></tr></thead><tbody>'+d.bang.map(x=>{
  const dau=x.nhom!==nh?`<tr><td colspan="9" style="background:var(--bg2,transparent);font-weight:600;padding-top:8px">${esc(d.nhom_ten[x.nhom])}</td></tr>`:'';nh=x.nhom;
  const ro=x.nhan==='co_gia_tri'||x.nhan==='nguoc';
  return dau+`<tr title="Báo tăng khi: ${esc(x.bao_tang)} · báo giảm khi: ${esc(x.bao_giam)} · nửa đầu ${csD(x.nua[0])}, nửa sau ${csD(x.nua[1])}"><td><a href="javascript:void 0" title="Xem giải thích trong Từ điển chỉ số" onclick="csGT('${x.ma}')">${esc(x.ten)}</a></td><td style="color:${csMau[x.nhan]};font-weight:600" class="nowrap">${esc(d.nhan[x.nhan])}</td><td class="nowrap" style="font-weight:600;color:${x.dang>0?'var(--ok)':x.dang<0?'var(--er)':'var(--mu)'}">${x.dang>0?'▲ tăng':x.dang<0?'▼ giảm':'–'}</td><td>${x.n}</td><td class="nowrap">${csP(x.dung)}% (${csP(x.lo)}–${csP(x.hi)})</td><td>${csP(x.kv)}%</td><td style="color:${ro?(x.hon>0?'var(--ok)':'var(--er)'):'var(--mu)'};font-weight:${ro?700:400}" class="nowrap">${csD(x.hon)}</td><td class="nowrap">${x.nt?csP(x.dt)+'% / '+x.nt+' lần':'–'}</td><td class="nowrap">${x.ng?csP(x.dg)+'% / '+x.ng+' lần':'–'}</td></tr>`}).join('')+'</tbody></table>';
 const p=d.tham_so;$('#csCach').innerHTML=`<b>Cách đọc.</b> "Đúng" = báo tăng rồi giá tăng, hoặc báo giảm rồi giá giảm, sau ${d.N} nến (giá đóng nến). "Đoán mò" = tỷ lệ đúng nếu báo cùng số lần nhưng không biết gì (nền: giá tăng ${csP(d.nen_tang)}% số lần, giảm ${csP(d.nen_giam)}%). <b>CÓ GIÁ TRỊ</b>: ≥ ${p.mau_toi_thieu} lần báo, hơn đoán mò có ý nghĩa sau khi hiệu chỉnh vì thử rất nhiều chỉ số × coin × khung (tỷ lệ phát hiện sai ${csP(p.fdr,0)}%), và cả hai nửa lịch sử đều hơn. <b>NGƯỢC</b>: có ý nghĩa nhưng ngược chiều (báo tăng thì sau đó giá hay giảm). Chưa tính phí giao dịch; chênh vài điểm % có thể không đủ bù phí. Rê chuột vào dòng để xem điều kiện báo. ${esc(d.ghi_chu)}`;
 const gds=d.giai_doan,hang=(nhom,chung)=>Object.keys(d.nhom_ten).filter(n=>nhom[n]).map(n=>`<tr><td class="nowrap"><b>${esc(d.nhom_ten[n])}</b></td>`+gds.map(g=>{const v=nhom[n][g.ma];if(!v)return csO(null);
   return chung?csO([0,v[2]],v[0]>=5&&(v[2]>0?v[1]/v[0]>=2/3:(v[0]-v[1])/v[0]>=2/3)).replace('</td>',` <span class="mu" style="font-weight:400">${v[2]>0?v[1]:v[0]-v[1]}/${v[0]}</span></td>`):csO(v,Math.abs(v[2])>=2)}).join('')+'</tr>').join('');
 const dau='<table><thead><tr><th>Nhóm</th>'+gds.map(g=>'<th class="nowrap">'+esc(g.ten)+'</th>').join('')+'</tr></thead><tbody>';
 $('#csNhom').innerHTML=dau+hang(d.nhom,false)+'</tbody></table>';
 $('#csChung').innerHTML='<table><thead><tr><th>Chỉ số (mọi coin)</th><th>Số coin đủ mẫu</th><th>Có giá trị</th><th>Ngược</th><th>Đúng (trung vị)</th><th>Hơn / kém (trung vị)</th></tr></thead><tbody>'+d.chung.map(x=>`<tr><td>${esc(x.ten)} <span class="mu">· ${esc(d.nhom_ten[x.nhom])}</span></td><td>${x.so_coin}</td><td style="color:${x.co_gia_tri?'var(--ok)':'var(--mu)'};font-weight:600">${x.co_gia_tri}</td><td style="color:${x.nguoc?'var(--er)':'var(--mu)'};font-weight:600">${x.nguoc}</td><td>${csP(x.dung)}%</td><td style="color:${x.hon>0?'var(--ok)':'var(--er)'}">${csD(x.hon)}</td></tr>`).join('')+'</tbody></table>';
 $('#csNhomChung').innerHTML='<div class="mu" style="margin:6px 0">Nhóm × giai đoạn, mọi coin: trung vị điểm % và số coin cùng chiều / số coin có số liệu. Ô đậm: ≥ 2/3 số coin cùng chiều.</div>'+dau+hang(d.nhom_chung,true)+'</tbody></table>';
 }catch(e){$('#csNd').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}finally{csDangTai=false}}
function csGT(m){window.tdCho=m;if(typeof di=='function'){di('tu-dien');history.pushState(null,'','#tu-dien')}}
async function csTdTai(){try{const t=await api('/api/mr/chi-so?lenh=theo_doi');
 if(!t.co){$('#csTd').innerHTML='<span class="mu">Chưa bắt đầu. Sổ theo dõi tự chạy trong lần cập nhật mỗi giờ: ghi tín hiệu lúc nó xuất hiện, đến hạn tự chấm đúng / sai.</span>';return}
 $('#csTdLuc').textContent='· từ '+csNg(t.bat_dau)+' · cập nhật '+csLucF(t.cap_nhat)+' · đang chờ chấm '+t.cho_cs+' tín hiệu chỉ số, '+t.cho_cl.length+' lệnh mô phỏng';
 const tn={co_gia_tri:'Chỉ số CÓ GIÁ TRỊ',nguoc:'Chỉ số hay NGƯỢC (đọc ngược lại)'};
 let h=t.cs.length?'<table><thead><tr><th>Loại</th><th>Coin</th><th>Khung</th><th>Số nến có tín hiệu đã chấm</th><th>Đúng (khoảng 95%)</th><th></th></tr></thead><tbody>'+t.cs.map(x=>`<tr${x.coin==='tat_ca'?' style="font-weight:600"':''}><td>${esc(tn[x.nhan]||x.nhan)}</td><td>${x.coin==='tat_ca'?'mọi coin':esc(x.coin.replace('USDT',''))}</td><td>${x.khung==='tat_ca'?'mọi khung':esc(x.khung)}</td><td>${x.n}</td><td class="nowrap">${csP(x.ty_le)}% (${csP(x.lo)}–${csP(x.hi)})</td><td class="mu">${x.du?'':'còn ít, chưa kết luận'}</td></tr>`).join('')+'</tbody></table>':'<div class="mu">Chỉ số: chưa có tín hiệu nào đến hạn chấm.</div>';
 h+=t.cl.length?'<table style="margin-top:8px"><thead><tr><th>Chiến lược</th><th>Nhãn kiểm thử</th><th>Lệnh mô phỏng đã đóng</th><th>Thắng</th><th>Lãi TB mỗi lệnh</th></tr></thead><tbody>'+t.cl.map(x=>`<tr><td>${esc(x.coin.replace('USDT',''))}</td><td>${x.nhan==='dat'?'ĐẠT':'chưa đủ bằng chứng'}</td><td>${x.n}</td><td>${x.thang}</td><td>${csD(x.lai_tb,2)}%</td></tr>`).join('')+'</tbody></table>':'<div class="mu" style="margin-top:6px">Chiến lược: chưa có lệnh mô phỏng nào đóng.</div>';
 h+=(t.th||[]).length?'<table style="margin-top:8px"><thead><tr><th>Tình huống (nến 1 giờ)</th><th>Số lần đã chấm</th><th>Giữ 24 giờ: có lời</th><th>Lãi TB</th><th>Đặt sẵn bán +3%: có lời</th><th>Lãi TB</th></tr></thead><tbody>'+t.th.map(x=>`<tr><td>${esc(x.ten)}</td><td>${x.n}</td><td>${x.thang_giu}</td><td>${csD(x.lai_giu,2)}%</td><td>${x.thang_chot} (${x.cham} lần chạm)</td><td>${csD(x.lai_chot,2)}%</td></tr>`).join('')+'</tbody></table>':'<div class="mu" style="margin-top:6px">Tình huống RSI cực đoan (dưới 20 / trên 80): chưa có lần nào đủ 24 giờ để chấm.</div>';
 if((t.cho_th||[]).length)h+='<div style="margin-top:6px">Tình huống đang chờ chấm: '+t.cho_th.map(x=>esc(x.coin.replace('USDT',''))+' (RSI '+(x.rsi==null?'?':Math.round(x.rsi))+', từ '+csLucF(x.luc)+')').join('; ')+'</div>';
 if(t.cho_cl.length)h+='<div style="margin-top:6px">Đang theo dõi lệnh mô phỏng: '+t.cho_cl.map(x=>esc(x.coin.replace('USDT',''))+' ('+esc(x.ten)+', từ '+csLucF(x.luc)+')').join('; ')+'</div>';
 $('#csTd').innerHTML=h+'<div class="hint sm">Khác với các bảng trên (đo trên quá khứ): đây là tín hiệu ghi lại TRƯỚC khi biết kết quả, nên cho biết chỉ số / quy tắc còn đúng ở hiện tại hay không. Mỗi nến tính 1 lần theo đa số các chỉ số cùng loại đang báo (chúng hay báo cùng nhau). Cần ≥ '+t.mau_ket_luan+' nến mới nên kết luận.'+esc(t.ghi_chu)+'</div>'}
 catch(e){$('#csTd').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
['#csCoin','#csKhung','#csTam'].forEach(i=>$(i).onchange=csTai);
$('#csChay').onclick=()=>hoi('Đo lại xác suất đúng của các chỉ số?','Chạy nền vài phút trên dữ liệu đã tải (không gọi mạng). Kết quả cũ được thay.',async()=>{try{const r=await api('/api/mr/chi-so',{lenh:'chay'});toast(r.thong_bao||'Đã bắt đầu');setTimeout(csTai,30000)}catch(e){toast(e.message,1)}});
'''

TRANG = dict(
    ma='chi-so', ten='Chỉ số & xác suất đúng', thu_tu=33, html=HTML, js=JS, khi_mo='csTai();csTdTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/></svg>',
    get=dict(tt=tt, theo_doi=theo_doi),
    post=dict(chay=chay),
)
