# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KHUNG GIAO DIEN NHIEU TRANG (P4, 20/11/2026; ban dau tach khoi LAVITA v47)

Menu ben (thu gon duoc; man hinh hep -> menu truot), che do toi theo he thong (hoac chon tay), chi thu vien chuan.
Tu nap module trang: DS_MODULE (trang_coin, xu_huong cua P1, van_hanh cua P3) + moi giao_dien/trang_*.py.
Hop dong 1 module trang (bien TRANG, giong v47):
  TRANG = dict(
    ma='xu-huong', ten='Xu hướng', icon='<svg ...>', thu_tu=30,       # thu_tu: vi tri tren menu (tuy chon)
    html='<section class="page" id="p-xu-huong">...</section>',
    js='...',                  # JS thuan; co san $, $$, esc, api, toast, hoi, di(ma), trang (ma trang dang mo)
    khi_mo='xhTai()',          # chay MOI LAN mo trang
    khoi_dong='',              # (tuy chon) chay 1 lan khi tai ung dung
    trang_con=[dict(ma, ten, icon, thu_tu, khi_mo)],   # (tuy chon) them muc menu cho cac <section id="p-<ma>"> nam trong html
    get={'lenh': ham(q)}, post={'lenh': ham(d)},        # GET /api/mr/<ma>?lenh=...  POST /api/mr/<ma> {"lenh":...}
    chi_admin=False,           # (tuy chon) ca trang chi Admin xem; post_admin=True: moi nguoi xem, rieng POST tu xa chi Admin (che do public)
  )   ham tra dict -> JSON; tra dict(_tep=(bytes, content_type, ten_file)) -> gui file.
