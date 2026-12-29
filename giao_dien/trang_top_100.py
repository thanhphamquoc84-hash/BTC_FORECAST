# -*- coding: utf-8 -*-
r"""BTC_FORECAST - THE "OI 100 COIN" trong trang Nhan dinh coin (30/12/2026): OI + long/short 100 coin, phan mem va Google AI doc song song."""
import sys, threading

import top_100 as T

_TT = dict(chay=False, loi=None)
_KHOA = threading.Lock()


def api_xem(q=None):
    return dict(k=T.doc(), nhom=T.NHOM, chay=_TT['chay'], loi=_TT['loi'])


def _nen():
    try:
        T.xuat(T.lam(ai=True))
    except Exception as e:      # noqa: BLE001
        print('top_100: %s' % e, file=sys.stderr)
        _TT['loi'] = str(e)[:300]
    finally:
        _TT['chay'] = False


def api_chay(d=None):
    with _KHOA:
        if not _TT['chay']:
            _TT.update(chay=True, loi=None)
            threading.Thread(target=_nen, daemon=True).start()
    return dict(chay=True)


HTML = r'''
<section class="page" id="p-top-100">
  <div class="top"><div><h1>OI 100 coin</h1><span class="sub">OI và long/short của 100 hợp đồng khối lượng lớn nhất Binance Futures</span></div><span class="sp"></span>
    <span class="mu sm" id="t1TT"></span><button class="btn pri sm" id="t1Nut" onclick="t1Chay()">Cập nhật</button></div>
  <div class="wrap"><div id="t1Tong"></div>
    <div class="card"><div class="row"><input id="t1Tim" placeholder="Tìm coin" oninput="t1Bang()" style="flex:1;min-width:110px;max-width:220px">
      <select id="t1Xep" onchange="t1Bang()" style="flex:1;min-width:150px;max-width:260px"><option value="kl">Khối lượng lớn nhất</option><option value="oi_24h">OI 24 giờ tăng nhiều</option><option value="-oi_24h">OI 24 giờ giảm nhiều</option>
      <option value="ls">Long đông nhất</option><option value="-ls">Short đông nhất</option><option value="funding">Funding cao nhất</option><option value="-funding">Funding thấp nhất</option></select></div>
      <div class="chips" id="t1Nhom" style="margin:10px 0"></div><div style="overflow-x:auto" id="t1Bang"></div>
      <p class="mu sm">Long/short là tỷ lệ số tài khoản, không phải số tiền. Số liệu tham khảo, không phải khuyến nghị đầu tư.</p></div></div>
</section>
'''

