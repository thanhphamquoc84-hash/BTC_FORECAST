# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "VUNG GIA & MOC" (F2 + F3, 21/11/2026): voi 1 coin - bien do dao dong va vung gia dong 4 muc (50 / 70 / 80 / 90%) cho 5 khung,
dat canh vung 70% cua mo hinh; cac moc ho tro / khang cu kem khoang cach, xac suat cham theo khung, co nam trong bien do khong; ket qua do "moc co can gia khong".
Loi: lavita_bien_do.py, lavita_moc_gia.py (chi doc reports\moc_gia\hien_tai.json + thong_ke\*.json + bang forecasts). API /api/mr/vung-gia: GET tt[&coin=].
"""
import os, re, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_bien_do as BD     # noqa: E402
import lavita_moc_gia as MG     # noqa: E402
import xu_huong as XH           # noqa: E402


def _mo_hinh(goc, coin):
    """Vung 70% / 90% moi nhat cua mo hinh cho tung khung (bang forecasts). Loi / chua co -> {}."""
    ra = {}
    try:
        c = sqlite3.connect('file:%s?mode=ro' % os.path.join(goc, 'data', 'btc.sqlite').replace(chr(92), '/'), uri=True, timeout=10)
        try:
            for hz, t, p, q05, q15, q50, q85, q95 in c.execute(
                    'SELECT horizon, created_ts, price_now, q05, q15, q50, q85, q95 FROM forecasts WHERE symbol=? AND created_ts='
                    '(SELECT MAX(created_ts) FROM forecasts WHERE symbol=?)', (coin, coin)):
                ra[hz] = dict(luc=t, gia=p, q05=q05, q15=q15, q50=q50, q85=q85, q95=q95)
        finally:
            c.close()
    except Exception:
        pass
    return ra


def tt(q=None):
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    coin = re.sub(r'[^A-Z0-9]', '', str((q or {}).get('coin') or 'BTCUSDT').upper())[:20] or 'BTCUSDT'
    ht = MG.doc_hien_tai(goc) or {}
    tk = BD.doc_thong_ke(goc) or {}
    ds = sorted(ht.get('coin') or {})
    w = XH._G['watchlist']() if XH._G['watchlist'] else []
    ds = [c for c in w if c in ds] + [c for c in ds if c not in w]
    x = (ht.get('coin') or {}).get(coin)
    return dict(co=bool(x), coin=coin, ds_coin=ds, tao_luc=ht.get('tao_luc'), du_lieu=x, mo_hinh=_mo_hinh(goc, coin) if x else {},
                khung=[dict(ma=k, ten=t) for k, t, _ in BD.KHUNG], kiem=tk.get('kiem'), kiem_dong=tk.get('kiem_dong'), kiem_cham=tk.get('kiem_cham'),
                che_do=tk.get('kiem_che_do'), che_do_chua_dc=(tk.get('chua_dc') or {}).get('kiem_che_do'), g=tk.get('g'),
                nam_kiem=tk.get('nam_kiem'), moc_tk=MG.doc_thong_ke(goc), ghi_chu=MG.GHI_CHU)


HTML = r'''<section class="page" id="p-vung-gia">
 <div class="top"><div><h1>Vùng giá & mốc</h1><div class="sub">Giá sẽ dao động trong khoảng nào, mốc hỗ trợ / kháng cự nào ở gần và khả năng chạm tới. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><select id="vgCoin" style="width:auto;display:inline-block"></select>
  <select id="vgMuc" style="width:auto;display:inline-block;margin-left:6px"><option value="50">Mức 50%</option><option value="70" selected>Mức 70%</option><option value="80">Mức 80%</option><option value="90">Mức 90%</option></select></div>
 <div class="wrap">
  <div class="card"><h2>Vùng giá theo khung <span class="mu sm" id="vgLuc" style="font-weight:normal"></span></h2>
   <div id="vgVung" class="sm"><span class="mu">…</span></div>
   <div class="hint sm"><b>Biên độ dao động</b>: giá cao nhất và thấp nhất của CẢ khung nằm trọn trong khoảng đó. <b>Giá đóng (thống kê)</b>: giá ở CUỐI khung, tính từ độ dao động hiện tại.
    <b>Giá đóng (mô hình)</b>: vùng của mô hình học máy đang chạy (chỉ có mức 70% và 90%). Cột "kiểm chứng" là tỷ lệ trúng thật trên dữ liệu chưa dùng để học – nên sát với mức đã chọn.
    Không vùng nào cho biết hướng.</div></div>
  <div class="card"><h2>Hai cách tính: đã điều chỉnh và chưa điều chỉnh</h2><div id="vgCheDo" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Tỷ lệ vùng giá đóng 70% TRÚNG THẬT (kiểm trên dữ liệu chưa dùng để học), chia theo mức dao động hiện tại so với mức thường 30 ngày. Càng gần 70% ở mọi cột càng tốt.
    <b>Chưa điều chỉnh</b>: dùng nguyên mức dao động hiện tại – quá hẹp lúc yên ắng, quá rộng sau cú biến động mạnh. <b>Đã điều chỉnh</b>: kéo mức dao động về phía mức thường (mỗi khung một mức kéo học từ dữ liệu; 0 = không kéo).
    Bảng trên hiện cả hai; rê chuột vào ô xác suất chạm để xem số chưa điều chỉnh.</div></div>
  <div class="card"><h2>Mốc hỗ trợ / kháng cự <span class="mu sm" style="font-weight:normal">– xác suất giá chạm mốc trong từng khung</span></h2>
   <div id="vgMoc" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Ô tô màu: mốc nằm TRONG biên độ dao động của khung đó (theo mức đang chọn). Xác suất chạm không nói giá sẽ dừng hay quay đầu ở mốc.</div></div>
  <div class="card"><h2>Mốc có thật sự cản giá không?</h2><div id="vgDo" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">So tỷ lệ giá chạm mốc thật với tỷ lệ chạm của một mức giá BẤT KỲ ở cùng khoảng cách. Dưới 1 = mốc có cản; khoảng 1 = không khác mức giá bất kỳ; trên 1 = giá hay tìm tới.</div></div>
  <div class="hint sm" id="vgGhiChu"></div>
 </div>
</section>'''

JS = r'''
const vgP=(v,d=1)=>v==null?'–':(v>=0?'+':'−')+Math.abs(v*100).toFixed(d).replace('.',',')+'%',vgT=(v,d=0)=>v==null?'–':(v*100).toFixed(d).replace('.',',')+'%';
function vgG(v){if(v==null)return '–';const s=v>=1000?0:v>=10?2:v>=0.1?4:6;return v.toLocaleString('vi-VN',{minimumFractionDigits:s,maximumFractionDigits:s})}
function vgXs(v){return v==null?'–':v<0.01?'dưới 1%':v>0.99?'trên 99%':vgT(v)}
function vgLucF(ms){if(!ms)return '';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function vgGT(m){window.tdCho=m;if(typeof di=='function'){di('tu-dien');history.pushState(null,'','#tu-dien')}}
async function vgTai(){const sel=$('#vgCoin'),P=$('#vgMuc').value;try{const d=await api('/api/mr/vung-gia?lenh=tt&coin='+encodeURIComponent(sel.value||'BTCUSDT'));
 if(!sel.options.length||sel.options.length!==d.ds_coin.length){sel.innerHTML=d.ds_coin.map(s=>`<option value="${esc(s)}">${esc(s.replace('USDT',''))}</option>`).join('');sel.value=d.coin}
 if(!d.co){$('#vgVung').innerHTML='<span class="mu">Chưa có số liệu cho coin này (tự tính trong lần cập nhật mỗi giờ).</span>';$('#vgMoc').innerHTML='';$('#vgDo').innerHTML='';return}
 const x=d.du_lieu,cd=x.sigma_thuong?x.sigma/x.sigma_thuong:null;$('#vgLuc').textContent='· giá '+vgG(x.gia)+' lúc '+vgLucF(x.luc)+(cd==null?'':' · mức dao động đang '+(cd>=1.3?'CAO':cd<0.7?'THẤP':'bình thường')+' ('+cd.toFixed(1).replace('.',',')+' lần mức thường 30 ngày)');
 const kc=(o,k)=>o&&o[k]&&o[k][P]!=null?(typeof o[k][P]==='object'?o[k][P].trong:o[k][P]):null;
 $('#vgVung').innerHTML='<table><thead><tr><th>Khung tới</th><th>Biên độ dao động '+P+'%</th><th>Kiểm chứng</th><th>Giá đóng '+P+'% (thống kê)</th><th>Kiểm chứng</th><th>Giá đóng (mô hình)</th></tr></thead><tbody>'+
  d.khung.map(k=>{const b=(x.bien_do[k.ma]||{})[P];if(!b)return '';const m=d.mo_hinh[k.ma],mh=m?(P==='90'?[m.q05,m.q95,'90%']:[m.q15,m.q85,'70%']):null;
   const c0=((x.bien_do_chua_dc||{})[k.ma]||{})[P],khac=c0&&Math.abs(c0.tren/b.tren-1)+Math.abs(c0.duoi/b.duoi-1)>0.0005;
   const dc=(a,z,pa,pz)=>khac&&a!=null?`<div class="mu" title="Chưa điều chỉnh theo mức dao động">chưa điều chỉnh: ${vgG(a)} – ${vgG(z)} (${vgP(pa)} / ${vgP(pz)})</div>`:'';
   return `<tr><td><b>${esc(k.ten)}</b></td><td class="nowrap">${vgG(b.duoi)} – ${vgG(b.tren)} <span class="mu">(${vgP(b.pt_duoi)} / ${vgP(b.pt_tren)})</span>${c0?dc(c0.duoi,c0.tren,c0.pt_duoi,c0.pt_tren):''}</td><td>${vgT(kc(d.kiem,k.ma),1)}</td>`+
    `<td class="nowrap">${b.dong_duoi==null?'–':vgG(b.dong_duoi)+' – '+vgG(b.dong_tren)+` <span class="mu">(${vgP(b.pt_dong_duoi)} / ${vgP(b.pt_dong_tren)})</span>`}${c0?dc(c0.dong_duoi,c0.dong_tren,c0.pt_dong_duoi,c0.pt_dong_tren):''}</td><td>${vgT(kc(d.kiem_dong,k.ma),1)}</td>`+
    `<td class="nowrap">${mh?vgG(mh[0])+' – '+vgG(mh[1])+` <span class="mu">(vùng ${mh[2]})</span>`:'<span class="mu">–</span>'}</td></tr>`}).join('')+'</tbody></table>';
 const cdT={yen:'Yên ắng (dưới 0,7 lần)',thuong:'Bình thường',cao:'Cao (1,3–2 lần)',rat_cao:'Rất cao (trên 2 lần)'};
 $('#vgCheDo').innerHTML=d.che_do&&d.che_do_chua_dc?'<table><thead><tr><th>Khung</th>'+Object.values(cdT).map(t=>`<th>${t}</th>`).join('')+'</tr></thead><tbody>'+
  d.khung.map(k=>{const a=d.che_do[k.ma],c=d.che_do_chua_dc[k.ma];if(!a||!c)return '';return `<tr><td><b>${esc(k.ten)}</b><div class="mu">mức kéo ${String(d.g&&d.g[k.ma]!=null?d.g[k.ma]:0).replace('.',',')}</div></td>`+
   Object.keys(cdT).map(t=>`<td class="nowrap"><b>${vgT(a[t]&&a[t].trung,0)}</b> <span class="mu">đã điều chỉnh</span><div class="mu">${vgT(c[t]&&c[t].trung,0)} chưa điều chỉnh</div></td>`).join('')+'</tr>'}).join('')+'</tbody></table>':'<span class="mu">Chưa có số đo.</span>';
 const dong=m=>`<tr><td class="nowrap" style="font-weight:600;color:${m.cach>0?'var(--er)':'var(--ok)'}">${m.cach>0?'Kháng cự':'Hỗ trợ'}</td><td class="nowrap"><b>${vgG(m.gia)}</b></td><td>${esc(m.ten)}</td><td class="nowrap">${vgP(m.cach)}</td>`+
  d.khung.map(k=>{const o=m.khung[k.ma];return `<td class="nowrap" title="${o.xs_chua_dc==null?'':'Chưa điều chỉnh: '+vgXs(o.xs_chua_dc)}" style="${o.trong?'background:color-mix(in srgb,var(--ac) 14%,transparent);font-weight:600':'color:var(--mu)'}">${vgXs(o.xs)}</td>`}).join('')+'</tr>';
 const tren=x.moc.filter(m=>m.cach>0),duoi=x.moc.filter(m=>m.cach<0);
 $('#vgMoc').innerHTML='<table><thead><tr><th></th><th>Giá</th><th style="min-width:160px">Mốc</th><th>Cách</th>'+d.khung.map(k=>`<th>${esc(k.ten)}</th>`).join('')+'</tr></thead><tbody>'+tren.map(dong).join('')+
  `<tr><td colspan="${4+d.khung.length}" style="text-align:center;font-weight:700;background:var(--bd)">Giá hiện tại ${vgG(x.gia)}</td></tr>`+duoi.map(dong).join('')+'</tbody></table>'+
  '<div style="margin-top:6px"><a href="javascript:void 0" onclick="vgGT(\'ho_tro_khang_cu\')">Mốc được xác định thế nào?</a> · <a href="javascript:void 0" onclick="vgGT(\'xs_cham\')">Xác suất chạm tính thế nào?</a> · <a href="javascript:void 0" onclick="vgGT(\'bien_do\')">Biên độ dao động là gì?</a></div>';
 const t=d.moc_tk;$('#vgDo').innerHTML=t&&t.moc?'<table><thead><tr><th>Loại mốc</th><th>Số lần</th><th>Tỷ lệ chạm thật</th><th>Mức giá bất kỳ cùng khoảng cách</th><th>Tỷ số</th><th>Nhận xét</th></tr></thead><tbody>'+
  t.moc.map(m=>`<tr><td>${esc(m.ten)}</td><td>${m.n.toLocaleString('vi-VN')}</td><td>${vgT(m.that,1)}</td><td>${vgT(m.du_bao,1)}</td><td style="font-weight:700">${m.ty_le==null?'–':m.ty_le.toFixed(2).replace('.',',')}</td><td>${m.ty_le==null?'':m.ty_le<0.93?'có cản nhẹ':m.ty_le>1.07?'giá hay tìm tới':'không khác mức giá bất kỳ'}</td></tr>`).join('')+
  `</tbody></table><div class="mu" style="margin-top:4px">Đo trên ${t.nam_kiem}–nay, khung 1 ngày, mốc cách giá 0,3–2,5 lần mức dao động.</div>`:'<span class="mu">Chưa có số đo.</span>';
 $('#vgGhiChu').textContent=d.ghi_chu}
 catch(e){$('#vgVung').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#vgCoin').addEventListener('change',vgTai);$('#vgMuc').addEventListener('change',vgTai);
'''

TRANG = dict(
    ma='vung-gia', ten='Vùng giá & mốc', thu_tu=33.7, html=HTML, js=JS, khi_mo='vgTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M3 6h18M3 18h18"/><path d="M5 14l4-3 3 2 4-4 3 2"/></svg>',
    get=dict(tt=tt),
    post={},
)
