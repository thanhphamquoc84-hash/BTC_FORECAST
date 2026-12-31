# -*- coding: utf-8 -*-
r"""P3 (20/11/2026) - van hanh chac chan cho lich LAVITA_DU_BAO_COIN (lavita_cap_nhat.py goi).

  ghi(loai, **truong)      : nhat ky co cau truc logs\van_hanh.jsonl (1 dong JSON / su kien), tu xoa dong > 30 ngay
  doc_nhat_ky(n)           : n dong cuoi (moi nhat truoc) cho trang "Loi & van hanh"
  mang_on()                : thu Binance /api/v3/ping, thu lai 3 lan (cho 30 s, 90 s) -> (ok, loi)
  ket_thuc_lan(ok, ...)    : dem loi lien tiep (data\van_hanh_trang_thai.json); hong 2 lan lien tiep -> bao Telegram 1 lan;
                             lan dau chay tot sau do -> bao "da hoi phuc"
  gui_telegram(text)       : token tu Windows Credential Manager (lavita_bi_mat) hoac bien moi truong; KHONG ghi/in token,
                             loi chi ghi ten loai loi (URL chua token)
  sao_luu(db)              : sqlite backup API (ban nhat quan ke ca khi dang ghi) -> data\sao_luu\btc_YYYYMMDD.sqlite,
                             1 lan / ngay, giu 7 ban, kiem quick_check, thieu cho trong dia thi bo qua
  ghi_phien_ban(db, id_tu) : phien ban mo hinh cho cac du bao vua tao (bang MOI lavita_phien_ban_du_bao - khong doi bang cu):
                             thoi diem huan luyen (mtime file models\<coin>\model_<khung>.joblib) + sha1 12 ky tu
Chi dung thu vien chuan.
"""
import datetime
import glob
import hashlib
import json
import os
import shutil
import sqlite3
import time
import urllib.error
import urllib.request

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
NGAY_GIU_NHAT_KY = 30
SO_BAN_SAO_LUU = 7
LOI_BAO = 2                      # hong 2 lan lien tiep -> bao Telegram
CHO_THU_LAI = (30, 90)           # giay giua cac lan thu mang
URL_PING = ('https://api.binance.com/api/v3/ping', 'https://data-api.binance.vision/api/v3/ping')
_NGU = time.sleep                # test thay


def _p(*a, goc=None):
    return os.path.join(goc or GOC, *a)


def _bay_gio():
    return datetime.datetime.now().isoformat(timespec='seconds')


# ---------------------------------------------------------------- nhat ky JSONL
def ghi(loai, goc=None, **truong):
    """Them 1 dong {ts, loai, ...}. Khong bao gio nem loi (nhat ky hong khong lam hong lan chay)."""
    p = _p('logs', 'van_hanh.jsonl', goc=goc)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'a', encoding='utf-8') as f:
            f.write(che(json.dumps(dict(ts=_bay_gio(), loai=loai, **truong), ensure_ascii=False, default=str)) + '\n')
        don_nhat_ky(goc=goc)
    except Exception:
        pass


def don_nhat_ky(ngay=NGAY_GIU_NHAT_KY, goc=None, bay_gio=None):
    """Xoa dong cu hon `ngay` ngay (chi viet lai file khi dong dau da qua han). Tra ve so dong da xoa."""
    p = _p('logs', 'van_hanh.jsonl', goc=goc)
    han = ((bay_gio or datetime.datetime.now()) - datetime.timedelta(days=ngay)).isoformat(timespec='seconds')
    try:
        with open(p, encoding='utf-8') as f:
            dau = f.readline()
            if not dau or json.loads(dau).get('ts', '') >= han:
                return 0
            f.seek(0)
            dong = f.readlines()
    except (OSError, ValueError):
        return 0
    giu = []
    for d in dong:
        try:
            if json.loads(d).get('ts', '') >= han:
                giu.append(d)
        except ValueError:
            pass
    tam = p + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        f.writelines(giu)
    os.replace(tam, p)
    return len(dong) - len(giu)


def doc_nhat_ky(n=50, loai=None, goc=None):
    p = _p('logs', 'van_hanh.jsonl', goc=goc)
    try:
        with open(p, encoding='utf-8') as f:
            dong = f.readlines()
    except OSError:
        return []
    out = []
    for d in reversed(dong):
        try:
            x = json.loads(d)
        except ValueError:
            continue
        if loai is None or x.get('loai') == loai:
            out.append(x)
            if len(out) >= n:
                break
    return out


