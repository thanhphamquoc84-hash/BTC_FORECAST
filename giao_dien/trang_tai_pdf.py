# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KHO TAI TOAN BO BAO CAO PDF (chi thu vien chuan)
Liet ke tat ca file .pdf trong thu muc reports/ (va thu muc con) de nguoi dung tai ve 1 cham tren dien thoai / may tinh.
"""
import os, subprocess, sys, threading, time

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
        'bao_cao_phan_tich': 'Báo cáo phân tích BTCUSDT (đa khung, OI, thanh khoản, lịch sử)',
        'bao_cao_cap_nhat': 'Báo cáo cập nhật BTCUSDT (3 bản độc lập + tổng hợp)',
        'thong_ke_dong_pha': 'Thống kê biến động BTC theo giờ / thứ / tuần và chỉ số đồng pha',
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


# ---- Lap bao cao phan tich BTCUSDT (giao_dien/bao_cao_phan_tich.py) chay o tien trinh con .venv (server _python khong co matplotlib)
_VIEC = dict(dang_chay=False, buoc='', loi='', tep='', bat_dau=0, xong_luc=0)
_KHOA = threading.Lock()


def _py_venv():
    p = os.path.join(GOC, '.venv', 'Scripts', 'python.exe')
    return p if os.path.isfile(p) else sys.executable


_LOAI = {'phan_tich': 'bao_cao_phan_tich.py', 'dong_pha': 'thong_ke_dong_pha.py'}


def _chay_lap(co_ai, loai='phan_tich'):
    lenh = [_py_venv(), os.path.join(GOC, 'giao_dien', _LOAI[loai])] + (['--ai'] if co_ai and loai == 'phan_tich' else [])
    moi_truong = dict(os.environ, PYTHONIOENCODING='utf-8')
    try:
        p = subprocess.Popen(lenh, cwd=GOC, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=moi_truong,
                             creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        cuoi = []
        for dong in p.stdout:
            d = dong.decode('utf-8', 'replace').strip()
            if d.startswith('BUOC '):
                _VIEC['buoc'] = d[5:]
            elif d.startswith('XONG '):
                _VIEC['tep'] = os.path.relpath(d[5:], REPORTS_DIR).replace('\\', '/')
            elif d:
                cuoi = (cuoi + [d])[-3:]
        p.wait(timeout=900)
        if p.returncode != 0 or not _VIEC['tep']:
            _VIEC['loi'] = 'Lập báo cáo lỗi: ' + (' | '.join(cuoi) or 'mã %s' % p.returncode)[-400:]
    except Exception as e:      # noqa: BLE001 - bao loi ra giao dien
        _VIEC['loi'] = 'Lập báo cáo lỗi: %s' % e
    finally:
        _VIEC.update(dang_chay=False, xong_luc=int(time.time()))


def api_lap(d=None):
    """Bat dau lap bao cao (chay nen, ~15 giay; kem Gemini them 1-3 phut). Moi luc chi 1 lan chay."""
    d = d or {}
    loai = d.get('loai') or 'phan_tich'
    if loai not in _LOAI:
        raise ValueError('Loại báo cáo không hợp lệ')
    with _KHOA:
        if _VIEC['dang_chay']:
            raise RuntimeError('Đang lập một báo cáo khác – đợi xong rồi bấm lại.')
        _VIEC.update(dang_chay=True, buoc='Bắt đầu…', loi='', tep='', bat_dau=int(time.time()), xong_luc=0)
    threading.Thread(target=_chay_lap, args=(bool(d.get('ai')), loai), daemon=True).start()
    return dict(thong_bao='Đang lập báo cáo…')


def api_trang_thai(q=None):
    v = dict(_VIEC)
    v['giay'] = int(time.time()) - v['bat_dau'] if v['bat_dau'] else 0
    return v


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
      <div style="font-weight:600">Lập báo cáo phân tích BTCUSDT</div>
      <div class="mu sm">Số liệu Binance lúc bấm: xu hướng 4 khung, Open Interest, funding, long/short, thanh khoản (sổ lệnh, trượt giá, hồ sơ khối lượng),
        mốc giá, kịch bản và thống kê những lần giống thế này trong lịch sử. Khoảng 15 giây; kèm Google Gemini thêm 1–3 phút.</div>
      <div class="row" style="gap:10px;margin-top:8px;flex-wrap:wrap;align-items:center">
        <button class="btn pri sm" id="pdfLap" onclick="pdfLap()">Lập báo cáo</button>
        <label class="sm" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="pdfAi"> Kèm bản Google Gemini viết độc lập</label>
        <span class="mu sm" id="pdfLapTT"></span>
      </div>
      <div style="font-weight:600;margin-top:14px">Thống kê biến động &amp; chỉ số đồng pha</div>
      <div class="mu sm">BTC theo giờ trong ngày, thứ trong tuần, 12 tuần gần nhất; đếm nến ngày / tuần / tháng và quy luật nến đã kiểm định; tương quan với ETH/altcoin, chứng khoán Mỹ, DXY, vàng, dầu, lợi suất, VIX,
        OI, funding, long/short, DVOL, ETF – chỉ số nào cùng chiều / ngược chiều / đi trước. Khoảng 1 phút.</div>
      <div class="row" style="gap:10px;margin-top:8px">
        <button class="btn sm" id="pdfLapDp" onclick="pdfLap('dong_pha')">Lập thống kê</button>
      </div>
    </div>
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
let _pdfHen = null;
async function pdfLap(loai){
  try{
    await api('/api/mr/tai-pdf', {lenh:'lap', loai: loai||'phan_tich', ai: $('#pdfAi').checked});
    $('#pdfLap').disabled = true; $('#pdfLapDp').disabled = true;
    pdfTheoDoi();
  }catch(e){toast(e.message, 1)}
}
async function pdfTheoDoi(){
  clearTimeout(_pdfHen);
  try{
    const v = await api('/api/mr/tai-pdf?lenh=trang_thai');
    const tt = $('#pdfLapTT');
    if(v.dang_chay){
      $('#pdfLap').disabled = true; $('#pdfLapDp').disabled = true;
      tt.textContent = v.buoc + ' (' + v.giay + ' giây)';
      _pdfHen = setTimeout(pdfTheoDoi, 2000);
      return;
    }
    $('#pdfLap').disabled = false; $('#pdfLapDp').disabled = false;
    if(v.loi){ tt.innerHTML = '<span style="color:var(--er)">' + esc(v.loi) + '</span>'; }
    else if(v.tep){
      const q = encodeURIComponent(v.tep);
      tt.innerHTML = 'Xong. <a href="/tai-pdf?tep=' + q + '" target="_blank" rel="noopener">Xem báo cáo</a>';
      if(Date.now()/1000 - v.xong_luc < 10) pdfTaiDs();
    } else tt.textContent = '';
  }catch(e){ $('#pdfLapTT').textContent = e.message; }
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
    khi_mo='pdfTaiDs();pdfTheoDoi()',
    get={'ds': api_ds, 'tai': api_tai, 'trang_thai': api_trang_thai},
    post={'lap': api_lap},
    post_admin=True,           # che do public / tu xa: chi Admin (da dang nhap) duoc lap bao cao
)
