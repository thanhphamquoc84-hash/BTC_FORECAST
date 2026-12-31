# -*- coding: utf-8 -*-
"""LAVITA (20/11/2026) - CANH BAO DO ANH TU DAT cho module Du bao coin (khong can pandas, chi thu vien chuan).

Quy tac luu o data/canh_bao_rieng.json: {"quy_tac": [...], "da_bao": {id: ms}, "nhat_ky": [...]}
  quy tac = dict(id, coin, loai, nguong, khung, vung, telegram, bat, nhac_lai_phut, ghi_chu)
  loai: gia_tren | gia_duoi (nguong = gia) · ngoai_vung (khung 1h/1d/1w/1m, vung 70/90: gia ra ngoai vung du bao moi nhat)
        bien_dong_24h (nguong = % thay doi 24 gio, ca 2 chieu) · btc_hoi (nguong = cap tin hieu 1 som / 2 xac nhan; chi tren trang)
Hai noi kiem tra:
  - Trang Du bao coin (trinh duyet, gia truc tiep): am thanh + thong bao Windows + bao ve may chu -> ghi da_bao (+ Telegram neu chon).
  - Lich moi gio (lavita_cap_nhat.py goi kiem_tra_lich): gia dong nen 1 gio moi nhat trong sqlite -> Telegram (neu chon) + nhat ky.
Chong lap: moi quy tac bao toi da 1 lan trong nhac_lai_phut (mac dinh 60), dung chung cho ca 2 noi.
Telegram: doc TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID trong .env (giong btc_forecast). Chi doc du lieu thi truong, khong ket noi san.
"""
import json
import os
import re
import sqlite3
import threading
import time
import urllib.parse
import urllib.request

GOC = os.path.dirname(os.path.abspath(__file__))
LOAI = {'gia_tren': 'Giá lên tới', 'gia_duoi': 'Giá xuống tới', 'ngoai_vung': 'Ra ngoài vùng dự báo',
        'bien_dong_24h': 'Biến động 24 giờ ≥', 'btc_hoi': 'BTC hồi từ đáy 24 giờ'}
KHUNG = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần', '1m': '1 tháng'}
_KHOA = threading.Lock()


def _file():
    return os.path.join(GOC, 'data', 'canh_bao_rieng.json')


