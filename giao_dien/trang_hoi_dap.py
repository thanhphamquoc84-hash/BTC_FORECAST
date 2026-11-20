# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "HOI - DAP" + THE "DOC KET QUA" o trang Chi tiet coin (Q1, 21/11/2026)

Khung nhieu trang tu nap (trang_*.py). Loi dien giai o dien_giai.py (ham thuan); module nay chi gom so lieu that:
  xu_huong.dong_coin (xu huong + vung + do dung da do)  +  du bao cu 1 ngay / 1 tuan truoc trong data\btc.sqlite (chi doc).
API: GET /api/mr/hoi-dap?lenh=doc&coin=BTCUSDT  -> dien giai 1 coin (+ van ban thuan)
     GET /api/mr/hoi-dap?lenh=hoi_dap            -> cau hoi hay gap, vi du bang so cua coin dau danh sach theo doi
"""
import os, sqlite3, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dien_giai as DG   # noqa: E402
import xu_huong as XH    # noqa: E402

NGAY = 86400000


def _vung_truoc(sym, bay_gio=None):
    """Du bao cu cua khung 1d, 1w lap quanh 1 ngay / 1 tuan truoc (lech toi da 3 gio / 12 gio). Khong co -> bo trong."""
    p = os.path.join(XH._G['goc'], 'data', 'btc.sqlite')
    out = {}
    if not os.path.isfile(p):
        return out
    bay_gio = bay_gio or int(time.time() * 1000)
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=5)
    try:
        c.row_factory = sqlite3.Row
        moi = c.execute('SELECT MAX(created_ts) m FROM forecasts WHERE symbol=?', (sym,)).fetchone()['m']
        if not moi:
            return out
        for h in ('1d', '1w'):
            for nhan, lui, lech in (('1 ngày trước', NGAY, 3 * 3600000), ('1 tuần trước', 7 * NGAY, 12 * 3600000)):
                r = c.execute('SELECT created_ts, price_now gia, q15, q85 FROM forecasts WHERE symbol=? AND horizon=? AND created_ts BETWEEN ? AND ? '
                              'ORDER BY ABS(created_ts-?) LIMIT 1', (sym, h, moi - lui - lech, moi - lui + lech, moi - lui)).fetchone()
                if r:
                    out.setdefault(h, {})[nhan] = dict(r)
    finally:
        c.close()
    return out


def _dien_giai(sym):
    XH._gan_mac_dinh()
    ht, kc, kd = XH._doc_json('xu_huong_hien_tai.json'), XH._doc_json('xu_huong.json'), XH._doc_json('kiem_dinh_lui.json')
    dong = XH.dong_coin(sym, ht, kc, kd, XH._du_bao(sym))
    return DG.dien_giai(sym, dong, _vung_truoc(sym), int(time.time() * 1000))


def _coin(q):
    XH._gan_mac_dinh()
    w = XH._G['watchlist']() if XH._G['watchlist'] else ['BTCUSDT']
    sym = ((q or {}).get('coin') or '').upper().strip()
    if not sym.isalnum() or len(sym) > 20:
        sym = ''
    return sym or (w[0] if w else 'BTCUSDT')


def doc(q=None):
    dg = _dien_giai(_coin(q))
    dg['van_ban'] = DG.van_ban(dg)
    return dg


def hoi_dap(q=None):
    dg = _dien_giai(_coin(q))
    return dict(coin=dg['coin'], ten=dg['ten'], co=dg['co'], ds=DG.hoi_dap(dg if dg['co'] else None), ghi_chu=DG.GHI_CHU)


HTML = r'''<section class="page" id="p-hoi-dap">
 <div class="top"><div><h1>Hỏi – đáp</h1><div class="sub">Cách đọc các con số, ví dụ bằng số liệu thật hôm nay. Tham khảo, không phải khuyến nghị đầu tư.</div></div></div>
 <div class="wrap"><div class="card"><h2>Câu hỏi hay gặp <span class="mu sm" id="hdCoin" style="font-weight:normal"></span></h2><div id="hdDS" class="sm"><span class="mu">…</span></div></div></div>
</section>'''

JS = r'''
async function hdTai(){try{const d=await api('/api/mr/hoi-dap?lenh=hoi_dap');
 $('#hdCoin').textContent=d.co?'· ví dụ lấy số của '+d.ten:'· chưa có số liệu để làm ví dụ';
 $('#hdDS').innerHTML=d.ds.map((x,i)=>`<details style="border-bottom:1px solid var(--bd);padding:8px 0"${i<2?' open':''}><summary style="cursor:pointer;font-weight:600">${i+1}. ${esc(x.hoi)}</summary><div style="margin:6px 0 2px 16px">${esc(x.dap)}${x.vi_du?'<div class="mu" style="margin-top:4px">Ví dụ hôm nay: '+esc(x.vi_du)+'</div>':''}</div></details>`).join('')+'<div class="hint sm" style="margin-top:8px">'+esc(d.ghi_chu)+'</div>'}
 catch(e){$('#hdDS').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
function dgUl(a){return '<ul style="margin:4px 0 8px 18px;padding:0">'+a.map(x=>'<li style="margin:2px 0">'+esc(x)+'</li>').join('')+'</ul>'}
const dgMau={cao:'var(--ok)',vua:'var(--wa)',thap:'var(--er)',chua:'var(--mu)'};
async function dgTai(){const sel=$('#cnCTSel'),e=$('#dgNoiDung');if(!sel||!e||!sel.value)return;const sym=sel.value;
 try{const d=await api('/api/mr/hoi-dap?lenh=doc&coin='+encodeURIComponent(sym));if(sel.value!==sym)return;
  let s=dgUl(d.tom_tat);
  if(d.luu_y.length)s+='<div style="color:var(--wa);font-weight:600">Lưu ý</div>'+dgUl(d.luu_y);
  s+=d.khung.map(k=>`<details style="border-top:1px solid var(--bd);padding:6px 0"><summary style="cursor:pointer"><b>Khung ${esc(k.ten)}</b>${k.xu_huong?' · '+esc(k.xu_huong):''}${k.tin?' · mức tin của vùng: <span style="color:'+(dgMau[k.tin.ma]||'inherit')+'">'+esc(k.tin.chu)+'</span>':''}</summary>${dgUl(k.cau)}</details>`).join('');
  if(d.kich_ban.length)s+='<details style="border-top:1px solid var(--bd);padding:6px 0"><summary style="cursor:pointer"><b>Nếu – thì</b></summary>'+dgUl(d.kich_ban)+'</details>';
  if(d.thay_doi.length)s+='<details style="border-top:1px solid var(--bd);padding:6px 0"><summary style="cursor:pointer"><b>Thay đổi so với trước</b></summary>'+dgUl(d.thay_doi)+'</details>';
  e.innerHTML=s+'<div class="hint sm">'+esc(d.ghi_chu)+' Cách đọc: trang <a href="#hoi-dap">Hỏi – đáp</a>.</div>'}
 catch(x){e.innerHTML='<span style="color:var(--er)">'+esc(x.message)+'</span>'}}
function dgGan(){const the=$('#cnCTThe');if(!the||$('#dgThe'))return;
 the.insertAdjacentHTML('afterend','<div class="card" style="margin-bottom:16px" id="dgThe"><h2>Đọc kết quả</h2><div id="dgNoiDung" class="sm"><span class="mu">…</span></div></div>');
 const sel=$('#cnCTSel');sel.addEventListener('change',dgTai);new MutationObserver(()=>{if(sel.value&&!dgGan.xong){dgGan.xong=1;dgTai()}}).observe(sel,{childList:true});
 if(sel.value){dgGan.xong=1;dgTai()}
 setInterval(()=>{if(document.visibilityState==='visible'&&typeof trang!=='undefined'&&trang==='chi-tiet')dgTai()},300000)}
'''

TRANG = dict(
    ma='hoi-dap', ten='Hỏi – đáp', thu_tu=85, html=HTML, js=JS, khi_mo='hdTai()', khoi_dong='dgGan()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/></svg>',
    get=dict(doc=doc, hoi_dap=hoi_dap),
    post={},
)
