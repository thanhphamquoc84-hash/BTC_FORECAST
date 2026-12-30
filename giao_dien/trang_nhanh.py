# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG CHU SIEU GON KIEU APP DIEN THOAI (chi thu vien chuan)
1 man hinh gon gang: BTC Hero Card (gia, 24h, khoang gia 1d/1w, xu huong 4 khung) + Canh bao moi nhat + Watchlist dang the.
"""
import json, os, re, sqlite3, time

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/><path d="M9 20v-6h6v6"/>'


def _doc_watchlist(goc):
    p = os.path.join(goc, 'config.yaml')
    try:
        with open(p, encoding='utf-8') as f:
            for line in f:
                s = line.strip()
                if s.startswith('watchlist:'):
                    m = re.findall(r'[A-Z0-9]+USDT', s)
                    if m:
                        return m
    except OSError:
        pass
    return ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT']


def _doc_json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _dinh_dang_gio(ts_ms):
    if not ts_ms:
        return ''
    sec = ts_ms / 1000.0 if ts_ms > 1e11 else float(ts_ms)
    return time.strftime('%H:%M %d/%m', time.localtime(sec))


def _luc_ban_tin(bt30):
    """Gio (ms) cua luot ban tin 30 phut ('YYYYMMDDHHMM'), 0 neu khong doc duoc."""
    try:
        return time.mktime(time.strptime(str(bt30.get('luot')), '%Y%m%d%H%M')) * 1000
    except (ValueError, OverflowError):
        return 0


def api_tong_quan(q, goc=None):
    goc = goc or GOC
    wl = _doc_watchlist(goc)
    if 'BTCUSDT' not in wl:
        wl = ['BTCUSDT'] + wl

    # 1. Doc du bao moi nhat + doi 24h tu btc.sqlite (chi doc)
    fc_by_sym = {}
    chg24 = {}
    cap_nhat_ts = 0
    db_path = os.path.join(goc, 'data', 'btc.sqlite')
    if os.path.isfile(db_path):
        c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=10)
        try:
            ph = ','.join('?' for _ in wl)
            rows = c.execute(
                'SELECT f.symbol, f.horizon, f.price_now, f.q05, f.q15, f.q50, f.q85, f.q95, f.created_ts '
                'FROM forecasts f '
                'JOIN (SELECT symbol, horizon, MAX(created_ts) AS mx FROM forecasts '
                '      WHERE symbol IN (%s) AND horizon IN ("1d","1w") GROUP BY symbol, horizon) m '
                'ON f.symbol=m.symbol AND f.horizon=m.horizon AND f.created_ts=m.mx' % ph,
                wl,
            ).fetchall()
            for sym, h, px, q05, q15, q50, q85, q95, ts in rows:
                fc_by_sym.setdefault(sym, {})[h] = {
                    'gia': px, 'q05': q05, 'q15': q15, 'q50': q50, 'q85': q85, 'q95': q95, 'ts': ts
                }
                if ts and ts > cap_nhat_ts:
                    cap_nhat_ts = ts
            # Tinh % doi 24h tu bang klines
            for sym in wl:
                krows = c.execute(
                    'SELECT close FROM klines WHERE symbol=? AND interval="1h" ORDER BY open_time DESC LIMIT 25',
                    (sym,),
                ).fetchall()
                if len(krows) >= 2 and krows[-1][0]:
                    chg24[sym] = (krows[0][0] - krows[-1][0]) / krows[-1][0] * 100.0
        except sqlite3.Error:
            pass
        finally:
            c.close()

    # 2. Gia tu ban_tin_30.json chi dung khi MOI HON lan du bao (ban tin Telegram tat -> tep dung lai, gia cu)
    bt30 = _doc_json(os.path.join(goc, 'data', 'ban_tin_30.json')) or {}
    bt30_coin, bt30_luc = bt30.get('coin') or {}, _luc_ban_tin(bt30)

    # 3. Doc xu huong hien tai
    xh_raw = _doc_json(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json')) or {}
    xh_coin = xh_raw.get('coin') or {}

    def _tt_xh(sym, tf):
        v = (xh_coin.get(sym) or {}).get(tf)
        if isinstance(v, dict):
            return v.get('state', 0)
        return 0

    # 4. Gop danh sach coin watchlist
    ds_coin = []
    btc_card = None
    for sym in wl:
        f1d = (fc_by_sym.get(sym) or {}).get('1d')
        f1w = (fc_by_sym.get(sym) or {}).get('1w')
        db_gia = f1d or f1w or {}
        gia = db_gia.get('gia')
        if gia is None or bt30_luc > (db_gia.get('ts') or 0):
            gia = (bt30_coin.get(sym) or {}).get('gia') or gia
        if gia is None:
            continue
        bien_do_1d = None
        if f1d and f1d.get('q15') and f1d.get('q85') and gia:
            bien_do_1d = round((f1d['q85'] - f1d['q15']) / (2.0 * gia) * 100.0, 1)
        item = {
            'symbol': sym,
            'ma': sym.replace('USDT', ''),
            'gia': gia,
            'doi_24h': round(chg24[sym], 2) if sym in chg24 else None,
            'bien_do_1d': bien_do_1d,
            'f1d': f1d,
            'f1w': f1w,
            'xh': {tf: _tt_xh(sym, tf) for tf in ('1h', '1d', '1w', '1m')},
        }
        ds_coin.append(item)
        if sym == 'BTCUSDT':
            btc_card = item

    # 5. Lay 3 canh bao moi nhat
    cb_raw = _doc_json(os.path.join(goc, 'data', 'canh_bao_tm.json')) or {}
    nhat_ky = cb_raw.get('nhat_ky') or []
    canh_bao = []
    for x in reversed(nhat_ky[-3:]):
        if not isinstance(x, dict):
            continue
        nd = str(x.get('noi_dung') or '').strip()
        if len(nd) > 130:
            nd = nd[:127].rstrip() + '…'
        canh_bao.append({
            'coin': str(x.get('coin') or '').replace('USDT', ''),
            'tieu_de': str(x.get('tieu_de') or x.get('loai') or 'Cảnh báo'),
            'tom_tat': nd,
            'gio': _dinh_dang_gio(x.get('luc') or x.get('ts') or 0),
        })

    return {
        'cap_nhat': _dinh_dang_gio(cap_nhat_ts),
        'btc': btc_card,
        'canh_bao': canh_bao,
        'coins': ds_coin,
    }


HTML = r'''
<section class="page" id="p-nhanh">
  <div class="top">
    <div>
      <h1>Trang chủ</h1>
      <span class="sub" id="nhGio">Đang tải số liệu…</span>
    </div>
    <span class="sp"></span>
    <button class="btn sm" onclick="nhTai()">Làm mới</button>
  </div>
  <div class="wrap nh-wrap">
    <div id="nhBtc"></div>

    <div class="nh-qa">
      <button class="nh-q" onclick="di('xu-huong')"><b>Xu hướng</b><span>6 khung</span></button>
      <button class="nh-q" onclick="di('vung-gia')"><b>Vùng giá</b><span>Hỗ trợ/KC</span></button>
      <button class="nh-q" onclick="di('chien-luoc')"><b>Chiến lược</b><span>Đã kiểm định</span></button>
      <button class="nh-q" onclick="di('boi-canh')"><b>Bối cảnh</b><span>Tâm lý & RS</span></button>
    </div>

    <div class="card nh-sec">
      <div class="nh-hd"><h2>Cảnh báo mới nhất</h2><a href="#canh-bao-tm" onclick="event.preventDefault();di('canh-bao-tm')">Xem tất cả →</a></div>
      <div id="nhCb"><div class="mu sm">Đang tải…</div></div>
    </div>

    <div class="card nh-sec">
      <div class="nh-hd"><h2>Coin theo dõi</h2><a href="#coin" onclick="event.preventDefault();di('coin')">Bảng đầy đủ →</a></div>
      <div id="nhCoins"><div class="mu sm">Đang tải…</div></div>
    </div>

    <div class="mu sm" style="text-align:center;padding:4px 0 12px">Số liệu tham khảo · Không phải khuyến nghị đầu tư</div>
  </div>
</section>
'''

JS = r'''
function nhGia(v){
  if(v==null||isNaN(v))return '—';
  const n=Number(v);
  if(n>=1000)return Math.round(n).toLocaleString('vi-VN');
  if(n>=10)return n.toLocaleString('vi-VN',{maximumFractionDigits:2});
  return n.toLocaleString('vi-VN',{maximumFractionDigits:4});
}
function nhBadgeXh(st,nhan){
  const cls=st>0?'ok':st<0?'er':'mu';
  const ic=st>0?'▲':st<0?'▼':'▬';
  const txt=st>0?'Tăng':st<0?'Giảm':'Ngang';
  return `<span class="nh-xh ${cls}">${nhan?esc(nhan)+' ':''}${ic} ${txt}</span>`;
}
function nhThanhVung(gia, f){
  if(!f||!f.q05||!f.q95||f.q95<=f.q05)return '';
  const span=f.q95-f.q05;
  const pct=x=>Math.max(0,Math.min(100,(x-f.q05)/span*100));
  const p15=pct(f.q15), p85=pct(f.q85), pNow=pct(gia);
  return `
    <div class="nh-rng">
      <div class="nh-rng-hd"><span>Khoảng 1 ngày (70% · 90%)</span><b>${nhGia(f.q15)} – ${nhGia(f.q85)}</b></div>
      <div class="nh-bar">
        <div class="nh-b70" style="left:${p15.toFixed(1)}%;width:${Math.max(2,p85-p15).toFixed(1)}%"></div>
        <div class="nh-dot" style="left:${pNow.toFixed(1)}%" title="Giá hiện tại"></div>
      </div>
      <div class="nh-rng-ft"><span>90%: ${nhGia(f.q05)}</span><span>${nhGia(f.q95)}</span></div>
    </div>`;
}
async function nhTai(){
  try{
    const d=await api('/api/mr/nhanh?lenh=tong_quan');
    $('#nhGio').textContent=d.cap_nhat?('Cập nhật: '+d.cap_nhat):'Chưa có số liệu mới';
    const b=d.btc;
    if(b){
      const c24=b.doi_24h;
      const c24Html=c24!=null?`<span class="pill ${c24>=0?'ok':'er'}">${c24>=0?'+':''}${c24.toFixed(2)}% (24h)</span>`:'';
      const w1=b.f1w&&b.f1w.q15&&b.f1w.q85?`<div class="nh-w1"><span>1 tuần (70%):</span><b>${nhGia(b.f1w.q15)} – ${nhGia(b.f1w.q85)}</b></div>`:'';
      $('#nhBtc').innerHTML=`
        <div class="card nh-hero">
          <div class="nh-hero-top">
            <div>
              <div class="nh-sym">BTC / USDT</div>
              <div class="nh-px">$${nhGia(b.gia)}</div>
            </div>
            <div>${c24Html}</div>
          </div>
          ${nhThanhVung(b.gia, b.f1d)}
          ${w1}
          <div class="nh-xhs">
            ${nhBadgeXh(b.xh['1h'],'1h')}
            ${nhBadgeXh(b.xh['1d'],'Ngày')}
            ${nhBadgeXh(b.xh['1w'],'Tuần')}
            ${nhBadgeXh(b.xh['1m'],'Tháng')}
          </div>
        </div>`;
    }else{
      $('#nhBtc').innerHTML='<div class="card"><div class="empty">Chưa có dữ liệu BTC</div></div>';
    }
    const cbs=d.canh_bao||[];
    $('#nhCb').innerHTML=cbs.length?cbs.map(x=>`
      <div class="nh-cb">
        <div class="nh-cb-t"><b>${esc(x.tieu_de)}</b><span>${esc(x.gio)}</span></div>
        <div class="mu sm">${esc(x.tom_tat)}</div>
      </div>`).join(''):'<div class="mu sm">Chưa có cảnh báo mới.</div>';
    const cs=d.coins||[];
    $('#nhCoins').innerHTML=cs.length?cs.map(c=>{
      const d24=c.doi_24h!=null?`<span class="nh-chg ${c.doi_24h>=0?'ok':'er'}">${c.doi_24h>=0?'+':''}${c.doi_24h.toFixed(1)}%</span>`:'';
      const bd=c.bien_do_1d!=null?`±${c.bien_do_1d}%`:'—';
      const ic1d=c.xh['1d']>0?'<span class="nh-i ok">▲</span>':c.xh['1d']<0?'<span class="nh-i er">▼</span>':'<span class="nh-i mu">▬</span>';
      const ic1w=c.xh['1w']>0?'<span class="nh-i ok">▲</span>':c.xh['1w']<0?'<span class="nh-i er">▼</span>':'<span class="nh-i mu">▬</span>';
      return `<div class="nh-row" onclick="di('chi-tiet')">
        <div class="nh-c1"><b>${esc(c.ma)}</b>${d24}</div>
        <div class="nh-c2"><b>$${nhGia(c.gia)}</b><span class="mu sm">1d ${bd}</span></div>
        <div class="nh-c3"><span class="mu sm">D</span>${ic1d} <span class="mu sm">W</span>${ic1w}</div>
      </div>`;
    }).join(''):'<div class="mu sm">Chưa có dữ liệu coin.</div>';
  }catch(e){
    $('#nhBtc').innerHTML='<div class="card"><div class="empty" style="color:var(--er)">'+esc(e.message)+'</div></div>';
  }
}
'''

TRANG = dict(
    ma='nhanh',
    ten='Trang chủ',
    icon=ICON,
    thu_tu=1,
    html=HTML,
    js=JS,
    khi_mo='nhTai()',
    get={'tong_quan': api_tong_quan},
)