# ---------------------------------------------------------------- trang thai / dem loi
def doc_trang_thai(goc=None):
    try:
        with open(_p('data', 'van_hanh_trang_thai.json', goc=goc), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return dict(loi_lien_tiep=0, da_bao_hong=False)


def _luu_trang_thai(tt, goc=None):
    p = _p('data', 'van_hanh_trang_thai.json', goc=goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(tt, f, ensure_ascii=False, indent=1)
    os.replace(p + '.tam', p)


def ket_thuc_lan(ok, loi=None, giay=None, goc=None, gui=None, **them):
    """Ghi ket qua 1 lan chay lich, dem loi lien tiep, bao Telegram khi hong LOI_BAO lan lien tiep / khi hoi phuc.
    loi: list chuoi ngan (khong chua token). gui: ham gui tin (mac dinh gui_telegram). Tra ve trang thai moi."""
    gui = gui or gui_telegram
    loi = [che(str(x))[:300] for x in (loi or [])]
    tt = doc_trang_thai(goc)
    tt.update(lan_cuoi=_bay_gio(), lan_cuoi_ok=bool(ok), lan_cuoi_giay=giay, lan_cuoi_loi=loi, **them)
    if ok:
        if tt.get('da_bao_hong'):
            n = tt.get('loi_lien_tiep', 0)
            ghi('telegram', goc=goc, viec='hoi_phuc',
                gui=bool(gui('✅ <b>Dự báo coin đã chạy lại bình thường</b> sau %d lần lỗi liên tiếp.' % n)))
        tt.update(loi_lien_tiep=0, da_bao_hong=False, lan_ok_cuoi=tt['lan_cuoi'])
    else:
        tt['loi_lien_tiep'] = tt.get('loi_lien_tiep', 0) + 1
        if tt['loi_lien_tiep'] >= LOI_BAO and not tt.get('da_bao_hong'):
            nd = ('⚠️ <b>Dự báo coin lỗi %d lần liên tiếp</b>\n%s\nLần chạy tốt gần nhất: %s. Xem trang "Lỗi & vận hành".'
                  % (tt['loi_lien_tiep'], _html('; '.join(loi) or 'không rõ'), tt.get('lan_ok_cuoi') or 'chưa có'))
            tt['da_bao_hong'] = bool(gui(nd))
            ghi('telegram', goc=goc, viec='bao_hong', gui=tt['da_bao_hong'])
    ghi('lan_chay', goc=goc, ok=bool(ok), giay=giay, loi=loi, loi_lien_tiep=tt['loi_lien_tiep'], **them)
    _luu_trang_thai(tt, goc)
    return tt


def _html(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# ---------------------------------------------------------------- Telegram (khong lo token)
_TK = []


def che(s):
    """Thay token Telegram (neu co trong chuoi) bang ban che - dung cho moi thu ghi ra nhat ky / tin nhan."""
    if not _TK:
        _TK.append(_lay_token()[0] or '')
    tk = _TK[0]
    if tk and tk in s:
        s = s.replace(tk, (tk[:4] + '…' + tk[-4:]) if len(tk) > 12 else '…')
    return s


def _lay_token():
    try:
        import lavita_bi_mat
        tk, chat = lavita_bi_mat.doc()
    except Exception:
        tk, chat = None, None
    return tk or os.environ.get('TELEGRAM_BOT_TOKEN'), chat or os.environ.get('TELEGRAM_CHAT_ID')


def gui_telegram(text, _mo=None):
    """True neu gui duoc. Loi: chi ghi ten loai loi (thong bao loi urllib co the chua URL co token)."""
    if _mo is None:                                  # cong tac chung data/telegram.json
        import lavita_bi_mat
        if lavita_bi_mat.tg_tat():
            ghi('telegram', viec='bo_qua', ly_do='đang tắt')
            return False
    tk, chat = _lay_token()
    if not (tk and chat):
        ghi('telegram', viec='bo_qua', ly_do='chưa lưu token')
        return False
    body = json.dumps(dict(chat_id=chat, text=text, parse_mode='HTML', disable_web_page_preview=True)).encode('utf-8')
    req = urllib.request.Request('https://api.telegram.org/bot%s/sendMessage' % tk, data=body,
                                 headers={'Content-Type': 'application/json'})
    try:
        with (_mo or urllib.request.urlopen)(req, timeout=20) as r:
            return 200 <= getattr(r, 'status', 200) < 300
    except Exception as e:
        ma = getattr(e, 'code', '')
        ghi('telegram', viec='loi', loi=type(e).__name__ + (' %s' % ma if ma else ''))
        return False


# ---------------------------------------------------------------- mang + thu lai
def mang_on(urls=URL_PING, cho=CHO_THU_LAI, _mo=None):
    """(True, '') neu 1 trong cac URL tra 200; thu lai len(cho) lan. (False, loi) neu het lan."""
    loi = ''
    for lan in range(len(cho) + 1):
        for u in urls:
            try:
                with (_mo or urllib.request.urlopen)(u, timeout=15) as r:
                    if 200 <= getattr(r, 'status', 200) < 300:
                        if lan:
                            ghi('mang', ok=True, lan_thu=lan + 1)
                        return True, ''
            except Exception as e:
                loi = '%s: %s' % (u.split('/')[2], type(e).__name__)
        if lan < len(cho):
            ghi('mang', ok=False, lan_thu=lan + 1, loi=loi, cho_giay=cho[lan])
            _NGU(cho[lan])
    return False, 'Mất mạng / không tới được Binance sau %d lần thử (%s)' % (len(cho) + 1, loi)


LOI_MANG = (ConnectionError, TimeoutError, urllib.error.URLError)


def la_loi_mang(e):
    if isinstance(e, LOI_MANG):
        return True
    ten = type(e).__module__ + '.' + type(e).__name__
    return ten.startswith('requests.') or 'Timeout' in ten or 'Connection' in ten


def thu_lai(fn, cho=CHO_THU_LAI, ten='viec'):
    """Chay fn(); loi MANG -> cho roi chay lai (toi da len(cho) lan nua). Loi khac -> nem ngay."""
    for lan in range(len(cho) + 1):
        try:
            return fn()
        except Exception as e:
            if not la_loi_mang(e) or lan >= len(cho):
                raise
            ghi('thu_lai', viec=ten, lan_thu=lan + 1, loi=type(e).__name__, cho_giay=cho[lan])
            _NGU(cho[lan])


# ---------------------------------------------------------------- sao luu
def ds_sao_luu(goc=None):
    out = []
    for p in sorted(glob.glob(_p('data', 'sao_luu', 'btc_*.sqlite', goc=goc)), reverse=True):
        st = os.stat(p)
        out.append(dict(ten=os.path.basename(p), mb=round(st.st_size / 1e6, 1),
                        luc=datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds')))
    return out


def sao_luu(db_path=None, goc=None, giu=SO_BAN_SAO_LUU, ngay=None, ep=False):
    """1 ban / ngay. Tra ve dict (lam, ten, mb, giay, xoa, loi). Khong nem loi."""
    db_path = db_path or _p('data', 'btc.sqlite', goc=goc)
    thu_muc = _p('data', 'sao_luu', goc=goc)
    ngay = ngay or datetime.date.today()
    dich = os.path.join(thu_muc, 'btc_%s.sqlite' % ngay.strftime('%Y%m%d'))
    kq = dict(lam=False, ten=os.path.basename(dich))
    if os.path.exists(dich) and not ep:
        return kq
    t0 = time.time()
    tam = dich + '.tam'
    try:
        os.makedirs(thu_muc, exist_ok=True)
        can = os.path.getsize(db_path) * 1.2
        if shutil.disk_usage(thu_muc).free < can:
            raise OSError('ổ đĩa còn %.1f GB, cần ~%.1f GB' % (shutil.disk_usage(thu_muc).free / 1e9, can / 1e9))
        src = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=60)
        dst = sqlite3.connect(tam)
        try:
            src.backup(dst)                        # 1 buoc: giu khoa doc den het -> ban nhat quan, khong chen giua luc ghi
            ok = dst.execute('PRAGMA quick_check').fetchone()[0]
        finally:
            dst.close()
            src.close()
        if ok != 'ok':
            raise sqlite3.DatabaseError('bản sao lưu lỗi quick_check: %s' % ok)
        os.replace(tam, dich)
        cu = sorted(glob.glob(os.path.join(thu_muc, 'btc_*.sqlite')), reverse=True)[giu:]
        for p in cu:
            os.remove(p)
        kq.update(lam=True, mb=round(os.path.getsize(dich) / 1e6, 1), giay=round(time.time() - t0, 1),
                  xoa=[os.path.basename(p) for p in cu])
        ghi('sao_luu', goc=goc, ok=True, ten=kq['ten'], mb=kq['mb'], giay=kq['giay'], xoa=kq['xoa'])
    except Exception as e:
        try:
            os.remove(tam)
        except OSError:
            pass
        kq.update(lam=True, loi='%s: %s' % (type(e).__name__, e))
        ghi('sao_luu', goc=goc, ok=False, ten=kq['ten'], loi=kq['loi'])
    return kq


# ---------------------------------------------------------------- phien ban mo hinh
BANG_PB = ('CREATE TABLE IF NOT EXISTS lavita_phien_ban_du_bao (symbol TEXT, created_ts INTEGER, horizon TEXT, '
           'forecast_id INTEGER, huan_luyen_luc TEXT, model_hash TEXT, ghi_luc TEXT, '
           'PRIMARY KEY (symbol, created_ts, horizon))')


def id_du_bao_cuoi(db_path):
    try:
        c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
        try:
            return c.execute('SELECT COALESCE(MAX(id), 0) FROM forecasts').fetchone()[0]
        finally:
            c.close()
    except sqlite3.Error:
        return 0


def _hash_mo_hinh(p, cache):
    st = os.stat(p)
    k = '%s|%d|%d' % (p, st.st_mtime_ns, st.st_size)
    if k not in cache:
        h = hashlib.sha1()
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''):
                h.update(b)
        cache[k] = h.hexdigest()[:12]
    return datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'), cache[k]


def ghi_phien_ban(db_path, id_tu, model_dir=None, goc=None):
    """Ghi phien ban mo hinh cho moi du bao co id > id_tu (vua tao lan nay). Tra ve so dong."""
    model_dir = model_dir or _p('models', goc=goc)
    p_cache = _p('data', 'phien_ban_mo_hinh_cache.json', goc=goc)
    try:
        with open(p_cache, encoding='utf-8') as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    c = sqlite3.connect(db_path, timeout=60)
    try:
        c.execute(BANG_PB)
        rows, luc, n = c.execute('SELECT id, symbol, created_ts, horizon FROM forecasts WHERE id>?', (id_tu,)).fetchall(), _bay_gio(), 0
        for fid, sym, cts, hz in rows:
            p = os.path.join(model_dir, sym, 'model_%s.joblib' % hz)
            if not os.path.isfile(p) and sym == 'BTCUSDT':
                p = os.path.join(model_dir, 'model_%s.joblib' % hz)
            if not os.path.isfile(p):
                continue
            hl, hs = _hash_mo_hinh(p, cache)
            c.execute('INSERT OR REPLACE INTO lavita_phien_ban_du_bao VALUES (?,?,?,?,?,?,?)', (sym, cts, hz, fid, hl, hs, luc))
            n += 1
        c.commit()
    finally:
        c.close()
    song = {k: v for k, v in cache.items() if os.path.exists(k.split('|')[0])}
    try:
        with open(p_cache + '.tam', 'w', encoding='utf-8') as f:
            json.dump(song, f)
        os.replace(p_cache + '.tam', p_cache)
    except OSError:
        pass
    return n


def phien_ban_tom_tat(db_path):
    """Cho trang: so du bao co phien ban + mo hinh moi nhat / cu nhat dang dung o lan du bao gan nhat."""
    try:
        c = sqlite3.connect('file:%s?mode=ro' % db_path.replace('\\', '/'), uri=True, timeout=30)
    except sqlite3.Error:
        return None
    try:
        if not c.execute("SELECT 1 FROM sqlite_master WHERE name='lavita_phien_ban_du_bao'").fetchone():
            return None
        n, lan = c.execute('SELECT COUNT(*), MAX(ghi_luc) FROM lavita_phien_ban_du_bao').fetchone()
        r = c.execute('SELECT MIN(huan_luyen_luc), MAX(huan_luyen_luc), COUNT(*), COUNT(DISTINCT model_hash) '
                      'FROM lavita_phien_ban_du_bao WHERE ghi_luc=?', (lan,)).fetchone()
        return dict(so_dong=n, ghi_luc=lan, hl_cu_nhat=r[0], hl_moi_nhat=r[1], so_du_bao=r[2], so_mo_hinh=r[3])
    except sqlite3.Error:
        return None
    finally:
        c.close()


# ---------------------------------------------------------------- lich chay ca khi chua dang nhap
TEN_LICH = 'LAVITA_DU_BAO_COIN'


def lenh_lich_khong_dang_nhap(goc=None, user=None):
    """Lenh schtasks tao lai lich moi gio phut 05 voi 'Run whether user is logged on or not'.
    /RP * -> Windows hoi mat khau trong cua so lenh (phan mem KHONG luu, KHONG thay mat khau)."""
    bat = _p('lavita_cap_nhat.bat', goc=goc)
    user = user or '%s\\%s' % (os.environ.get('USERDOMAIN', '.'), os.environ.get('USERNAME', ''))
    return ('schtasks /Create /TN %s /TR "\\"%s\\"" /SC HOURLY /MO 1 /ST 00:05 /RU "%s" /RP * /F'
            % (TEN_LICH, bat, user))
