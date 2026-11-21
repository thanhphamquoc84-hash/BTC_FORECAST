# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "CONG CU RUI RO" (Q5, 21/11/2026): co vi the · kich ban BTC giam · so sanh quy tac · nhat ky quyet dinh.
Loi: lavita_cong_cu.py (thu vien chuan) + lavita_so_sanh.py (pandas, chay bang .venv nhu mo phong P5). Danh muc dung chung voi trang Ra quyet dinh.
API /api/mr/cong-cu: GET tt, co_vi_the · POST nk_them, nk_xoa, so_sanh. Khong noi san, khong dat lenh.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_cong_cu as CC   # noqa: E402
import quyet_dinh as QD       # noqa: E402

VAO = ['ngoai_vung_duoi', 'ngoai_vung_tren', 'pha_dinh', 'giam_manh', 'tren_tb']


def _goc():
    return QD._G['goc']


def _db_path():
    return os.path.join(_goc(), 'data', 'btc.sqlite')


def _coin_tt(c, sym):
    """Gia moi nhat + vung 1 ngay + moc gay xu huong (neu co) de goi y cho may tinh co vi the."""
    g, g_luc, _ = QD._gia_cuoi(c, sym)
    v = (QD._du_bao_moi(c).get(sym) or {}).get('1d') or {}
    moc = None
    try:
        import xu_huong as XH
        XH._gan_mac_dinh()
        h = (((XH._doc_json('xu_huong_hien_tai.json') or {}).get('coin') or {}).get(sym) or {}).get('1d') or {}
        moc = h.get('swing_lo')
    except Exception:
        moc = None
    return dict(coin=sym, gia=g, gia_luc=g_luc, vung_1d={k: v.get(k) for k in ('q05', 'q15', 'q85', 'q95')} if v else None, day_gan_nhat_1d=moc)


def tt(q=None):
    q = q or {}
    try:
        sym = CC.chuan_coin(q.get('coin') or 'BTC')
    except ValueError:
        sym = 'BTCUSDT'
    ds = QD._doc_dm()
    c = QD._db()
    out = dict(co_du_lieu=bool(c), coin=None, kich_ban=None, beta={}, hanh_dong=CC.HANH_DONG, ghi_chu=CC.GHI_CHU,
               nhat_ky=CC.nk_xem(_db_path(), _goc()), so_dong_danh_muc=len(ds))
    if not c:
        return out
    try:
        out['coin'] = _coin_tt(c, sym)
        gt = {}
        for x in ds:
            g = QD._gia_cuoi(c, x['coin'])[0]
            if g:
                gt[x['coin']] = gt.get(x['coin'], 0) + x['so_luong'] * g
    finally:
        c.close()
    if gt:
        b = CC.beta_btc(_db_path(), sorted(gt))
        out['beta'] = b
        out['kich_ban'] = CC.kich_ban_btc(gt, b)
    return out


def co_vi_the(q=None):
    q = q or {}
    vung = None
    c = QD._db()
    if c:
        try:
            vung = _coin_tt(c, CC.chuan_coin(q.get('coin') or 'BTC'))['vung_1d']
        finally:
            c.close()
    return CC.co_vi_the(q.get('von'), q.get('rui_ro'), q.get('gia_vao'), q.get('gia_dung'), q.get('phi') or 0.1, vung)


def nk_them(d):
    CC.nk_them(d or {}, _goc())
    return dict(thong_bao='Đã ghi nhật ký', nhat_ky=CC.nk_xem(_db_path(), _goc()))


def nk_xoa(d):
    CC.nk_xoa((d or {}).get('id'), _goc())
    return dict(thong_bao='Đã xóa', nhat_ky=CC.nk_xem(_db_path(), _goc()))


KHOA_QT = ('vao', 'vao_n', 'vao_pct', 'vung', 'vung_khung', 'ra_giu', 'ra_cat_lo', 'ra_chot_loi')


