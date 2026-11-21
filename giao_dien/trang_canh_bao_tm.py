# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "CANH BAO TU DONG" (Q3, 21/11/2026): bat/tat tung loai, gio yen lang, lich su da bao.
Loi o lavita_canh_bao_tm.py. API: GET /api/mr/canh-bao-tm?lenh=tt · POST {lenh:'luu', ...cau hinh}.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_canh_bao_tm as CB   # noqa: E402


def _goc():
    try:
        import trang_coin as T
        return T.GOC
    except Exception:
        return CB.GOC


def _kiem_chung():
    """Bang kiem chung qua khu cho cac coin dang theo doi (reports\\canh_bao_kiem_chung.json)."""
    kc = CB._json(_goc(), 'canh_bao_kiem_chung.json')
    if not kc:
        return None
    ds = []
    for s in CB._watchlist(_goc()):
        x = (kc.get('coin') or {}).get(s) or {}
        for k, v in (x.get('loai') or {}).items():
            if not v.get('n') and k not in ('ngoai_vung_duoi', 'ngoai_vung_tren', 'vung_rong'):
                continue                                 # D2: loai xu huong chua tung xay ra voi coin nay -> khong chiem dong
            ds.append(dict(coin=s, loai=(kc.get('ten') or {}).get(k, k), n=v['n'], ket_luan=v['ket_luan'], khac_nen=v['khac_nen']))
    return dict(tao_luc=kc.get('tao_luc'), ds=ds, ghi_chu=kc.get('ghi_chu'))


def tt(q=None):
    d = CB.doc(_goc())
    return dict(cau_hinh=d['cau_hinh'], cho=len(d['cho']), ghi_chu=CB.GHI_CHU, kiem_chung=_kiem_chung(),
                loai=[dict(ma=k, ten=v[0], uu_tien=v[1], gian_cach_gio=v[2], mo_ta=v[3]) for k, v in CB.LOAI.items()],
                nhat_ky=[dict(luc=x.get('luc'), ten_loai=x.get('ten_loai'), uu_tien=x.get('uu_tien'), tieu_de=x.get('tieu_de'), noi_dung=x.get('noi_dung'),
                              da_gui=x.get('da_gui'), ly_do=x.get('ly_do')) for x in reversed(d['nhat_ky'][-50:])])


def luu(d):
    return dict(cau_hinh=CB.luu_cau_hinh(d or {}, _goc()), thong_bao='Đã lưu')


HTML = r'''<section class="page" id="p-canh-bao-tm">
 <div class="top"><div><h1>Cảnh báo tự động</h1><div class="sub">Phần mềm tự canh các coin đang theo dõi mỗi giờ. Tham khảo, không phải khuyến nghị đầu tư.</div></div></div>
 <div class="wrap">
  <div class="card"><h2>Cài đặt</h2><div id="tmCH" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Chống báo trùng: cùng một loại trên cùng một coin chỉ báo lại sau khoảng giãn cách. Giờ yên lặng: tin ưu tiên thường được gửi sau khi hết giờ yên lặng; tin ưu tiên cao vẫn gửi ngay.
   Cảnh báo giá / vùng do anh tự đặt vẫn ở trang Cảnh báo.</div></div>
  <div class="card"><h2>Lịch sử <span class="mu sm" id="tmCho" style="font-weight:normal"></span></h2><div id="tmNK" class="sm"><span class="mu">…</span></div></div>
  <div class="card"><h2>Kiểm chứng quá khứ: sau cảnh báo, giá đã đi thế nào?</h2><div id="tmKC" class="sm"><span class="mu">…</span></div></div>
 </div>
</section>'''

