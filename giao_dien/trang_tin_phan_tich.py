# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "TIN & PHAN TICH" (01/01/2027): bai moi tu blog ca nhan, trang phan tich, trang tin,
tin bao thuat lai loi nguoi noi tieng tren X (nguon_phan_tich.py) va kenh Telegram cong khai (tin_telegram.py).
Loc theo coin, so ngay, nhom. Moi nguon loi hien rieng, nguon khac van hien. Noi dung bai la du lieu chua kiem chung.
"""
import re, time
from concurrent.futures import ThreadPoolExecutor

import nguon_phan_tich as PT
import tin_telegram as TG

NHOM = dict(PT.NHOM, telegram='Kênh Telegram')
MIEN_TRU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'


def _telegram(ngay, now):
    bai, loi = TG.doc_nhieu(gio=ngay * 24, now=now)
    ra = []
    for b in bai:
        dong = b['noi_dung'].split('\n')
        ra.append(dict(t=b['t'], gio_vn=b['gio_vn'], nhom='telegram', nguon='@' + b['kenh'], tieu_de=PT.chu_tron(dong[0], 220),
                       mo_ta=PT.chu_tron(' '.join(dong[1:]), 300), link=b['link']))
    return ra, {'@' + k: v for k, v in loi.items()}


def api_xem(q=None):
    q = q or {}
    ma = (q.get('coin') or '').strip().upper()
    if ma and not re.fullmatch(r'[A-Z0-9]{1,15}', ma):
        raise ValueError('Mã coin chỉ gồm chữ và số, ví dụ BTC, ETH.')
    try:
        ngay = min(30.0, max(1.0, float(q.get('ngay') or 7)))
    except ValueError:
        ngay = 7.0
    nhom = q.get('nhom') or ''
    if nhom and nhom not in NHOM:
        raise ValueError('Nhóm nguồn không hợp lệ.')
    if q.get('moi') == '1':             # nut Cap nhat: bo ban nho, doc lai tu nguon
        PT._BO_NHO.clear()
        TG._BO_NHO.clear()
    now = time.time() * 1000
    with ThreadPoolExecutor(2) as ex:
        f_pt = ex.submit(PT.doc_tat_ca, [nhom] if nhom in PT.NHOM else None, ngay=ngay, now=now) if nhom != 'telegram' else None
        f_tg = ex.submit(_telegram, ngay, now) if nhom in ('', 'telegram') else None
        bai, loi = [], {}
        for f in (f_pt, f_tg):
            if f is None:
                continue
            try:
                b, l = f.result()
                bai += b
                loi.update(l)
            except Exception as e:      # noqa: BLE001
                loi['(đọc nguồn)'] = str(e)
    if ma:
        ma, mau = PT.mau_coin(ma)
        bai = PT.loc_coin(bai, mau)
    bai = [b for b in bai if b['link'].startswith(('https://', 'http://'))]
    bai.sort(key=lambda x: -x['t'])
    dem = {}
    for b in bai:
        dem[b['nhom']] = dem.get(b['nhom'], 0) + 1
    return dict(luc=PT.gio_vn(now), coin=ma, ngay=ngay, nhom=NHOM, dem=dem, loi=[dict(nguon=k, loi=v) for k, v in sorted(loi.items())],
                bai=[dict(t=b['t'], gio=b['gio_vn'], nhom=b['nhom'], nguon=b['nguon'], tieu_de=b['tieu_de'], mo_ta=b.get('mo_ta') or '', link=b['link'])
                     for b in bai[:300]], tong=len(bai))


HTML = r'''
<section class="page" id="p-tin-phan-tich">
  <div class="top"><div><h1>Tin &amp; phân tích</h1><span class="sub">Blog cá nhân, trang phân tích, trang tin, lời người nổi tiếng qua báo, kênh Telegram</span></div><span class="sp"></span>
    <span class="mu sm" id="tpTT" role="status"></span><button class="btn pri sm" id="tpNut" onclick="tpTai(1)">Cập nhật</button></div>
  <style>#p-tin-phan-tich .tp-b{padding:10px 0;border-bottom:1px solid var(--line,#e5e7eb)}#p-tin-phan-tich .tp-b:last-child{border-bottom:0}
   #p-tin-phan-tich .tp-b a{font-weight:600;overflow-wrap:anywhere}#p-tin-phan-tich .tp-n{display:inline-block;font-size:12px;padding:1px 8px;border-radius:10px;background:var(--soft,#eef2f7);margin-right:6px}
   #p-tin-phan-tich .tp-loc{display:flex;gap:8px;flex-wrap:wrap;align-items:center}#p-tin-phan-tich .tp-loc input{width:170px}#p-tin-phan-tich .tp-loc select{width:auto}
   #p-tin-phan-tich .tp-loi{background:#fff7e6;color:#7a4b00;border-radius:10px;padding:8px 12px;margin-bottom:10px}</style>
  <div class="wrap" style="max-width:900px;margin:0 auto">
    <div class="card"><div class="tp-loc">
      <input id="tpCoin" placeholder="Mã coin (trống = tất cả)" aria-label="Mã coin" onkeydown="if(event.key=='Enter')tpTai()">
      <select id="tpNgay" aria-label="Số ngày" onchange="tpTai()"><option value="1">1 ngày</option><option value="3">3 ngày</option><option value="7" selected>7 ngày</option><option value="14">14 ngày</option><option value="30">30 ngày</option></select>
      <button class="btn sm" onclick="tpTai()">Lọc</button></div>
      <div id="tpNhom" class="row" style="gap:6px;flex-wrap:wrap;margin-top:10px"></div></div>
    <div class="card"><div id="tpLoi"></div><div id="tpDs"><div class="empty">Đang tải…</div></div></div>
    <div class="mu sm" style="padding:0 4px 20px">Nội dung bài là dữ liệu chưa kiểm chứng. "Báo thuật lại" là bài báo kể lại lời người đó trên X, không phải bài gốc. Giờ là giờ Việt Nam; so giờ đăng với giờ nến trước khi coi là nguyên nhân. Kênh Telegram chỉ đọc được khoảng 40 bài mới nhất mỗi kênh. '''+MIEN_TRU+r'''</div>
  </div>
</section>
'''

JS = r'''
let _tpN='';
function tpVe(d){
 const ds=[['','Tất cả',d.tong]].concat(Object.entries(d.nhom).map(([k,v])=>[k,v,d.dem[k]||0]));
 $('#tpNhom').innerHTML=ds.map(([k,v,n])=>`<button class="btn sm${k==_tpN?' pri':''}" aria-pressed="${k==_tpN}" onclick="_tpN='${k}';tpTai()">${esc(v)}${k==_tpN||!_tpN?' ('+n+')':''}</button>`).join('');
 $('#tpLoi').innerHTML=d.loi.length?'<div class="tp-loi sm"><b>Không đọc được:</b> '+d.loi.map(x=>esc(x.nguon)+' ('+esc(x.loi)+')').join('; ')+'</div>':'';
 $('#tpDs').innerHTML=d.bai.length?d.bai.map(x=>`<div class="tp-b"><div class="mu sm"><span class="tp-n">${esc(d.nhom[x.nhom]||x.nhom)}</span>${esc(x.nguon)} · ${esc(x.gio)}</div>
  <a href="${esc(x.link)}" target="_blank" rel="noopener noreferrer">${esc(x.tieu_de)}</a>${x.mo_ta?'<div class="sm" style="margin-top:4px">'+esc(x.mo_ta)+'</div>':''}</div>`).join('')
  +(d.tong>d.bai.length?'<div class="mu sm">Hiện '+d.bai.length+' / '+d.tong+' bài mới nhất.</div>':'')
  :'<div class="empty">Không có bài nào'+(d.coin?' nhắc '+esc(d.coin):'')+' trong '+d.ngay+' ngày.</div>';
 $('#tpTT').textContent='Đọc lúc '+d.luc}
async function tpTai(moi){const n=$('#tpNut');if(n.disabled)return;n.disabled=true;$('#tpTT').textContent='Đang đọc nguồn…';
 const p=new URLSearchParams({lenh:'xem',coin:$('#tpCoin').value.trim(),ngay:$('#tpNgay').value,nhom:_tpN});if(moi)p.set('moi','1');
 try{tpVe(await api('/api/mr/tin-phan-tich?'+p))}catch(e){$('#tpTT').textContent='';$('#tpDs').innerHTML='<div class="empty">'+esc(e.message)+'</div>';toast(e.message,1)}finally{n.disabled=false}}
'''

TRANG = dict(ma='tin-phan-tich', ten='Tin & phân tích', thu_tu=21, html=HTML, js=JS, khi_mo='tpTai()', get={'xem': api_xem})
