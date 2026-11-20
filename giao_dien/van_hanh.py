# -*- coding: utf-8 -*-
r"""P3 (20/11/2026) - the "Loi & van hanh" (ghep vao trang_coin.py bang vai dong; P4 chuyen sang trang rieng).

GET  van_hanh                 : lan chay gan nhat, loi lien tiep, kiem du lieu, sao luu, phien ban mo hinh, nhat ky JSONL
GET  lich_kdn_lenh            : lenh tao lich "chay ca khi chua dang nhap" (de anh xem / tu chep)
POST lich_kdn_mo              : mo CUA SO LENH rieng chay lenh tren - Windows hoi mat khau trong cua so do
                                (phan mem khong nhan, khong luu mat khau). Giao dien hoi xac nhan truoc.
Doc file: logs\van_hanh.jsonl, data\van_hanh_trang_thai.json, data\kiem_du_lieu.json, data\sao_luu\ (chi doc).
"""
import json
import os
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if GOC not in sys.path:
    sys.path.insert(0, GOC)
import lavita_van_hanh as VH  # noqa: E402


def _json(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _che_do_dang_nhap():
    """'Interactive only' / 'Interactive/Background' ... tu schtasks (cot Logon Mode), None neu chua co lich."""
    if os.name != 'nt':
        return None
    import csv, io
    try:
        r = subprocess.run(['schtasks', '/Query', '/TN', VH.TEN_LICH, '/FO', 'CSV', '/V', '/NH'], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode:
        return None
    dong = next(csv.reader(io.StringIO(r.stdout.decode('oem', 'replace').splitlines()[0])), [])
    return dong[4] if len(dong) > 4 else None


def van_hanh(q=None):
    goc = GOC
    kiem = _json(os.path.join(goc, 'data', 'kiem_du_lieu.json'))
    if kiem:                                   # chi gui coin co van de (trang gon)
        kiem = dict(kiem, coin={s: v for s, v in kiem.get('coin', {}).items() if v.get('muc') != 'ok'})
    return dict(
        trang_thai=VH.doc_trang_thai(goc),
        kiem=kiem,
        sao_luu=VH.ds_sao_luu(goc),
        phien_ban=VH.phien_ban_tom_tat(os.path.join(goc, 'data', 'btc.sqlite')),
        nhat_ky=VH.doc_nhat_ky(int((q or {}).get('n', 40)), goc=goc),
        dang_nhap=_che_do_dang_nhap() if (q or {}).get('lich') else None,
    )


def lich_kdn_lenh(q=None):
    return dict(lenh=VH.lenh_lich_khong_dang_nhap(GOC))


def lich_kdn_mo(d):
    """Mo cua so lenh: Windows hoi mat khau tai do. Khong truyen / luu mat khau."""
    if os.name != 'nt':
        raise RuntimeError('Chỉ dùng trên Windows')
    if not os.path.isfile(os.path.join(GOC, 'lavita_cap_nhat.bat')):
        raise RuntimeError('Thiếu lavita_cap_nhat.bat')
    viec = os.path.join(GOC, 'data', '_viec')
    os.makedirs(viec, exist_ok=True)
    bat = os.path.join(viec, 'lich_khong_dang_nhap.bat')
    with open(bat, 'w', encoding='ascii', errors='replace') as f:
        f.write('@echo off\r\necho Tao lai lich %s: chay moi gio phut 05, CA KHI CHUA DANG NHAP.\r\n'
                'echo Windows se hoi mat khau dang nhap Windows cua anh (go roi Enter, khong hien chu).\r\n'
                'echo Phan mem du bao KHONG nhan va KHONG luu mat khau - Windows Task Scheduler tu cat.\r\necho.\r\n'
                '%s\r\necho.\r\npause\r\n' % (VH.TEN_LICH, VH.lenh_lich_khong_dang_nhap(GOC)))
    subprocess.Popen(['cmd', '/c', bat], creationflags=getattr(subprocess, 'CREATE_NEW_CONSOLE', 0), stdin=None)
    VH.ghi('lich', viec='mo_cua_so_tao_lich_khong_dang_nhap', goc=GOC)
    return dict(thong_bao='Đã mở cửa sổ lệnh – nhập mật khẩu Windows ở cửa sổ đó, xong bấm phím bất kỳ.')


HTML = r'''
  <div class="card" style="margin-top:16px" id="vhThe"><h2>Lỗi &amp; vận hành<span class="sp"></span><button class="btn sm" id="vhMoi">Làm mới</button></h2>
   <div id="vhTT" class="sm"><span class="mu">…</span></div>
   <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px;margin-top:8px">
    <div><b>Kiểm dữ liệu (lần chạy gần nhất)</b><div id="vhKD" class="sm"></div></div>
    <div><b>Sao lưu CSDL</b> <span class="mu sm">(1 bản/ngày, giữ 7 – data\sao_luu)</span><div id="vhSL" class="sm"></div>
     <div style="margin-top:6px"><b>Phiên bản mô hình</b><div id="vhPB" class="sm"></div></div></div>
   </div>
   <div style="margin-top:10px;border-top:1px solid var(--bd);padding-top:8px"><b>Chạy cả khi chưa đăng nhập Windows</b> <span id="vhDN" class="mu sm"></span>
    <div class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"><button class="btn sm" id="vhDNXem">Xem lệnh</button><button class="btn sm" id="vhDNMo">Đổi lịch (Windows hỏi mật khẩu)</button></div>
    <pre class="console" id="vhDNLenh" style="display:none;white-space:pre-wrap;max-height:90px;margin-top:6px"></pre>
    <div class="hint sm">Hiện lịch chỉ chạy khi anh đăng nhập. Đổi sang "chạy cả khi chưa đăng nhập": mở cửa sổ lệnh, Windows hỏi mật khẩu đăng nhập của anh – phần mềm không nhận và không lưu mật khẩu (Windows tự cất). Đổi mật khẩu Windows sau này thì phải làm lại bước này.</div></div>
   <details style="margin-top:8px"><summary class="sm">Nhật ký vận hành (30 ngày, logs\van_hanh.jsonl)</summary><div id="vhNK" class="sm" style="max-height:260px;overflow:auto"></div></details>
   <div class="hint sm">Mỗi lần lịch chạy: kiểm mạng (tự thử lại 3 lần), tải giá + dự báo, kiểm nến 1 giờ thiếu/lặp/bất thường/cũ, ghi phiên bản mô hình, sao lưu CSDL mỗi ngày. Lỗi 2 lần liên tiếp → báo Telegram; chạy lại được → báo hồi phục.</div></div>
'''

JS_LOI = r'''
var vhMau={ok:'var(--ok)',canh_bao:'var(--wa)',loi:'var(--er)'};var vhChu={ok:'ổn',canh_bao:'cảnh báo',loi:'lỗi'};
var vhGio=s=>s?esc(String(s).replace('T',' ').slice(0,16)):'–';
function vhTuoi(s){if(!s)return '';const p=(Date.now()-new Date(s).getTime())/6e4;return p<90?Math.round(p)+' phút trước':p<2880?Math.round(p/60)+' giờ trước':Math.round(p/1440)+' ngày trước'}
async function vhTai(lich){try{const d=await api('/api/mr/'+VHM+'?lenh=van_hanh'+(lich?'&lich=1':''));const t=d.trang_thai||{};
 $('#vhTT').innerHTML=t.lan_cuoi?`Lần chạy gần nhất: <b>${vhGio(t.lan_cuoi)}</b> (${vhTuoi(t.lan_cuoi)}) · ${t.lan_cuoi_giay??'–'} giây · `+
  (t.lan_cuoi_ok?'<b style="color:var(--ok)">● tốt</b>':'<b style="color:var(--er)">● lỗi</b>')+
  (t.loi_lien_tiep?` · <span style="color:var(--er)">${t.loi_lien_tiep} lần lỗi liên tiếp</span>${t.da_bao_hong?' (đã báo Telegram)':''}`:'')+
  ` · lần tốt gần nhất ${vhGio(t.lan_ok_cuoi)}`+((t.lan_cuoi_loi||[]).length?`<div style="color:var(--er);margin-top:4px">${t.lan_cuoi_loi.map(esc).join('<br>')}</div>`:'')
  :'<span class="mu">Chưa có lần chạy nào ghi nhật ký vận hành (lịch chạy bản mới sẽ ghi).</span>';
 const k=d.kiem;$('#vhKD').innerHTML=k?`<span style="color:${vhMau[k.muc]}">● ${vhChu[k.muc]}</span> ${esc(k.tom_tat)} <span class="mu">(${vhGio(k.luc)}, cửa sổ ${k.cua_so_gio} giờ, cũ quá ${k.gio_cu} giờ = lỗi)</span>`+
  Object.entries(k.coin||{}).map(([s,v])=>`<div><span style="color:${vhMau[v.muc]}">${esc(s.replace('USDT',''))}</span>: ${v.chi_tiet.map(esc).join('; ')}</div>`).join(''):'<span class="mu">Chưa kiểm.</span>';
 $('#vhSL').innerHTML=d.sao_luu.length?d.sao_luu.map(b=>`<div>${esc(b.ten)} · ${b.mb} MB · ${vhGio(b.luc)}</div>`).join(''):'<span class="mu">Chưa có bản sao lưu.</span>';
 const pb=d.phien_ban;$('#vhPB').innerHTML=pb?`Lần dự báo ${vhGio(pb.ghi_luc)}: ${pb.so_du_bao} dự báo, ${pb.so_mo_hinh} mô hình, huấn luyện từ ${vhGio(pb.hl_cu_nhat)} đến ${vhGio(pb.hl_moi_nhat)} <span class="mu">(tổng ${pb.so_dong} dòng)</span>`:'<span class="mu">Chưa ghi (bắt đầu từ lần lịch chạy bản mới).</span>';
 if(lich)$('#vhDN').textContent=d.dang_nhap?'· hiện tại: '+d.dang_nhap:'· chưa có lịch';
 $('#vhNK').innerHTML=d.nhat_ky.length?'<table class="tb"><tr><th>Lúc</th><th>Loại</th><th>Chi tiết</th></tr>'+d.nhat_ky.map(x=>{const{ts,loai,...r}=x;
  const xau=r.ok===false||r.viec=='loi'||(r.muc&&r.muc!='ok');return `<tr><td>${vhGio(ts)}</td><td${xau?' style="color:var(--er)"':''}>${esc(loai)}</td><td>${esc(Object.entries(r).map(([a,b])=>a+'='+(typeof b=='object'?JSON.stringify(b):b)).join(' · '))}</td></tr>`}).join('')+'</table>':'<span class="mu">Trống.</span>'}
 catch(e){$('#vhTT').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
$('#vhMoi').onclick=()=>vhTai(1);
$('#vhDNXem').onclick=async()=>{try{const r=await api('/api/mr/'+VHM+'?lenh=lich_kdn_lenh');const p=$('#vhDNLenh');p.textContent=r.lenh;p.style.display=''}catch(e){toast(e.message,1)}};
$('#vhDNMo').onclick=()=>hoi('Đổi lịch sang chạy cả khi chưa đăng nhập?','Mở cửa sổ lệnh tạo lại lịch "LAVITA_DU_BAO_COIN" (mỗi giờ phút 05) với chế độ chạy cả khi chưa đăng nhập. Windows sẽ hỏi mật khẩu đăng nhập Windows của anh trong cửa sổ đó – phần mềm không nhận, không lưu.',
 async()=>{try{const r=await api('/api/mr/'+VHM,{lenh:'lich_kdn_mo'});toast(r.thong_bao)}catch(e){toast(e.message,1)}});
setInterval(()=>{if(!document.hidden)vhTai()},300000);
'''

GET = dict(van_hanh=van_hanh, lich_kdn_lenh=lich_kdn_lenh)
POST = dict(lich_kdn_mo=lich_kdn_mo)
QUYEN = dict(lich_kdn_mo=('SO_HOA', 'GHI'))
KHI_MO = 'vhTai(1)'

# Ghep vao trang coin (khung cu): API qua /api/mr/coin. Khung moi P4 dung TRANG ben duoi (bo 4 dong VHG trong trang_coin.py).
JS = "var VHM='coin';" + JS_LOI

ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>')

# Hop dong module trang P4 (P4_HOP_DONG_MODULE_TRANG.md): /api/mr/van-hanh?lenh=..., tien to JS 'vh'
TRANG = dict(
    ma='van-hanh', ten='Vận hành', icon=ICON,
    html=('<section class="page" id="p-van-hanh"> <div class="top"><div><h1>Lỗi &amp; vận hành</h1>'
          '<div class="sub">Lịch tự chạy, kiểm dữ liệu, sao lưu, phiên bản mô hình, nhật ký.</div></div></div>'
          '<div class="wrap">' + HTML.replace('style="margin-top:16px" id="vhThe"', 'id="vhThe"', 1) + '</div></section>'),
    js="var VHM='van-hanh';" + JS_LOI, khi_mo=KHI_MO, get=GET, post=POST, quyen=QUYEN,
)