JS = r'''
let tmD=null;
function tmLuc(ms){if(!ms)return '–';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getHours())+':'+p(d.getMinutes())+' '+p(d.getDate())+'/'+p(d.getMonth()+1)}
function tmVe(){const c=tmD.cau_hinh,yl=c.yen_lang,g=n=>[...Array(24).keys()].map(h=>`<option value="${h}"${h===n?' selected':''}>${h}:00</option>`).join('');
 $('#tmCH').innerHTML=`<label style="display:block;margin:4px 0"><input type="checkbox" data-tm="bat"${c.bat?' checked':''}> <b>Bật cảnh báo tự động</b></label>
  <label style="display:block;margin:4px 0"><input type="checkbox" data-tm="telegram"${c.telegram?' checked':''}> Gửi qua Telegram (tắt = chỉ ghi lịch sử ở đây)</label>
  <table style="margin:8px 0"><thead><tr><th>Bật</th><th>Loại</th><th>Ưu tiên</th><th>Giãn cách</th><th>Ý nghĩa</th></tr></thead><tbody>`+
  tmD.loai.map(l=>`<tr><td><input type="checkbox" data-tml="${esc(l.ma)}"${c.loai[l.ma]?' checked':''}></td><td class="nowrap">${esc(l.ten)}</td><td style="color:${l.uu_tien==='cao'?'var(--er)':'var(--wa)'}">${l.uu_tien==='cao'?'cao':'thường'}</td><td class="nowrap">${l.gian_cach_gio} giờ</td><td class="mu">${esc(l.mo_ta)}</td></tr>`).join('')+
  `</tbody></table><label><input type="checkbox" data-tm="yl"${yl.bat?' checked':''}> Giờ yên lặng từ</label> <select data-tm="tu" style="width:auto;display:inline-block">${g(yl.tu)}</select> đến <select data-tm="den" style="width:auto;display:inline-block">${g(yl.den)}</select><div style="margin-top:8px">Ngưỡng rủi ro danh mục: báo khi rủi ro 1 ngày vượt <input data-tm="ndm" type="number" min="1" max="90" step="1" value="${c.nguong_danh_muc}" style="width:70px;display:inline-block"> % giá trị danh mục</div>`}
async function tmTai(){try{tmD=await api('/api/mr/canh-bao-tm?lenh=tt');tmVe();
 $('#tmCho').textContent=tmD.cho?'· '+tmD.cho+' tin đang chờ hết giờ yên lặng':'';
 $('#tmNK').innerHTML=tmD.nhat_ky.length?'<table><thead><tr><th>Lúc</th><th>Loại</th><th>Nội dung</th><th>Telegram</th></tr></thead><tbody>'+tmD.nhat_ky.map(x=>`<tr><td class="mu nowrap">${tmLuc(x.luc)}</td><td class="nowrap" style="color:${x.uu_tien==='cao'?'var(--er)':'var(--wa)'}">${esc(x.ten_loai||'')}</td><td><b>${esc(x.tieu_de||'')}</b><div class="mu">${esc(x.noi_dung||'')}</div></td><td class="nowrap">${x.da_gui?'đã gửi':esc(x.ly_do||'không gửi')}</td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có cảnh báo nào. Phần mềm kiểm mỗi giờ sau lần cập nhật theo lịch.</span>';
 const k=tmD.kiem_chung;$('#tmKC').innerHTML=k&&k.ds.length?'<table><thead><tr><th>Coin</th><th>Loại cảnh báo</th><th>Số lần</th><th>Kết quả sau đó</th></tr></thead><tbody>'+k.ds.map(x=>`<tr><td>${esc(x.coin.replace('USDT',''))}</td><td class="nowrap">${esc(x.loai)}</td><td>${x.n}</td><td style="color:${x.khac_nen?'inherit':'var(--mu)'}">${esc(x.ket_luan)}</td></tr>`).join('')+'</tbody></table><div class="hint sm">'+esc(k.ghi_chu||'')+' Lập lúc '+tmLuc(k.tao_luc)+'.</div>':'<span class="mu">Chưa đo. Phần mềm tự đo lại mỗi Chủ nhật.</span>';}
 catch(e){$('#tmNK').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#tmCH').addEventListener('change',async()=>{const q=s=>$('#tmCH [data-tm="'+s+'"]'),loai={};$$('#tmCH [data-tml]').forEach(e=>loai[e.dataset.tml]=e.checked);
 try{const r=await api('/api/mr/canh-bao-tm',{lenh:'luu',bat:q('bat').checked,telegram:q('telegram').checked,loai,yen_lang:{bat:q('yl').checked,tu:+q('tu').value,den:+q('den').value},nguong_danh_muc:+q('ndm').value});tmD.cau_hinh=r.cau_hinh;toast(r.thong_bao)}
 catch(e){toast(e.message,1);tmTai()}});
'''

TRANG = dict(
    ma='canh-bao-tm', ten='Cảnh báo tự động', thu_tu=45, html=HTML, js=JS, khi_mo='tmTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.7 21a2 2 0 0 1-3.4 0"/><path d="M2 8c0-2.2.7-4.3 2-6M22 8a10 10 0 0 0-2-6"/></svg>',
    get=dict(tt=tt),
    post=dict(luu=luu),
)
