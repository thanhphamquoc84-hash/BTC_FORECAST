# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "TINH HUONG & DAY / DINH" (E2, 21/11/2026): bang tra tinh huong da kiem chung (lavita_tinh_huong.py, thong_ke\tinh_huong.json)
+ BTC dang cach day / dinh cac khung bao xa va thong ke qua khu (lavita_btc_day_dinh.py). API /api/mr/tinh-huong: GET tt. Chi doc.
Cung noi dung voi bot /tinhhuong va /daydinh.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_tinh_huong as TH      # noqa: E402
import xu_huong as XH               # noqa: E402


def tt(q=None):
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    tk = TH.doc_thong_ke(goc) or {}
    k1 = (tk.get('khung') or {}).get('1h') or {}
    chot = {d['ma']: d for d in (tk.get('chot_loi') or {}).get('tinh_huong', [])}
    ds = []
    for d in k1.get('tinh_huong', []):
        c = chot.get(d['ma'], {})
        x = dict(ma=d['ma'], ten=d['ten'], nhan=d['nhan'], nhan_ten=TH.NHAN[d['nhan']], co='loi_kiem' in d)
        if x['co']:
            x.update(chieu=d['chieu'], giu=TH._tg(d), n=d['n'], dung=d['dung'], dung_nen=d['dung_nen'], loi=d['loi_kiem'], hon=d['hon_nen'],
                     coin='%d/%d' % (d['coin_co_loi'], d['so_coin']), thang='%d/%d' % (d['thang_hon'], d['so_thang']))
        if 'loi_kiem' in c:
            x['chot'] = dict(nhan=c['nhan'], nhan_ten=TH.NHAN[c['nhan']], pa=TH.ten_pa(tuple(c['tam'])), cham=c['cham'], co_loi=c['dung'], co_loi_nen=c['dung_nen'], loi=c['loi_kiem'])
        ds.append(x)
    ngan = []
    for k, ten in (('15m', '15 phút'), ('5m', '5 phút')):
        x = (tk.get('khung') or {}).get(k)
        if x:
            ngan.append(dict(khung=ten, dat=[d['ten'] + ' (giữ %s)' % TH._tg(d) for d in x['tinh_huong'] if d['nhan'] == 'dat'], so=len(x['tinh_huong'])))
    ra = dict(co=bool(ds), lap_luc=tk.get('lap_luc'), nam_kiem=tk.get('nam_kiem'), phi=tk.get('phi'), tinh_huong=ds, khung_ngan=ngan,
              mua_dan=[x for x in tk.get('mua_dan') or [] if x['pa'][2] is None and x['pa'][3] == 24], luc_thuong_chot=(tk.get('chot_loi') or {}).get('luc_thuong') or [],
              ghi_chu=tk.get('ghi_chu') or TH.GHI_CHU, btc=None)
    try:
        import lavita_btc_day_dinh as DD
        ht = DD.hien_tai(DD._doc_dong(os.path.join(goc, 'data', 'btc.sqlite'), DD.MUC[-1][0] + 50))
        ra['btc'] = dict(hien_tai=ht, thong_ke=DD.doc_thong_ke(goc), muc_bao=DD.MUC[DD.MUC_BAO][1], ghi_chu=DD.GHI_CHU)
    except Exception as e:
        ra['btc_loi'] = type(e).__name__
    return ra


HTML = r'''<section class="page" id="p-tinh-huong">
 <div class="top"><div><h1>Tình huống & đáy / đỉnh BTC</h1><div class="sub">Tình huống nào đã qua kiểm chứng, và BTC đang ở đâu so với đáy / đỉnh các khung. Tham khảo, không phải khuyến nghị đầu tư.</div></div></div>
 <div class="wrap">
  <div class="card"><h2>BTC so với đáy / đỉnh các khung <span class="mu sm" id="thBtcLuc" style="font-weight:normal"></span></h2>
   <div id="thBtc" class="sm"><span class="mu">…</span></div>
   <div class="hint sm" id="thBtcGC"></div></div>
  <div class="card"><h2>Tình huống trên nến 1 giờ <span class="mu sm" id="thLuc" style="font-weight:normal"></span></h2>
   <div id="thDS" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Cách đọc: chọn chiều và thời gian giữ trên dữ liệu cũ, rồi chỉ báo kết quả của giai đoạn kiểm. <b>ĐẠT</b> = có lời sau phí, hơn lúc thường rõ, ≥ 60% coin có lời.
    Bấm tên tình huống để mở giải thích trong Từ điển chỉ số (nếu có).</div></div>
  <div class="card"><h2>Cách bỏ vốn khi RSI dưới 20</h2><div id="thMD" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Lời tính trên TOÀN BỘ vốn dự định (phần chưa mua coi như lời 0). Mua dần là cách giảm rủi ro, không phải nguồn lợi nhuận: lúc thường nó vẫn không có lời.</div></div>
  <div class="card"><h2>Vì sao không nhìn tỷ lệ thắng một mình</h2><div id="thLT" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Mua BẤT KỲ LÚC NÀO rồi đặt sẵn giá bán: tỷ lệ có lời rất cao nhưng trung bình vẫn lỗ, vì những lần không chạm mức chốt lỗ sâu hơn nhiều.</div></div>
  <div class="hint sm" id="thGhiChu"></div>
 </div>
</section>'''

