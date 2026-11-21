# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAN TIN SANG / BAN TIN TUAN QUA TELEGRAM (D4, dot 4, 21/11/2026).
Moi sang 1 tin gon (gio dat duoc, mac dinh 07 gio): gia + xu huong cac coin dang theo doi, canh bao 24 gio qua, danh muc, boi canh, chi so dang bao gi,
so theo doi tin hieu, suc khoe he thong. Chu nhat kem "TUAN QUA": du bao dung bao nhieu, canh bao trong tuan, ket qua do chi so.
Gui trong lan cap nhat moi gio co san (khong them tac vu Windows): lan cap nhat dau tien tu gio da dat den 21 gio, moi ngay 1 lan.
Chi DOC so lieu da co; khong goi mang ngoai viec gui Telegram. Cau hinh: data\ban_tin.json. Xem ngay: bot /bantin, /bantin tuan.
Tham khao, khong phai khuyen nghi dau tu.
"""
import json, os, sqlite3, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))

GIO = 3600000
MAC_DINH = dict(bat=True, gio=7, tuan=True, da_gui_ngay='', da_gui_tuan='')
GIO_MUON_NHAT = 21
THU = ['thứ Hai', 'thứ Ba', 'thứ Tư', 'thứ Năm', 'thứ Sáu', 'thứ Bảy', 'Chủ nhật']
MUI = {1: '▲', 0: '▬', -1: '▼'}
KHUNG = ['1h', '4h', '8h', '1d', '1w', '1m']
GHI_CHU = 'Tham khảo, không phải khuyến nghị đầu tư.'


# ---------- cau hinh ----------
def _file(goc=None):
    return os.path.join(goc or GOC, 'data', 'ban_tin.json')


def doc(goc=None):
    d = dict(MAC_DINH)
    try:
        with open(_file(goc), encoding='utf-8') as f:
            d.update({k: v for k, v in json.load(f).items() if k in MAC_DINH})
    except (OSError, ValueError):
        pass
    return d


def _ghi(d, goc=None):
    p = _file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)


def luu_cau_hinh(q, goc=None):
    d = doc(goc)
    if 'bat' in q:
        d['bat'] = bool(q['bat'])
    if 'tuan' in q:
        d['tuan'] = bool(q['tuan'])
    if 'gio' in q:
        g = int(q['gio'])
        if not 0 <= g <= GIO_MUON_NHAT:
            raise ValueError('Giờ gửi từ 0 đến %d' % GIO_MUON_NHAT)
        d['gio'] = g
    _ghi(d, goc)
    return d


# ---------- tung muc (moi muc tu bat loi: 1 muc hong khong lam mat ca ban tin) ----------
def _pt(v, so=1):
    return '–' if v is None else ('+' if v >= 0 else '−') + ('%.*f' % (so, abs(v) * 100)).replace('.', ',') + '%'


def _gia(v):
    try:
        import dien_giai as DG
        return DG.gia(v)
    except Exception:
        return ('%.6g' % v).replace('.', ',')


def _watchlist(goc):
    import lavita_canh_bao_tm as CB
    return CB._watchlist(goc)


def muc_gia(c, coins, bay_gio):
    ra = []
    for s in coins:
        r = c.execute("SELECT open_time, close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
        if not r:
            continue
        cu = {}
        for ten, gio in (('24 giờ', 24), ('7 ngày', 168)):
            x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' AND open_time=?", (s, r[0] - gio * GIO)).fetchone()
            cu[ten] = (r[1] / x[0] - 1) if x and x[0] else None
        ra.append('• %s %s (24 giờ %s · 7 ngày %s)%s' % (s[:-4], _gia(r[1]), _pt(cu['24 giờ']), _pt(cu['7 ngày']),
                                                        ' – SỐ CŨ' if bay_gio - r[0] > 4 * GIO else ''))
    return ['GIÁ'] + ra if ra else []


def muc_xu_huong(goc, coins):
    with open(os.path.join(goc, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8') as f:
        co = json.load(f).get('coin') or {}
    ra = ['%-5s %s' % (s[:-4], ' '.join(MUI.get((co[s].get(k) or {}).get('state'), '·') for k in KHUNG)) for s in coins if s in co]
    return ['XU HƯỚNG (1h 4h 8h 1d 1w 1m · ▲ tăng ▬ ngang ▼ giảm)'] + ra if ra else []


def muc_canh_bao(goc, bay_gio, gio=24, toi_da=4):
    import lavita_canh_bao_tm as CB
    nk = [x for x in CB.doc(goc)['nhat_ky'] if bay_gio - (x.get('luc') or 0) <= gio * GIO]
    dau = 'CẢNH BÁO %s QUA: %s' % ('24 GIỜ' if gio == 24 else '7 NGÀY', '%d tin' % len(nk) if nk else 'không có')
    return [dau] + ['• ' + x['tieu_de'] for x in nk[-toi_da:][::-1]] + (['• … và %d tin khác (/canhbao)' % (len(nk) - toi_da)] if len(nk) > toi_da else [])


def muc_danh_muc(goc):
    import lavita_cong_cu as CC
    tt = CC.danh_muc_tom_tat(goc)
    if not tt.get('co'):
        return []
    d = 'DANH MỤC: %s USDT' % CC._so(tt['tong'])
    if tt.get('lai') is not None and tt.get('von'):
        d += ' · lãi / lỗ so với giá vốn %s' % CC._pt(tt['lai'] / tt['von'])
    if tt.get('rui_ro_1d'):
        d += ' · rủi ro 1 ngày (mức 90%%) %s' % CC._pt(tt['rui_ro_1d_pct'])
    return [d]


def muc_boi_canh(goc, bay_gio, coins):
    import lavita_boi_canh as BC
    th = BC.tong_hop(goc, 'BTCUSDT', bay_gio, coins)
    ra = ['• %s: %s%s' % (x['ten'], x['gia_tri'], ' (số cũ)' if x.get('cu') else '') for x in th['the'][:4]]
    return ['BỐI CẢNH'] + ra if ra else []


def muc_chi_so(goc, coin='BTCUSDT', key='1d'):
    import lavita_chi_so as CSO
    th, d = CSO.doc_tong_hop(goc), CSO.doc_coin(goc, coin)
    if not th or not d:
        return []
    ht = ((CSO.doc_hien_tai(goc) or {}).get('coin') or {}).get(coin)
    cau = [c for c in CSO.nhan_dinh_coin(d, key, 'N1', th['nguong_p'], ht) if c.startswith('Lúc này')]
    return ['CHỈ SỐ %s khung %s – %s' % (coin[:-4], CSO.KHUNG_TEN[key], cau[0][0].lower() + cau[0][1:])] if cau else []


def muc_theo_doi(goc):
    import lavita_theo_doi as TD
    t = TD.tom_tat(goc)
    x = next((x for x in t['cs'] if x['coin'] == 'tat_ca' and x['nhan'] == 'co_gia_tri'), None)
    if not t['co'] or not x:
        return []
    return ['THEO DÕI VỀ SAU: chỉ số có giá trị đúng %d/%d nến (%s)%s' % (x['dung'], x['n'], _pt(x['ty_le']).lstrip('+'), '' if x['du'] else ' – còn ít, chưa kết luận')]


def muc_suc_khoe(goc, bay_gio):
    import lavita_bot_telegram as BOT
    vd = BOT.giam_sat(goc, bay_gio)
    return ['HỆ THỐNG: ⚠ ' + ' · '.join(c for _, c in vd)] if vd else ['HỆ THỐNG: chạy bình thường, số liệu mới.']


def muc_tuan(c, goc, coins, bay_gio):
    """TUAN QUA: du bao da cham trong 7 ngay (coin dang theo doi), canh bao trong tuan, ket qua do chi so."""
    ra = ['', 'TUẦN QUA']
    ten = {'1h': '1 giờ', '4h': '4 giờ', '8h': '8 giờ', '1d': '1 ngày', '1w': '1 tuần'}
    try:
        q = ('SELECT horizon, COUNT(*), AVG(hit70), AVG(hit90), AVG(up_correct) FROM forecasts WHERE scored_ts>=? AND symbol IN (%s) GROUP BY horizon'
             % ','.join('?' * len(coins)))
        dong = {r[0]: r for r in c.execute(q, [bay_gio - 7 * 24 * GIO] + list(coins))}
        for k in ('4h', '1d', '1w'):
            r = dong.get(k)
            if r and r[1] and r[2] is not None:
                ra.append('• Dự báo khung %s (%d lần đã chấm): giá nằm trong vùng 70%% ở %.0f%% số lần, vùng 90%% ở %.0f%%%s' % (
                    ten[k], r[1], r[2] * 100, r[3] * 100, (', đoán chiều đúng %.0f%%' % (r[4] * 100)) if r[4] is not None else ''))
        if len(ra) == 2:
            ra.append('• Chưa có dự báo nào đến hạn chấm trong tuần.')
    except sqlite3.Error:
        ra.append('• Không đọc được bảng dự báo.')
    for ham in (lambda: [muc_canh_bao(goc, bay_gio, 168)[0].capitalize()], lambda: _dem_chi_so(goc)):
        try:
            ra += ['• ' + x for x in ham()]
        except Exception:
            pass
    return ra


def _dem_chi_so(goc):
    import lavita_chi_so as CSO
    th = CSO.doc_tong_hop(goc)
    if not th:
        return []
    hon, _ = CSO.nhom_ro(((th.get('nhom_gd') or {}).get('1d') or {}).get('N1') or {}, 'tat_ca', True)
    return ['Đo chỉ số (%d coin): %d trường hợp có giá trị, %d hay ngược; khung 1 ngày nhóm hơn đoán mò: %s (/chiso)' % (
        len(th['coin']), th['dem']['co_gia_tri'], th['dem']['nguoc'], ', '.join(CSO.NHOM_TEN[n] for n, _ in hon) or 'không có')]


def noi_dung(goc=None, bay_gio=None, tuan=False, coins=None):
    """Van ban ban tin (khong gui). Moi muc loi thi bo qua muc do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = coins or _watchlist(goc)
    lt = time.localtime(bay_gio / 1000)
    ra = ['BẢN TIN %s – %s %s' % ('TUẦN' if tuan else 'SÁNG', THU[lt.tm_wday], time.strftime('%d/%m/%Y', lt))]
    p = os.path.join(goc, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        muc = [lambda: muc_gia(c, coins, bay_gio) if c else [], lambda: muc_xu_huong(goc, coins), lambda: muc_canh_bao(goc, bay_gio), lambda: muc_danh_muc(goc),
               lambda: muc_boi_canh(goc, bay_gio, coins), lambda: muc_chi_so(goc), lambda: muc_theo_doi(goc), lambda: muc_suc_khoe(goc, bay_gio)]
        for ham in muc:
            try:
                x = ham()
            except Exception:
                x = []
            if x:
                ra += [''] + x
        if tuan and c:
            ra += muc_tuan(c, goc, coins, bay_gio)
    finally:
        if c:
            c.close()
    return '\n'.join(ra + ['', 'Chi tiết: /btc · /xuhuong · /canhbao · /chiso · /bantin tuan', GHI_CHU])


# ---------- gui theo lich ----------
def _gui_mac_dinh(text):
    import lavita_van_hanh as VH
    return VH.gui_telegram(VH._html(text))


def gui(goc=None, bay_gio=None, tuan=False, gui_ham=None, coins=None):
    """Gui ngay 1 ban tin (cat theo gioi han Telegram). -> True neu moi phan gui duoc."""
    import lavita_bot_telegram as BOT
    ok = True
    for phan in BOT.cat(noi_dung(goc, bay_gio, tuan, coins)):
        ok = bool((gui_ham or _gui_mac_dinh)(phan)) and ok
    return ok


def moi_gio(goc=None, bay_gio=None, gui_ham=None, coins=None, log=None):
    """Goi tu lich moi gio: den gio thi gui ban tin sang (Chu nhat kem tuan), moi ngay 1 lan. Khong bao gio nem loi. -> 'ngay' | 'tuan' | None"""
    try:
        goc = goc or GOC
        bay_gio = bay_gio or int(time.time() * 1000)
        d = doc(goc)
        lt = time.localtime(bay_gio / 1000)
        hom_nay = time.strftime('%Y%m%d', lt)
        if not d['bat'] or d['da_gui_ngay'] == hom_nay or not d['gio'] <= lt.tm_hour <= GIO_MUON_NHAT:
            return None
        tuan = bool(d['tuan']) and lt.tm_wday == 6
        if not gui(goc, bay_gio, tuan, gui_ham, coins):
            if log:
                log('Ban tin: gui Telegram khong duoc (thu lai gio sau)')
            return None
        d['da_gui_ngay'] = hom_nay
        if tuan:
            d['da_gui_tuan'] = hom_nay
        _ghi(d, goc)
        if log:
            log('Ban tin %s: da gui' % ('tuan' if tuan else 'sang'))
        return 'tuan' if tuan else 'ngay'
    except Exception as e:
        if log:
            log('Ban tin loi: %s' % e)
        return None


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    print(noi_dung(tuan='--tuan' in sys.argv))