def doc():
    try:
        with open(_file(), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    d.setdefault('quy_tac', [])
    d.setdefault('da_bao', {})
    d.setdefault('nhat_ky', [])
    return d


def _ghi(d):
    os.makedirs(os.path.dirname(_file()), exist_ok=True)
    tam = _file() + '.tam'
    with open(tam, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, _file())


def chuan_hoa(q):
    """Kiem tra + chuan hoa 1 quy tac tu giao dien. Loi -> ValueError (tieng Viet)."""
    coin = re.sub(r'\s+', '', str(q.get('coin') or '')).upper()
    if coin and not coin.endswith('USDT'):
        coin += 'USDT'
    loai = q.get('loai')
    if loai not in LOAI:
        raise ValueError('Loại cảnh báo không hợp lệ')
    if loai == 'btc_hoi':
        coin = 'BTCUSDT'
    if not re.fullmatch(r'[A-Z0-9]{2,20}USDT', coin):
        raise ValueError('Coin dạng BTC hoặc BTCUSDT')
    r = dict(coin=coin, loai=loai, telegram=bool(q.get('telegram')), bat=q.get('bat', True) not in (False, 0, '0', 'false'),
             ghi_chu=str(q.get('ghi_chu') or '')[:100])
    try:
        r['nhac_lai_phut'] = max(5, min(7 * 1440, int(q.get('nhac_lai_phut') or 60)))
    except (TypeError, ValueError):
        raise ValueError('Nhắc lại sau (phút) phải là số')
    if loai == 'ngoai_vung':
        if q.get('khung') not in KHUNG or str(q.get('vung')) not in ('70', '90'):
            raise ValueError('Chọn khung (1h/1d/1w/1m) và vùng (70/90)')
        r.update(khung=q['khung'], vung=str(q['vung']))
    else:
        try:
            n = float(str(q.get('nguong')).replace(',', '.'))
        except (TypeError, ValueError):
            raise ValueError('Ngưỡng phải là số')
        if n <= 0 or (loai == 'btc_hoi' and n not in (1, 2)):
            raise ValueError('Ngưỡng không hợp lệ' + (' (1 = dấu hiệu sớm, 2 = xác nhận)' if loai == 'btc_hoi' else ''))
        r['nguong'] = n
    return r


def mo_ta(r):
    c = r['coin'][:-4]
    if r['loai'] == 'ngoai_vung':
        return '%s ra ngoài vùng %s%% dự báo %s' % (c, r['vung'], KHUNG[r['khung']])
    if r['loai'] == 'bien_dong_24h':
        return '%s biến động 24 giờ ≥ %s%%' % (c, ('%g' % r['nguong']).replace('.', ','))
    if r['loai'] == 'btc_hoi':
        return 'BTC hồi: %s' % ('dấu hiệu sớm trở lên' if r['nguong'] == 1 else 'xác nhận')
    return '%s %s %s' % (c, 'lên tới ≥' if r['loai'] == 'gia_tren' else 'xuống tới ≤', ('%g' % r['nguong']))


def luu(q):
    """Them (khong co id) / sua (co id) / xoa (xoa=1) / bat-tat (chi co id + bat)."""
    with _KHOA:
        d = doc()
        i = str(q.get('id') or '')
        cu = next((x for x in d['quy_tac'] if x['id'] == i), None)
        if i and not cu:
            raise ValueError('Không thấy cảnh báo này')
        if q.get('xoa') in (1, '1', True):
            d['quy_tac'] = [x for x in d['quy_tac'] if x['id'] != i]
            d['da_bao'].pop(i, None)
            tb = 'Đã xóa cảnh báo'
        elif cu and set(q) <= {'id', 'bat', 'lenh'}:
            cu['bat'] = q.get('bat') not in (False, 0, '0', 'false')
            tb = ('Đã bật: ' if cu['bat'] else 'Đã tắt: ') + mo_ta(cu)
        else:
            r = chuan_hoa(q)
            if cu:
                cu.clear()
                cu.update(r, id=i)
                d['da_bao'].pop(i, None)
                tb = 'Đã sửa: ' + mo_ta(r)
            else:
                if len(d['quy_tac']) >= 100:
                    raise ValueError('Tối đa 100 cảnh báo')
                r['id'] = '%x' % int(time.time() * 1000)
                while any(x['id'] == r['id'] for x in d['quy_tac']):
                    r['id'] += 'a'
                d['quy_tac'].append(r)
                tb = 'Đã thêm: ' + mo_ta(r)
        _ghi(d)
    return dict(thong_bao=tb, **danh_sach())


def danh_sach():
    d = doc()
    return dict(quy_tac=[dict(x, mo_ta=mo_ta(x), lan_cuoi=d['da_bao'].get(x['id'])) for x in d['quy_tac']],
                nhat_ky=d['nhat_ky'][-30:][::-1], co_telegram=bool(_telegram()[0]), loai=LOAI, khung=KHUNG)


# ---------------- Telegram ----------------
def _telegram():
    tk, chat = os.environ.get('TELEGRAM_BOT_TOKEN', ''), os.environ.get('TELEGRAM_CHAT_ID', '')
    try:
        with open(os.path.join(GOC, '.env'), encoding='utf-8') as f:
            for dong in f:
                k, _, v = dong.strip().partition('=')
                v = v.strip().strip('"\'')
                if k.strip() == 'TELEGRAM_BOT_TOKEN' and v:
                    tk = v
                elif k.strip() == 'TELEGRAM_CHAT_ID' and v:
                    chat = v
    except OSError:
        pass
    if '123456789:AA' in tk:          # con la mau .env.example
        tk = ''
    return tk, chat


def gui_telegram(text):
    import lavita_bi_mat
    if lavita_bi_mat.tg_tat():                          # cong tac chung data/telegram.json
        return False
    tk, chat = _telegram()
    if not (tk and chat):
        return False
    data = urllib.parse.urlencode(dict(chat_id=chat, text=text)).encode()
    try:
        with urllib.request.urlopen('https://api.telegram.org/bot%s/sendMessage' % tk, data=data, timeout=15) as r:
            return r.status == 200
    except Exception:                                   # noqa: BLE001
        return False


# ---------------- bao (dung chung) ----------------
def bao(i, noi_dung, nguon='trang', bay_gio=None, gui=None):
    """Ghi nhan 1 lan kich hoat. Trong thoi gian nhac lai -> bo qua (tra ve da_bao=False).
    gui: ham gui Telegram (de test)."""
    bay_gio = bay_gio or int(time.time() * 1000)
    with _KHOA:
        d = doc()
        r = next((x for x in d['quy_tac'] if x['id'] == str(i)), None)
        if not r or not r.get('bat', True):
            return dict(da_bao=False, ly_do='không có / đang tắt')
        cuoi = d['da_bao'].get(r['id'])
        if cuoi and bay_gio - cuoi < r.get('nhac_lai_phut', 60) * 60000:
            return dict(da_bao=False, ly_do='vừa báo, chờ nhắc lại')
        d['da_bao'][r['id']] = bay_gio
        tg = False
        if r.get('telegram'):
            tg = (gui or gui_telegram)('⚠ LAVITA – %s\n%s\n(tham khảo, không phải khuyến nghị đầu tư)' % (mo_ta(r), noi_dung))
        d['nhat_ky'].append(dict(luc=bay_gio, id=r['id'], mo_ta=mo_ta(r), noi_dung=str(noi_dung)[:300], nguon=nguon, telegram=tg))
        d['nhat_ky'] = d['nhat_ky'][-200:]
        _ghi(d)
    return dict(da_bao=True, telegram=tg)


def danh_gia(r, gia, gia_24h=None, vung=None):
    """Dieu kien 1 quy tac voi gia hien tai. vung = dict(q05,q15,q85,q95) cua khung. -> noi dung (str) neu kich hoat, None neu khong."""
    if gia is None:
        return None
    g = '%g' % gia
    if r['loai'] == 'gia_tren' and gia >= r['nguong']:
        return '%s = %s ≥ %g' % (r['coin'][:-4], g, r['nguong'])
    if r['loai'] == 'gia_duoi' and gia <= r['nguong']:
        return '%s = %s ≤ %g' % (r['coin'][:-4], g, r['nguong'])
    if r['loai'] == 'bien_dong_24h' and gia_24h:
        p = (gia / gia_24h - 1) * 100
        if abs(p) >= r['nguong']:
            return '%s %+.1f%% trong 24 giờ (giá %s)' % (r['coin'][:-4], p, g)
    if r['loai'] == 'ngoai_vung' and vung:
        lo, hi = (vung['q15'], vung['q85']) if r['vung'] == '70' else (vung['q05'], vung['q95'])
        if gia > hi:
            return '%s = %s, TRÊN vùng %s%% %s (%g – %g)' % (r['coin'][:-4], g, r['vung'], KHUNG[r['khung']], lo, hi)
        if gia < lo:
            return '%s = %s, DƯỚI vùng %s%% %s (%g – %g)' % (r['coin'][:-4], g, r['vung'], KHUNG[r['khung']], lo, hi)
    return None


def kiem_tra_lich(db_path=None, bay_gio=None, gui=None):
    """Goi tu lich moi gio: gia dong nen 1 gio moi nhat trong sqlite. Bo qua btc_hoi (hourly_job da canh bao rieng)."""
    d = doc()
    qt = [r for r in d['quy_tac'] if r.get('bat', True) and r['loai'] != 'btc_hoi']
    if not qt:
        return []
    p = db_path or os.path.join(GOC, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30)
    ra = []
    try:
        for r in qt:
            x = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (r['coin'],)).fetchone()
            if not x:
                continue
            y = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (r['coin'], x[0] - 24 * 3600000)).fetchone()
            vung = None
            if r['loai'] == 'ngoai_vung':
                v = c.execute('SELECT q05, q15, q85, q95 FROM forecasts WHERE symbol=? AND horizon=? ORDER BY created_ts DESC LIMIT 1',
                              (r['coin'], r['khung'])).fetchone()
                vung = dict(zip(('q05', 'q15', 'q85', 'q95'), v)) if v else None
            nd = danh_gia(r, x[1], y[0] if y else None, vung)
            if nd and bao(r['id'], nd + ' (giá đóng nến 1 giờ)', 'lich', bay_gio, gui)['da_bao']:
                ra.append(nd)
    finally:
        c.close()
    return ra


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print('\n'.join(kiem_tra_lich()) or 'Không có cảnh báo')
