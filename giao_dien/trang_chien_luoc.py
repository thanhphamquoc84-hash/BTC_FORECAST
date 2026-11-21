# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "CHIEN LUOC THEO COIN" (R1, 21/11/2026): ket qua kiem thu ngoai mau cua bo 27 quy tac co dinh cho tung coin top 50.
Loi: lavita_chien_luoc.py (pandas, chay bang .venv). Trang chi DOC reports\chien_luoc\ket_qua.json; nut "Chay lai" chay nen.
API /api/mr/chien-luoc: GET tt · POST chay.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import xu_huong as XH   # noqa: E402

NHAN = {'dat': 'ĐẠT', 'chua_du': 'CHƯA ĐỦ BẰNG CHỨNG', 'khong_dat': 'KHÔNG ĐẠT', 'khong_du_du_lieu': 'KHÔNG ĐỦ DỮ LIỆU'}
THU_TU = {'dat': 0, 'chua_du': 1, 'khong_dat': 2, 'khong_du_du_lieu': 3}


def _doc(goc):
    try:
        with open(os.path.join(goc, 'reports', 'chien_luoc', 'ket_qua.json'), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def tt(q=None):
    XH._gan_mac_dinh()
    d = _doc(XH._G['goc'])
    if not d:
        return dict(co=False, nhan=NHAN)
    uni = XH._universe()
    w = set(XH._G['watchlist']() if XH._G['watchlist'] else [])
    for x in d['ds']:
        x['ten_coin'] = uni.get(x['coin'], {}).get('name', '')
        x['hang'] = uni.get(x['coin'], {}).get('rank')
        x['theo_doi'] = x['coin'] in w
    d['ds'].sort(key=lambda x: (THU_TU.get(x['nhan'], 9), x.get('hang') or 999))
    d.update(co=True, nhan=NHAN)
    return d


def tin_hieu(goc=None):
    """Cac coin DAT dang thoa dieu kien vao (dung cho bot / canh bao). -> ds dict(coin, ten, ...)"""
    XH._gan_mac_dinh()
    d = _doc(goc or XH._G['goc']) or {}
    return [x for x in d.get('ds', []) if x.get('nhan') == 'dat' and (x.get('hien_tai') or {}).get('dieu_kien_vao')]


def chay(d=None):
    XH._gan_mac_dinh()
    if not XH._G['bat_dau']:
        raise RuntimeError('Chưa gắn trình chạy việc nền')
    if XH._G['can_venv']:
        XH._G['can_venv']()
    return XH._G['bat_dau']('Chiến lược: kiểm thử 27 quy tắc × top 50 (vài phút)', [[XH._G['py'](), 'lavita_chien_luoc.py']])


HTML = r'''<section class="page" id="p-chien-luoc">
 <div class="top"><div><h1>Chiến lược theo coin</h1><div class="sub">Kết quả kiểm thử NGOÀI MẪU của bộ quy tắc cố định cho từng coin. Kết quả quá khứ, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><button class="btn sm" id="clChay">Chạy lại kiểm thử</button></div>
 <div class="wrap">
  <div class="card"><h2>Cách kiểm thử <span class="mu sm" id="clLuc" style="font-weight:normal"></span></h2><div class="sm" id="clCach"></div></div>
  <div class="card"><h2>Kết quả <span class="mu sm" id="clDem" style="font-weight:normal"></span></h2><div id="clBang" class="sm" style="overflow-x:auto"><span class="mu">…</span></div></div>
 </div>
</section>'''

JS = r'''
const clPt=(v,d=1)=>v==null?'–':(v>=0?'+':'')+(v*100).toFixed(d).replace('.',',')+'%',clP0=v=>v==null?'–':(v*100).toFixed(0)+'%';
const clMau={dat:'var(--ok)',chua_du:'var(--wa)',khong_dat:'var(--er)',khong_du_du_lieu:'var(--mu)'};
function clLuc(ms){if(!ms)return '–';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function clNg(ms){const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getDate())+'/'+p(d.getMonth()+1)+'/'+String(d.getFullYear()).slice(2)}
async function clTai(){try{const d=await api('/api/mr/chien-luoc?lenh=tt');
 if(!d.co){$('#clBang').innerHTML='<span class="mu">Chưa có kết quả. Bấm "Chạy lại kiểm thử" (vài phút, chạy nền).</span>';$('#clCach').textContent='';return}
 const t=d.tham_so;$('#clLuc').textContent='· lập lúc '+clLuc(d.tao_luc)+(d.dang_chay?' · ĐANG CHẠY '+d.dang_chay:'');
 $('#clCach').innerHTML=`<ul style="margin:4px 0 4px 18px;padding:0"><li><b>${d.so_quy_tac} quy tắc cố định</b> (9 cách vào × 3 cách ra), chỉ mua, có phí và trượt giá, khớp lệnh ở nến sau.</li><li><b>Chọn trên quá khứ, chấm trên phần chưa thấy:</b> mỗi ${t.ngay_cham} ngày, chọn quy tắc tốt nhất của ${t.ngay_chon} ngày trước đó rồi chỉ tính lệnh của ${t.ngay_cham} ngày sau. Không quy tắc nào lãi thì đứng ngoài đoạn đó. Mọi con số dưới đây là ngoài mẫu.</li><li><b>So với may rủi:</b> ${d.ngau_nhien} lần vào lệnh ngẫu nhiên cùng tần suất, cùng cách ra; hiệu chỉnh vì thử nhiều coin (tỷ lệ phát hiện sai ${clP0(t.fdr)}).</li><li><b>ĐẠT</b> khi: ≥ ${t.lenh_toi_thieu} lệnh, lãi trung bình mỗi lệnh dương, cả hai nửa giai đoạn đều lãi, và hơn ngẫu nhiên sau hiệu chỉnh.</li></ul><div class="hint sm">Tỷ lệ thắng cao chưa đủ: xem cùng "Lãi TB mỗi lệnh". ${esc(d.ghi_chu)}</div>`;
 $('#clDem').textContent='· ĐẠT '+d.dem.dat+' · chưa đủ bằng chứng '+d.dem.chua_du+' · không đạt '+d.dem.khong_dat+' · không đủ dữ liệu '+d.dem.khong_du_du_lieu;
 $('#clBang').innerHTML='<table><thead><tr><th>Coin</th><th>Nhãn</th><th>Số lệnh</th><th>Tỷ lệ thắng (khoảng 95%)</th><th>Lãi TB mỗi lệnh</th><th>Lãi gộp</th><th>Mua rồi giữ</th><th>Sụt giảm lớn nhất</th><th>Hơn ngẫu nhiên</th><th>Quy tắc cho đoạn hiện tại</th></tr></thead><tbody>'+d.ds.map(x=>{const m=x.ngoai_mau,h=x.hien_tai;
  if(!x.co)return `<tr><td><b>${esc(x.coin.replace('USDT',''))}</b></td><td style="color:var(--mu)">${esc(d.nhan[x.nhan])}</td><td colspan="8" class="mu">${esc(x.ly_do||'')}</td></tr>`;
  return `<tr title="${esc(x.ly_do_nhan)} · ${clNg(x.tu)} – ${clNg(x.den)}, ${x.so_doan} đoạn (${x.doan_dung_ngoai} đoạn đứng ngoài)"><td><b>${esc(x.coin.replace('USDT',''))}</b>${x.theo_doi?' ★':''}</td><td style="color:${clMau[x.nhan]};font-weight:600" class="nowrap">${esc(d.nhan[x.nhan])}</td><td>${m.so_lenh}</td><td class="nowrap">${m.so_lenh?clP0(m.ty_le_thang)+' ('+clP0(m.khoang[0])+'–'+clP0(m.khoang[1])+')':'–'}</td><td style="color:${m.lai_tb>0?'var(--ok)':'var(--er)'}">${clPt(m.lai_tb,2)}</td><td style="color:${m.lai>0?'var(--ok)':'var(--er)'}">${clPt(m.lai)}</td><td>${clPt(x.mua_giu)}</td><td>${clPt(m.sut_giam)}</td><td>${x.p_ngau_nhien==null?'–':clP0(1-x.p_ngau_nhien)}</td><td class="mu">${h?esc(h.ten)+(h.dieu_kien_vao?(x.nhan==='dat'?' <b style="color:var(--in)">· điều kiện vào đang thỏa</b>':' · điều kiện vào đang thỏa (quy tắc chưa đạt kiểm thử)'):''):'đứng ngoài (không quy tắc nào lãi trong '+t.ngay_chon+' ngày qua)'}</td></tr><tr><td></td><td colspan="9" class="mu" style="padding-top:0">${esc(x.ly_do_nhan)}</td></tr>`}).join('')+'</tbody></table>'}
 catch(e){$('#clBang').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#clChay').onclick=()=>hoi('Chạy lại kiểm thử chiến lược?','Chạy nền vài phút trên dữ liệu đã tải (không gọi mạng). Kết quả cũ được thay.',async()=>{try{const r=await api('/api/mr/chien-luoc',{lenh:'chay'});toast(r.thong_bao||'Đã bắt đầu');setTimeout(clTai,20000)}catch(e){toast(e.message,1)}});
'''

TRANG = dict(
    ma='chien-luoc', ten='Chiến lược theo coin', thu_tu=34, html=HTML, js=JS, khi_mo='clTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>',
    get=dict(tt=tt),
    post=dict(chay=chay),
)
