# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG TAI KHOAN BINANCE FUTURES (so du, vi the, lenh cho, dat lenh 2 buoc). Chi Admin.
Logic & an toan nam o san_binance.py. Secret khong bao gio ra trinh duyet.
"""
import san_binance as SB

SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<rect x="3" y="6" width="18" height="13" rx="2"/><path d="M3 10h18"/><path d="M7 15h3"/>'

_HTTP = None        # kiem thu gan ham http gia


def _cfg():
    return SB.doc_cau_hinh()


def _san(cfg):
    return SB.lay_san(cfg, http=_HTTP)


def _f(x, nd=2):
    try:
        return round(float(x), nd)
    except (TypeError, ValueError):
        return 0.0


def api_trang_thai(q):
    cfg = _cfg()
    kq = {'testnet': cfg['testnet'], 'cho_dat_lenh': cfg['cho_dat_lenh'], 'cho_tu_xa': cfg['cho_tu_xa'],
          'tu_may_nay': bool(q.get('_tu_may_nay')), 'gioi_han_usd': cfg['gioi_han_usd'], 'don_bay_toi_da': cfg['don_bay_toi_da'],
          'co_key': bool(cfg['key'] and cfg['secret']), 'key': SB.che_key(cfg['key']), 'nhat_ky': SB.doc_nhat_ky(so_dong=15)}
    if not kq['co_key']:
        return kq
    try:
        san = _san(cfg)
        tk = san.tai_khoan()
        kq['tai_khoan'] = {'vi': _f(tk.get('totalWalletBalance')), 'lai_lo': _f(tk.get('totalUnrealizedProfit')),
                           'kha_dung': _f(tk.get('availableBalance')), 'ky_quy': _f(tk.get('totalPositionInitialMargin')),
                           'margin': _f(tk.get('totalMarginBalance'))}
        kq['vi_the'] = [{'sym': p['symbol'], 'ps': p.get('positionSide', 'BOTH'), 'so_luong': float(p['positionAmt']),
                         'chieu': 'LONG' if float(p['positionAmt']) > 0 else 'SHORT', 'gia_vao': float(p.get('entryPrice') or 0),
                         'gia_mark': float(p.get('markPrice') or 0), 'lai_lo': _f(p.get('unRealizedProfit')),
                         'thanh_ly': float(p.get('liquidationPrice') or 0), 'don_bay': int(float(p.get('leverage') or 1)),
                         'gia_tri': _f(abs(float(p.get('notional') or 0)))} for p in san.vi_the()]
        kq['lenh_cho'] = [{'sym': o['symbol'], 'id': o['orderId'], 'side': o['side'], 'type': o['type'], 'gia': float(o.get('price') or 0),
                           'so_luong': o.get('origQty'), 'da_khop': o.get('executedQty'), 'ps': o.get('positionSide', 'BOTH'),
                           'luc': o.get('time')} for o in san.lenh_cho()]
        kq['hedge'] = san.hedge_mode()
        try:
            kq['lenh_dk'] = [{'sym': o.get('symbol'), 'id': o.get('algoId'), 'side': o.get('side'), 'type': o.get('orderType') or o.get('type'),
                              'trigger': float(o.get('triggerPrice') or 0), 'so_luong': o.get('quantity'), 'ps': o.get('positionSide', 'BOTH'),
                              'dong_het': str(o.get('closePosition')).lower() == 'true'} for o in san.lenh_dk_cho()]
        except Exception as e:
            kq['lenh_dk'] = []
            kq['loi_dk'] = str(e)
    except Exception as e:
        kq['loi'] = str(e)
    return kq


def _tu_may(d):
    return bool(d.get('_tu_may_nay'))


def api_xem_truoc(d):
    cfg = _cfg()
    return SB.xem_truoc_mo(d, cfg, _san(cfg), tu_may_nay=_tu_may(d))


def api_xem_dong(d):
    cfg = _cfg()
    return SB.xem_truoc_dong(d, cfg, _san(cfg), tu_may_nay=_tu_may(d))


def api_xem_sltp(d):
    cfg = _cfg()
    return SB.xem_truoc_sltp(d, cfg, _san(cfg), tu_may_nay=_tu_may(d))


def api_huy_lenh_dk(d):
    cfg = _cfg()
    SB._kiem_quyen(cfg, _tu_may(d))
    _san(cfg).huy_lenh_dk(d.get('id'))
    SB.ghi_nhat_ky({'ts': int(SB.time.time() * 1000), 'nguoi': d.get('_nguoi_thuc_hien') or 'may_chu', 'testnet': cfg['testnet'],
                    'kieu': 'huy_sltp', 'params': {'symbol': d.get('sym'), 'algoId': d.get('id')}})
    return {'ok': True}


def api_xac_nhan(d):
    cfg = _cfg()
    return SB.xac_nhan(d.get('ma_xac_nhan'), cfg, _san(cfg), tu_may_nay=_tu_may(d), nguoi=d.get('_nguoi_thuc_hien') or '')


def api_huy_lenh(d):
    cfg = _cfg()
    SB._kiem_quyen(cfg, _tu_may(d))
    r = _san(cfg).huy_lenh(SB._chuan_sym(d.get('sym')), d.get('id'))
    SB.ghi_nhat_ky({'ts': int(SB.time.time() * 1000), 'nguoi': d.get('_nguoi_thuc_hien') or 'may_chu', 'testnet': cfg['testnet'],
                    'kieu': 'huy', 'params': {'symbol': r.get('symbol'), 'orderId': r.get('orderId')}, 'ket_qua': {'status': r.get('status')}})
    return {'ok': True}


def api_huy_tat_ca(d):
    cfg = _cfg()
    SB._kiem_quyen(cfg, _tu_may(d))
    sym = SB._chuan_sym(d.get('sym'))
    _san(cfg).huy_tat_ca(sym)
    SB.ghi_nhat_ky({'ts': int(SB.time.time() * 1000), 'nguoi': d.get('_nguoi_thuc_hien') or 'may_chu', 'testnet': cfg['testnet'],
                    'kieu': 'huy_tat_ca', 'params': {'symbol': sym}})
    return {'ok': True}


HTML = r'''
<section class="page" id="p-san-binance">
  <style>
    .sbn-banner{border-radius:10px;padding:10px 12px;font-weight:600;margin-bottom:12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
    .sbn-banner.thu{background:var(--inbg);color:var(--in)}.sbn-banner.that{background:var(--erbg);color:var(--er)}
    .sbn-kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}
    .sbn-kv div{background:var(--bg);border-radius:10px;padding:10px 12px}.sbn-kv b{display:block;font-size:19px}
    .sbn-row{display:flex;align-items:center;gap:10px;padding:11px 2px;border-bottom:1px solid var(--bd)}.sbn-row:last-child{border:0}
    .sbn-row .t{flex:1;min-width:0}.sbn-row .t b{font-size:15px}.sbn-row .t small{display:block;color:var(--mu)}
    .sbn-pnl{min-width:84px;text-align:center;border-radius:8px;padding:7px 8px;color:#fff;font-weight:650}
    .sbn-pnl.ok{background:var(--ok)}.sbn-pnl.er{background:var(--er)}
    .sbn-form{display:grid;gap:10px}.sbn-form label{font-size:12.5px;color:var(--mu);display:block;margin-bottom:3px}
    .sbn-form input,.sbn-form select{width:100%;max-width:none}
    .sbn-2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
    .sbn-chieu{display:grid;grid-template-columns:1fr 1fr;gap:8px}
    .sbn-chieu button{border:1px solid var(--bd);background:var(--card);border-radius:9px;padding:11px;font:650 15px/1 inherit;cursor:pointer;color:var(--mu)}
    .sbn-chieu button.on[data-c=LONG]{background:var(--ok);border-color:var(--ok);color:#fff}
    .sbn-chieu button.on[data-c=SHORT]{background:var(--er);border-color:var(--er);color:#fff}
    .sbn-tt{background:var(--bg);border-radius:10px;padding:12px;line-height:1.7;font-size:14px}
    .sbn-tt .lon{font-size:17px;font-weight:700}
    .sbn-nk{font-size:12.5px}.sbn-nk div{padding:6px 0;border-bottom:1px dashed var(--bd)}
  </style>
  <div class="top">
    <div><h1>Tài khoản Binance Futures</h1><span class="sub">Số dư, vị thế, lệnh chờ và đặt lệnh (xem trước → xác nhận). Chỉ quản trị viên.</span></div>
    <span class="sp"></span><button class="btn pri sm" onclick="sbnTai()">Làm mới</button>
  </div>
  <div class="wrap">
    <div id="sbnBanner"></div>
    <div class="card" id="sbnChuaKey" style="display:none">
      <h2>Chưa kết nối</h2>
      <p class="sm">Tạo API key trên Binance (<b>chỉ bật Futures</b>, giới hạn IP, <b>không bật rút tiền</b>), rồi tự dán vào file <code>.env</code> trong thư mục phần mềm:</p>
      <pre>BINANCE_API_KEY=...
BINANCE_API_SECRET=...
BINANCE_TESTNET=1            # 1 = sàn thử (tiền ảo), 0 = tài khoản thật
BINANCE_CHO_DAT_LENH=0       # đổi thành 1 để cho phép đặt lệnh
BINANCE_CHO_DAT_LENH_TU_XA=0 # 1 = cho phép đặt từ điện thoại (Admin)
BINANCE_GIOI_HAN_USD=200     # tối đa mỗi lệnh (USDT, đã tính đòn bẩy)
BINANCE_DON_BAY_TOI_DA=5</pre>
      <p class="sm mu">Lưu file rồi bấm Làm mới. Key và secret chỉ nằm trên máy chủ, không gửi ra trình duyệt.</p>
    </div>
    <div class="card" id="sbnTk" style="display:none"><h2>Tài sản (USDT)</h2><div class="sbn-kv" id="sbnKv"></div></div>
    <div class="card" id="sbnDat" style="display:none">
      <h2>Đặt lệnh</h2>
      <div class="sbn-form">
        <div class="sbn-chieu" id="sbnChieu"><button data-c="LONG" class="on">Mua / Long</button><button data-c="SHORT">Bán / Short</button></div>
        <div class="sbn-2">
          <div><label>Coin</label><input id="sbnSym" value="BTC" autocomplete="off" placeholder="BTC, ETH, SOL…"></div>
          <div><label>Loại lệnh</label><select id="sbnLoai"><option value="MARKET">Thị trường</option><option value="LIMIT">Giới hạn</option></select></div>
        </div>
        <div class="sbn-2">
          <div><label>Giá trị lệnh (USDT, đã tính đòn bẩy)</label><input id="sbnUsd" type="number" min="5" step="5" value="50"></div>
          <div><label>Đòn bẩy</label><input id="sbnLev" type="number" min="1" step="1" value="2"></div>
        </div>
        <div id="sbnGiaO" style="display:none"><label>Giá giới hạn</label><input id="sbnGia" type="number" step="any"></div>
        <div class="sbn-2" id="sbnSlTpO">
          <div><label>Cắt lỗ (giá) <span id="sbnSlPt"></span></label><input id="sbnSl" type="number" step="any" placeholder="không bắt buộc"></div>
          <div><label>Chốt lời (giá) <span id="sbnTpPt"></span></label><input id="sbnTp" type="number" step="any" placeholder="không bắt buộc"></div>
        </div>
        <div class="chips" id="sbnNhanh"><span class="sm mu">Nhanh:</span><span class="chip" data-sl="1" data-tp="2">SL 1% · TP 2%</span><span class="chip" data-sl="2" data-tp="4">SL 2% · TP 4%</span><span class="chip" data-sl="3" data-tp="6">SL 3% · TP 6%</span></div>
        <div class="sm mu" id="sbnGhiChu"></div>
        <button class="btn pri" id="sbnXem" onclick="sbnXemTruoc()">Xem trước lệnh</button>
      </div>
    </div>
    <div class="card" id="sbnVt" style="display:none"><h2>Vị thế đang mở <span class="sp"></span><span class="sm mu" id="sbnVtSo"></span></h2><div id="sbnVtDs"></div></div>
    <div class="card" id="sbnLc" style="display:none"><h2>Lệnh chờ</h2><div id="sbnLcDs"></div></div>
    <div class="card" id="sbnDk" style="display:none"><h2>Cắt lỗ / Chốt lời đang chờ</h2><div id="sbnDkDs"></div></div>
    <div class="card"><h2>Nhật ký lệnh từ phần mềm</h2><div class="sbn-nk" id="sbnNk"><div class="mu">Chưa có lệnh nào.</div></div></div>
  </div>
  <div class="modal" id="sbnModal"><div class="box"><h3 id="sbnMT">Xác nhận lệnh</h3><div id="sbnMB"></div>
    <div class="row" style="justify-content:flex-end;margin-top:12px"><button class="btn" onclick="sbnDong()">Hủy</button><button class="btn pri" id="sbnMOk">Xác nhận đặt lệnh</button></div></div></div>
  <div class="modal" id="sbnSlModal"><div class="box"><h3 id="sbnSlT">Đặt cắt lỗ / chốt lời</h3><div class="sm mu" id="sbnSlMo"></div>
    <div class="sbn-2" style="margin-top:10px"><div><label class="sm mu">Cắt lỗ (giá)</label><input id="sbnSl2" type="number" step="any" style="width:100%"></div>
    <div><label class="sm mu">Chốt lời (giá)</label><input id="sbnTp2" type="number" step="any" style="width:100%"></div></div>
    <div class="row" style="justify-content:flex-end;margin-top:12px"><button class="btn" onclick="$('#sbnSlModal').classList.remove('on')">Hủy</button><button class="btn pri" id="sbnSlOk">Xem trước</button></div></div></div>
</section>
'''

JS = r'''
let sbnTT=null,sbnChieuChon='LONG',sbnHen=null,sbnGiaHt=0;
const sbnSo=(x,n=2)=>Number(x||0).toLocaleString('vi-VN',{maximumFractionDigits:n});
const sbnGia=x=>{x=Number(x||0);return sbnSo(x,x>=100?2:x>=1?4:6)};
function sbnDong(){$('#sbnModal').classList.remove('on');if(sbnHen){clearInterval(sbnHen);sbnHen=null}}
async function sbnTai(){
  let d;try{d=await api('/api/mr/san-binance?lenh=trang_thai')}catch(e){$('#sbnBanner').innerHTML='<div class="sbn-banner that">'+esc(e.message)+'</div>';return}
  sbnTT=d;
  const quyen=d.cho_dat_lenh?(d.tu_may_nay||d.cho_tu_xa?'Đặt lệnh: BẬT':'Đặt lệnh từ xa: TẮT'):'Chỉ xem (đặt lệnh đang TẮT)';
  $('#sbnBanner').innerHTML='<div class="sbn-banner '+(d.testnet?'thu':'that')+'">'+(d.testnet?'SÀN THỬ (tiền ảo)':'⚠ TÀI KHOẢN THẬT')+
    ' · '+quyen+' · Key '+esc(d.key)+(d.hedge?' · Hedge mode':'')+'</div>'+(d.loi?'<div class="sbn-banner that">'+esc(d.loi)+'</div>':'');
  $('#sbnChuaKey').style.display=d.co_key?'none':'';
  const ok=d.co_key&&!d.loi;
  ['sbnTk','sbnVt','sbnLc','sbnDk'].forEach(i=>$('#'+i).style.display=ok?'':'none');
  const coQuyen=d.cho_dat_lenh&&(d.tu_may_nay||d.cho_tu_xa);
  $('#sbnDat').style.display=ok&&d.cho_dat_lenh&&(d.tu_may_nay||d.cho_tu_xa)?'':'none';
  $('#sbnGhiChu').textContent='Tối đa '+sbnSo(d.gioi_han_usd)+' USDT/lệnh · đòn bẩy tối đa '+d.don_bay_toi_da+'x · mã xác nhận hết hạn sau 60 giây.';
  $('#sbnLev').max=d.don_bay_toi_da;
  if(ok){const t=d.tai_khoan;
    $('#sbnKv').innerHTML=[['Số dư ví',t.vi],['Lãi/lỗ chưa chốt',t.lai_lo],['Khả dụng',t.kha_dung],['Ký quỹ đang dùng',t.ky_quy]].map(([l,v],i)=>
      '<div><span class="sm mu">'+l+'</span><b'+(i==1?' style="color:var(--'+(v>=0?'ok':'er')+')"':'')+'>'+(i==1&&v>0?'+':'')+sbnSo(v)+'</b></div>').join('');
    $('#sbnVtSo').textContent=d.vi_the.length+' vị thế';
    $('#sbnVtDs').innerHTML=d.vi_the.length?d.vi_the.map(p=>'<div class="sbn-row"><div class="t"><b>'+esc(p.sym)+'</b> <span class="pill '+(p.chieu=='LONG'?'ok':'er')+'">'+p.chieu+' '+p.don_bay+'x</span>'+
      '<small>KL '+sbnSo(Math.abs(p.so_luong),6)+' · vào '+sbnGia(p.gia_vao)+' · mark '+sbnGia(p.gia_mark)+(p.thanh_ly?' · thanh lý '+sbnGia(p.thanh_ly):'')+'</small></div>'+
      '<div class="sbn-pnl '+(p.lai_lo>=0?'ok':'er')+'">'+(p.lai_lo>0?'+':'')+sbnSo(p.lai_lo)+'</div>'+
      (coQuyen?'<div style="display:flex;flex-direction:column;gap:4px"><button class="btn sm" onclick="sbnMoSlTp(\''+p.sym+'\',\''+p.ps+'\','+p.gia_mark+',\''+p.chieu+'\')">SL/TP</button><button class="btn sm dan" onclick="sbnXemDong(\''+p.sym+'\',\''+p.ps+'\')">Đóng</button></div>':'')+'</div>').join(''):'<div class="mu sm">Không có vị thế nào.</div>';
    const dk=d.lenh_dk||[];
    $('#sbnDkDs').innerHTML=(d.loi_dk?'<div class="sm" style="color:var(--er)">'+esc(d.loi_dk)+'</div>':'')+(dk.length?dk.map(o=>'<div class="sbn-row"><div class="t"><b>'+esc(o.sym)+'</b> <span class="pill '+(o.type=='STOP_MARKET'?'er':'ok')+'">'+(o.type=='STOP_MARKET'?'Cắt lỗ':o.type=='TAKE_PROFIT_MARKET'?'Chốt lời':esc(o.type))+'</span>'+
      '<small>Kích hoạt '+sbnGia(o.trigger)+' (giá Mark) · '+esc(o.side)+' '+(o.dong_het?'toàn bộ':esc(o.so_luong))+(o.ps!='BOTH'?' · '+esc(o.ps):'')+'</small></div>'+
      (coQuyen?'<button class="btn sm" onclick="sbnHuyDk(\''+o.sym+'\','+o.id+')">Hủy</button>':'')+'</div>').join(''):'<div class="mu sm">Không có lệnh cắt lỗ / chốt lời nào.</div>');
    $('#sbnLcDs').innerHTML=d.lenh_cho.length?d.lenh_cho.map(o=>'<div class="sbn-row"><div class="t"><b>'+esc(o.sym)+'</b> <span class="pill '+(o.side=='BUY'?'ok':'er')+'">'+esc(o.side+' '+o.type)+'</span>'+
      '<small>Giá '+sbnGia(o.gia)+' · KL '+esc(o.so_luong)+' · đã khớp '+esc(o.da_khop)+'</small></div>'+
      (d.cho_dat_lenh&&(d.tu_may_nay||d.cho_tu_xa)?'<button class="btn sm" onclick="sbnHuy(\''+o.sym+'\','+o.id+')">Hủy</button>':'')+'</div>').join(''):'<div class="mu sm">Không có lệnh chờ.</div>';
  }
  $('#sbnNk').innerHTML=(d.nhat_ky||[]).length?d.nhat_ky.map(n=>{const p=n.params||{},k=n.ket_qua||{};return '<div>'+new Date(n.ts).toLocaleString('vi-VN')+' · '+(n.testnet?'thử':'<b style="color:var(--er)">THẬT</b>')+' · '+esc(n.kieu)+' '+esc(p.symbol||'')+' '+esc(p.side||'')+' '+esc(p.quantity||'')+
    ' → '+(n.loi?'<span style="color:var(--er)">'+esc(n.loi)+'</span>':esc((k.status||'')+(k.avgPrice&&Number(k.avgPrice)?' @ '+k.avgPrice:'')))+' <span class="mu">('+esc(n.nguoi||'')+')</span></div>'}).join(''):'<div class="mu">Chưa có lệnh nào.</div>';
}
function sbnHienXacNhan(r,tieuDe,dong){
  const t=r.tom_tat;let con=t.het_han_giay;
  $('#sbnMT').textContent=tieuDe;
  $('#sbnMB').innerHTML='<div class="sbn-banner '+(t.testnet?'thu':'that')+'">'+(t.testnet?'Sàn thử – tiền ảo':'⚠ TÀI KHOẢN THẬT – tiền thật')+'</div><div class="sbn-tt">'+dong(t)+
    '<div class="sm mu">Mã xác nhận còn <b id="sbnCon">'+con+'</b> giây.</div></div>';
  $('#sbnModal').classList.add('on');
  if(sbnHen)clearInterval(sbnHen);
  sbnHen=setInterval(()=>{con--;const c=$('#sbnCon');if(c)c.textContent=Math.max(0,con);if(con<=0){sbnDong();toast('Hết hạn xác nhận – hãy xem trước lại',1)}},1000);
  $('#sbnMOk').disabled=false;
  $('#sbnMOk').onclick=async()=>{$('#sbnMOk').disabled=true;
    try{const k=await api('/api/mr/san-binance',{lenh:'xac_nhan',ma_xac_nhan:r.ma_xac_nhan});sbnDong();
      if(k.lenh&&k.lenh.status)toast('Đã gửi lệnh: '+k.lenh.status+(k.lenh.avgPrice&&Number(k.lenh.avgPrice)?' @ '+k.lenh.avgPrice:''));
      (k.dk||[]).forEach(x=>toast('Đã đặt '+x.ten+' @ '+x.trigger));(k.canh_bao||[]).forEach(x=>toast(x,1));}
    catch(e){sbnDong();toast(e.message,1)}
    sbnTai()};
}
async function sbnXemTruoc(){
  const b={lenh:'xem_truoc',sym:$('#sbnSym').value,chieu:sbnChieuChon,loai:$('#sbnLoai').value,usd:$('#sbnUsd').value,don_bay:$('#sbnLev').value,gia:$('#sbnGia').value,sl:$('#sbnSl').value,tp:$('#sbnTp').value};
  $('#sbnXem').disabled=true;
  try{const r=await api('/api/mr/san-binance',b);
    sbnHienXacNhan(r,'Xác nhận '+(r.tom_tat.chieu=='LONG'?'MUA / LONG':'BÁN / SHORT'),t=>
      '<div class="lon" style="color:var(--'+(t.chieu=='LONG'?'ok':'er')+')">'+t.chieu+' '+esc(t.sym)+' · '+t.don_bay+'x</div>'+
      'Loại: '+(t.loai=='MARKET'?'Thị trường':'Giới hạn @ '+sbnGia(t.gia))+'<br>Số lượng: <b>'+esc(t.so_luong)+'</b><br>Giá hiện tại: '+sbnGia(t.gia_hien_tai)+
      '<br>Giá trị lệnh: <b>'+sbnSo(t.gia_tri_usd)+' USDT</b><br>Ký quỹ cần: ~'+sbnSo(t.ky_quy_usd)+' USDT'+sbnDongSlTp(t))}
  catch(e){toast(e.message,1)}
  $('#sbnXem').disabled=false;
}
async function sbnXemDong(sym,ps){
  try{const r=await api('/api/mr/san-binance',{lenh:'xem_dong',sym:sym,position_side:ps});
    sbnHienXacNhan(r,'Đóng vị thế '+sym,t=>'<div class="lon">Đóng '+t.dong+' '+esc(t.sym)+' (lệnh thị trường)</div>Số lượng: <b>'+esc(t.so_luong)+'</b><br>Giá vào: '+sbnGia(t.gia_vao)+
      '<br>Giá hiện tại: '+sbnGia(t.gia_hien_tai)+'<br>Lãi/lỗ tạm tính: <b style="color:var(--'+(t.lai_lo_usd>=0?'ok':'er')+')">'+sbnSo(t.lai_lo_usd)+' USDT</b>')}
  catch(e){toast(e.message,1)}
}
function sbnDongSlTp(t){
  return (t.sl?'<br>Cắt lỗ: <b style="color:var(--er)">'+sbnGia(t.sl)+'</b> (lỗ ≈ '+sbnSo(t.lo_khi_sl)+' USDT)':'<br><span style="color:var(--wa)">⚠ Không có cắt lỗ</span>')+
    (t.tp?'<br>Chốt lời: <b style="color:var(--ok)">'+sbnGia(t.tp)+'</b> (lãi ≈ '+sbnSo(t.lai_khi_tp)+' USDT)':'')+(t.sl||t.tp?'<div class="sm mu">Chưa trừ phí; kích hoạt theo giá Mark.</div>':'');
}
function sbnMoSlTp(sym,ps,gia,chieu){
  $('#sbnSlT').textContent='Cắt lỗ / chốt lời '+sym+' ('+chieu+')';$('#sbnSlMo').textContent='Giá Mark hiện tại '+sbnGia(gia)+'. '+(chieu=='LONG'?'Cắt lỗ phải thấp hơn, chốt lời cao hơn giá hiện tại.':'Cắt lỗ phải cao hơn, chốt lời thấp hơn giá hiện tại.');
  $('#sbnSl2').value='';$('#sbnTp2').value='';$('#sbnSlModal').classList.add('on');
  $('#sbnSlOk').onclick=async()=>{try{const r=await api('/api/mr/san-binance',{lenh:'xem_sltp',sym:sym,position_side:ps,sl:$('#sbnSl2').value,tp:$('#sbnTp2').value});
    $('#sbnSlModal').classList.remove('on');
    sbnHienXacNhan(r,'Xác nhận cắt lỗ / chốt lời',t=>'<div class="lon">'+esc(t.sym)+' '+t.chieu+' · KL '+esc(t.so_luong)+'</div>Giá vào: '+sbnGia(t.gia_vao)+'<br>Giá hiện tại: '+sbnGia(t.gia_hien_tai)+
      (t.sl?'<br>Cắt lỗ: <b style="color:var(--er)">'+sbnGia(t.sl)+'</b>'+(t.lo_khi_sl!=null?' (≈ '+(t.lo_khi_sl>0?'+':'')+sbnSo(t.lo_khi_sl)+' USDT so với giá vào)':''):'')+
      (t.tp?'<br>Chốt lời: <b style="color:var(--ok)">'+sbnGia(t.tp)+'</b>'+(t.lai_khi_tp!=null?' (≈ '+(t.lai_khi_tp>0?'+':'')+sbnSo(t.lai_khi_tp)+' USDT so với giá vào)':''):'')+
      '<div class="sm mu">Kích hoạt theo giá Mark, đóng bằng lệnh thị trường.</div>')}
    catch(e){toast(e.message,1)}};
}
function sbnHuyDk(sym,id){hoi('Hủy cắt lỗ / chốt lời?','Hủy lệnh điều kiện '+id+' của '+sym+'. Vị thế sẽ không còn được bảo vệ ở mức giá này.',async()=>{try{await api('/api/mr/san-binance',{lenh:'huy_lenh_dk',sym:sym,id:id});toast('Đã hủy')}catch(e){toast(e.message,1)}sbnTai()})}
$('#sbnNhanh').addEventListener('click',async e=>{const c=e.target.closest('.chip');if(!c)return;
  let g=0;try{const r=await fetch('https://fapi.binance.com/fapi/v1/ticker/price?symbol='+encodeURIComponent(($('#sbnSym').value||'BTC').toUpperCase().replace(/USDT$/,'')+'USDT'));g=Number((await r.json()).price)}catch(er){}
  if(!g){toast('Không lấy được giá để tính nhanh – hãy nhập tay',1);return}
  const sl=Number(c.dataset.sl)/100,tp=Number(c.dataset.tp)/100,L=sbnChieuChon=='LONG';
  const lam=x=>Number(x.toPrecision(6));
  $('#sbnSl').value=lam(g*(L?1-sl:1+sl));$('#sbnTp').value=lam(g*(L?1+tp:1-tp));$('#sbnSlPt').textContent='(−'+c.dataset.sl+'%)';$('#sbnTpPt').textContent='(+'+c.dataset.tp+'%)'});
$('#sbnLoai').addEventListener('change',e=>{$('#sbnSlTpO').style.display=$('#sbnNhanh').style.display=e.target.value=='LIMIT'?'none':''});
function sbnHuy(sym,id){hoi('Hủy lệnh chờ?','Hủy lệnh '+id+' của '+sym+'.',async()=>{try{await api('/api/mr/san-binance',{lenh:'huy_lenh',sym:sym,id:id});toast('Đã hủy lệnh')}catch(e){toast(e.message,1)}sbnTai()})}
$('#sbnChieu').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;sbnChieuChon=b.dataset.c;$$('#sbnChieu button').forEach(x=>x.classList.toggle('on',x===b))});
$('#sbnLoai').addEventListener('change',e=>{$('#sbnGiaO').style.display=e.target.value=='LIMIT'?'':'none'});
'''

TRANG = dict(
    ma='san-binance',
    ten='Tài khoản Binance',
    icon=ICON,
    thu_tu=14,
    chi_admin=True,
    html=HTML,
    js=JS,
    khi_mo='sbnTai()',
    get={'trang_thai': api_trang_thai},
    post={'xem_truoc': api_xem_truoc, 'xem_dong': api_xem_dong, 'xem_sltp': api_xem_sltp, 'huy_lenh_dk': api_huy_lenh_dk, 'xac_nhan': api_xac_nhan,
          'huy_lenh': api_huy_lenh, 'huy_tat_ca': api_huy_tat_ca},
)
