# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - CONG CU RA QUYET DINH 2 (Q5, 21/11/2026) - chi thu vien chuan, chi doc du lieu thi truong da tai.

  co_vi_the(...)        may tinh co vi the theo muc rui ro anh dat (phep tinh, khong phai khuyen nghi)
  beta_btc(db, coins)   do nhay cua tung coin voi BTC tu loi suat ngay (1 nam) + thuc te nhung ngay BTC giam manh
  kich_ban_btc(...)     danh muc mat bao nhieu neu BTC giam X% (uoc tinh theo beta lich su)
  nhat ky quyet dinh    anh ghi ly do vao / ra; phan mem doi chieu sau voi dien bien that (data\nhat_ky_quyet_dinh.json)
Khong noi san, khong dat lenh. Tham khao, khong phai khuyen nghi dau tu.
"""
import json, os, re, sqlite3, statistics, threading, time, uuid

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))      # goc repo (file nay nam trong lavita\<nhom>\)
GIO, NGAY = 3600000, 86400000
RE_COIN = re.compile(r'[A-Z0-9]{2,20}USDT')
HANH_DONG = {'mua': 'Mua / mua thêm', 'ban': 'Bán / giảm', 'giu': 'Giữ nguyên', 'cho': 'Đứng ngoài / chờ'}
GHI_CHU = 'Tham khảo, không phải khuyến nghị đầu tư.'
_KHOA = threading.Lock()


def so(x, ten, lo=None, hi=None):
    try:
        v = float(str(x).replace(',', '.'))
    except (TypeError, ValueError):
        raise ValueError('%s phải là số' % ten)
    if v != v or (lo is not None and v < lo) or (hi is not None and v > hi):
        raise ValueError('%s ngoài khoảng cho phép' % ten)
    return v


def chuan_coin(s):
    s = re.sub(r'\s+', '', str(s or '')).upper()
    if s and not s.endswith('USDT'):
        s += 'USDT'
    if not RE_COIN.fullmatch(s):
        raise ValueError('Coin dạng BTC hoặc BTCUSDT')
    return s


# ---------- 1. co vi the ----------
def co_vi_the(von, rui_ro_pct, gia_vao, gia_dung, phi_pct=0.1, vung_1d=None):
    """Mua (spot): mat toi da rui_ro_pct% von neu gia cham gia_dung. vung_1d = dict(q15, q85, q05) de canh bao moc dung qua sat."""
    von = so(von, 'Vốn', 0.01)
    rr = so(rui_ro_pct, 'Mức rủi ro (%)', 0.01, 100)
    vao = so(gia_vao, 'Giá vào', 1e-12)
    dung = so(gia_dung, 'Mốc dừng', 0)
    phi = so(phi_pct, 'Phí (%)', 0, 5) / 100
    if dung >= vao:
        raise ValueError('Mốc dừng phải THẤP hơn giá vào (chỉ tính cho lệnh mua)')
    mat_moi_dv = (vao - dung) / vao + 2 * phi                 # ty le mat tren gia tri vi the neu cham moc dung (phi 2 dau)
    tien_rr = von * rr / 100
    gia_tri = tien_rr / mat_moi_dv
    cb = []
    if gia_tri > von:
        cb.append('Cỡ vị thế tính ra (%s) lớn hơn vốn – đã giới hạn bằng vốn; rủi ro thực tế vì thế thấp hơn mức anh đặt.' % ('%.2f' % gia_tri))
        gia_tri = von
    if vung_1d and vung_1d.get('q15') and dung >= vung_1d['q15']:
        cb.append('Mốc dừng nằm TRONG vùng dao động thường gặp trong 1 ngày (vùng 70%: 7/10 lần giá cuối ngày nằm trong đó) – dễ bị chạm chỉ vì dao động bình thường.')
    elif vung_1d and vung_1d.get('q05') and dung >= vung_1d['q05']:
        cb.append('Mốc dừng nằm trong vùng 90% của 1 ngày – vẫn có thể bị chạm bởi dao động thường gặp.')
    if (vao - dung) / vao < 0.005:
        cb.append('Mốc dừng cách giá vào dưới 0,5% – phí và trượt giá chiếm phần lớn khoản lỗ.')
    return dict(von=von, rui_ro_pct=rr, gia_vao=vao, gia_dung=dung, khoang_dung=(vao - dung) / vao, tien_rui_ro=tien_rr,
                gia_tri=gia_tri, ty_le_von=gia_tri / von, so_luong=gia_tri / vao, mat_neu_cham=gia_tri * mat_moi_dv,
                canh_bao=cb, ghi_chu='Phép tính theo mức rủi ro anh đặt, giả định khớp đúng mốc dừng (thực tế có thể trượt giá). ' + GHI_CHU)


# ---------- 2. beta voi BTC + kich ban ----------
def _mo(db_path):
    return sqlite3.connect('file:%s?mode=ro' % str(db_path).replace('\\', '/'), uri=True, timeout=30)


def _loi_suat_ngay(c, sym, ngay=365):
    """{moc ngay (ms, 00:00 UTC): loi suat ngay} tu nen 1 gio dong luc 00:00 UTC."""
    m = c.execute("SELECT MAX(open_time) FROM klines WHERE symbol=? AND interval='1h'", (sym,)).fetchone()[0]
    if m is None:
        return {}
    d = dict(c.execute("SELECT open_time+?, close FROM klines WHERE symbol=? AND interval='1h' AND open_time>=? AND (open_time+?) % ? = 0",
                       (GIO, sym, m - (ngay + 2) * NGAY, GIO, NGAY)).fetchall())
    ks = sorted(d)
    return {b: d[b] / d[a] - 1 for a, b in zip(ks, ks[1:]) if b - a == NGAY and d[a]}


def beta(r_coin, r_btc, nguong_giam=-0.03):
    """-> dict(beta, n, tuong_quan, khi_btc_giam=dict(n, btc_tb, coin_tb)) | None neu < 60 ngay chung."""
    chung = sorted(set(r_coin) & set(r_btc))
    if len(chung) < 60:
        return None
    x, y = [r_btc[k] for k in chung], [r_coin[k] for k in chung]
    mx, my = statistics.fmean(x), statistics.fmean(y)
    vx = sum((a - mx) ** 2 for a in x)
    vy = sum((b - my) ** 2 for b in y)
    cxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    if not vx:
        return None
    xau = [(a, b) for a, b in zip(x, y) if a <= nguong_giam]
    return dict(beta=cxy / vx, n=len(chung), tuong_quan=(cxy / (vx * vy) ** 0.5) if vy else None,
                khi_btc_giam=dict(n=len(xau), nguong=nguong_giam, btc_tb=statistics.fmean(a for a, _ in xau), coin_tb=statistics.fmean(b for _, b in xau)) if len(xau) >= 5 else None)


def beta_btc(db_path, coins, ngay=365):
    c = _mo(db_path)
    try:
        btc = _loi_suat_ngay(c, 'BTCUSDT', ngay)
        return {s: (dict(beta=1.0, n=len(btc), tuong_quan=1.0, khi_btc_giam=None) if s == 'BTCUSDT' else beta(_loi_suat_ngay(c, s, ngay), btc)) for s in coins}
    finally:
        c.close()


def kich_ban_btc(gia_tri, betas, muc=(5, 10, 20, 30)):
    """gia_tri = {coin: gia tri hien tai}. -> ds kich ban: BTC giam X% -> danh muc mat uoc tinh. Coin chua du lich su -> khong tinh, bao rieng."""
    tong = sum(gia_tri.values())
    co = {s: v for s, v in gia_tri.items() if betas.get(s)}
    thieu = sorted(s for s in gia_tri if s not in co)
    if not tong or not co:
        return dict(co=False, thieu=thieu, ds=[], tong=tong)
    beta_dm = sum(v * betas[s]['beta'] for s, v in co.items()) / sum(co.values())
    ds = []
    for x in muc:
        mat = {s: max(-1.0, -x / 100 * betas[s]['beta']) * v for s, v in co.items()}
        ds.append(dict(btc=-x / 100, mat=sum(mat.values()), mat_pct=sum(mat.values()) / tong,
                       nang_nhat=sorted(((s, m) for s, m in mat.items()), key=lambda t: t[1])[:3]))
    return dict(co=True, tong=tong, phan_tinh_duoc=sum(co.values()) / tong, thieu=thieu, beta_danh_muc=beta_dm, ds=ds,
                ghi_chu='Ước tính theo độ nhạy lịch sử 1 năm (beta, lợi suất ngày). Khi thị trường sụt mạnh các coin thường giảm cùng nhau nhiều hơn mức này; '
                        'coin chưa đủ 60 ngày lịch sử không được tính. ' + GHI_CHU)


# ---------- 3. nhat ky quyet dinh ----------
def _file_nk(goc=None):
    return os.path.join(goc or GOC, 'data', 'nhat_ky_quyet_dinh.json')


def nk_doc(goc=None):
    try:
        with open(_file_nk(goc), encoding='utf-8') as f:
            return [x for x in json.load(f).get('ds', []) if isinstance(x, dict)]
    except (OSError, ValueError, AttributeError):
        return []


def _nk_ghi(ds, goc=None):
    p = _file_nk(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(dict(phien_ban=1, ds=ds), f, ensure_ascii=False, indent=1)
    os.replace(p + '.tam', p)


def nk_them(d, goc=None, bay_gio=None):
    hd = d.get('hanh_dong')
    if hd not in HANH_DONG:
        raise ValueError('Chọn hành động: ' + ', '.join(HANH_DONG.values()))
    ly_do = str(d.get('ly_do') or '').strip()
    if len(ly_do) < 5:
        raise ValueError('Ghi lý do (ít nhất 5 ký tự) – đây là phần quan trọng nhất của nhật ký')
    r = dict(id=uuid.uuid4().hex[:12], luc=bay_gio or int(time.time() * 1000), coin=chuan_coin(d.get('coin')), hanh_dong=hd,
             gia=so(d.get('gia'), 'Giá lúc quyết định', 1e-12), ly_do=ly_do[:500], ky_vong=str(d.get('ky_vong') or '').strip()[:300],
             moc_dung=so(d['moc_dung'], 'Mốc dừng', 0) if d.get('moc_dung') not in (None, '') else None)
    with _KHOA:
        ds = nk_doc(goc)
        if len(ds) >= 1000:
            raise ValueError('Nhật ký đã đầy 1000 dòng – xóa bớt dòng cũ')
        ds.append(r)
        _nk_ghi(ds, goc)
    return r


def nk_xoa(i, goc=None):
    with _KHOA:
        ds = nk_doc(goc)
        moi = [x for x in ds if x.get('id') != str(i)]
        if len(moi) == len(ds):
            raise ValueError('Không thấy dòng nhật ký')
        _nk_ghi(moi, goc)
    return len(moi)


def nk_doi_chieu(r, gia_nay, thap_nhat=None, cao_nhat=None, bay_gio=None):
    """So 1 dong nhat ky voi dien bien that tu luc ghi. Chi neu su kien, khong cham diem dung / sai."""
    bay_gio = bay_gio or int(time.time() * 1000)
    out = dict(r, ngay=round((bay_gio - r['luc']) / NGAY, 1), gia_nay=gia_nay, doi=None, cham_dung=None, nhan_xet='Chưa có giá để đối chiếu.')
    if not gia_nay or not r.get('gia'):
        return out
    doi = gia_nay / r['gia'] - 1
    out.update(doi=doi, thap_nhat=thap_nhat, cao_nhat=cao_nhat)
    p = ['Từ lúc ghi (%s ngày) giá %s %s%%' % (str(out['ngay']).replace('.', ','), 'tăng' if doi >= 0 else 'giảm', ('%.1f' % abs(doi * 100)).replace('.', ','))]
    if thap_nhat and cao_nhat:
        p.append('thấp nhất %s%%, cao nhất %s%% so với giá lúc ghi' % (('%+.1f' % ((thap_nhat / r['gia'] - 1) * 100)).replace('.', ','),
                                                                    ('%+.1f' % ((cao_nhat / r['gia'] - 1) * 100)).replace('.', ',')))
    if r.get('moc_dung') and thap_nhat is not None:
        out['cham_dung'] = thap_nhat <= r['moc_dung']
        p.append('ĐÃ chạm mốc dừng anh ghi' if out['cham_dung'] else 'chưa chạm mốc dừng anh ghi')
    thuan = {'mua': doi >= 0, 'ban': doi <= 0}.get(r['hanh_dong'])
    if thuan is not None:
        p.append('diễn biến đến nay %s với quyết định (một kết quả đơn lẻ chưa nói lên quyết định hay hay dở)' % ('THUẬN' if thuan else 'NGƯỢC'))
    out['nhan_xet'] = '; '.join(p) + '.'
    return out


def nk_xem(db_path, goc=None, bay_gio=None):
    ds = nk_doc(goc)
    if not ds:
        return []
    out = []
    c = _mo(db_path) if os.path.isfile(str(db_path)) else None
    try:
        for r in sorted(ds, key=lambda x: -x.get('luc', 0)):
            g = lo = hi = None
            if c:
                x = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (r['coin'],)).fetchone()
                g = x[0] if x else None
                y = c.execute("SELECT MIN(low), MAX(high) FROM klines WHERE symbol=? AND interval='1h' AND open_time>=?", (r['coin'], r['luc'])).fetchone()
                lo, hi = (y[0], y[1]) if y else (None, None)
            out.append(nk_doi_chieu(r, g, lo, hi, bay_gio))
    finally:
        if c:
            c.close()
    return out


# ---------- 4. tom tat danh muc (R2: bot /danhmuc + canh bao rui ro danh muc) ----------
def danh_muc_doc(goc=None):
    try:
        with open(os.path.join(goc or GOC, 'data', 'danh_muc.json'), encoding='utf-8') as f:
            return [x for x in json.load(f).get('ds', []) if isinstance(x, dict) and RE_COIN.fullmatch(str(x.get('coin', '')))]
    except (OSError, ValueError, AttributeError):
        return []


def danh_muc_tom_tat(goc=None, db_path=None):
    """Gia tri, lai / lo so voi gia von, rui ro 1 ngay theo vung 90% (mep duoi q05 cua tung coin, cong lai = gia dinh cac coin cung xau mot luc).
    -> dict(co, tong, von, lai, rui_ro_1d, rui_ro_1d_pct, dong, thieu_gia, thieu_vung)."""
    goc = goc or GOC
    ds = danh_muc_doc(goc)
    db_path = db_path or os.path.join(goc, 'data', 'btc.sqlite')
    if not ds or not os.path.isfile(str(db_path)):
        return dict(co=False, so_dong=len(ds))
    c = _mo(db_path)
    dong, thieu_gia, thieu_vung = [], [], []
    try:
        for x in ds:
            s = x['coin']
            g = c.execute("SELECT close FROM klines WHERE symbol=? AND interval='1h' ORDER BY open_time DESC LIMIT 1", (s,)).fetchone()
            if not g:
                thieu_gia.append(s)
                continue
            v = c.execute("SELECT price_now, q05, q95 FROM forecasts WHERE symbol=? AND horizon='1d' ORDER BY created_ts DESC LIMIT 1", (s,)).fetchone()
            gt = x['so_luong'] * g[0]
            mat = gt * (v[1] / v[0] - 1) if v and v[0] else None
            if mat is None:
                thieu_vung.append(s)
            dong.append(dict(coin=s, so_luong=x['so_luong'], gia=g[0], gia_von=x.get('gia_von') or 0, gia_tri=gt, von=x['so_luong'] * (x.get('gia_von') or 0),
                             lai=gt - x['so_luong'] * (x.get('gia_von') or 0) if x.get('gia_von') else None, mat_1d=mat))
    finally:
        c.close()
    tong = sum(d['gia_tri'] for d in dong)
    von = sum(d['von'] for d in dong if d['gia_von'])
    rr = sum(d['mat_1d'] for d in dong if d['mat_1d'] is not None)
    co_vung = sum(d['gia_tri'] for d in dong if d['mat_1d'] is not None)
    return dict(co=bool(dong), so_dong=len(ds), tong=tong, von=von, lai=(sum(d['gia_tri'] for d in dong if d['gia_von']) - von) if von else None,
                rui_ro_1d=rr, rui_ro_1d_pct=(rr / tong) if tong else None, phan_co_vung=(co_vung / tong) if tong else None,
                dong=sorted(dong, key=lambda d: -d['gia_tri']), thieu_gia=sorted(set(thieu_gia)), thieu_vung=sorted(set(thieu_vung)))


def _so(v, n=2):
    return '–' if v is None else '{:,.{}f}'.format(v, n).replace(',', '§').replace('.', ',').replace('§', '.')


def _pt(v, n=1):
    return '–' if v is None else ('%+.*f' % (n, v * 100)).replace('.', ',') + '%'


def danh_muc_van_ban(tt, kich_ban=None):
    """Van ban thuan cho Telegram."""
    if not tt.get('co'):
        return 'Chưa nhập danh mục (trang Ra quyết định → Danh mục).' if not tt.get('so_dong') else 'Chưa có giá cho các coin trong danh mục.'
    from lavita.tin import lavita_mau as M                                 # B5 (19/12/2026) mau chung
    lai = (' · lãi / lỗ so với giá vốn %s USDT (%s)' % (_so(tt['lai']), _pt(tt['lai'] / tt['von']))) if tt.get('lai') is not None and tt['von'] else ''
    kl = 'Giá trị %s USDT%s' % (_so(tt['tong']), lai)
    if tt['rui_ro_1d']:
        kl += '; ngày xấu (1 trong 20 ngày) có thể mất khoảng %s USDT (%s)' % (_so(-tt['rui_ro_1d']), _pt(tt['rui_ro_1d_pct']))
    coin = ['%s: %s USDT (%s danh mục)%s' % (x['coin'][:-4], _so(x['gia_tri']), _pt(x['gia_tri'] / tt['tong'], 0).lstrip('+'),
                                           (', so với giá vốn ' + _pt(x['gia'] / x['gia_von'] - 1)) if x['gia_von'] else '') for x in tt['dong'][:15]]
    rr = []
    if tt['rui_ro_1d']:
        rr.append('Rủi ro 1 ngày (mức 90%%): nếu mọi coin cùng rơi về mép dưới vùng 90%%, danh mục mất khoảng %s USDT (%s). Mỗi coin riêng lẻ chỉ xấu hơn mức đó khoảng 1/20 lần.'
                  % (_so(-tt['rui_ro_1d']), _pt(tt['rui_ro_1d_pct'])))
    if kich_ban and kich_ban.get('co'):
        rr.append('Nếu BTC giảm: ' + ' · '.join('%s → danh mục %s' % (_pt(x['btc'], 0), _pt(x['mat_pct'])) for x in kich_ban['ds']) + ' (ước tính theo độ nhạy 1 năm)')
    if tt['thieu_vung']:
        rr.append('Chưa có vùng dự báo (không tính vào rủi ro): ' + ', '.join(s[:-4] for s in tt['thieu_vung']))
    if tt['thieu_gia']:
        rr.append('Chưa có giá: ' + ', '.join(s[:-4] for s in tt['thieu_gia']))
    return M.tin('DANH MỤC', kl, [('TỪNG COIN', coin)] + ([('RỦI RO', rr)] if rr else []), ghi='Rủi ro là ước tính thống kê, không phải mức chặn lỗ.',
                 luc_so_lieu=int(time.time() * 1000))
