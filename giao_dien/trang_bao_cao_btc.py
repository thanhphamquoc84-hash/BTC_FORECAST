# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "BAO CAO BTC DA THI TRUONG" (01/01/2027): bam 1 nut -> bao cao 12 muc moi (bao_cao_da_thi_truong.py), kem danh sach bao cao da lap.
"""
import threading, time

import bao_cao_da_thi_truong as B

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 17v-3M12 17v-6M16 17v-2"/>'
_KHOA = threading.Lock()
_VIEC = dict(dang=False, buoc='', loi='', kq=None, bat_dau=0)


def _chay(ai):
    try:
        _VIEC['kq'] = B.lap(ai, lambda s: _VIEC.update(buoc=s))
    except Exception as e:      # noqa: BLE001 - bao loi ra giao dien
        _VIEC['loi'] = 'Lập báo cáo lỗi: %s' % e
    finally:
        _VIEC['dang'] = False


def api_lap(d):
    with _KHOA:
        if _VIEC['dang']:
            raise RuntimeError('Đang lập một báo cáo khác – đợi xong rồi bấm lại.')
        _VIEC.update(dang=True, buoc='Bắt đầu', loi='', kq=None, bat_dau=time.time())
    threading.Thread(target=_chay, args=(bool((d or {}).get('ai')),), daemon=True).start()
    return dict(ok=True)


def api_trang_thai(q=None):
    return dict(_VIEC, giay=int(time.time() - _VIEC['bat_dau']) if _VIEC['dang'] else 0)


def api_xem(q):
    ma = q.get('ma')
    return {'_tep': (B.doc(ma), 'text/html; charset=utf-8', ma + '.html')}


HTML = r'''
<section class="page" id="p-bao-cao-btc">
  <div class="top"><div><h1>Báo cáo BTC đa thị trường</h1><span class="sub">Giá, futures, quyền chọn, vĩ mô, ETF trong một báo cáo 12 mục</span></div></div>
  <div class="wrap nh-wrap">
    <div class="card">
      <div class="row" style="gap:12px;flex-wrap:wrap;align-items:center">
        <button class="btn pri" id="bbLap" onclick="bbLap()">Lập báo cáo mới</button>
        <label class="sm" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="bbAi" checked> Kèm Google AI và tra nguyên nhân</label>
      </div>
      <div class="mu sm" id="bbTT" role="status" style="margin-top:10px">Khoảng nửa phút. Kèm Google AI thì lâu hơn và tốn 2 lượt gọi. Mỗi lần lập cũng ghi một dòng vào nhật ký Nhận định coin để chấm đúng sai sau này.</div>
    </div>
    <div class="card"><div id="bbDs"><div class="empty">Đang tải danh sách…</div></div></div>
  </div>
</section>
'''

JS = r'''
const bbGio=t=>new Date(t).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit',year:'numeric'});
const BB_HUONG={tang:'nghiêng tăng',giam:'nghiêng giảm',lan:'chưa rõ hướng'};
async function bbTai(){
 try{const d=await api('/api/mr/bao-cao-btc?lenh=ds');
  $('#bbDs').innerHTML=d.ds.length?d.ds.map(x=>`<div class="nh-row" style="cursor:default;flex-wrap:wrap;gap:8px"><div style="min-width:0;flex:1 1 200px"><div style="font-weight:600">${esc(x.ma)}</div>
   <div class="mu sm">${bbGio(x.luc)}${x.gia?' · '+Math.round(x.gia).toLocaleString('vi-VN')+' USD, '+BB_HUONG[x.nghieng]+(x.ai?', có Google AI':''):' · bản dựng tay'}</div>
   ${x.loi.length?'<div class="sm" style="color:var(--er)">Thiếu: '+esc(x.loi.join('; '))+'</div>':''}</div>
   <div class="row" style="gap:6px;flex:none"><button class="btn sm" onclick="bbXem('${esc(x.ma)}')">Xem</button><button class="btn sm" onclick="bbXem('${esc(x.ma)}',1)">Tải về</button></div></div>`).join('')
   :'<div class="empty"><b>Chưa có báo cáo nào</b>Bấm Lập báo cáo mới để có bản đầu tiên.</div>'}
 catch(e){$('#bbDs').innerHTML='<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>'}}
async function bbXem(ma,tai){const u='/api/mr/bao-cao-btc?lenh=xem&ma='+encodeURIComponent(ma),w=tai?null:window.open('','_blank');
 try{if(tai)return await taiTep(u,ma+'.html');
  const r=await fetch(u,{headers:{'X-Lavita':'1'}});if(!r.ok)throw new Error((await r.json()).loi||'Lỗi '+r.status);
  const b=URL.createObjectURL(await r.blob());if(w)w.location=b;else location.href=b;setTimeout(()=>URL.revokeObjectURL(b),60000)}
 catch(e){if(w)w.close();toast(e.message,1)}}
let _bbHen=null,_bbCho=false;
async function bbLap(){$('#bbLap').disabled=true;
 try{await api('/api/mr/bao-cao-btc',{lenh:'lap',ai:$('#bbAi').checked});_bbCho=true;bbTheoDoi()}catch(e){$('#bbLap').disabled=false;toast(e.message,1)}}
async function bbTheoDoi(){clearTimeout(_bbHen);
 try{const v=await api('/api/mr/bao-cao-btc?lenh=trang_thai');$('#bbLap').disabled=v.dang;
  if(v.dang){_bbCho=true;$('#bbTT').textContent=v.buoc+' ('+v.giay+' giây)';_bbHen=setTimeout(bbTheoDoi,2000);return}
  if(!_bbCho)return;
  _bbCho=false;
  if(v.loi)$('#bbTT').innerHTML='<span style="color:var(--er)">'+esc(v.loi)+'</span>';
  else if(v.kq){$('#bbTT').innerHTML='Xong báo cáo <b>'+esc(v.kq.ma)+'</b>. <button class="btn pri sm" onclick="bbXem(\''+esc(v.kq.ma)+'\')">Xem báo cáo</button>'+(v.kq.loi_drive?'<div style="color:var(--er)">'+esc(v.kq.loi_drive)+'</div>':'');bbTai()}
 }catch(e){$('#bbTT').textContent=e.message;if(_bbCho)_bbHen=setTimeout(bbTheoDoi,5000)}}
'''

TRANG = dict(ma='bao-cao-btc', ten='Báo cáo BTC đa thị trường', icon=ICON, thu_tu=8, html=HTML, js=JS, khi_mo='bbTai();bbTheoDoi()',
             get={'ds': lambda q: dict(ds=B.danh_sach()), 'xem': api_xem, 'trang_thai': api_trang_thai}, post={'lap': api_lap}, post_admin=True)
