# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KHO TAI TOAN BO BAO CAO PDF (chi thu vien chuan)
Liet ke tat ca file .pdf trong thu muc reports/ (va thu muc con) de nguoi dung tai ve 1 cham tren dien thoai / may tinh.
"""
import os, time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(GOC, 'reports')
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><path d="M12 18v-6"/><path d="M9 15l3 3 3-3"/>'


def _ten_dep(rel_path):
    ten = os.path.basename(rel_path)
    mau = {
        'ban_tin_sang': 'Bản tin sáng tổng hợp',
        'bao_cao_30_phut': 'Báo cáo tín hiệu 30 phút',
        'bao_cao_ngay': 'Báo cáo kết quả ngày',
        'bao_cao_chien_luoc': 'Báo cáo chiến lược BTC',
        'tu_van': 'Báo cáo tư vấn chiến lược',
    }
    low = ten.lower()
    for k, v in mau.items():
        if k in low:
            return v + ' (' + ten + ')'
    return ten


def _duong_dan_an_toan(rel):
    rel = (rel or '').replace('\\', '/').lstrip('/')
    if not rel or '..' in rel.split('/') or not rel.lower().endswith('.pdf'):
        raise ValueError('Tên file PDF không hợp lệ')
    root = os.path.realpath(REPORTS_DIR)
    full = os.path.realpath(os.path.join(root, rel))
    if not (full == root or full.startswith(root + os.sep)):
        raise ValueError('Đường dẫn không hợp lệ')
    if not os.path.isfile(full):
        raise ValueError('Không tìm thấy file PDF')
    return full


def api_ds(q):
    ds = []
    if os.path.isdir(REPORTS_DIR):
        for r, _, files in os.walk(REPORTS_DIR):
            for fn in files:
                if not fn.lower().endswith('.pdf'):
                    continue
                full = os.path.join(r, fn)
                rel = os.path.relpath(full, REPORTS_DIR).replace('\\', '/')
                try:
                    st = os.stat(full)
                except OSError:
                    continue
                ds.append({
                    'tep': rel,
                    'ten': fn,
                    'mo_ta': _ten_dep(rel),
                    'kb': round(st.st_size / 1024.0, 1),
                    'mtime': int(st.st_mtime),
                    'gio': time.strftime('%H:%M %d/%m/%Y', time.localtime(st.st_mtime)),
                })
    ds.sort(key=lambda x: -x['mtime'])
    return {'ds': ds}


def api_tai(q):
    full = _duong_dan_an_toan(q.get('tep', ''))
    with open(full, 'rb') as f:
        data = f.read()
    return {'_tep': (data, 'application/pdf', os.path.basename(full))}


HTML = r'''
<section class="page" id="p-tai-pdf">
  <div class="top">
    <div>
      <h1>Báo cáo PDF</h1>
      <span class="sub">Toàn bộ báo cáo PDF mới nhất để tải về điện thoại / máy tính</span>
    </div>
    <span class="sp"></span>
    <button class="btn sm" onclick="pdfTaiDs()">Làm mới</button>
  </div>
  <div class="wrap nh-wrap">
    <div class="card">
      <div id="pdfDs"><div class="empty">Đang tải danh sách báo cáo PDF…</div></div>
    </div>
  </div>
</section>
'''

JS = r'''
async function pdfTaiDs(){
  try{
    const d = await api('/api/mr/tai-pdf?lenh=ds');
    const ds = d.ds || [];
    if(!ds.length){
      $('#pdfDs').innerHTML = '<div class="empty"><b>Chưa có báo cáo PDF nào</b>Các báo cáo PDF trong thư mục reports/ sẽ tự động hiện tại đây.</div>';
      return;
    }
    $('#pdfDs').innerHTML = ds.map(x=>{
      const q=encodeURIComponent(x.tep);
      return `<div class="nh-row" style="cursor:default">
        <div style="min-width:0;flex:1">
          <div style="font-weight:600;word-break:break-word">${esc(x.mo_ta)}</div>
          <div class="mu sm">${esc(x.gio)} · ${x.kb>=1024?(x.kb/1024).toFixed(1)+' MB':x.kb+' KB'}</div>
        </div>
        <div class="row" style="gap:6px;flex:none">
          <a class="btn sm" style="text-decoration:none" href="/tai-pdf?tep=${q}" target="_blank" rel="noopener">Xem</a>
          <a class="btn pri sm" style="text-decoration:none" href="/tai-pdf?tep=${q}&amp;tai=1" download="${esc(x.ten)}">Tải PDF</a>
        </div>
      </div>`;
    }).join('');
  }catch(e){
    $('#pdfDs').innerHTML = '<div class="empty" style="color:var(--er)">'+esc(e.message)+'</div>';
  }
}
async function pdfTaiTep(tep, ten){
  try{
    toast('Đang tải ' + ten + '…');
    await taiTep('/api/mr/tai-pdf?lenh=tai&tep=' + encodeURIComponent(tep), ten);
  }catch(e){toast(e.message, 1)}
}
'''

TRANG = dict(
    ma='tai-pdf',
    ten='Tải báo cáo PDF',
    icon=ICON,
    thu_tu=8,
    html=HTML,
    js=JS,
    khi_mo='pdfTaiDs()',
    get={'ds': api_ds, 'tai': api_tai},
)