JS = r'''
let t1D=null,t1N='',t1Hen=0;
const t1S=(v,n=2)=>v==null?'–':(+v).toLocaleString('vi-VN',{minimumFractionDigits:n,maximumFractionDigits:n}).replace('-','−');
const t1P=v=>v==null?'–':'<span style="color:var(--'+(v>0?'ok':v<0?'er':'mu')+')">'+(v>0?'+':'')+t1S(v,1)+'%</span>';
const t1U=v=>v==null?'–':v>=1e9?t1S(v/1e9,2)+' tỷ':t1S(v/1e6,1)+' tr';
const t1G=t=>new Date(t).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'});
function t1Ve(d){t1D=d;$('#t1Nut').disabled=d.chay;const k=d.k;
 $('#t1TT').textContent=d.chay?'Đang lấy số liệu, Google AI đọc song song…':d.loi||(k?'Lúc '+t1G(k.luc):'');
 if(!k){$('#t1Tong').innerHTML='<div class="card mu">Chưa có số liệu. Bấm Cập nhật để lấy.</div>';return}
 const t=k.tong,a=k.ai,do_='<span style="color:var(--er)">';
 let h='<div class="card"><h2>Toàn nhóm</h2><p>Tổng OI <b>'+t1U(t.oi_usd)+' USD</b>, 24 giờ '+t1P(t.oi_24h)+'. Long/short trung vị <b>'+t1S(t.ls_giua)+'</b> (24 giờ trước '+t1S(t.ls_giua_24h)+'): '+t.long_dong+' coin long đông hơn, '+t.short_dong+' coin short đông hơn.</p>'
  +(k.thieu.length?'<p class="mu sm">Không lấy được: '+esc(k.thieu.join(', '))+'</p>':'')+'</div><div class="card"><h2>Google AI đọc độc lập</h2>';
 if(k.ai_loi)h+='<p class="mu sm">Lần gần nhất Google AI lỗi: '+esc(k.ai_loi)+'</p>';
 if(a){h+='<p class="mu sm">'+esc(a.nguon)+', số liệu lúc '+t1G(a.luc)+'</p><p>'+esc(a.tom_tat)+'</p><p><b>Trùng nhóm với phần mềm '+a.khop+'/'+a.coin.length+' coin.</b></p><ul style="padding-left:18px">'
  +a.coin.map(c=>'<li style="margin:6px 0"><b>'+esc(c.ten)+'</b>: '+esc(d.nhom[c.nhom])+(c.khop?'':' '+do_+'(phần mềm: '+esc(d.nhom[c.pm])+')</span>')+(c.sai_chieu?' '+do_+'<b>Google AI đọc sai chiều.</b></span>':'')+(c.so_sai.length?' '+do_+'Có số không khớp dữ liệu gốc.</span>':'')+'<br><span class="mu sm">'+esc(c.ly_do)+'</span></li>').join('')+'</ul>'
  +(a.kiem_lai?'<p><b>Claude kiểm lại:</b> '+esc(a.kiem_lai)+'</p>':'<p class="mu sm">Chưa được Claude kiểm lại.</p>')}
 else h+='<p class="mu">Chưa có.</p>';
 $('#t1Tong').innerHTML=h+'</div>';
 $('#t1Nhom').innerHTML=[['','Tất cả',k.coin.length]].concat(Object.keys(d.nhom).map(m=>[m,d.nhom[m],t.nhom[m]])).map(x=>'<button type="button" class="chip'+(x[0]==t1N?' on':'')+'" onclick="t1N=\''+x[0]+'\';t1Ve(t1D)">'+esc(x[1])+' '+x[2]+'</button>').join('');t1Bang()}
function t1Bang(){if(!t1D||!t1D.k)return;const s=$('#t1Tim').value.trim().toUpperCase();let c=$('#t1Xep').value,m=1;if(c[0]=='-'){c=c.slice(1);m=-1}
 const ds=t1D.k.coin.filter(x=>(!t1N||x.nhom==t1N)&&x.ten.includes(s)).sort((a,b)=>a[c]==null?1:b[c]==null?-1:m*(b[c]-a[c]));
 $('#t1Bang').innerHTML='<table style="white-space:nowrap"><thead><tr>'+['Coin','Giá 24h','OI','OI 1h','OI 4h','OI 24h','Long/short','24h trước','Top trader','Funding','Nhóm'].map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'
 +ds.map(x=>'<tr><td><b>'+esc(x.ten)+'</b></td><td>'+[t1P(x.gia_24h),t1U(x.oi_usd),t1P(x.oi_1h),t1P(x.oi_4h),t1P(x.oi_24h),'<b>'+t1S(x.ls)+'</b>',t1S(x.ls_24h),t1S(x.top),t1S(x.funding,4)+'%',esc(t1D.nhom[x.nhom])].join('</td><td>')+'</td></tr>').join('')+'</tbody></table>'+(ds.length?'':'<p class="mu">Không có coin nào khớp.</p>')}
async function t1Mo(){clearTimeout(t1Hen);try{const d=await api('/api/mr/top-100?lenh=xem');t1Ve(d);if(d.chay)t1Hen=setTimeout(t1Mo,4000)}catch(e){toast(e.message,1)}}
async function t1Chay(){try{await api('/api/mr/top-100',{lenh:'chay'});t1Mo()}catch(e){toast(e.message,1)}}
'''

TRANG = dict(ma='top-100', ten='OI 100 coin', thu_tu=14, html=HTML, js=JS, khi_mo='t1Mo()', get={'xem': api_xem}, post={'chay': api_chay}, post_admin=True)
