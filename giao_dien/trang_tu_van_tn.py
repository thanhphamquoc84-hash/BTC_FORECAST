# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - MAN HINH TU VAN CHIEN LUOC TRONG NGAY THEO COIN & CHIEN LUOC CU THE (chi thu vien chuan)
Chon coin cu the + chon chien luoc cu the:
  - Xep hang & tu van 6 chien luoc trong ngay (nen 15 phut)
  - Thong ke thang / thua theo: cac ngay trong tuan nay, tuan truoc, trong thang, thang truoc, trong nam
  - Chi ro LY DO THUA cho tung lenh thua
"""
import json, os, sqlite3, subprocess, sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_DIR = os.path.join(GOC, 'data', 'cache_tu_van_tn')
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'


def _ds_coin():
    db = os.path.join(GOC, 'data', 'nen_ngan.sqlite')
    syms = []
    if os.path.isfile(db):
        c = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=10)
        try:
            rows = c.execute("SELECT DISTINCT symbol FROM da_tai WHERE interval='15m' ORDER BY symbol").fetchall()
            syms = [r[0] for r in rows]
        except sqlite3.Error:
            syms = []
        finally:
            c.close()
    if not syms and os.path.isdir(CACHE_DIR):
        syms = sorted(f[:-5] for f in os.listdir(CACHE_DIR) if f.endswith('.json'))
    uu_tien = ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'LINKUSDT', 'DOGEUSDT', 'AVAXUSDT', 'AAVEUSDT', 'NEARUSDT']
    dau = [s for s in uu_tien if s in syms]
    con = [s for s in syms if s not in dau]
    return dau + con


def _py_venv():
    for p in (os.path.join(GOC, '.venv', 'Scripts', 'python.exe'), os.path.join(GOC, '.venv', 'bin', 'python'), sys.executable):
        if p and os.path.isfile(p):
            return p
    return sys.executable


def _tinh_cache(sym):
    py = _py_venv()
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
    cp = subprocess.run(
        [py, '-m', 'lavita.nghien_cuu.lavita_tu_van_tn', '--coin', sym],
        cwd=GOC, env=env, capture_output=True, text=True, timeout=45,
    )
    if cp.returncode != 0:
        err = (cp.stderr or cp.stdout or '').strip().splitlines()
        raise RuntimeError(err[-1] if err else 'Không tính được dữ liệu cho ' + sym)


def api_ds_coin(q):
    return {'coins': _ds_coin()}


def api_xem(q):
    sym = (q.get('coin') or 'BTCUSDT').strip().upper()
    if not sym.isalnum():
        raise ValueError('Mã coin không hợp lệ')
    if not sym.endswith('USDT'):
        sym += 'USDT'
    lam_moi = q.get('lam_moi') == '1'
    p = os.path.join(CACHE_DIR, '%s.json' % sym)
    if lam_moi or not os.path.isfile(p):
        _tinh_cache(sym)
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        raise RuntimeError('Chưa có dữ liệu nến 15 phút cho ' + sym)


HTML = r'''
<section class="page" id="p-tu-van-tn">
  <div class="top">
    <div>
      <h1>Tư vấn chiến lược trong ngày</h1>
      <span class="sub" id="tvSub">Chọn coin & chiến lược (nến 15 phút, đã trừ phí 0,12%)</span>
    </div>
    <span class="sp"></span>
    <button class="btn sm" onclick="tvTai(true)">Đo lại</button>
  </div>
  <div class="wrap nh-wrap">
    <div class="card tv-loc">
      <div class="tv-sel">
        <div>
          <label class="f">Chọn Coin</label>
          <select id="tvCoin" onchange="tvTai(false)"></select>
        </div>
        <div>
          <label class="f">Chọn Chiến lược trong ngày</label>
          <select id="tvCl" onchange="tvVe()"></select>
        </div>
      </div>
    </div>

    <div id="tvNoiDung"><div class="card"><div class="empty">Đang tải dữ liệu…</div></div></div>
  </div>
</section>
'''

JS = r'''
let tvData = null;
let tvLocKetQua = 'thua';
let tvLocMoc = 'tat_ca';

function tvPt(v){
  if(v==null||isNaN(v))return '—';
  const n=Number(v);
  return (n>=0?'+':'')+n.toFixed(2).replace('.',',')+'%';
}
function tvCls(v){return v>0?'ok':v<0?'er':'mu'}

async function tvMo(){
  const sel=$('#tvCoin');
  if(!sel.options.length){
    try{
      const r=await api('/api/mr/tu-van-tn?lenh=ds_coin');
      const ds=r.coins||['BTCUSDT','ETHUSDT','SOLUSDT','BNBUSDT'];
      sel.innerHTML=ds.map(s=>`<option value="${esc(s)}">${esc(s.replace('USDT',''))} (${esc(s)})</option>`).join('');
    }catch(e){
      sel.innerHTML='<option value="BTCUSDT">BTC (BTCUSDT)</option>';
    }
  }
  tvTai(false);
}

async function tvTai(lamMoi){
  const sym=$('#tvCoin').value||'BTCUSDT';
  $('#tvNoiDung').innerHTML='<div class="card"><div class="empty">Đang tính chiến lược 15 phút cho '+esc(sym.replace('USDT',''))+'…</div></div>';
  try{
    tvData=await api('/api/mr/tu-van-tn?lenh=xem&coin='+encodeURIComponent(sym)+(lamMoi?'&lam_moi=1':''));
    $('#tvSub').textContent=`${tvData.ma_coin} · Dữ liệu 15p đến ${tvData.du_lieu_den} · Phí ${tvData.phi_pt}%/lệnh`;
    const selCl=$('#tvCl');
    const cur=selCl.value||'__all__';
    const opts=['<option value="__all__">★ Tư vấn & Xếp hạng tất cả 6 chiến lược</option>']
      .concat((tvData.chien_luoc||[]).map(c=>`<option value="${esc(c.ma)}">${esc(c.ten)} (${tvPt(c.moc.nam_nay.lai_pt)} năm nay)</option>`));
    selCl.innerHTML=opts.join('');
    if([...selCl.options].some(o=>o.value===cur))selCl.value=cur;
    tvVe();
  }catch(e){
    $('#tvNoiDung').innerHTML='<div class="card"><div class="empty" style="color:var(--er)">'+esc(e.message)+'</div></div>';
  }
}

function tvChonCl(ma){
  $('#tvCl').value=ma;
  tvVe();
  $('main').scrollTop=0;
}

function tvDatLocKq(v){tvLocKetQua=v;tvVe()}
function tvDatLocMoc(v){tvLocMoc=v;tvVe()}

function tvVe(){
  if(!tvData)return;
  const ma=$('#tvCl').value||'__all__';
  const ds=tvData.chien_luoc||[];
  if(ma==='__all__'){
    const html=ds.map((c,i)=>{
      const nam=c.moc.nam_nay, th=c.moc.thang_nay, tu=c.moc.tuan_nay;
      return `<div class="card tv-cl-card" onclick="tvChonCl('${esc(c.ma)}')">
        <div class="nh-hd">
          <b>#${i+1} · ${esc(c.ten)}</b>
          <span class="pill ${esc(c.mau)}">${esc(c.nhan)}</span>
        </div>
        <div class="mu sm" style="margin-bottom:8px">${esc(c.ket_luan)}</div>
        <div class="tv-mini">
          <div><span>Tuần này</span><b class="${tvCls(tu.lai_pt)}">${tu.thang}T / ${tu.thua}B (${tvPt(tu.lai_pt)})</b></div>
          <div><span>Tháng này</span><b class="${tvCls(th.lai_pt)}">${th.thang}T / ${th.thua}B (${tvPt(th.lai_pt)})</b></div>
          <div><span>Năm nay</span><b class="${tvCls(nam.lai_pt)}">${nam.thang}T / ${nam.thua}B (${tvPt(nam.lai_pt)})</b></div>
        </div>
        <div class="mu sm" style="margin-top:8px;color:var(--in)">Chạm để xem chi tiết từng ngày & lý do thua →</div>
      </div>`;
    }).join('');
    $('#tvNoiDung').innerHTML=html||'<div class="card"><div class="empty">Không có chiến lược</div></div>';
    return;
  }

  const c=ds.find(x=>x.ma===ma)||ds[0];
  if(!c)return;
  const m=c.moc;
  const dongMoc=(ten, o)=>`
    <tr>
      <td><b>${esc(ten)}</b></td>
      <td class="nowrap"><span class="ok">${o.thang} thắng</span> · <span class="er">${o.thua} thua</span></td>
      <td class="nowrap">${o.ty_le!=null?o.ty_le+'%':'—'}</td>
      <td class="nowrap"><b class="${tvCls(o.lai_pt)}">${o.so?tvPt(o.lai_pt):'—'}</b></td>
    </tr>`;

  const ngayHtml=(c.ngay_trong_tuan||[]).map(ng=>`
    <div class="tv-ngay">
      <b>${esc(ng.ngay_hien)}</b>
      <span>${ng.so?`<span class="ok">${ng.thang}T</span> / <span class="er">${ng.thua}B</span>`:'<span class="mu">0 lệnh</span>'}</span>
      <b class="${tvCls(ng.lai_pt)}">${ng.so?tvPt(ng.lai_pt):'—'}</b>
    </div>`).join('');

  const ldHtml=(c.top_ly_do_thua||[]).map(x=>`
    <div class="hbar">
      <div class="nm">${esc(x.ten)}</div>
      <div class="tr"><div style="width:${x.ty_le}%"></div></div>
      <div class="v">${x.so} (${Math.round(x.ty_le)}%)</div>
    </div>`).join('')||'<div class="mu sm">Chưa có lệnh thua nào.</div>';

  const allLenh=c.lenh||[];
  const loc=allLenh.filter(x=>{
    if(tvLocKetQua==='thua'&&x.thang)return false;
    if(tvLocKetQua==='thang'&&!x.thang)return false;
    if(tvLocMoc!=='tat_ca'&&x.moc!==tvLocMoc)return false;
    return true;
  });

  const lenhHtml=loc.slice(0,50).map(x=>`
    <div class="tv-lenh ${x.thang?'win':'loss'}">
      <div class="tv-lenh-hd">
        <div>
          <span class="pill ${x.chieu==='Long'?'ok':'er'}">${esc(x.chieu)}</span>
          <b>${esc(x.thu)} ${esc(x.ngay_hien)} ${esc(x.gio)}</b>
          <span class="mu sm">· ${esc(x.phien)}</span>
        </div>
        <b class="${x.thang?'ok':'er'}">${tvPt(x.lai_pt)}</b>
      </div>
      <div class="mu sm" style="margin-top:4px">
        Vào <b>${esc(x.gia_vao)}</b> → Ra <b>${esc(x.gia_ra)}</b> · Thoát: <b>${esc(x.thoat)}</b> · Giữ ${x.so_nen} nến (15p) · Lãi đỉnh: +${x.mfe_r}R
      </div>
      ${!x.thang&&x.ly_do_thua?`<div class="tv-ld"><b>Lý do thua:</b> ${esc(x.ly_do_thua)}</div>`:''}
    </div>`).join('')||'<div class="empty">Không có lệnh nào khớp bộ lọc này.</div>';

  $('#tvNoiDung').innerHTML=`
    <div class="card">
      <div class="nh-hd">
        <h2 style="margin:0">${esc(c.ten)}</h2>
        <span class="pill ${esc(c.mau)}">${esc(c.nhan)}</span>
      </div>
      <div class="mu sm" style="margin:6px 0 10px">${esc(c.mo_ta)}</div>
      <div style="font-weight:600;margin-bottom:6px">${esc(c.ket_luan)}</div>
      ${(c.goi_y||[]).map(g=>`<div class="sm" style="margin:3px 0">• ${esc(g)}</div>`).join('')}
    </div>

    <div class="card">
      <h2>Thống kê thắng / thua theo giai đoạn</h2>
      <div style="overflow-x:auto">
        <table>
          <thead><tr><th>Giai đoạn</th><th>Thắng / Thua</th><th>Tỷ lệ</th><th>Lãi/Lỗ sau phí</th></tr></thead>
          <tbody>
            ${dongMoc('Tuần này', m.tuan_nay)}
            ${dongMoc('Tuần trước', m.tuan_truoc)}
            ${dongMoc('Tháng này', m.thang_nay)}
            ${dongMoc('Tháng trước', m.thang_truoc)}
            ${dongMoc('Năm nay', m.nam_nay)}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Chi tiết các ngày trong tuần này</h2>
      <div class="tv-ngay-grid">${ngayHtml}</div>
    </div>

    <div class="card">
      <h2>Nguyên nhân thua phổ biến nhất (trong năm)</h2>
      ${ldHtml}
    </div>

    <div class="card">
      <h2>Chi tiết từng lệnh & Lý do thua (${loc.length} lệnh)</h2>
      <div class="row" style="margin-bottom:10px;gap:6px">
        <div class="seg">
          <button class="${tvLocKetQua==='thua'?'on':''}" onclick="tvDatLocKq('thua')">Chỉ lệnh thua</button>
          <button class="${tvLocKetQua==='tat_ca'?'on':''}" onclick="tvDatLocKq('tat_ca')">Tất cả</button>
          <button class="${tvLocKetQua==='thang'?'on':''}" onclick="tvDatLocKq('thang')">Chỉ thắng</button>
        </div>
        <select style="width:auto;min-width:140px" onchange="tvDatLocMoc(this.value)">
          <option value="tat_ca" ${tvLocMoc==='tat_ca'?'selected':''}>Cả năm (gần nhất)</option>
          <option value="tuan_nay" ${tvLocMoc==='tuan_nay'?'selected':''}>Tuần này</option>
          <option value="tuan_truoc" ${tvLocMoc==='tuan_truoc'?'selected':''}>Tuần trước</option>
          <option value="thang_nay" ${tvLocMoc==='thang_nay'?'selected':''}>Tháng này</option>
          <option value="thang_truoc" ${tvLocMoc==='thang_truoc'?'selected':''}>Tháng trước</option>
        </select>
      </div>
      ${lenhHtml}
    </div>
  `;
}
'''

TRANG = dict(
    ma='tu-van-tn',
    ten='Tư vấn trong ngày',
    icon=ICON,
    thu_tu=5,
    html=HTML,
    js=JS,
    khi_mo='tvMo()',
    get={'ds_coin': api_ds_coin, 'xem': api_xem},
)
