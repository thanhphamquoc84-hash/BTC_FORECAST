# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "TU DIEN CHI SO" (E1, 21/11/2026): moi chi so / con so cua phan mem, xep theo cau hoi no tra loi,
kem do gi - cach tinh - cach doc - luu y - bang chung da do. Loi: lavita_tu_dien.py. API /api/mr/tu-dien: GET tt. Chi doc.
Trang khac mo thang 1 muc: location.hash = '#tu-dien' roi goi tdMo('<ma>') (hoac window.tdCho = '<ma>' truoc khi mo trang).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_tu_dien as TD    # noqa: E402
import xu_huong as XH          # noqa: E402


def tt(q=None):
    XH._gan_mac_dinh()
    return TD.du_lieu(XH._G['goc'])


HTML = r'''<section class="page" id="p-tu-dien">
 <div class="top"><div><h1>Từ điển chỉ số</h1><div class="sub">Mọi chỉ số của phần mềm, xếp theo câu hỏi nó trả lời – đo gì, tính thế nào, đọc thế nào, đã đo được gì. Tham khảo, không phải khuyến nghị đầu tư.</div></div></div>
 <div class="wrap">
  <div class="card">
   <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
    <input id="tdTim" placeholder="Tìm: rsi, bollinger, funding, vùng 70…" style="flex:1;min-width:180px;max-width:360px">
    <select id="tdXep" style="width:auto"><option value="">Mọi mức bằng chứng</option></select>
    <span class="mu sm" id="tdDem"></span>
   </div>
   <div id="tdChuGiai" class="sm" style="margin-top:10px;display:flex;gap:6px 14px;flex-wrap:wrap"></div>
  </div>
  <div class="card"><h2>Thứ tự nên đọc</h2><div id="tdNhom" class="sm"><span class="mu">…</span></div></div>
  <div id="tdDS"><span class="mu">…</span></div>
  <div class="hint sm" id="tdGhiChu"></div>
 </div>
</section>'''

JS = r'''
let tdDL=null;
const tdMau={co:'var(--ok)',yeu:'var(--wa)',khong:'var(--mu)',nguoc:'var(--er)',chua:'var(--mu)',kn:'var(--in)'};
const tdNhan=(x,t)=>`<span class="nowrap" style="font-size:11px;font-weight:700;color:${tdMau[x]};border:1px solid ${tdMau[x]};border-radius:4px;padding:1px 5px">${esc(t)}</span>`;
function tdKhongDau(s){return String(s||'').toLowerCase().replace(/đ/g,'d').normalize('NFD').replace(/[̀-ͯ]/g,'')}
function tdVe(){const d=tdDL;if(!d)return;const q=tdKhongDau($('#tdTim').value.trim()),xep=$('#tdXep').value;
 const khop=m=>(!xep||m.xep===xep)&&(!q||q.split(/\s+/).every(t=>tdKhongDau(m.ten+' '+m.ten_khac+' '+m.nhom_ten+' '+m.ma).includes(t)));
 const ds=d.muc.filter(khop);$('#tdDem').textContent=ds.length+' / '+d.muc.length+' mục';
 const dong=(a,b)=>`<div style="margin-top:6px"><b>${a}:</b> ${esc(b)}</div>`;
 $('#tdDS').innerHTML=d.nhom.map(n=>{const ms=ds.filter(m=>m.nhom===n.ma);if(!ms.length)return '';
  return `<div class="card" id="td-nhom-${n.ma}"><h2>${esc(n.ten)} <span class="mu sm" style="font-weight:normal">– ${esc(n.cau_hoi)}</span></h2><div class="sm mu" style="margin-bottom:8px">${esc(n.mo_ta)}</div>`+
   ms.map(m=>`<details id="td-${m.ma}" style="border-top:1px solid var(--bd);padding:8px 0"${(q||ms.length<=2)?' open':''}><summary style="cursor:pointer;display:flex;gap:8px;align-items:center;flex-wrap:wrap"><b>${esc(m.ten)}</b>${tdNhan(m.xep,m.xep_ten)}<span class="mu sm" style="flex-basis:100%">${esc(m.do_gi)}</span></summary>
    <div class="sm" style="padding:2px 0 4px 2px">${dong('Cách tính',m.cach_tinh)}${dong('Cách đọc',m.cach_doc)}${dong('Lưu ý',m.luu_y)}${m.bang_chung?dong('Bằng chứng đã đo',m.bang_chung):''}${dong('Xem ở',m.o_dau)}${m.ten_khac?`<div class="mu" style="margin-top:6px">Tên khác: ${esc(m.ten_khac)}</div>`:''}</div></details>`).join('')+'</div>'}).join('')||'<div class="card"><span class="mu">Không có mục nào khớp.</span></div>'}
function tdMo(ma){const e=document.getElementById('td-'+ma);if(!e)return;e.open=true;e.scrollIntoView({behavior:'smooth',block:'start'})}
async function tdTai(){try{if(!tdDL){tdDL=await api('/api/mr/tu-dien?lenh=tt');const d=tdDL;
  $('#tdXep').innerHTML='<option value="">Mọi mức bằng chứng</option>'+Object.entries(d.xep).map(([k,v])=>`<option value="${k}">${esc(v.ten)}</option>`).join('');
  $('#tdChuGiai').innerHTML=Object.entries(d.xep).map(([k,v])=>`<span>${tdNhan(k,v.ten)} <span class="mu">${esc(v.y_nghia)}</span></span>`).join('');
  $('#tdNhom').innerHTML='<ol style="margin:0;padding-left:20px">'+d.nhom.map(n=>`<li style="margin:3px 0"><a href="javascript:void 0" onclick="document.getElementById('td-nhom-${n.ma}')&&document.getElementById('td-nhom-${n.ma}').scrollIntoView({behavior:'smooth'})"><b>${esc(n.ten)}</b></a> – ${esc(n.cau_hoi)} <span class="mu">(${n.so} mục)</span></li>`).join('')+'</ol>';
  $('#tdGhiChu').textContent=d.ghi_chu}
 tdVe();if(window.tdCho){const m=window.tdCho;window.tdCho=null;setTimeout(()=>tdMo(m),50)}}
 catch(e){$('#tdDS').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#tdTim').addEventListener('input',tdVe);$('#tdXep').addEventListener('change',tdVe);
'''

TRANG = dict(
    ma='tu-dien', ten='Từ điển chỉ số', thu_tu=88, html=HTML, js=JS, khi_mo='tdTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
    get=dict(tt=tt),
    post={},
)
