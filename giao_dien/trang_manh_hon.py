# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - THE "MANH HON BTC" trong trang Nhan dinh coin (30/12/2026): bang tin BTC moi nhat (manh_hon_btc.py) + nut cap nhat.
"""
import threading

import manh_hon_btc as M
import mau_bang_tin_btc as MB

_KHOA = threading.Lock()


def api_xem(q=None):
    b = M.doc_bang_tin()
    return dict(luc=b['x']['luc'] if b else None, than=MB.than(b) if b else '')


def api_chay(d=None):
    if not _KHOA.acquire(blocking=False):
        raise RuntimeError('Đang cập nhật rồi – đợi vài giây.')
    try:
        M.lam()
    finally:
        _KHOA.release()
    return api_xem()


def api_tai(q=None):
    b = M.doc_bang_tin()
    if not b:
        raise ValueError('Chưa có số liệu – bấm Cập nhật trước.')
    return {'_tep': (MB.dung(b).encode('utf-8'), 'text/html; charset=utf-8', MB.ten_tep(b))}


HTML = r'''
<section class="page" id="p-manh-hon-btc">
  <div class="top"><div><h1>Mạnh hơn BTC</h1><span class="sub">Dòng tiền BTC và các coin mạnh hơn BTC theo 5 khung</span></div><span class="sp"></span>
    <span class="mu sm" id="mhTT"></span><button class="btn sm" onclick="mhTai()">Tải về</button><button class="btn pri sm" id="mhNut" onclick="mhChay()">Cập nhật</button></div>
  <div class="wrap" style="max-width:1160px;margin:0 auto"><div id="mhBang" style="border-radius:16px;overflow:hidden"></div></div>
</section>
'''

# Shadow DOM: CSS cua bang tin (nen toi) khong lan sang phan con lai cua ung dung
JS = r'''
function mhVe(d){const e=$('#mhBang'),s=e.shadowRoot||e.attachShadow({mode:'open'});
 s.innerHTML=d.than||'<p style="text-align:center;padding:40px 10px;font-family:inherit">Chưa có số liệu. Bấm Cập nhật để lấy.</p>'}
async function mhMo(){try{mhVe(await api('/api/mr/manh-hon-btc?lenh=xem'))}catch(e){toast(e.message,1)}}
async function mhChay(){const n=$('#mhNut'),t=$('#mhTT');if(n.disabled)return;n.disabled=true;t.textContent='Đang so 60 coin…';
 try{mhVe(await api('/api/mr/manh-hon-btc',{lenh:'chay'}));t.textContent='Đã cập nhật'}catch(e){t.textContent='';toast(e.message,1)}finally{n.disabled=false}}
async function mhTai(){try{await taiTep('/api/mr/manh-hon-btc?lenh=tai','bang_tin_btc.html')}catch(e){toast(e.message,1)}}
'''

TRANG = dict(ma='manh-hon-btc', ten='Mạnh hơn BTC', thu_tu=13, html=HTML, js=JS, khi_mo='mhMo()',
             get={'xem': api_xem, 'tai': api_tai}, post={'chay': api_chay}, post_admin=True)
