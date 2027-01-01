# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "BAO CAO GIO & NGAY" (01/01/2027): lap / xem bao cao gio, bao cao ngay (bao_cao_dinh_ky.py),
bang cham diem cac loai bao cao va cac quy tac da thu (lavita_rut_chien_luoc.py).
"""
import threading, time

import bao_cao_dinh_ky as K
import so_bai_hoc as BH

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4"/><path d="M12 12v3l2 1"/>'
_KHOA = threading.Lock()
_VIEC = dict(dang=False, buoc='', loi='', kq=None, bat_dau=0)


def _chay(loai, ai):
    try:
        _VIEC['kq'] = K.lap(loai, ai, lambda s: _VIEC.update(buoc=s))
    except Exception as e:      # noqa: BLE001 - bao loi ra giao dien
        _VIEC['loi'] = 'Lập báo cáo lỗi: %s' % e
    finally:
        _VIEC['dang'] = False


def api_lap(d):
    d = d or {}
    if d.get('loai') not in K.TEN:
        raise ValueError('Loại báo cáo không hợp lệ')
    with _KHOA:
        if _VIEC['dang']:
            raise RuntimeError('Đang lập một báo cáo khác – đợi xong rồi bấm lại.')
        _VIEC.update(dang=True, buoc='Bắt đầu', loi='', kq=None, bat_dau=time.time())
    threading.Thread(target=_chay, args=(d['loai'], bool(d.get('ai'))), daemon=True).start()
    return dict(ok=True)


def api_trang_thai(q=None):
    return dict(_VIEC, giay=int(time.time() - _VIEC['bat_dau']) if _VIEC['dang'] else 0)


def api_xem(q):
    ma = q.get('ma')
    return {'_tep': (K.doc(ma), 'text/html; charset=utf-8', '%s.html' % ma)}


def api_danh_gia(q=None):
    return dict(K.danh_gia(), cl=K.chien_luoc(), bh=BH.xem())


HTML = r'''
<section class="page" id="p-bao-cao-dinh-ky">
  <div class="top"><div><h1>Báo cáo giờ &amp; ngày</h1><span class="sub">BTC và thị trường, tự chấm đúng sai khi đến hạn</span></div></div>
  <div class="wrap nh-wrap">
    <div class="card">
      <div class="row" style="gap:12px;flex-wrap:wrap;align-items:center">
        <button class="btn pri" id="dkGio" onclick="dkLap('gio')">Lập báo cáo giờ</button>
        <button class="btn pri" id="dkNgay" onclick="dkLap('ngay')">Lập báo cáo ngày</button>
        <label class="sm" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="dkAi" checked> Báo cáo ngày kèm Google AI</label>
      </div>
      <div class="mu sm" id="dkTT" role="status" style="margin-top:10px">Phần mềm tự lập báo cáo giờ mỗi giờ và báo cáo ngày sau 07:00.</div>
    </div>
    <div class="card"><h3>Báo cáo đã lập</h3><div id="dkDs"><div class="empty">Đang tải danh sách…</div></div></div>
    <div class="card"><h3>Loại báo cáo nào đáng tin</h3><div class="mu sm">So điều từng loại đã nói với giá thật sau đó.</div><div id="dkDg"><div class="empty">Đang chấm…</div></div></div>
    <div class="card"><h3>Các quy tắc đã thử</h3><div id="dkCl"><div class="empty">Đang tải…</div></div></div>
    <div class="card"><h3>Sổ bài học</h3><div class="mu sm">Nhận xét mới chỉ là giả thuyết. Đủ 30 lần kiểm và hơn mốc mới thành quy tắc.</div><div id="dkBh"><div class="empty">Đang tải…</div></div></div>
    <div class="mu sm">Số liệu tham khảo, không phải khuyến nghị đầu tư.</div>
  </div>
</section>
'''

JS = r'''
const dkT=t=>new Date(t).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'});
const DK_MUC={tot:['Dùng được','var(--ok)'],kem:['Chưa hơn mốc','var(--er)'],it:['Ít mẫu','inherit']},DK_KET={loc:['Dùng để lọc rủi ro','var(--ok)'],dat:['Đạt cả hai giai đoạn','var(--ok)'],khong:['Không đạt','var(--er)']};
const dkDong=(ten,n,phu)=>`<div class="nh-row" style="cursor:default;display:block"><div style="display:flex;gap:10px;justify-content:space-between;align-items:baseline"><b style="min-width:0">${esc(ten)}</b><span class="sm" style="flex:none;font-weight:600;color:${n[1]}">${n[0]}</span></div>${phu.map(x=>'<div class="mu sm">'+esc(x)+'</div>').join('')}</div>`;
async function dkDsTai(){
 try{const d=await api('/api/mr/bao-cao-dinh-ky?lenh=ds');
  $('#dkDs').innerHTML=d.ds.length?d.ds.map(x=>`<div class="nh-row" style="cursor:default;flex-wrap:wrap;gap:8px"><div style="min-width:0;flex:1 1 220px"><b>${x.loai=='ngay'?'Báo cáo ngày':'Báo cáo giờ'} ${dkT(x.luc)}</b>
   <div class="mu sm">${esc(x.ket)}</div><div class="mu sm">${x.den?'Đã chấm '+x.den+' vùng giá, '+x.trung+' lần trong vùng 70%':'Chưa đến hạn chấm'}</div>
   ${x.thieu?'<div class="sm" style="color:var(--er)">Thiếu '+x.thieu+' phần số liệu</div>':''}${x.ai_loi?'<div class="sm" style="color:var(--er)">'+esc(x.ai_loi)+'</div>':''}</div>
   <div class="row" style="gap:6px;flex:none"><button class="btn sm" onclick="dkXem('${esc(x.ma)}')">Xem</button><button class="btn sm" onclick="dkXem('${esc(x.ma)}',1)">Tải về</button></div></div>`).join('')
   :'<div class="empty"><b>Chưa có báo cáo nào</b>Bấm Lập báo cáo giờ để có bản đầu tiên.</div>'}
 catch(e){$('#dkDs').innerHTML='<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>'}}
async function dkDgTai(){
 try{const d=await api('/api/mr/bao-cao-dinh-ky?lenh=danh_gia'),c=d.cl;
  $('#dkDg').innerHTML=d.ds.map(x=>dkDong(x.ten,DK_MUC[x.muc],[x.do+(x.n?', '+x.n+' lần':'')+': '+x.kq,x.nx])).join('');
  $('#dkCl').innerHTML=c?'<div class="mu sm">Thử trên nến 1 giờ của '+c.so_coin+' coin, '+c.tu.split('-').reverse().join('/')+' đến '+c.den.split('-').reverse().join('/')+', đã trừ phí 0,1% mỗi chiều. Chỉ tính đạt khi đúng ở cả hai giai đoạn.</div>'+c.ds.map(x=>dkDong(x.ten,DK_KET[x.ket],['Lấy từ: '+x.tu,...x.dong])).join('')
   :'<div class="empty">Chưa chạy bản thử quy tắc trên máy này.</div>';
  $('#dkBh').innerHTML=d.bh.bai.map(x=>dkDong(x.chu,[esc(x.ten_bac),x.bac=='quy_tac'?'var(--ok)':x.bac=='bac_bo'?'var(--er)':'inherit'],['Từ: '+x.nguon+(x.n?' · đã kiểm '+x.n+' lần':''),...(x.ly_do?[x.ly_do]:[])])).join('')
   +(d.bh.doi.length?'<h4>Đổi hạng gần đây</h4>'+d.bh.doi.map(x=>'<div class="mu sm">'+dkT(x.luc)+': '+esc(x.chu)+'</div>').join(''):'')||'<div class="empty">Chưa có bài học nào.</div>'}
 catch(e){for(const i of ['#dkDg','#dkCl','#dkBh'])$(i).innerHTML='<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>'}}
async function dkXem(ma,tai){const u='/api/mr/bao-cao-dinh-ky?lenh=xem&ma='+encodeURIComponent(ma),w=tai?null:window.open('','_blank');
 try{if(tai)return await taiTep(u,ma+'.html');
  const r=await fetch(u,{headers:{'X-Lavita':'1'}});if(!r.ok)throw new Error((await r.json()).loi||'Lỗi '+r.status);
  const b=URL.createObjectURL(await r.blob());if(w)w.location=b;else location.href=b;setTimeout(()=>URL.revokeObjectURL(b),60000)}
 catch(e){if(w)w.close();toast(e.message,1)}}
let _dkHen=null,_dkCho=false;
const dkKhoa=v=>{$('#dkGio').disabled=v;$('#dkNgay').disabled=v};
async function dkLap(loai){dkKhoa(true);
 try{await api('/api/mr/bao-cao-dinh-ky',{lenh:'lap',loai:loai,ai:$('#dkAi').checked});_dkCho=true;dkTheoDoi()}catch(e){dkKhoa(false);toast(e.message,1)}}
async function dkTheoDoi(){clearTimeout(_dkHen);
 try{const v=await api('/api/mr/bao-cao-dinh-ky?lenh=trang_thai');dkKhoa(v.dang);
  if(v.dang){_dkCho=true;$('#dkTT').textContent=v.buoc+' ('+v.giay+' giây)';_dkHen=setTimeout(dkTheoDoi,2000);return}
  if(!_dkCho)return;
  _dkCho=false;
  if(v.loi)$('#dkTT').innerHTML='<span style="color:var(--er)">'+esc(v.loi)+'</span>';
  else if(v.kq){$('#dkTT').innerHTML='Đã lập xong. <button class="btn pri sm" onclick="dkXem(\''+esc(v.kq.ma)+'\')">Xem báo cáo</button>'+(v.kq.loi_drive?'<div style="color:var(--er)">'+esc(v.kq.loi_drive)+'</div>':'');dkDsTai();dkDgTai()}
 }catch(e){$('#dkTT').textContent=e.message;if(_dkCho)_dkHen=setTimeout(dkTheoDoi,5000)}}
'''

TRANG = dict(ma='bao-cao-dinh-ky', ten='Báo cáo giờ & ngày', icon=ICON, thu_tu=8, html=HTML, js=JS, khi_mo='dkDsTai();dkDgTai();dkTheoDoi()',
             get={'ds': lambda q: dict(ds=K.danh_sach(q.get('loai'))), 'xem': api_xem, 'trang_thai': api_trang_thai, 'danh_gia': api_danh_gia}, post={'lap': api_lap}, post_admin=True)
