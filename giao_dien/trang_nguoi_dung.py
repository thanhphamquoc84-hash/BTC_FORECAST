# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG DUYET NGUOI DUNG GOOGLE (Web App Public)
Chi Admin (may local hoac email trong ADMIN_EMAILS) moi goi duoc API trang nay.
"""
import os, sys, time

THU_MUC = os.path.dirname(os.path.abspath(__file__))
if THU_MUC not in sys.path:
    sys.path.insert(0, THU_MUC)
import xac_thuc_google as XG  # noqa: E402

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'


def _dinh_dang_gio(ts):
    if not ts:
        return '—'
    return time.strftime('%H:%M %d/%m/%Y', time.localtime(ts))


def api_ds(q):
    cfg = XG.doc_cau_hinh()
    ds = XG.danh_sach_nguoi_dung(cfg=cfg)
    for u in ds:
        u['tao_str'] = _dinh_dang_gio(u.get('tao_luc'))
        u['cuoi_str'] = _dinh_dang_gio(u.get('lan_cuoi'))
        u['duyet_str'] = _dinh_dang_gio(u.get('duyet_luc'))
    return {
        'co_client_id': bool(cfg.get('client_id')),
        'admin_emails': cfg.get('admin_emails', []),
        'nguoi_dung': ds,
    }


def api_duyet(d):
    em = (d.get('email') or '').strip().lower()
    tt = (d.get('trang_thai') or 'da_duyet').strip()
    ten = (d.get('ten') or '').strip()
    u = XG.cap_nhat_trang_thai(em, tt, duyet_boi=d.get('_nguoi_thuc_hien', 'admin'), ten=ten)
    return {'ok': True, 'nguoi_dung': u}


def api_xoa(d):
    em = (d.get('email') or '').strip().lower()
    XG.xoa_nguoi_dung(em)
    return {'ok': True}


HTML = r'''
<section class="page" id="p-nguoi-dung">
  <div class="top">
    <div>
      <h1>Người dùng Web Public</h1>
      <p class="sub">Duyệt tài khoản Google được phép xem trên điện thoại (chỉ đọc)</p>
    </div>
    <div class="row">
      <button class="btn" onclick="ndTai()">Làm mới</button>
    </div>
  </div>
  <div class="wrap">
    <div id="ndCanhBao"></div>

    <div class="card">
      <h3 style="margin:0 0 10px">Thêm sẵn email Google được phép xem</h3>
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <input id="ndEmail" type="email" placeholder="vd: banbe@gmail.com" style="flex:1;min-width:210px;padding:9px 11px;border:1px solid var(--bd);border-radius:8px;background:var(--bg);color:var(--fg)">
        <input id="ndTen" type="text" placeholder="Tên gợi nhớ (tùy chọn)" style="flex:1;min-width:160px;padding:9px 11px;border:1px solid var(--bd);border-radius:8px;background:var(--bg);color:var(--fg)">
        <button class="btn pri" onclick="ndThem()">Duyệt sẵn</button>
      </div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px">Đang chờ duyệt <span id="ndDemCho" class="tag">0</span></h3>
      <div id="ndCho" class="empty">Chưa có yêu cầu nào.</div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px">Đã duyệt <span id="ndDemDuyet" class="tag">0</span></h3>
      <div id="ndDuyet" class="empty">Chưa có người dùng nào.</div>
    </div>

    <div class="card">
      <h3 style="margin:0 0 10px">Đã từ chối / Thu hồi <span id="ndDemTuChoi" class="tag">0</span></h3>
      <div id="ndTuChoi" class="empty">Trống.</div>
    </div>
  </div>
</section>
'''

JS = r'''
function ndDong(u, nut){
  const badge = u.vai_tro === 'admin' ? '<span class="tag" style="background:var(--pri);color:#fff;margin-left:6px">Admin</span>' : '';
  return `<div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;padding:10px 0;border-bottom:1px solid var(--bd)">
    <div>
      <div><b>${esc(u.ten||u.email)}</b>${badge}</div>
      <div style="font-size:12.5px;color:var(--mu)">${esc(u.email)} · Vào gần nhất: ${esc(u.cuoi_str||'—')}</div>
    </div>
    <div class="row" style="gap:6px">${nut}</div>
  </div>`;
}
async function ndTai(){
  try{
    const d = await api('/api/mr/nguoi-dung?lenh=ds');
    let cb = '';
    if(!d.co_client_id){
      cb += '<div class="card" style="border-color:var(--wa)"><b>Chưa cấu hình GOOGLE_CLIENT_ID</b><div style="font-size:13px;color:var(--mu);margin-top:4px">Thêm <code>GOOGLE_CLIENT_ID=...</code> và <code>ADMIN_EMAILS=email_cua_ban@gmail.com</code> vào file <code>.env</code> để bật đăng nhập Google khi chạy <code>CHAY_WEB_PUBLIC.bat</code>.</div></div>';
    }
    $('#ndCanhBao').innerHTML = cb;
    const ds = d.nguoi_dung || [];
    const cho = ds.filter(x=>x.trang_thai==='cho_duyet');
    const duyet = ds.filter(x=>x.trang_thai==='da_duyet');
    const tc = ds.filter(x=>x.trang_thai==='tu_choi');
    $('#ndDemCho').textContent = cho.length;
    $('#ndDemDuyet').textContent = duyet.length;
    $('#ndDemTuChoi').textContent = tc.length;
    $('#ndCho').innerHTML = cho.length ? cho.map(u=>ndDong(u,
      `<button class="btn pri" onclick="ndDat(${esc(JSON.stringify(u.email))},'da_duyet')">Duyệt</button>`+
      `<button class="btn" style="color:var(--er)" onclick="ndDat(${esc(JSON.stringify(u.email))},'tu_choi')">Từ chối</button>`
    )).join('') : '<div class="empty">Không có tài khoản nào đang chờ duyệt.</div>';
    $('#ndDuyet').innerHTML = duyet.length ? duyet.map(u=>ndDong(u,
      u.vai_tro==='admin' ? '<span style="font-size:12px;color:var(--mu)">Quản trị</span>' :
      `<button class="btn" style="color:var(--er)" onclick="ndDat(${esc(JSON.stringify(u.email))},'tu_choi')">Thu hồi</button>`
    )).join('') : '<div class="empty">Chưa có người dùng nào được duyệt.</div>';
    $('#ndTuChoi').innerHTML = tc.length ? tc.map(u=>ndDong(u,
      `<button class="btn pri" onclick="ndDat(${esc(JSON.stringify(u.email))},'da_duyet')">Duyệt lại</button>`+
      `<button class="btn" onclick="ndXoa(${esc(JSON.stringify(u.email))})">Xóa</button>`
    )).join('') : '<div class="empty">Trống.</div>';
  }catch(e){
    $('#ndCho').innerHTML = '<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>';
  }
}
async function ndDat(email, tt){
  try{
    await api('/api/mr/nguoi-dung',{lenh:'duyet',email:email,trang_thai:tt});
    toast(tt==='da_duyet'?'Đã duyệt '+email:'Đã thu hồi quyền '+email);
    ndTai();
  }catch(e){toast(e.message,1)}
}
async function ndThem(){
  const email = ($('#ndEmail').value||'').trim();
  const ten = ($('#ndTen').value||'').trim();
  if(!email){toast('Nhập email Google trước',1);return}
  try{
    await api('/api/mr/nguoi-dung',{lenh:'duyet',email:email,ten:ten,trang_thai:'da_duyet'});
    $('#ndEmail').value='';$('#ndTen').value='';
    toast('Đã duyệt sẵn '+email);
    ndTai();
  }catch(e){toast(e.message,1)}
}
async function ndXoa(email){
  try{
    await api('/api/mr/nguoi-dung',{lenh:'xoa',email:email});
    toast('Đã xóa '+email);
    ndTai();
  }catch(e){toast(e.message,1)}
}
'''

TRANG = dict(
    ma='nguoi-dung',
    ten='Người dùng',
    icon=ICON,
    thu_tu=68,
    chi_admin=True,
    html=HTML,
    js=JS,
    khi_mo='ndTai()',
    get={'ds': api_ds},
    post={'duyet': api_duyet, 'xoa': api_xoa},
)
