# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - XAC THUC GOOGLE + DUYET NGUOI DUNG CHO WEB APP PUBLIC (chi thu vien chuan)

Dung khi chay: python giao_dien\khung.py --public [--cong 8768] [--domain ten.mien]
Cau hinh (bien moi truong, file .env hoac data\google_auth.json - ngoai Git):
  GOOGLE_CLIENT_ID : OAuth 2.0 Web Client ID tao tren Google Cloud Console
  ADMIN_EMAILS     : danh sach email Admin cach nhau dau phay (vd: email_cua_ban@gmail.com)
                     Admin tu dong duoc duyet va co quyen duyet / tu choi / thu hoi nguoi dung khac.
Danh sach nguoi dung luu tai data\nguoi_dung.json (ngoai Git):
  - Nguoi moi dang nhap Google -> trang_thai = 'cho_duyet' -> hien trang cho Admin duyet.
  - Admin bam Duyet -> trang_thai = 'da_duyet' -> vao xem du lieu (chi doc, chan moi POST he thong).
  - Admin bam Thu hoi / Tu choi -> trang_thai = 'tu_choi' -> bi dang xuat ngay lap tuc.
"""
import html, json, os, secrets, threading, time, urllib.error, urllib.parse, urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP_CAU_HINH = os.path.join(GOC, 'data', 'google_auth.json')
TEP_NGUOI_DUNG = os.path.join(GOC, 'data', 'nguoi_dung.json')
COOKIE = 'btcf_gphien'
PHIEN_GIAY = 7 * 24 * 3600
TOKENINFO_URL = 'https://oauth2.googleapis.com/tokeninfo?id_token='

_PHIEN = {}   # token -> {'email': str, 'het_han': float}
_KHOA = threading.Lock()


def _doc_env_file(goc=None):
    """Doc nhe file .env (chi thu vien chuan, khong can python-dotenv)."""
    kq = {}
    p = os.path.join(goc or GOC, '.env')
    try:
        with open(p, encoding='utf-8') as f:
            for dong in f:
                s = dong.strip()
                if not s or s.startswith('#') or '=' not in s:
                    continue
                k, v = s.split('=', 1)
                kq[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return kq


def doc_cau_hinh(tep=None, goc=None):
    """Tra {'client_id': str, 'admin_emails': list[str], 'public_hosts': list[str]}."""
    cfg = {}
    p = tep or os.path.join(goc or GOC, 'data', 'google_auth.json')
    try:
        with open(p, encoding='utf-8') as f:
            cfg = json.load(f) or {}
    except (OSError, ValueError):
        cfg = {}
    envf = _doc_env_file(goc)

    def _lay(ten_env, ten_cfg, mac_dinh=''):
        v = os.environ.get(ten_env)
        if v is None or not v.strip():
            v = envf.get(ten_env)
        if v is None or not str(v).strip():
            v = cfg.get(ten_cfg, mac_dinh)
        return v

    cid = str(_lay('GOOGLE_CLIENT_ID', 'client_id', '')).strip()
    raw_ad = _lay('ADMIN_EMAILS', 'admin_emails', '')
    if isinstance(raw_ad, list):
        admins = [str(x).strip().lower() for x in raw_ad if str(x).strip()]
    else:
        admins = [x.strip().lower() for x in str(raw_ad).replace(';', ',').split(',') if x.strip()]
    raw_hosts = _lay('PUBLIC_HOSTS', 'public_hosts', '')
    if isinstance(raw_hosts, list):
        hosts = [str(x).strip().lower() for x in raw_hosts if str(x).strip()]
    else:
        hosts = [x.strip().lower() for x in str(raw_hosts).replace(';', ',').split(',') if x.strip()]
    return {'client_id': cid, 'admin_emails': sorted(set(admins)), 'public_hosts': sorted(set(hosts))}


def luu_cau_hinh(client_id, admin_emails, tep=None):
    p = tep or TEP_CAU_HINH
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if isinstance(admin_emails, str):
        admins = [x.strip().lower() for x in admin_emails.replace(';', ',').split(',') if x.strip()]
    else:
        admins = [str(x).strip().lower() for x in (admin_emails or []) if str(x).strip()]
    d = {'client_id': (client_id or '').strip(), 'admin_emails': sorted(set(admins))}
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    return d


def _doc_ds_unlocked(tep=None):
    p = tep or TEP_NGUOI_DUNG
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
            if isinstance(d, dict):
                return d
    except (OSError, ValueError):
        pass
    return {}


def _luu_ds_unlocked(ds, tep=None):
    p = tep or TEP_NGUOI_DUNG
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(ds, f, ensure_ascii=False, indent=2)
    os.replace(tmp, p)


def la_admin_email(email, cfg=None):
    em = (email or '').strip().lower()
    if not em:
        return False
    c = cfg if cfg is not None else doc_cau_hinh()
    return em in c.get('admin_emails', [])


def danh_sach_nguoi_dung(tep=None, cfg=None):
    c = cfg if cfg is not None else doc_cau_hinh()
    with _KHOA:
        ds = _doc_ds_unlocked(tep)
    ra = []
    for em, u in ds.items():
        item = dict(u)
        item['email'] = em
        if la_admin_email(em, c):
            item['vai_tro'] = 'admin'
            item['trang_thai'] = 'da_duyet'
        ra.append(item)
    thu_tu = {'cho_duyet': 0, 'da_duyet': 1, 'tu_choi': 2}
    ra.sort(key=lambda x: (thu_tu.get(x.get('trang_thai'), 9), -(x.get('lan_cuoi') or x.get('tao_luc') or 0)))
    return ra


def lay_nguoi_dung(email, tep=None, cfg=None):
    em = (email or '').strip().lower()
    if not em:
        return None
    c = cfg if cfg is not None else doc_cau_hinh()
    with _KHOA:
        ds = _doc_ds_unlocked(tep)
        u = dict(ds.get(em) or {})
    if la_admin_email(em, c):
        u.setdefault('email', em)
        u.setdefault('ten', em.split('@')[0])
        u['vai_tro'] = 'admin'
        u['trang_thai'] = 'da_duyet'
        return u
    if not u:
        return None
    u['email'] = em
    return u


def cap_nhat_trang_thai(email, trang_thai, duyet_boi='admin', ten='', tep=None, cfg=None):
    em = (email or '').strip().lower()
    if not em or '@' not in em:
        raise ValueError('Email không hợp lệ')
    if trang_thai not in ('cho_duyet', 'da_duyet', 'tu_choi'):
        raise ValueError('Trạng thái không hợp lệ')
    c = cfg if cfg is not None else doc_cau_hinh()
    if la_admin_email(em, c) and trang_thai != 'da_duyet':
        raise ValueError('Không thể khóa tài khoản Admin')
    now = int(time.time())
    with _KHOA:
        ds = _doc_ds_unlocked(tep)
        u = ds.get(em) or {'email': em, 'ten': ten or em.split('@')[0], 'anh': '', 'vai_tro': 'xem', 'tao_luc': now, 'lan_cuoi': 0}
        if ten:
            u['ten'] = ten
        u['trang_thai'] = trang_thai
        u['vai_tro'] = 'admin' if la_admin_email(em, c) else 'xem'
        u['duyet_boi'] = duyet_boi
        u['duyet_luc'] = now
        ds[em] = u
        _luu_ds_unlocked(ds, tep)
        if trang_thai != 'da_duyet':
            for tk in [k for k, v in _PHIEN.items() if v.get('email') == em]:
                _PHIEN.pop(tk, None)
        return dict(u)


def xoa_nguoi_dung(email, tep=None, cfg=None):
    em = (email or '').strip().lower()
    c = cfg if cfg is not None else doc_cau_hinh()
    if la_admin_email(em, c):
        raise ValueError('Không thể xóa tài khoản Admin')
    with _KHOA:
        ds = _doc_ds_unlocked(tep)
        ds.pop(em, None)
        _luu_ds_unlocked(ds, tep)
        for tk in [k for k, v in _PHIEN.items() if v.get('email') == em]:
            _PHIEN.pop(tk, None)


def xac_minh_google_token(id_token, client_id):
    """Xac minh Google ID Token qua oauth2.googleapis.com/tokeninfo. Tra dict {email, ten, anh}."""
    if not id_token or len(id_token) < 20:
        raise ValueError('Thiếu mã xác thực Google')
    if not client_id:
        raise ValueError('Chưa cấu hình GOOGLE_CLIENT_ID trên máy chủ')
    url = TOKENINFO_URL + urllib.parse.quote(id_token, safe='')
    req = urllib.request.Request(url, headers={'Accept': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError:
        raise ValueError('Mã đăng nhập Google không hợp lệ hoặc đã hết hạn')
    except Exception as e:
        raise ValueError('Không kết nối được máy chủ Google để xác minh (%s)' % type(e).__name__)
    aud = str(data.get('aud') or '')
    iss = str(data.get('iss') or '')
    email = str(data.get('email') or '').strip().lower()
    verified = str(data.get('email_verified') or '').lower() == 'true'
    try:
        exp = int(data.get('exp') or 0)
    except ValueError:
        exp = 0
    if aud != client_id:
        raise ValueError('Mã Google không khớp ứng dụng này')
    if iss not in ('accounts.google.com', 'https://accounts.google.com'):
        raise ValueError('Nguồn xác thực không phải Google')
    if not email or not verified:
        raise ValueError('Tài khoản Google chưa xác minh email')
    if exp <= int(time.time()):
        raise ValueError('Phiên đăng nhập Google đã hết hạn, vui lòng thử lại')
    return {
        'email': email,
        'ten': str(data.get('name') or email.split('@')[0]),
        'anh': str(data.get('picture') or ''),
    }


def _bao_telegram_user_moi(email, ten):
    """Gui thong bao Telegram cho Admin khi co nguoi dung moi xin duyet (best-effort, khong gay loi)."""
    try:
        import sys
        if GOC not in sys.path:
            sys.path.insert(0, GOC)
        try:
            import lavita_bi_mat as BM
            if BM.tg_tat():                              # cong tac chung data/telegram.json
                return
            tk, cid = BM.doc()
        except Exception:
            tk, cid = '', ''
        envf = _doc_env_file()
        tk = tk or os.environ.get('TELEGRAM_BOT_TOKEN') or envf.get('TELEGRAM_BOT_TOKEN') or ''
        cid = cid or os.environ.get('TELEGRAM_CHAT_ID') or envf.get('TELEGRAM_CHAT_ID') or ''
        if not tk or not cid:
            return
        msg = 'Web App BTC_FORECAST: Người dùng mới đang chờ duyệt\n• Tên: %s\n• Email: %s\nVào mục Hệ thống → Người dùng để duyệt.' % (ten, email)
        body = urllib.parse.urlencode({'chat_id': cid, 'text': msg}).encode('utf-8')
        req = urllib.request.Request('https://api.telegram.org/bot%s/sendMessage' % tk, data=body, method='POST')
        urllib.request.urlopen(req, timeout=5).read()
    except Exception:
        pass


def dang_nhap_bang_google(id_token, tep=None, cfg=None, verifier=None):
    """Xu ly dang nhap Google. Tra dict {ok, trang_thai, token, user, thong_bao}."""
    c = cfg if cfg is not None else doc_cau_hinh()
    ham = verifier or xac_minh_google_token
    info = ham(id_token, c.get('client_id', ''))
    em = info['email'].strip().lower()
    now = int(time.time())
    la_ad = la_admin_email(em, c)
    moi_xin = False

    with _KHOA:
        ds = _doc_ds_unlocked(tep)
        u = ds.get(em)
        if not u:
            u = {
                'email': em,
                'ten': info.get('ten') or em.split('@')[0],
                'anh': info.get('anh') or '',
                'trang_thai': 'da_duyet' if la_ad else 'cho_duyet',
                'vai_tro': 'admin' if la_ad else 'xem',
                'tao_luc': now,
                'lan_cuoi': now,
            }
            moi_xin = not la_ad
        else:
            u['ten'] = info.get('ten') or u.get('ten') or em.split('@')[0]
            u['anh'] = info.get('anh') or u.get('anh') or ''
            u['lan_cuoi'] = now
            if la_ad:
                u['trang_thai'] = 'da_duyet'
                u['vai_tro'] = 'admin'
        ds[em] = u
        _luu_ds_unlocked(ds, tep)

        if u['trang_thai'] == 'da_duyet':
            tk = secrets.token_urlsafe(32)
            for k in [k for k, v in _PHIEN.items() if v.get('het_han', 0) < now]:
                _PHIEN.pop(k, None)
            _PHIEN[tk] = {'email': em, 'het_han': now + PHIEN_GIAY}
            return {'ok': True, 'trang_thai': 'da_duyet', 'token': tk, 'user': dict(u), 'thong_bao': ''}

    if moi_xin:
        threading.Thread(target=_bao_telegram_user_moi, args=(em, u['ten']), daemon=True).start()

    if u['trang_thai'] == 'cho_duyet':
        return {
            'ok': False,
            'trang_thai': 'cho_duyet',
            'token': '',
            'user': dict(u),
            'thong_bao': 'Tài khoản %s đang chờ Admin duyệt. Vui lòng liên hệ quản trị viên.' % em,
        }
    return {
        'ok': False,
        'trang_thai': 'tu_choi',
        'token': '',
        'user': dict(u),
        'thong_bao': 'Tài khoản %s chưa được cấp quyền truy cập.' % em,
    }


def _tach_cookie(cookie_hdr):
    for p in (cookie_hdr or '').split(';'):
        k, _, v = p.strip().partition('=')
        if k == COOKIE:
            return v
    return ''


def nguoi_dung_hien_tai(cookie_hdr, tep=None, cfg=None):
    """Kiem tra cookie va doi chieu trang_thai live trong nguoi_dung.json. Tra dict user hoac None."""
    tk = _tach_cookie(cookie_hdr)
    if not tk:
        return None
    now = time.time()
    with _KHOA:
        p = _PHIEN.get(tk)
        if not p or p.get('het_han', 0) <= now:
            _PHIEN.pop(tk, None)
            return None
        em = p['email']
    u = lay_nguoi_dung(em, tep=tep, cfg=cfg)
    if not u or u.get('trang_thai') != 'da_duyet':
        with _KHOA:
            _PHIEN.pop(tk, None)
        return None
    return u


def dang_xuat(cookie_hdr):
    tk = _tach_cookie(cookie_hdr)
    if tk:
        with _KHOA:
            _PHIEN.pop(tk, None)


def host_public_hop_le(host, ds_domain=None):
    """Kiem tra Host khi chay --public. Neu ds_domain rong -> chap nhan moi ten mien hop le."""
    h = (host or '').strip().lower()
    if not h or any(c in h for c in ' /\\@'):
        return False
    if not ds_domain:
        return True
    for mau in ds_domain:
        m = mau.strip().lower()
        if not m:
            continue
        if m.startswith('*.'):
            if h.endswith(m[1:]) and len(h) > len(m) - 1:
                return True
        elif h == m:
            return True
    return False


def trang_dang_nhap_html(client_id, thong_bao=''):
    cid = (client_id or '').strip()
    tb_html = '<div class="tb">%s</div>' % html.escape(thong_bao) if thong_bao else ''
    if not cid:
        khung_nut = ('<div class="tb er">Máy chủ chưa cấu hình <b>GOOGLE_CLIENT_ID</b>.<br>'
                     'Thêm <code>GOOGLE_CLIENT_ID=...</code> và <code>ADMIN_EMAILS=...</code> vào file <code>.env</code> hoặc <code>data/google_auth.json</code> rồi khởi động lại.</div>')
        gsi_script = ''
    else:
        khung_nut = ('<div id="nutG" class="g-wrap"></div>'
                     '<div id="kq" class="tb" style="display:none"></div>')
        gsi_script = (
            '<script src="https://accounts.google.com/gsi/client" async defer></script>\n'
            '<script>\n'
            'const CID=' + json.dumps(cid) + ';\n'
            'function bao(t,loai){const e=document.getElementById("kq");e.style.display="block";e.className="tb "+(loai||"");e.textContent=t}\n'
            'async function xuLyGoogle(resp){\n'
            '  bao("Đang xác minh tài khoản Google...","info");\n'
            '  try{\n'
            '    const r=await fetch("/dang-nhap-google",{method:"POST",headers:{"Content-Type":"application/json","X-Lavita":"1"},body:JSON.stringify({credential:resp.credential})});\n'
            '    const j=await r.json();\n'
            '    if(r.ok&&j.ok){location.replace("/");return}\n'
            '    bao(j.thong_bao||j.loi||"Không đăng nhập được",j.trang_thai==="cho_duyet"?"warn":"er");\n'
            '  }catch(e){bao("Lỗi kết nối máy chủ: "+e.message,"er")}\n'
            '}\n'
            'window.onload=function(){\n'
            '  if(!window.google||!google.accounts){bao("Không tải được nút đăng nhập Google (kiểm tra mạng).","er");return}\n'
            '  google.accounts.id.initialize({client_id:CID,callback:xuLyGoogle,ux_mode:"popup"});\n'
            '  google.accounts.id.renderButton(document.getElementById("nutG"),{theme:"outline",size:"large",shape:"pill",width:290,text:"signin_with",locale:"vi"});\n'
            '};\n'
            '</script>'
        )
    return (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="theme-color" content="#0f172a">'
        '<link rel="manifest" href="/manifest.json">'
        '<title>Đăng nhập – Dự báo coin</title><style>'
        '*{box-sizing:border-box}body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:#0f172a;color:#e2e8f0;'
        'display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;padding:16px}'
        '.box{background:#1e293b;border:1px solid #334155;border-radius:18px;padding:28px 24px;width:100%;max-width:380px;'
        'box-shadow:0 20px 50px rgba(0,0,0,.35);text-align:center}'
        '.logo{width:52px;height:52px;border-radius:14px;background:linear-gradient(135deg,#2563eb,#0ea5e9);'
        'display:inline-flex;align-items:center;justify-content:center;margin-bottom:14px;color:#fff}'
        'h1{margin:0 0 8px;font-size:21px;font-weight:700;color:#f8fafc}'
        'p{margin:0 0 20px;font-size:14px;color:#94a3b8;line-height:1.5}'
        '.g-wrap{display:flex;justify-content:center;min-height:44px;margin:8px 0 4px}'
        '.tb{margin-top:16px;padding:12px 14px;border-radius:10px;font-size:13.5px;line-height:1.5;text-align:left;'
        'background:#334155;color:#f1f5f9}'
        '.tb.warn{background:#422006;border:1px solid #a16207;color:#fef08a}'
        '.tb.er{background:#450a0a;border:1px solid #b91c1c;color:#fecaca}'
        '.tb.info{background:#172554;border:1px solid #1d4ed8;color:#bfdbfe}'
        '.note{margin-top:18px;font-size:12px;color:#64748b}'
        'code{background:#0f172a;padding:2px 6px;border-radius:4px;font-size:12px}'
        '</style></head><body><div class="box">'
        '<div class="logo"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M3 17l6-6 4 4 8-8"/><path d="M14 7h7v7"/></svg></div>'
        '<h1>Dự báo coin</h1>'
        '<p>Đăng nhập bằng tài khoản Google.<br>Tài khoản mới cần được quản trị viên duyệt trước khi xem số liệu.</p>'
        + khung_nut + tb_html +
        '<div class="note">Chỉ xem dữ liệu · Không khuyến nghị đầu tư</div>'
        '</div>' + gsi_script + '</body></html>'
    )
