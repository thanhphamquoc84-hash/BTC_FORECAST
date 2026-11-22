# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "NGHIEN CUU" (H8, 22/11/2026): moi nghien cuu 1 the - cau hoi, nhan dinh (kem ngay viet), cac bang so (kem ngay do), gioi han, nut "Do lai".
Loi: lavita_nghien_cuu.py (doc reports\nghien_cuu\*.json va thong_ke\nghien_cuu\*.json - chi thu vien chuan). So tu do lai hang tuan (lich Chu nhat) hoac khi bam nut.
API /api/mr/nghien-cuu: GET tt ; POST do_lai {ma}.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lavita_nghien_cuu as NC   # noqa: E402
import xu_huong as XH            # noqa: E402


def tt(q=None):
    XH._gan_mac_dinh()
    goc = XH._G['goc']
    return dict(ds=NC.doc_tat_ca(goc), ghi_chu=NC.GHI_CHU)


def do_lai(d):
    """Chay do lai 1 nghien cuu (hoac tat ca cac nghien cuu nhe) bang moi truong co pandas, o tien trinh nen cua giao dien."""
    XH._gan_mac_dinh()
    ma = str((d or {}).get('ma') or '')
    if ma != 'nhe' and ma not in NC.THEO_MA:
        raise ValueError('Không có nghiên cứu này.')
    if not XH._G['bat_dau'] or not XH._G['py']:
        raise RuntimeError('Giao diện chưa sẵn sàng chạy việc nền.')
    if XH._G['can_venv']:
        XH._G['can_venv']()
    argv = [XH._G['py'](), 'lavita_nghien_cuu.py'] + (['--chi-nhe'] if ma == 'nhe' else [ma])
    ten = 'Nghiên cứu: đo lại các nghiên cứu nhẹ' if ma == 'nhe' else 'Nghiên cứu: đo lại "%s"%s' % (NC.THEO_MA[ma]['ten'], ' (vài phút)' if NC.THEO_MA[ma]['nang'] else '')
    return XH._G['bat_dau'](ten, [argv])


HTML = r'''<section class="page" id="p-nghien-cuu">
 <div class="top"><div><h1>Nghiên cứu</h1><div class="sub">Kết quả các phép đo trên dữ liệu quá khứ: câu hỏi, nhận định, bảng số, giới hạn. Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><button class="btn" id="ncNhe" title="Đo lại các nghiên cứu chỉ dùng BTC (vài chục giây)">Đo lại nghiên cứu nhẹ</button></div>
 <div class="wrap">
  <div class="card"><div class="sm" id="ncMuc"><span class="mu">…</span></div>
   <div class="hint sm"><b>Số trong bảng tự đo lại</b> mỗi tuần (Chủ nhật) và khi bấm "Đo lại"; ngày đo ghi dưới mỗi nghiên cứu. <b>Nhận định là lời viết tay</b>, kèm ngày viết – khi số đã đo lại nhiều lần mà nhận định còn ngày cũ,
    hãy đọc bảng số trước. Nghiên cứu "nặng" đọc dữ liệu của mọi coin nên mất vài phút. Mọi phép đo chỉ đọc dữ liệu giá đã có trong máy; phần mềm không đặt lệnh.</div></div>
  <div id="ncDs"><div class="card"><span class="mu">…</span></div></div>
 </div>
</section>'''

JS = r'''
function ncLuc(ms){if(!ms)return '–';const d=new Date(ms),p=n=>String(n).padStart(2,'0');return p(d.getDate())+'/'+p(d.getMonth()+1)+'/'+d.getFullYear()+' '+p(d.getHours())+':'+p(d.getMinutes())}
function ncBang(b){return `<details style="margin-top:10px"${b.mo?' open':''}><summary style="cursor:pointer"><b>${esc(b.tieu_de)}</b> <span class="mu">(${b.dong.length} dòng)</span></summary>`+
 `<div style="overflow-x:auto;margin-top:6px"><table><thead><tr>${b.cot.map(c=>`<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>`+
 b.dong.map(r=>`<tr>${r.map((v,i)=>`<td class="${i?'nowrap':''}"${i?'':' style="font-weight:600"'}>${esc(v)}</td>`).join('')}</tr>`).join('')+'</tbody></table></div>'+
 (b.ghi_chu?`<div class="hint sm">${esc(b.ghi_chu)}</div>`:'')+'</details>'}
async function ncTai(){try{const d=await api('/api/mr/nghien-cuu?lenh=tt');let nhom='';
 $('#ncMuc').innerHTML='<b>Mục lục:</b> '+d.ds.map(x=>`<a href="#nghien-cuu" onclick="document.getElementById('nc-${x.ma}').scrollIntoView({behavior:'smooth'});return false">${esc(x.ten)}</a>`).join(' · ');
 $('#ncDs').innerHTML=d.ds.map(x=>{const dau=x.nhom!==nhom?`<h2 style="margin:18px 0 8px">${esc(x.nhom)}</h2>`:'';nhom=x.nhom;if(x.bang.length)x.bang[0].mo=true;
  return dau+`<div class="card" id="nc-${x.ma}"><h2>${esc(x.ten)} <span class="pill ${x.nang?'':'in'}">${x.nang?'nặng':'nhẹ'}</span><span class="sp"></span>`+
   `<button class="btn sm" onclick="ncDo('${x.ma}')">Đo lại</button></h2>`+
   `<div><b>Câu hỏi:</b> ${esc(x.cau_hoi)}</div>`+
   `<div style="margin-top:6px;border-left:4px solid var(--in);padding-left:10px"><b>Nhận định</b> <span class="mu sm">(viết ngày ${esc(x.viet)})</span><div>${esc(x.nhan_dinh)}</div></div>`+
   (x.hien_tai?`<div style="margin-top:6px"><b>Hiện tại:</b> ${esc(x.hien_tai)}</div>`:'')+
   (x.co?x.bang.map(ncBang).join(''):'<div class="mu" style="margin-top:8px">Chưa có số đo – bấm "Đo lại".</div>')+
   `<div class="hint sm"><b>Giới hạn:</b> ${esc(x.gioi_han)}</div>`+
   (x.co?`<div class="mu sm">Số đo lúc ${ncLuc(x.do_luc)} · dữ liệu đến ${ncLuc(x.du_lieu_den)} · ${esc(x.nguon||'')} · mất ${String(x.giay).replace('.',',')} giây</div>`:'')+'</div>'}).join('');
 }catch(e){$('#ncDs').innerHTML='<div class="card"><span class="mu">Lỗi tải: '+esc(e.message)+'</span></div>'}}
async function ncDo(ma){try{const r=await api('/api/mr/nghien-cuu',{lenh:'do_lai',ma});toast((r.thong_bao||'Đã bắt đầu')+'. Xong thì mở lại trang này để xem số mới.')}catch(e){toast(e.message,1)}}
document.addEventListener('click',e=>{if(e.target.id==='ncNhe')ncDo('nhe')});
'''

TRANG = dict(
    ma='nghien-cuu', ten='Nghiên cứu', thu_tu=91.5, html=HTML, js=JS, khi_mo='ncTai()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3"/><path d="M8 15h8"/></svg>',
    get=dict(tt=tt),
    post=dict(do_lai=do_lai),
)