def so_sanh(d):
    """So 5 dieu kien vao voi CUNG coin, giai doan va cach ra."""
    d = d or {}
    py = QD._py()
    if not py:
        raise RuntimeError('Chưa cài môi trường .venv (cần pandas).')
    chung = {k: d.get(k) for k in ('ngay', 'ra_giu', 'ra_cat_lo', 'ra_chot_loi', 'phi') if d.get(k) not in (None, '')}
    chung.update(coin=CC.chuan_coin(d.get('coin') or 'BTC'), ngau_nhien=100)
    if isinstance(d.get('ds'), list):               # R2: quy tac tu dat (2-5 quy tac, moi cai tham so rieng; cung coin + giai doan)
        if not 2 <= len(d['ds']) <= 5:
            raise ValueError('Cần 2 đến 5 quy tắc để so sánh')
        chung = {k: v for k, v in chung.items() if k in ('coin', 'ngay', 'phi', 'ngau_nhien')}
        ds = []
        for x in d['ds']:
            if not isinstance(x, dict) or x.get('vao') not in VAO:
                raise ValueError('Quy tắc sai dạng')
            ds.append(dict(chung, **{k: x[k] for k in KHOA_QT if x.get(k) not in (None, '')}))
    else:
        vao = [v for v in (d.get('vao') or VAO) if v in VAO][:5]
        if len(vao) < 2:
            raise ValueError('Chọn ít nhất 2 điều kiện vào để so sánh')
        ds = [dict(chung, vao=v) for v in vao]
    r = subprocess.run([py, os.path.join(_goc(), 'lavita_so_sanh.py'), '--db', _db_path()], input=json.dumps(dict(ds=ds)).encode('utf-8'),
                       capture_output=True, timeout=540, cwd=_goc(), env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'),
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        kq = json.loads(r.stdout.decode('utf-8'))
    except ValueError:
        raise RuntimeError('So sánh lỗi: ' + (r.stderr.decode('utf-8', 'replace').strip().splitlines() or ['không rõ'])[-1][:200])
    if not kq.get('co'):
        raise ValueError(kq.get('loi') or 'So sánh lỗi')
    return kq


_O = 'style="width:auto;display:inline-block;padding:4px 6px"'
HTML = r'''<section class="page" id="p-cong-cu">
 <div class="top"><div><h1>Công cụ rủi ro</h1><div class="sub">Cỡ vị thế · kịch bản BTC giảm · so sánh quy tắc · nhật ký quyết định. Không nối sàn, không đặt lệnh. Tham khảo, không phải khuyến nghị đầu tư.</div></div></div>
 <div class="wrap">
  <div class="card"><h2>Máy tính cỡ vị thế (lệnh mua)</h2><div class="sm">
   Coin <input id="ccCoin" value="BTC" size="6" __O__> Vốn <input id="ccVon" size="9" __O__ placeholder="USDT"> Chấp nhận mất tối đa <input id="ccRR" value="1" size="3" __O__> % vốn ·
   Giá vào <input id="ccVao" size="9" __O__> Mốc dừng <input id="ccDung" size="9" __O__> <button class="btn sm pri" id="ccTinh">Tính</button></div>
   <div id="ccGoiY" class="hint sm"></div><div id="ccKQ" class="sm" style="margin-top:8px"></div></div>
  <div class="card"><h2>Nếu BTC giảm… <span class="mu sm" style="font-weight:normal">(danh mục nhập ở trang Ra quyết định)</span></h2><div id="ccKB" class="sm"><span class="mu">…</span></div></div>
  <div class="card"><h2>So sánh 5 cách vào lệnh</h2><div class="sm">
   Coin <input id="ssCoin" value="BTC" size="6" __O__> Số ngày <input id="ssNgay" value="365" size="4" __O__> Giữ tối đa <input id="ssGiu" value="72" size="4" __O__> giờ ·
   Cắt lỗ <input id="ssCL" value="0" size="3" __O__> % · Chốt lời <input id="ssCLoi" value="0" size="3" __O__> % (0 = không dùng) <button class="btn sm pri" id="ssChay">So sánh</button></div>
   <div class="hint sm">Cùng coin, cùng giai đoạn, cùng cách ra; chỉ khác điều kiện vào. Có phí và trượt giá. Xếp hạng theo nửa đầu rồi xem nửa sau để biết thứ hạng có giữ được không. Máy đang bận có thể mất vài phút.</div>
   <div id="ssKQ" class="sm" style="margin-top:8px"></div>
   <details style="margin-top:10px"><summary style="cursor:pointer"><b>Hoặc so sánh quy tắc tự đặt (2–5 quy tắc, tham số riêng)</b></summary>
    <div class="sm" style="margin-top:6px">Dùng coin và số ngày ở trên. "N giờ" và "X %" chỉ dùng cho cách vào có ghi N, X; vùng 70/90 chỉ dùng cho cách vào theo vùng (khung 1 ngày).</div>
    <div id="ssQT" class="sm" style="overflow-x:auto;margin-top:6px"></div>
    <div style="margin-top:6px"><button class="btn sm" id="ssThem">+ Thêm quy tắc</button> <button class="btn sm pri" id="ssChay2">So sánh quy tắc tự đặt</button></div>
    <div id="ssKQ2" class="sm" style="margin-top:8px"></div></details></div>
  <div class="card"><h2>Nhật ký quyết định</h2><div class="sm">
   Coin <input id="nkCoin" value="BTC" size="6" __O__> <select id="nkHD" __O__></select> Giá lúc quyết định <input id="nkGia" size="9" __O__> Mốc dừng (nếu có) <input id="nkDung" size="9" __O__><br>
   <input id="nkLyDo" placeholder="Lý do (bắt buộc): vì sao quyết định như vậy?" style="width:100%;margin-top:6px"> <input id="nkKV" placeholder="Kỳ vọng / điều kiện sẽ đổi ý (tùy chọn)" style="width:100%;margin-top:6px">
   <div style="margin-top:6px"><button class="btn sm pri" id="nkGhi">Ghi nhật ký</button></div></div>
   <div id="nkDS" class="sm" style="margin-top:10px"><span class="mu">…</span></div></div>
 </div>
</section>'''.replace('__O__', _O)

JS = r'''
const ccSo=(v,n=2)=>v==null?'–':Number(v).toLocaleString('vi-VN',{maximumFractionDigits:n});
const ccPt=(v,d=1)=>v==null?'–':(v>=0?'+':'')+(v*100).toFixed(d).replace('.',',')+'%';
function ccLuc(ms){const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function ccVeNK(ds){$('#nkDS').innerHTML=ds.length?'<table><thead><tr><th>Lúc</th><th>Coin</th><th>Quyết định</th><th>Lý do / kỳ vọng</th><th>Đối chiếu đến nay</th><th></th></tr></thead><tbody>'+ds.map(x=>`<tr><td class="mu nowrap">${ccLuc(x.luc)}</td><td>${esc(x.coin.replace('USDT',''))}</td><td class="nowrap">${esc(ccHD[x.hanh_dong]||x.hanh_dong)}<div class="mu">giá ${ccSo(x.gia,6)}${x.moc_dung?' · dừng '+ccSo(x.moc_dung,6):''}</div></td><td>${esc(x.ly_do)}${x.ky_vong?'<div class="mu">'+esc(x.ky_vong)+'</div>':''}</td><td>${esc(x.nhan_xet)}</td><td><button class="btn sm" data-nkx="${esc(x.id)}">Xóa</button></td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có dòng nào. Ghi lý do TRƯỚC khi biết kết quả để sau này đối chiếu trung thực.</span>'}
let ccHD={};
async function ccTai(){try{const d=await api('/api/mr/cong-cu?lenh=tt&coin='+encodeURIComponent($('#ccCoin').value||'BTC'));ccHD=d.hanh_dong;
 if(!$('#nkHD').options.length)$('#nkHD').innerHTML=Object.entries(ccHD).map(([k,v])=>`<option value="${k}">${esc(v)}</option>`).join('');
 const c=d.coin;if(c&&c.gia){if(!$('#ccVao').value)$('#ccVao').value=c.gia;if(!$('#nkGia').value)$('#nkGia').value=c.gia;
  $('#ccGoiY').innerHTML='Giá mới nhất '+ccSo(c.gia,6)+(c.vung_1d?' · vùng 1 ngày: 70% '+ccSo(c.vung_1d.q15,6)+' – '+ccSo(c.vung_1d.q85,6)+', 90% '+ccSo(c.vung_1d.q05,6)+' – '+ccSo(c.vung_1d.q95,6):' · chưa có vùng 1 ngày')+(c.day_gan_nhat_1d?' · đáy gần nhất khung ngày: '+ccSo(c.day_gan_nhat_1d,6):'')+'. Mốc dừng do anh tự chọn.'}
 const k=d.kich_ban;$('#ccKB').innerHTML=!d.so_dong_danh_muc?'<span class="mu">Chưa nhập danh mục (trang Ra quyết định → Danh mục).</span>':!k||!k.co?'<span class="mu">Chưa đủ dữ liệu để tính.</span>':
  `<div>Danh mục hiện ${ccSo(k.tong)} USDT · độ nhạy với BTC (beta) ${ccSo(k.beta_danh_muc)}: BTC đổi 1% thì danh mục thường đổi khoảng ${ccSo(k.beta_danh_muc)}%.</div><table style="margin-top:6px"><thead><tr><th>BTC</th><th>Danh mục ước mất</th><th>%</th><th>Mất nhiều nhất ở</th></tr></thead><tbody>`+k.ds.map(x=>`<tr><td>${ccPt(x.btc,0)}</td><td style="color:var(--er)">${ccSo(x.mat)} USDT</td><td>${ccPt(x.mat_pct)}</td><td class="mu">${x.nang_nhat.map(y=>esc(y[0].replace('USDT',''))+' '+ccSo(y[1])).join(' · ')}</td></tr>`).join('')+'</tbody></table>'+
  (k.thieu.length?'<div style="color:var(--wa)">Không tính được (thiếu lịch sử): '+esc(k.thieu.map(s=>s.replace('USDT','')).join(', '))+' – phần tính được chiếm '+ccPt(k.phan_tinh_duoc,0).replace('+','')+' danh mục.</div>':'')+'<div class="hint sm">'+esc(k.ghi_chu)+'</div>';
 ccVeNK(d.nhat_ky)}catch(e){$('#ccKB').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#ccCoin').addEventListener('change',()=>{$('#ccVao').value='';ccTai()});
$('#ccTinh').onclick=async()=>{try{const q=new URLSearchParams({lenh:'co_vi_the',coin:$('#ccCoin').value,von:$('#ccVon').value,rui_ro:$('#ccRR').value,gia_vao:$('#ccVao').value,gia_dung:$('#ccDung').value});
 const r=await api('/api/mr/cong-cu?'+q);$('#ccKQ').innerHTML=`<div>Mua tối đa <b>${ccSo(r.so_luong,6)}</b> ${esc($('#ccCoin').value.toUpperCase())} ≈ <b>${ccSo(r.gia_tri)} USDT</b> (${ccPt(r.ty_le_von,0).replace('+','')} vốn). Mốc dừng cách giá vào ${ccPt(-r.khoang_dung)}; nếu chạm mốc, mất khoảng <b>${ccSo(r.mat_neu_cham)} USDT</b> (đã tính phí 2 đầu).</div>`+r.canh_bao.map(c=>'<div style="color:var(--wa)">⚠ '+esc(c)+'</div>').join('')+'<div class="hint sm">'+esc(r.ghi_chu)+'</div>'}
 catch(e){$('#ccKQ').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}};
const ssVAO={ngoai_vung_duoi:'Giá dưới cạnh dưới vùng',ngoai_vung_tren:'Giá trên cạnh trên vùng',pha_dinh:'Vượt đỉnh N giờ',giam_manh:'Giảm ≥ X% trong N giờ',tren_tb:'Cắt lên trung bình N giờ'};
let ssDS=[{vao:'ngoai_vung_duoi',vao_n:24,vao_pct:10,vung:90,ra_giu:72,ra_cat_lo:0,ra_chot_loi:0},{vao:'pha_dinh',vao_n:24,vao_pct:10,vung:90,ra_giu:72,ra_cat_lo:5,ra_chot_loi:10}];
function ssVeQT(){const o='style="width:70px;padding:3px 5px"';$('#ssQT').innerHTML='<table><thead><tr><th>#</th><th>Cách vào</th><th>N giờ</th><th>X %</th><th>Vùng</th><th>Giữ tối đa (giờ)</th><th>Cắt lỗ %</th><th>Chốt lời %</th><th></th></tr></thead><tbody>'+ssDS.map((r,i)=>`<tr data-ssi="${i}"><td>${i+1}</td><td><select data-k="vao" style="width:auto;padding:3px 5px">${Object.entries(ssVAO).map(([k,v])=>`<option value="${k}"${k===r.vao?' selected':''}>${esc(v)}</option>`).join('')}</select></td><td><input data-k="vao_n" value="${r.vao_n}" ${o}></td><td><input data-k="vao_pct" value="${r.vao_pct}" ${o}></td><td><select data-k="vung" style="width:auto;padding:3px 5px"><option${r.vung==90?' selected':''}>90</option><option${r.vung==70?' selected':''}>70</option></select></td><td><input data-k="ra_giu" value="${r.ra_giu}" ${o}></td><td><input data-k="ra_cat_lo" value="${r.ra_cat_lo}" ${o}></td><td><input data-k="ra_chot_loi" value="${r.ra_chot_loi}" ${o}></td><td>${ssDS.length>2?'<button class="btn sm" data-ssx="1">Bỏ</button>':''}</td></tr>`).join('')+'</tbody></table>'}
function ssDoc(){$$('#ssQT tr[data-ssi]').forEach(tr=>{const r=ssDS[+tr.dataset.ssi];tr.querySelectorAll('[data-k]').forEach(e=>{r[e.dataset.k]=e.dataset.k==='vao'?e.value:+String(e.value).replace(',','.')})})}
ssVeQT();
$('#ssThem').onclick=()=>{ssDoc();if(ssDS.length>=5)return toast('Tối đa 5 quy tắc',1);ssDS.push(Object.assign({},ssDS[ssDS.length-1]));ssVeQT()};
$('#ssQT').addEventListener('click',e=>{const b=e.target.closest('[data-ssx]');if(!b)return;ssDoc();ssDS.splice(+b.closest('tr').dataset.ssi,1);ssVeQT()});
$('#ssChay2').onclick=()=>{ssDoc();ssChayChung($('#ssChay2'),$('#ssKQ2'),'So sánh quy tắc tự đặt',{lenh:'so_sanh',coin:$('#ssCoin').value,ngay:$('#ssNgay').value,ds:ssDS})};
$('#ssChay').onclick=()=>ssChayChung($('#ssChay'),$('#ssKQ'),'So sánh',{lenh:'so_sanh',coin:$('#ssCoin').value,ngay:$('#ssNgay').value,ra_giu:$('#ssGiu').value,ra_cat_lo:$('#ssCL').value,ra_chot_loi:$('#ssCLoi').value});
async function ssChayChung(b,kq,nhan,than){b.disabled=true;b.textContent='Đang chạy…';kq.innerHTML='<span class="mu">Đang mô phỏng…</span>';
 try{const r=await api('/api/mr/cong-cu',than);
  const m=v=>v==null?'':'color:'+(v>=0?'var(--ok)':'var(--er)');
  kq.innerHTML='<table><thead><tr><th>Quy tắc</th><th>Số lệnh</th><th>Lãi cả kỳ</th><th>Mua rồi giữ</th><th>Sụt giảm lớn nhất</th><th>Tỷ lệ thắng</th><th>Hơn ngẫu nhiên</th><th>Nửa đầu</th><th>Nửa sau</th></tr></thead><tbody>'+
   r.ds.map(x=>x.co?`<tr><td>${esc(x.ten)}</td><td>${x.so_lenh}</td><td style="${m(x.lai)}">${ccPt(x.lai)}</td><td>${ccPt(x.mua_giu)}</td><td>${ccPt(x.sut_giam)}</td><td>${x.ty_le_thang==null?'–':ccPt(x.ty_le_thang,0).replace('+','')}</td><td>${x.hon_ngau_nhien==null?'–':ccPt(x.hon_ngau_nhien,0).replace('+','')}</td><td style="${m(x.nua_dau)}">${ccPt(x.nua_dau)}</td><td style="${m(x.nua_sau)}">${ccPt(x.nua_sau)}</td></tr>`:`<tr><td>${esc(x.ten)}</td><td colspan="8" class="mu">${esc(x.loi)}</td></tr>`).join('')+'</tbody></table>'+
   '<ul style="margin:8px 0 0 18px;padding:0">'+r.nhan_xet.map(c=>'<li>'+esc(c)+'</li>').join('')+'</ul>'}
 catch(e){kq.innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}b.disabled=false;b.textContent=nhan}
$('#nkGhi').onclick=async()=>{try{const r=await api('/api/mr/cong-cu',{lenh:'nk_them',coin:$('#nkCoin').value,hanh_dong:$('#nkHD').value,gia:$('#nkGia').value,moc_dung:$('#nkDung').value,ly_do:$('#nkLyDo').value,ky_vong:$('#nkKV').value});
 toast(r.thong_bao);$('#nkLyDo').value='';$('#nkKV').value='';ccVeNK(r.nhat_ky)}catch(e){toast(e.message,1)}};
$('#nkDS').addEventListener('click',e=>{const b=e.target.closest('[data-nkx]');if(b)hoi('Xóa dòng nhật ký?','Không khôi phục được.',async()=>{try{const r=await api('/api/mr/cong-cu',{lenh:'nk_xoa',id:b.dataset.nkx});toast(r.thong_bao);ccVeNK(r.nhat_ky)}catch(x){toast(x.message,1)}})});
'''

TRANG = dict(
    ma='cong-cu', ten='Công cụ rủi ro', thu_tu=36, html=HTML, js=JS, khi_mo='ccTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 10h2M12 10h2M16 10h0M8 14h2M12 14h2M8 18h2M12 18h4"/></svg>',
    get=dict(tt=tt, co_vi_the=co_vi_the),
    post=dict(nk_them=nk_them, nk_xoa=nk_xoa, so_sanh=so_sanh),
)