1 module loi khi nap -> trang do bao loi, cac trang khac van chay; JS moi module nam trong <script> rieng.
Chi nghe 127.0.0.1, kiem Host + header X-Lavita. Tuy chon mang noi bo (mat khau, chi xem) TAT mac dinh: xem mang_noi_bo.py.
Chay: CHAY_GIAO_DIEN.bat  (hoac python giao_dien\khung.py [--cong 8766] [--khong_mo])
"""
import glob, gzip, html, importlib, json, os, sys, threading, traceback, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
import mang_noi_bo as MNB  # noqa: E402
import xac_thuc_google as XG  # noqa: E402

CONG = 8766
DS_MODULE = ['trang_coin', 'xu_huong', 'quyet_dinh', 'van_hanh']        # nap truoc theo thu tu nay; sau do moi trang_*.py con lai
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
KHE = {   # cho cam co dinh tren menu: neu module chua co -> trang "chua cai"
    'xu-huong': dict(ten='Xu hướng', thu_tu=30, module='xu_huong', phan='P1 – xu hướng đa khung',
                     icon=SVG % '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 5-6"/>'),
    'quyet-dinh': dict(ten='Ra quyết định', thu_tu=35, module='quyet_dinh', phan='P5 – công cụ ra quyết định',
                       icon=SVG % '<path d="M3 6h18M7 12h10M10 18h4"/>'),
    'van-hanh': dict(ten='Vận hành', thu_tu=60, module='van_hanh', phan='P3 – vận hành chắc chắn',
                     icon=SVG % '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>'),
}

# CAU TRUC MENU DUY NHAT (29/12/2026; 31/12 xep lai theo viec can lam): 16 trang, 35 the; cac trang cu thanh THE CON trong trang moi. Dia chi cu (#adx, #canh-bao...) van mo dung the.
# Menu ben (may tinh), 4 tab day + dai the (dien thoai) deu sinh tu bang nay.
# (ten nhom, [(ten trang, ma tab dien thoai | None = nam trong 'Them', [ma cac the con; the dau = mac dinh])])
CAU_TRUC_MENU = [
    ('Tổng quan', [
        ('Trang chủ', 'nha', ['nhanh'])]),
    ('Thị trường', [                                                              # ca thi truong dang the nao, coin nao manh
        ('Bảng giá', 'tt', ['coin', 'chi-tiet']),
        ('Dòng tiền', 'tt', ['manh-hon-btc', 'manh-11-khung', 'top-100', 'chi-so-binance']),
        ('Bối cảnh', 'tt', ['boi-canh', 'tinh-huong'])]),
    ('Phân tích coin', [                                                          # soi ky 1 coin
        ('Nhận định coin', 'pt', ['nhan-dinh', 'tin-phan-tich']),
        ('Xu hướng', 'pt', ['xu-huong', 'adx']),
        ('Mốc giá', 'pt', ['vung-gia', 'khang-cu-ho-tro']),
        ('Nến & AI', 'pt', ['nen-truc-tiep', 'mau-nen-tang', 'mau-nen-giam'])]),
    ('Giao dịch', [
        ('Quyết định', 'gd', ['quyet-dinh', 'cong-cu']),
        ('Chiến lược', 'gd', ['tu-van-tn', 'chien-luoc', 'ro-long-short']),
        ('Cảnh báo', 'gd', ['canh-bao-tm', 'canh-bao']),
        ('Tài khoản Binance', 'gd', ['san-binance'])]),
    ('Báo cáo & hệ thống', [
        ('Báo cáo', None, ['bao-cao-dinh-ky', 'bao-cao-btc', 'tai-pdf', 'bao-cao-tuan']),
        ('Kiểm chứng', None, ['suc-khoe', 'chi-so', 'nghien-cuu']),               # phan mem dung bao nhieu
        ('Hướng dẫn', None, ['y-nghia', 'tu-dien', 'hoi-dap']),
        ('Hệ thống', None, ['cai-dat', 'van-hanh', 'nguoi-dung'])]),
]
NHOM_MENU = [(ten, [m for _, _, ds in trs for m in ds]) for ten, trs in CAU_TRUC_MENU]
TRANG_GOP = [(ten, tab, ds, nhom) for nhom, trs in CAU_TRUC_MENU for ten, tab, ds in trs]
TEN_MENU = {'coin': 'Bảng giá & Dự báo', 'canh-bao': 'Cảnh báo tự đặt', 'y-nghia': 'Đọc bảng dự báo'}
# Dien thoai: thanh day 4 tab + 'Them' (ma tab, ten, icon)
TAB_DT = [('nha', 'Trang chủ', '<path d="M3 10.5L12 3l9 7.5"/><path d="M5 9.5V20h14V9.5"/>'),
          ('tt', 'Thị trường', '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>'),
          ('pt', 'Phân tích', '<path d="M7 4v16"/><rect x="5" y="8" width="4" height="6" rx="1"/><path d="M17 4v16"/><rect x="15" y="10" width="4" height="7" rx="1"/>'),
          ('gd', 'Giao dịch', '<path d="M4 8h13l-3-3"/><path d="M20 16H7l3 3"/>')]
# Ten ngan tren the con (ten trang da noi ro chu de)
TEN_NGAN = {'coin': 'Bảng dự báo', 'xu-huong': 'Đa khung', 'nen-truc-tiep': 'Trực tiếp & AI', 'mau-nen-tang': 'Mẫu nến tăng', 'mau-nen-giam': 'Mẫu nến giảm',
            'chi-so-binance': 'Chỉ số Binance', 'boi-canh': 'Tâm lý & chỉ số', 'canh-bao-tm': 'Tự động', 'canh-bao': 'Tự đặt', 'tai-pdf': 'Báo cáo PDF', 'bao-cao-btc': 'BTC đa thị trường', 'bao-cao-dinh-ky': 'Giờ & ngày', 'manh-11-khung': '11 khung', 'tin-phan-tich': 'Tin & phân tích'}
ICON_TIM = SVG % '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>'
NHOM_KHAC = 'Khác'


def trang_gop(co_menu, ten_cua):
    """[(ten, tab, [ma the con], nhom)] - chi giu the dang co; trang chua xep cho -> 1 trang rieng o nhom 'Khac'."""
    ds = [(ten, tab, [m for m in con if m in co_menu], nhom) for ten, tab, con, nhom in TRANG_GOP]
    da_xep = {m for x in TRANG_GOP for m in x[2]}
    return [x for x in ds if x[2]] + [(ten_cua[m], None, [m], NHOM_KHAC) for m in co_menu if m not in da_xep]


def nhom_cua(ma):
    """-> (so thu tu nhom, vi tri trong nhom, ten nhom) cua 1 trang."""
    for i, (ten, ds) in enumerate(NHOM_MENU):
        if ma in ds:
            return i, ds.index(ma), ten
    return len(NHOM_MENU), 0, NHOM_KHAC


TRANGS, LOI_NAP = [], []          # module da nap (dict TRANG) ; [(ten module, loi)]
MANG_TT = ''                      # dong bao 'dang mo cho dien thoai' o menu ben (chi khi --mang_noi_bo)
T = None                          # module trang_coin (giu cho test / tuong thich)


def nap_trang():
    """Nap module trang. Tra (ds TRANG, ds loi). Module khong ton tai -> bo qua im lang; loi khac -> ghi lai."""
    global T
    ten_ds = list(DS_MODULE)
    for p in sorted(glob.glob(os.path.join(THU_MUC, 'trang_*.py'))):
        t = os.path.basename(p)[:-3]
        if t not in ten_ds:
            ten_ds.append(t)
    ds, loi = [], []
    for ten in ten_ds:
        if not os.path.isfile(os.path.join(THU_MUC, ten + '.py')):
            continue
        try:
            m = importlib.import_module(ten)
            tr = dict(m.TRANG)
            if not tr.get('ma'):
                raise ValueError('TRANG thiếu "ma"')
            tr['_module'] = ten
            k = KHE.get(tr['ma'], {})
            tr.setdefault('thu_tu', k.get('thu_tu', 100))
            tr.setdefault('icon', k.get('icon', ''))
            ds.append(tr)
            if ten == 'trang_coin':
                T = m
        except Exception as e:                         # 1 trang loi khong lam hong ca ung dung
            traceback.print_exc()
            loi.append((ten, '%s: %s' % (type(e).__name__, e)))
    return ds, loi


def _tim(ma):
    for tr in TRANGS:
        if tr['ma'] == ma:
            return tr
    return None


# ------------------------------------------------------------------ ghep HTML
JS_CHUNG = r'''
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(p,b){const o={headers:{'X-Lavita':'1'}};if(b!==undefined){o.method='POST';o.headers['Content-Type']='application/json';o.body=JSON.stringify(b)}
 let r;for(let lan=0;;lan++){try{r=await fetch(p,o);break}catch(e){if(b!==undefined||lan>=2)throw e;await new Promise(x=>setTimeout(x,300*(lan+1)))}}
 let j={};try{j=await r.json()}catch(e){}if(!r.ok)throw new Error(j.loi||('Lỗi '+r.status));return j}
async function taiTep(p,ten){const r=await fetch(p,{headers:{'X-Lavita':'1'}});if(!r.ok){let j={};try{j=await r.json()}catch(e){}throw new Error(j.loi||('Lỗi '+r.status))}
 const u=URL.createObjectURL(await r.blob()),a=document.createElement('a');a.href=u;a.download=ten||'tep';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),30000)}
function toast(m,er){const d=document.createElement('div');d.textContent=m;if(er)d.className='er';$('#toast').append(d);setTimeout(()=>d.remove(),er?7000:3500)}
function hoi(t,p,ok){$('#mT').textContent=t;$('#mP').textContent=p;$('#modal').classList.add('on');$('#mOk').onclick=()=>{$('#modal').classList.remove('on');ok()};$('#mNo').onclick=()=>$('#modal').classList.remove('on')}
let trang='';const KHI_MO={};
const nhe=()=>document.documentElement.classList.contains('nhe');
'''

JS_DIEU_HUONG = r'''
function di(p){if(!p||!document.getElementById('p-'+p))p=TRANG_DAU;trang=p;
 $$('.page').forEach(s=>s.classList.toggle('on',s.id=='p-'+p));const g=GOP_CUA[p];$$('#nav a').forEach(a=>a.classList.toggle('on',a.dataset.g==g));
 const tb=TAB_CUA[p];$$('#tabbar button[data-tab]').forEach(b=>{const on=b.dataset.tab===tb;b.classList.toggle('on',on);if(on)b.dataset.p=p});
 $('#tbThem').classList.toggle('on',!tb);$$('#dai .dai-tab').forEach(d=>d.classList.toggle('on',d.dataset.tab===tb));
 $$('#dai button').forEach(b=>b.classList.toggle('on',b.dataset.g==g));
 const nhieu=(TRANG_GOP[g]||{con:[]}).con.length>1;document.body.classList.toggle('co-the',nhieu);
 $$('#the .the-ds').forEach(d=>d.classList.toggle('on',nhieu&&d.dataset.g==g));$$('#the button').forEach(b=>b.classList.toggle('on',b.dataset.p==p));
 for(const cb of [$('#dai .dai-tab.on button.on'),$('#the .the-ds.on button.on')])if(cb){const d=cb.parentElement;d.scrollLeft=cb.offsetLeft-(d.clientWidth-cb.offsetWidth)/2}
 const a=$('#nav a.on');if(a){const n=a.closest('.nav-grp');if(n)n.classList.remove('dong')}
 const m=MUC.find(x=>x.ma==p),ten=m?m.ten:'';$('#dauTen').textContent=ten;document.title=(ten?ten+' – ':'')+'Dự báo coin';
 document.body.classList.remove('menu-mo');if(location.hash!='#'+p)history.replaceState(null,'','#'+p);$('main').scrollTop=0;
 if(KHI_MO[p])try{KHI_MO[p]()}catch(e){console.error(e);toast('Lỗi khi mở trang: '+e.message,1)}}
window.addEventListener('hashchange',()=>{const p=location.hash.slice(1);if(p&&p!=trang)di(p)});
$('#nav').addEventListener('click',e=>{const h=e.target.closest('.nav-nhom');if(h){const g=h.closest('.nav-grp');if(g&&!g.classList.contains('luon-mo'))g.classList.toggle('dong');return}
 const a=e.target.closest('a[data-p]');if(!a)return;e.preventDefault();di(a.dataset.p);history.pushState(null,'','#'+a.dataset.p)});
$('#tabbar').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.id==='tbThem'){document.body.classList.toggle('menu-mo');return}
 if(b.dataset.p){di(b.dataset.p);history.pushState(null,'','#'+b.dataset.p)}});
$('#dai').addEventListener('click',e=>{const b=e.target.closest('button[data-p]');if(!b)return;di(b.dataset.p);history.pushState(null,'','#'+b.dataset.p)});
$('#the').addEventListener('click',e=>{const b=e.target.closest('button[data-p]');if(!b)return;di(b.dataset.p);history.pushState(null,'','#'+b.dataset.p)});
const boDau=s=>s.normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/đ/g,'d').replace(/Đ/g,'D').toLowerCase();
const timKq=$('#timKq');
$('#timNhanh').addEventListener('input',e=>{const t=boDau(e.target.value.trim());if(!t){timKq.classList.remove('on');timKq.innerHTML='';return}
 const kq=MUC.filter(m=>boDau(m.ten+' '+m.gop).includes(t)).slice(0,10);
 timKq.innerHTML=kq.length?kq.map(m=>{const ic=$('#nav a[data-g="'+GOP_CUA[m.ma]+'"] svg');return '<a data-p="'+m.ma+'">'+(ic?ic.outerHTML:'')+'<span>'+esc(m.ten)+'</span><small>'+esc(m.gop)+'</small></a>'}).join(''):'<div class="kq-rong">Không thấy chức năng phù hợp</div>';
 timKq.classList.add('on')});
timKq.addEventListener('click',e=>{const a=e.target.closest('a[data-p]');if(!a)return;$('#timNhanh').value='';timKq.classList.remove('on');$('#timNhanh').blur();di(a.dataset.p);history.pushState(null,'','#'+a.dataset.p)});
document.addEventListener('click',e=>{if(!e.target.closest('.tim'))timKq.classList.remove('on')});
$('#timNhanh').addEventListener('keydown',e=>{if(e.key==='Escape'){e.target.value='';timKq.classList.remove('on')}if(e.key==='Enter'){const a=timKq.querySelector('a[data-p]');if(a)a.click()}});
$('#nutMenu').onclick=()=>document.body.classList.toggle('menu-mo');$('#phu').onclick=()=>document.body.classList.remove('menu-mo');
const datGon=v=>{document.body.classList.toggle('thu-gon',v);try{localStorage.setItem('menuGon',v?'1':'')}catch(e){}};
$('#nutGon').onclick=()=>datGon(!document.body.classList.contains('thu-gon'));
try{datGon(localStorage.getItem('menuGon')=='1')}catch(e){}
const TEN_NEN={'':'Nền: theo máy','sang':'Nền: sáng','toi':'Nền: tối'};
function datNen(v){if(v)document.documentElement.dataset.theme=v;else delete document.documentElement.dataset.theme;$('#nutNen span').textContent=TEN_NEN[v||''];try{localStorage.setItem('nen',v||'')}catch(e){}}
$('#nutNen').onclick=()=>{const v=document.documentElement.dataset.theme||'';datNen(v==''?'sang':v=='sang'?'toi':'')};
datNen(document.documentElement.dataset.theme||'');
const TEN_NHE={'':'Chế độ nhẹ: tự động','1':'Chế độ nhẹ: bật','0':'Chế độ nhẹ: tắt'};
function nheTT(){let v='';try{v=localStorage.getItem('nhe')||''}catch(e){}$('#nutNhe span').textContent=TEN_NHE[v]+(nhe()?' ✓':'')}
$('#nutNhe').onclick=()=>{let v='';try{v=localStorage.getItem('nhe')||''}catch(e){}v=v==''?'1':v=='1'?'0':'';try{localStorage.setItem('nhe',v)}catch(e){}
 const bat=v=='1'||(v!='0'&&(matchMedia('(pointer:coarse)').matches||innerWidth<=760));document.documentElement.classList.toggle('nhe',bat);nheTT();
 toast(bat?'Đã bật chế độ nhẹ: bớt hiệu ứng, giá trực tiếp cập nhật thưa hơn':'Đã tắt chế độ nhẹ')};
nheTT();
'''

# Che do nhe (29/12/2026, may yeu): tu bat khi man hinh cam ung / hep; localStorage 'nhe' = '1' bat, '0' tat, '' tu dong.
# Tat hieu ung mo/bong, ve lai gia truc tiep thua hon, ngat gia truc tiep khi tat man hinh / chuyen ung dung.
NEN_SOM = ("<script>try{const v=localStorage.getItem('nen');if(v)document.documentElement.dataset.theme=v}catch(e){}"
           "try{const n=localStorage.getItem('nhe')||'';if(n=='1'||(n!='0'&&(matchMedia('(pointer:coarse)').matches||innerWidth<=760)))"
           "document.documentElement.classList.add('nhe')}catch(e){}</script>")
ICON_MENU = SVG % '<path d="M3 6h18M3 12h18M3 18h18"/>'
ICON_GON = SVG % '<path d="M15 18l-6-6 6-6"/>'
ICON_NEN = SVG % '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>'
ICON_NHE = SVG % '<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>'
ICON_LOGO = SVG % '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/>'
MANIFEST_JSON = json.dumps({
    'name': 'Dự báo coin – LAVITA',
    'short_name': 'Dự báo coin',
    'start_url': '/',
    'display': 'standalone',
    'background_color': '#0f172a',
    'theme_color': '#0f172a',
    'icons': [{'src': '/icon.svg', 'sizes': 'any', 'type': 'image/svg+xml'}],
}, ensure_ascii=False).encode('utf-8')
ICON_PWA_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#0f172a"/>'
    '<path d="M12 44l14-14 9 9 17-17" fill="none" stroke="#38bdf8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M38 22h14v14" fill="none" stroke="#38bdf8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
).encode('utf-8')


def _trang_tam(ma, ten, noi_dung):
    return ('<section class="page" id="p-%s"><div class="top"><div><h1>%s</h1></div></div><div class="wrap"><div class="card">'
            '<div class="empty">%s</div></div></div></section>' % (ma, html.escape(ten), noi_dung))


def muc_menu():
    """[(thu_tu, ma, ten, icon, khi_mo)] - trang cua module + trang con + cho cam con trong / module loi."""
    ds = []
    for tr in TRANGS:
        if tr.get('ten'):
            ds.append((tr['thu_tu'], tr['ma'], tr['ten'], tr.get('icon', ''), tr.get('khi_mo') or ''))
        for c in tr.get('trang_con') or []:
            ds.append((c.get('thu_tu', 100), c['ma'], c['ten'], c.get('icon', ''), c.get('khi_mo') or ''))
    co = {x[1] for x in ds}
    for ma, k in KHE.items():
        if ma not in co:
            ds.append((k['thu_tu'], ma, k['ten'], k['icon'], ''))
    ds = [(x[0], x[1], TEN_MENU.get(x[1], x[2]), x[3], x[4]) for x in ds]
    return sorted(ds, key=lambda x: nhom_cua(x[1])[:2] + (x[0], x[2]))


def trang_html():
    with open(os.path.join(THU_MUC, 'khung.css'), encoding='utf-8') as f:
        css = f.read()
    menu = muc_menu()
    co_html = set()
    sec = []
    for tr in TRANGS:
        sec.append(tr.get('html', ''))
        co_html.update(x[1] for x in menu if ('id="p-%s"' % x[1]) in tr.get('html', ''))
    loi_theo_ma = {}
    for ten, e in LOI_NAP:
        ma = next((m for m, k in KHE.items() if k['module'] == ten), None)
        loi_theo_ma[ma or ten] = e
    for _, ma, ten, _, _ in menu:
        if ma in co_html:
            continue
        if ma in loi_theo_ma:
            sec.append(_trang_tam(ma, ten, '<b style="color:var(--er)">Trang này lỗi khi nạp</b>%s<br>Các trang khác vẫn dùng bình thường.' % html.escape(loi_theo_ma[ma])))
        else:
            k = KHE.get(ma, {})
            sec.append(_trang_tam(ma, ten, '<b>Trang %s chưa được cài</b>Phần %s đang làm; sau khi gộp, trang tự hiện ở đây.' % (html.escape(ten), html.escape(k.get('phan', '')))))
    for ten, e in LOI_NAP:                                   # module loi khong thuoc cho cam -> them muc menu bao loi
        if ten not in [k['module'] for k in KHE.values()]:
            menu.append((999, ten, ten + ' (lỗi)', '', ''))
            sec.append(_trang_tam(ten, ten, '<b style="color:var(--er)">Module %s lỗi khi nạp</b>%s' % (html.escape(ten), html.escape(e))))
    co_menu = [x[1] for x in menu]
    ten_cua, icon_cua = {x[1]: x[2] for x in menu}, {x[1]: x[3] for x in menu}
    gop = trang_gop(co_menu, ten_cua)

    def ten_the(m):
        return TEN_NGAN.get(m, ten_cua[m])
    nav, nhom_truoc = '', None
    the, tab_cua, gop_cua, muc = '<div id="the">', {}, {}, []
    for g, (ten, tab, con, nh) in enumerate(gop):
        if nh != nhom_truoc:
            nav += ('</div></div>' if nhom_truoc is not None else '') + (
                '<div class="nav-grp"><div class="nav-nhom"><span>%s</span><i class="nv-ar">▾</i></div><div class="nav-ds">' % html.escape(nh))
            nhom_truoc = nh
        goi_y = ten + (': ' + ' · '.join(ten_the(m) for m in con) if len(con) > 1 else '')
        nav += '<a data-g="%d" data-p="%s" href="#%s" title="%s">%s<span>%s</span></a>' % (
            g, con[0], con[0], html.escape(goi_y), icon_cua[con[0]] or ICON_LOGO, html.escape(ten))
        if len(con) > 1:
            the += '<div class="the-ds" data-g="%d">%s</div>' % (g, ''.join(
                '<button data-p="%s">%s</button>' % (m, html.escape(ten_the(m))) for m in con))
        for m in con:
            gop_cua[m] = g
            muc.append(dict(ma=m, ten=ten_cua[m], gop=ten))
            if tab:
                tab_cua[m] = tab
    if nhom_truoc is not None:
        nav += '</div></div>'
    the += '</div>'
    tabbar, dai = '<div id="tabbar">', '<div id="dai">'
    for id_t, ten_t, ic in TAB_DT:
        ds = [(g, x[0], x[2][0]) for g, x in enumerate(gop) if x[1] == id_t]
        if not ds:
            continue
        tabbar += '<button data-tab="%s" data-p="%s">%s<span>%s</span></button>' % (id_t, ds[0][2], SVG % ic, html.escape(ten_t))
        if len(ds) > 1:                                      # tab chi co 1 trang -> khong can dai trang
            dai += '<div class="dai-tab" data-tab="%s">%s</div>' % (id_t, ''.join(
                '<button data-g="%d" data-p="%s">%s</button>' % (g, m, html.escape(t)) for g, t, m in ds))
    tabbar += '<button id="tbThem">' + ICON_MENU + '<span>Thêm</span></button></div>'
    dai += '</div>'
    dau = menu[0][1] if menu else ''
    js_mo = ''.join('KHI_MO[%s]=()=>{%s};\n' % (json.dumps(ma), km) for _, ma, _, _, km in menu if km)
    kd = ''.join('try{%s}catch(e){console.error(e)}\n' % tr['khoi_dong'] for tr in TRANGS if tr.get('khoi_dong'))
    the_tren = ''.join(tr.get('thanh_ben', '') for tr in TRANGS)
    scripts = '<script>' + JS_CHUNG + 'const TRANG_DAU=%s,TAB_CUA=%s,GOP_CUA=%s,TRANG_GOP=%s,MUC=%s;</script>\n' % tuple(
        json.dumps(x, ensure_ascii=False).replace('<', '\\u003c')
        for x in (dau, tab_cua, gop_cua, [dict(ten=x[0], con=x[2]) for x in gop], muc))
    for tr in TRANGS:
        if tr.get('js'):
            scripts += '<script>/* %s */\n%s\n</script>\n' % (tr['_module'], tr['js'])
    scripts += ('<script>' + js_mo + JS_DIEU_HUONG + kd +
                'di(location.hash.slice(1));\n</script>')
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
            '<meta name="apple-mobile-web-app-capable" content="yes">\n'
            '<meta name="theme-color" content="#0f172a">\n'
            '<link rel="manifest" href="/manifest.json">\n'
            '<meta name="color-scheme" content="light dark">\n'
            '<title>Dự báo coin</title>\n' + NEN_SOM + '\n<style>\n' + css + '\n</style></head><body>\n'
            '<aside id="side"><div class="brand"><div class="logo">' + ICON_LOGO + '</div><div><b>Dự báo coin</b><span>tham khảo, không phải khuyến nghị đầu tư</span></div>'
            '<button class="side-tg" id="nutGon" title="Thu gọn / mở rộng menu">' + ICON_GON + '</button></div>\n'
            '<nav id="nav">' + nav + '</nav>\n'
            '<div class="side-foot"><div id="sideViec"></div>' + MANG_TT + the_tren +
            '<a id="nutNhe" title="Chế độ nhẹ cho điện thoại yếu">' + ICON_NHE + '<span>Chế độ nhẹ</span></a>'
            '<a id="nutNen" title="Đổi nền sáng / tối">' + ICON_NEN + '<span>Nền: theo máy</span></a></div></aside>\n'
            '<div id="phu"></div>\n<main>\n<div id="dau"><button class="btn ghost" id="nutMenu" title="Menu">' + ICON_MENU + '</button><b id="dauTen"></b>'
            '<div class="tim">' + ICON_TIM + '<input id="timNhanh" type="search" placeholder="Tìm chức năng, vd: nến, cảnh báo…" autocomplete="off"><div id="timKq"></div></div>'
            + dai + the + '</div>\n'
            + '\n'.join(sec) + '\n</main>\n' + tabbar + '\n'
            '<div class="modal" id="modal"><div class="box"><h3 id="mT"></h3><p id="mP"></p><div class="row" style="justify-content:flex-end">'
            '<button class="btn" id="mNo">Hủy</button><button class="btn pri" id="mOk">Đồng ý</button></div></div></div>\n'
            '<div class="toast" id="toast"></div>\n' + scripts + '</body></html>')


# ------------------------------------------------------------------ may chu
class May(ThreadingHTTPServer):
    """Hang cho ket noi rong hon mac dinh (5): luc mo trang co ~10 yeu cau cung luc, Windows tu choi phan vuot hang cho -> 'Failed to fetch'."""
    request_queue_size = 128
    daemon_threads = True


class H(BaseHTTPRequestHandler):
    mang_noi_bo = False            # True chi khi chay --mang_noi_bo (anh dong y); test dat rieng
    che_do_public = False          # True chi khi chay --public (dang nhap Google + Admin duyet)
    tu_xa = False                  # True chi khi chay --tu_xa (qua Cloudflare Tunnel, dang nhap bang mat khau rieng)
    ten_may = {'127.0.0.1', 'localhost'}
    ds_domain = []
    google_cfg = None
    google_tep = None
    google_verifier = None

    def log_message(self, *a):
        pass

    def _gui(self, code, body, ctype='application/json; charset=utf-8', them=None):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        them = dict(them or {})
        if (len(body) > 1400 and ctype.split(';')[0] in ('text/html', 'application/json')
                and 'Content-Encoding' not in them and 'gzip' in (self.headers.get('Accept-Encoding') or '')):
            body = gzip.compress(body, 5)
            them['Content-Encoding'] = 'gzip'
            them['Vary'] = 'Accept-Encoding'
        try:
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'strict-origin-when-cross-origin' if self.che_do_public else 'no-referrer')
            if self.che_do_public:
                self.send_header('Cross-Origin-Opener-Policy', 'same-origin-allow-popups')
            for k, v in (them or {}).items():
                self.send_header(k, v)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True

    def _ip(self):
        return self.client_address[0]

    def _host(self):
        return (self.headers.get('Host') or '').rsplit(':', 1)[0].strip('[]').lower()

    def _co_proxy(self):
        return bool(self.headers.get('CF-Connecting-IP') or self.headers.get('X-Forwarded-For') or self.headers.get('X-Forwarded-Host'))

    def _tu_may_nay(self):
        return MNB.la_may_nay(self._ip()) and not self._co_proxy() and self._host() in ('127.0.0.1', 'localhost')

    def _hop_le(self):
        """Host hop le + nguon hop le. May nay: Host 127.0.0.1/localhost. Public: kiem ten mien. Mang noi bo: IP rieng + ten may."""
        host = self._host()
        if MNB.la_may_nay(self._ip()) and not self._co_proxy():
            return host in ('127.0.0.1', 'localhost')
        if self.che_do_public:
            return XG.host_public_hop_le(host, self.ds_domain)
        if self.tu_xa:                                 # chi nghe 127.0.0.1: khach tu xa den qua cloudflared (co header proxy)
            return MNB.la_may_nay(self._ip()) and self._co_proxy() and XG.host_public_hop_le(host, self.ds_domain)
        return self.mang_noi_bo and MNB.la_mang_rieng(self._ip()) and host in self.ten_may

    def _google_cfg(self):
        return self.google_cfg if self.google_cfg is not None else XG.doc_cau_hinh()

    def _user_google(self):
        if not self.che_do_public:
            return None
        return XG.nguoi_dung_hien_tai(self.headers.get('Cookie'), tep=self.google_tep, cfg=self._google_cfg())

    def _la_admin(self):
        if self._tu_may_nay():
            return True
        if self.che_do_public:
            u = self._user_google()
            return bool(u and u.get('vai_tro') == 'admin')
        if self.tu_xa:                                 # mat khau rieng cua chu may = quyen quan tri
            return MNB.phien_hop_le(self.headers.get('Cookie'))
        return False

    def _trang_mk(self, loi):
        t = MNB.TRANG_DANG_NHAP.replace('{LOI}', loi)
        if self.tu_xa:
            t = t.replace('Xem từ mạng nội bộ (chỉ xem)', 'Truy cập từ xa – mật khẩu riêng')
        return t.encode('utf-8')

    def _ip_khach(self):
        """IP that cua khach (che do --tu_xa: cloudflared ghi CF-Connecting-IP; may chu chi nghe 127.0.0.1 nen khong gia duoc)."""
        if self.tu_xa:
            return (self.headers.get('CF-Connecting-IP') or '').strip() or self._ip()
        return self._ip()

    def _da_dang_nhap(self):
        if self._tu_may_nay():
            return True
        if self.che_do_public:
            return self._user_google() is not None
        return MNB.phien_hop_le(self.headers.get('Cookie'))

    def _la_https(self):
        proto = (self.headers.get('X-Forwarded-Proto') or '').split(',')[0].strip().lower()
        return proto == 'https' or bool(self.headers.get('CF-Visitor') and 'https' in self.headers.get('CF-Visitor'))

    def _ma_api(self, p):
        if not (self._hop_le() and self.headers.get('X-Lavita') == '1' and p.startswith('/api/mr/')):
            return None
        return _tim(p[len('/api/mr/'):])

    def _chay(self, h, x):
        try:
            kq = h(x)
        except Exception as e:
            return self._gui(400, {'loi': str(e)})
        if isinstance(kq, dict) and '_tep' in kq:
            b, ct, ten = kq['_tep']
            return self._gui(200, b, ct, {'Content-Disposition': 'attachment; filename="%s"' % ten})
        return self._gui(200, kq)

    def do_GET(self):
        u = urlparse(self.path)
        if not self._hop_le():
            return self._gui(403, {'loi': 'forbidden'})
        if u.path == '/manifest.json':
            return self._gui(200, MANIFEST_JSON, 'application/manifest+json; charset=utf-8')
        if u.path == '/icon.svg':
            return self._gui(200, ICON_PWA_SVG, 'image/svg+xml')
        if u.path == '/dang-xuat' and self.che_do_public:
            XG.dang_xuat(self.headers.get('Cookie'))
            sec = '; Secure' if self._la_https() else ''
            return self._gui(303, b'', 'text/plain', {'Location': '/dang-nhap', 'Set-Cookie': '%s=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0%s' % (XG.COOKIE, sec)})
        if u.path == '/dang-xuat' and self.tu_xa:
            MNB.dang_xuat(self.headers.get('Cookie'))
            sec = '; Secure' if self._la_https() else ''
            return self._gui(303, b'', 'text/plain', {'Location': '/dang-nhap', 'Set-Cookie': '%s=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0%s' % (MNB.COOKIE, sec)})
        if u.path == '/dang-nhap' and not self._tu_may_nay():
            if self.che_do_public:
                cid = self._google_cfg().get('client_id', '')
                return self._gui(200, XG.trang_dang_nhap_html(cid).encode('utf-8'), 'text/html; charset=utf-8')
            return self._gui(200, self._trang_mk(''), 'text/html; charset=utf-8')
        if not self._da_dang_nhap():
            if u.path == '/':
                return self._gui(303, b'', 'text/plain', {'Location': '/dang-nhap'})
            return self._gui(401, {'loi': 'Cần đăng nhập'})
        if u.path == '/':
            return self._gui(200, HTML.encode('utf-8'), 'text/html; charset=utf-8')
        if u.path == '/tai-pdf':
            tr_pdf = _tim('tai-pdf')
            h_pdf = (tr_pdf.get('get') or {}).get('tai') if tr_pdf else None
            if not h_pdf:
                return self._gui(404, {'loi': 'Không có'})
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                kq = h_pdf(q)
                b, ct, ten = kq['_tep']
                disp = 'attachment' if q.get('tai') == '1' else 'inline'
                return self._gui(200, b, ct, {'Content-Disposition': '%s; filename="%s"' % (disp, ten)})
            except Exception as e:
                return self._gui(400, {'loi': str(e)})
        tr = self._ma_api(u.path)
        if not tr:
            return self._gui(404, {'loi': 'Không có'})
        if tr.get('chi_admin') and not self._la_admin():
            return self._gui(403, {'loi': 'Chỉ quản trị viên mới có quyền truy cập mục này'})
        q = {k: v[0] for k, v in parse_qs(u.query).items() if not k.startswith('_')}
        q['_tu_may_nay'] = self._tu_may_nay()          # co do may chu gan, trinh duyet khong gia duoc
        if (tr['ma'] == 'nen-truc-tiep' and q.get('lenh') == 'tu_van_ai') or (tr['ma'] in ('mau-nen-tang', 'mau-nen-giam') and q.get('lenh') == 'ai_nhan_dinh'):
            u_g = self._user_google() if self.che_do_public else None
            q['_khach'] = (u_g.get('email') if u_g else None) or (self.headers.get('CF-Connecting-IP') or '').strip() or self._ip()
            q['_la_admin'] = self._la_admin()
        h = (tr.get('get') or {}).get(q.get('lenh', ''))
        if not h:
            return self._gui(404, {'loi': 'Không có lệnh này'})
        return self._chay(h, q)

    def do_POST(self):
        p = urlparse(self.path).path
        if not self._hop_le():
            return self._gui(403, {'loi': 'forbidden'})
        n = min(int(self.headers.get('Content-Length') or 0), 1 << 20)
        raw = self.rfile.read(n)
        if p == '/dang-nhap-google' and self.che_do_public:
            try:
                d = json.loads(raw or b'{}')
            except ValueError:
                d = {}
            try:
                kq = XG.dang_nhap_bang_google(d.get('credential', ''), tep=self.google_tep, cfg=self._google_cfg(), verifier=self.google_verifier)
            except ValueError as e:
                return self._gui(401, {'ok': False, 'loi': str(e)})
            if not kq.get('ok'):
                return self._gui(403, {'ok': False, 'trang_thai': kq.get('trang_thai'), 'thong_bao': kq.get('thong_bao')})
            sec = '; Secure' if self._la_https() else ''
            ck = '%s=%s; HttpOnly; SameSite=Lax; Path=/; Max-Age=%d%s' % (XG.COOKIE, kq['token'], XG.PHIEN_GIAY, sec)
            return self._gui(200, {'ok': True, 'user': {'email': kq['user']['email'], 'ten': kq['user']['ten'], 'vai_tro': kq['user'].get('vai_tro', 'xem')}}, them={'Set-Cookie': ck})
        if p == '/dang-nhap' and not self._tu_may_nay() and not self.che_do_public:
            mk = parse_qs(raw.decode('utf-8', 'replace')).get('mat_khau', [''])[0]
            tk, loi = MNB.kiem_mat_khau(self._ip_khach(), mk, gioi_han_chung=self.tu_xa)
            if not tk:
                return self._gui(401, self._trang_mk('<div class="l">%s</div>' % html.escape(loi)), 'text/html; charset=utf-8')
            sec = '; Secure' if self._la_https() else ''
            return self._gui(303, b'', 'text/plain', {'Location': '/', 'Set-Cookie': '%s=%s; HttpOnly; SameSite=Strict; Path=/; Max-Age=%d%s' % (MNB.COOKIE, tk, MNB.PHIEN_GIAY, sec)})
        tr = self._ma_api(p)
        if not self._tu_may_nay():
            if not ((self.che_do_public or self.tu_xa) and tr and (tr.get('chi_admin') or tr.get('post_admin')) and self._la_admin()):
                return self._gui(403, {'loi': 'Từ xa chỉ được xem – thao tác hệ thống trên máy chủ.'})
        if not tr:
            return self._gui(404, {'loi': 'Không có'})
        try:
            d = json.loads(raw or b'{}')
        except ValueError:
            d = {}
        if not isinstance(d, dict):
            d = {}
        d = {k: v for k, v in d.items() if not str(k).startswith('_')}   # bo moi truong '_...' do trinh duyet gui
        d['_tu_may_nay'] = self._tu_may_nay()
        if self.che_do_public and self._la_admin() and not self._tu_may_nay():
            u = self._user_google()
            if u:
                d['_nguoi_thuc_hien'] = u['email']
        h = (tr.get('post') or {}).get(d.get('lenh', ''))
        if not h:
            return self._gui(404, {'loi': 'Không có lệnh này'})
        return self._chay(h, d)


HTML = ''


def chuan_bi():
    global TRANGS, LOI_NAP, HTML
    TRANGS, LOI_NAP = nap_trang()
    HTML = trang_html()


def main(argv=None):
    global MANG_TT
    argv = list(sys.argv[1:] if argv is None else argv)
    if '--dat_mat_khau' in argv:
        import getpass
        while True:
            mk = getpass.getpass('Mật khẩu xem từ mạng nội bộ (≥ 10 ký tự, gõ không hiện): ')
            if mk != getpass.getpass('Gõ lại mật khẩu: '):
                print('Hai lần gõ khác nhau – gõ lại.')
                continue
            try:
                MNB.dat_mat_khau(mk)
                break
            except ValueError as e:
                print(e)
        print('Đã lưu (chỉ bản băm) vào', MNB.TEP)
        return
    cong = int(argv[argv.index('--cong') + 1]) if '--cong' in argv else int(os.environ.get('PORT') or CONG)
    dia_chi = '127.0.0.1'
    if '--public' in argv:                             # che do Web App Public: dang nhap Google + Admin duyet
        cfg_g = XG.doc_cau_hinh()
        H.che_do_public = True
        ds_d = list(cfg_g.get('public_hosts', []))
        if '--domain' in argv:
            raw_d = argv[argv.index('--domain') + 1]
            ds_d.extend(x.strip().lower() for x in raw_d.split(',') if x.strip())
        H.ds_domain = sorted(set(ds_d))
        dia_chi = '0.0.0.0'
        MANG_TT = ('<div class="mang-tt" title="Web App Public – đăng nhập Google & Admin duyệt"><span class="dot"></span>'
                   '<span>Web Public · <a href="/dang-xuat" style="color:inherit;text-decoration:underline">Đăng xuất</a></span></div>')
    elif '--tu_xa' in argv:                            # dien thoai o bat ky dau qua Cloudflare Tunnel, dang nhap bang mat khau rieng
        if not MNB.co_mat_khau():
            print('Chưa đặt mật khẩu: chạy  khung.py --dat_mat_khau  trước.')
            return
        H.tu_xa = True                                 # van chi nghe 127.0.0.1: chi cloudflared tren may nay noi vao duoc
        H.ds_domain = ['*.trycloudflare.com']
        if '--domain' in argv:
            raw_d = argv[argv.index('--domain') + 1]
            H.ds_domain = sorted({x.strip().lower() for x in raw_d.split(',') if x.strip()})
        MANG_TT = ('<div class="mang-tt" title="Truy cập từ xa bằng mật khẩu riêng"><span class="dot"></span>'
                   '<span>Từ xa · <a href="/dang-xuat" style="color:inherit;text-decoration:underline">Đăng xuất</a></span></div>')
    elif '--mang_noi_bo' in argv:                      # TAT mac dinh - chi khi anh dong y (XEM_TREN_DIEN_THOAI.bat)
        if not MNB.co_mat_khau():
            print('Chưa đặt mật khẩu: chạy  khung.py --dat_mat_khau  trước.')
            return
        H.mang_noi_bo, H.ten_may, dia_chi = True, MNB.ten_hop_le(), '0.0.0.0'
        ips = MNB.ip_lan()
        MANG_TT = ('<div class="mang-tt" title="Máy khác trong mạng nhà mở địa chỉ này, cần mật khẩu, chỉ xem được"><span class="dot"></span>'
                   '<span>Điện thoại (chỉ xem): %s</span></div>' % html.escape(', '.join('%s:%d' % (ip, cong) for ip in ips) or 'không thấy IP mạng nội bộ'))
    chuan_bi()
    url = 'http://127.0.0.1:%d/' % cong
    try:
        may = May((dia_chi, cong), H)
    except OSError:                                   # dang chay roi -> chi mo trinh duyet
        if '--khong_mo' not in argv:
            webbrowser.open(url)
        return
    print('Du bao coin tai %s (dong cua so nay de tat)' % url)
    if H.che_do_public:
        cfg_g = XG.doc_cau_hinh()
        print('WEB PUBLIC DANG BAT - dang nhap Google + Admin duyet. Cong: %d' % cong)
        if not cfg_g.get('client_id'):
            print('  [CANH BAO] Chua dat GOOGLE_CLIENT_ID trong .env hoac data\\google_auth.json!')
        print('  Admin: %s' % (', '.join(cfg_g.get('admin_emails', [])) or '(chua dat ADMIN_EMAILS)'))
    if H.mang_noi_bo:
        print('MANG NOI BO DANG BAT - chi xem, can mat khau. Tren dien thoai (cung Wi-Fi nha) mo:')
        for ip in MNB.ip_lan():
            print('   http://%s:%d/' % (ip, cong))
        print('Dong cua so nay = tat. Chi dung o mang nha tin cay (HTTP khong ma hoa).')
    for ten, e in LOI_NAP:
        print('Khong nap duoc trang %s: %s' % (ten, e))
    if '--khong_mo' not in argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        may.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == '__main__':
    main()