JS = r'''
const thP=(v,d=1)=>v==null?'–':(v*100).toFixed(d).replace('.',',')+'%',thD=(v,d=2)=>v==null?'–':(v>=0?'+':'−')+Math.abs(v*100).toFixed(d).replace('.',',')+'%';
const thG=v=>v==null?'–':Math.round(v).toLocaleString('vi-VN'),thMau={dat:'var(--ok)',yeu:'var(--wa)',mat:'var(--mu)',khong:'var(--mu)',it_mau:'var(--mu)'};
const thTdMa={rsi_20:'rsi_20',rsi_80:'rsi_80',rsi_30:'rsi_qua',rsi_70:'rsi_qua',bb_duoi:'bollinger',bb_tren:'bollinger',pha_dinh_20:'pha_20',pha_day_20:'pha_20',kl_lon_do:'kl_lon',kl_lon_xanh:'kl_lon',btc_roi_2:'btc_2pt',btc_tang_2:'btc_2pt'};
function thLucF(ms){if(!ms)return '';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function thGT(m){window.tdCho=m;if(typeof di=='function'){di('tu-dien');history.pushState(null,'','#tu-dien')}}
function thTgio(g){return g<48?g+' giờ':Math.round(g/24)+' ngày'}
async function thTai(){try{const d=await api('/api/mr/tinh-huong?lenh=tt');
 const b=d.btc;if(b&&b.hien_tai){const h=b.hien_tai;$('#thBtcLuc').textContent='· giá đóng nến 1 giờ '+thG(h.gia)+' lúc '+thLucF(h.luc);
   let s='<table><thead><tr><th>Khung</th><th>Đáy</th><th>Đang cao hơn đáy</th><th>Đỉnh</th><th>Đang thấp hơn đỉnh</th></tr></thead><tbody>'+h.muc.map(m=>`<tr><td><b>${esc(m.ten)}</b></td><td>${thG(m.day)}</td><td>${thP(m.cach_day)}</td><td>${thG(m.dinh)}</td><td>${thP(-m.cach_dinh)}</td></tr>`).join('')+'</tbody></table>';
   if(h.su_kien.length)s+=h.su_kien.map(x=>`<div style="margin-top:6px;font-weight:700;color:${x.phia==='day'?'var(--er)':'var(--ok)'}">▶ Nến vừa đóng CHẠM mức ${x.phia==='day'?'thấp nhất':'cao nhất'} ${esc(x.ten)}.</div>`).join('');
   const tk=b.thong_ke;if(tk){const bang=(phia,ten)=>`<div style="margin-top:12px"><b>${ten}</b> <span class="mu">(BTC, ${Math.round(tk.so_nam)} năm, chưa trừ phí)</span><table><thead><tr><th>Khung</th><th>Số lần</th><th>Nhìn tới</th><th>Giá cao hơn</th><th>Lúc thường</th><th>Trung bình</th><th>Lúc thường</th><th>5% lần xấu nhất</th></tr></thead><tbody>`+tk[phia].filter(x=>x.n).map(x=>`<tr><td>${esc(x.ten)}</td><td>${x.n}${x.n<30?' <span class="mu">(ít)</span>':''}</td><td>${thTgio(x.tam)}</td><td>${thP(x.tang,0)}</td><td class="mu">${thP(x.nen_tang,0)}</td><td style="font-weight:600;color:${x.tb>x.nen_tb?'var(--ok)':'var(--er)'}">${thD(x.tb,1)}</td><td class="mu">${thD(x.nen_tb,1)}</td><td>${thD(x.xau_5,1)}</td></tr>`).join('')+'</tbody></table></div>';
    s+=bang('day','Sau khi chạm đáy')+bang('dinh','Sau khi chạm đỉnh')}
   $('#thBtc').innerHTML=s;$('#thBtcGC').textContent='Cảnh báo Telegram tự gửi khi BTC chạm đáy / đỉnh từ mức '+b.muc_bao+' trở lên. '+b.ghi_chu}
  else $('#thBtc').innerHTML='<span class="mu">Chưa có dữ liệu nến 1 giờ của BTC.</span>';
 if(!d.co){$('#thDS').innerHTML='<span class="mu">Chưa có thống kê tình huống.</span>';return}
 $('#thLuc').textContent='· đo '+thLucF(d.lap_luc)+' · kiểm trên '+d.nam_kiem+'–nay · đã trừ phí '+thP(d.phi);
 const ten=x=>thTdMa[x.ma]?`<a href="javascript:void 0" onclick="thGT('${thTdMa[x.ma]}')">${esc(x.ten)}</a>`:esc(x.ten);
 $('#thDS').innerHTML='<table><thead><tr><th style="min-width:170px">Tình huống</th><th>Kết luận</th><th>Lịch sử nghiêng về</th><th>Số lần</th><th>Đúng chiều</th><th>Lúc thường</th><th>TB mỗi lần</th><th>Coin có lời</th><th style="min-width:220px">Đặt sẵn giá bán</th></tr></thead><tbody>'+
  d.tinh_huong.map(x=>`<tr><td>${ten(x)}</td><td class="nowrap" style="font-weight:700;color:${thMau[x.nhan]}">${esc(x.nhan_ten)}</td>`+(x.co?`<td class="nowrap">${x.chieu>0?'▲ tăng':'▼ giảm'} trong ${esc(x.giu)}</td><td>${x.n}</td><td>${thP(x.dung)}</td><td class="mu">${thP(x.dung_nen)}</td><td style="font-weight:600;color:${x.loi>0?'var(--ok)':'var(--er)'}">${thD(x.loi)}</td><td>${x.coin}</td>`:'<td colspan="6" class="mu">ít mẫu</td>')+
   `<td>${x.chot&&(x.chot.nhan==='dat'||x.chot.nhan==='yeu')?`<span style="color:${thMau[x.chot.nhan]};font-weight:600">${esc(x.chot.nhan_ten)}</span>: ${esc(x.chot.pa)} – có lời ${thP(x.chot.co_loi)}, TB ${thD(x.chot.loi)}`:'<span class="mu">–</span>'}</td></tr>`).join('')+'</tbody></table>'+
  d.khung_ngan.map(k=>`<div style="margin-top:6px">Khung ${esc(k.khung)} (${k.so} tình huống): ${k.dat.length?'chỉ ĐẠT: '+esc(k.dat.join('; ')):'không tình huống nào đạt'}.</div>`).join('');
 const md=d.mua_dan,dong=x=>`<tr><td>${x.pa[0]===1?'Mua 1 lần':'Chia 3, mỗi nấc thấp hơn '+Math.round(x.pa[1]*100)+'%'}</td><td>${x.n}</td><td>${thP(x.co_loi)}</td><td style="font-weight:600;color:${x.tb>0?'var(--ok)':'var(--er)'}">${thD(x.tb)}</td><td>${thP(x.von,0)}</td><td>${thD(x.xau_5,1)}</td><td>${thD(x.xau_1,1)}</td></tr>`;
 const bmd=(nh,t)=>{const r=md.filter(x=>x.nhom===nh);return r.length?`<div style="margin-top:8px"><b>${t}</b><table><thead><tr><th>Cách mua (bán sau 24 giờ)</th><th>Số lần</th><th>Có lời</th><th>TB trên vốn dự định</th><th>Vốn đã dùng</th><th>5% lần xấu nhất</th><th>1% lần xấu nhất</th></tr></thead><tbody>`+r.map(dong).join('')+'</tbody></table></div>':''};
 $('#thMD').innerHTML=(bmd('rsi_20','Mua khi RSI(14) nến 1 giờ dưới 20')+bmd('thuong','Để so sánh: mua bất kỳ lúc nào'))||'<span class="mu">Chưa có số đo.</span>';
 $('#thLT').innerHTML=d.luc_thuong_chot.length?'<table><thead><tr><th>Cách thoát (mua bất kỳ lúc nào)</th><th>Chạm mức chốt</th><th>Có lời</th><th>Trung bình mỗi lần</th></tr></thead><tbody>'+d.luc_thuong_chot.map(x=>`<tr><td>${esc(x[0])}</td><td>${thP(x[1])}</td><td>${thP(x[2])}</td><td style="font-weight:600;color:var(--er)">${thD(x[3])}</td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có số đo.</span>';
 $('#thGhiChu').textContent=d.ghi_chu}
 catch(e){$('#thDS').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
'''

TRANG = dict(
    ma='tinh-huong', ten='Tình huống & đáy / đỉnh', thu_tu=33.5, html=HTML, js=JS, khi_mo='thTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M3 17l5-9 4 6 3-4 6 9"/><path d="M3 21h18"/></svg>',
    get=dict(tt=tt),
    post={},
)
