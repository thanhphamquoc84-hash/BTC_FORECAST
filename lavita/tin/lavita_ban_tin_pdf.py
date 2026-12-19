# -*- coding: utf-8 -*-
r"""LAVITA A1 (19/12/2026) - BAN TIN SANG BANG PDF theo mau chung: o KET LUAN dau trang + 9 muc danh so (+ danh muc / tuan qua / he thong neu co)
+ trang hinh (toan canh, vung gia BTC, BTC giua day va dinh). So lieu lay tu lavita_ban_tin_gop (cung nguon voi ban chu);
bo cac dong giai thich co dinh "↳", giu canh bao "⚠". Muc chien luoc = ket qua 36 chien luoc hom qua + nhom danh gia (thay bang so nghien cuu cu).
Can matplotlib (.venv). Loi muc nao bo muc do. Chay thu: .venv\Scripts\python.exe -m lavita.tin.lavita_ban_tin_pdf [duong_dan.pdf] [--tuan]
"""
import io, os, re, sqlite3, sys, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
sys.path.insert(0, os.path.join(GOC, 'lavita', 'tin'))

from lavita.tin.lavita_mau import MIEN_TRU, pt     # noqa: E402


def gon_muc(dong):
    """Bo tieu de goc + dong giai thich '↳' (va dong noi tiep cua no); giu '•', '–', '⚠'. -> list dong."""
    ra, bo = [], False
    for d in dong[1:]:
        s = d.strip()
        if s.startswith('↳'):
            bo = True
            continue
        if bo and d.startswith('  ') and not s.startswith(('–', '⚠', '•')):
            continue
        bo = False
        if s:
            ra.append(d.rstrip())
    return ra


def _goi(ham, *a):
    try:
        return ham(*a) or []
    except Exception:                                                        # noqa: BLE001
        return []


def muc_chien_luoc_moi(goc, bay_gio, _lq=None):
    """Muc 9: 36 chien luoc - ket qua hom qua + nhom danh gia. -> (dong, cau ket luan)."""
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    from lavita.tin import lavita_tin_hieu_moi as TM
    from lavita.tin import lavita_tu_van as TV
    kq = GD.doc(goc)
    if not kq or not kq.get('ds'):
        return [], None
    ra, kl = [], None
    try:
        tu, den = TM.hom_qua(bay_gio)
        lq = _lq or TM.lenh_trong(goc, tu, den, bay_gio)
        tat = [z for v in lq['ds'].values() for z in v]
        dong = [z for z in tat if z['dong']]
        th, tu_ = sum(z['lai'] > 0 for z in dong), sum(z['lai'] <= 0 for z in dong)
        co = sum(1 for v in lq['ds'].values() if v)
        if tat:
            kl = 'Chiến lược hôm qua: %d lệnh – %d thắng, %d thua, %d đang mở; lệnh đã đóng cộng %s.' % (len(tat), th, tu_, len(tat) - len(dong), pt(sum(z['lai'] for z in dong)))
            ra.append('• Hôm qua (%s): %d chiến lược có lệnh, %d lệnh – %d thắng, %d thua, %d đang mở · lệnh đã đóng cộng %s' % (
                time.strftime('%d/%m', time.localtime(tu / 1000)), co, len(tat), th, tu_, len(tat) - len(dong), pt(sum(z['lai'] for z in dong))))
            nn = {}
            for z in dong:
                if z['lai'] <= 0 and z.get('nn'):
                    for k in z['nn']['nhan'].split(' + '):
                        nn[k] = nn.get(k, 0) + 1
            if nn:
                ra.append('  – Thua do: ' + '; '.join('%s %d' % (k, v) for k, v in sorted(nn.items(), key=lambda kv: -kv[1])))
        else:
            ra.append('• Hôm qua: không chiến lược nào có lệnh.')
    except Exception as e:                                                   # noqa: BLE001
        ra.append('• Hôm qua: không dò được (%s).' % type(e).__name__)
    nhom = {}
    for x in kq['ds']:
        nhom.setdefault(TV.danh_gia(x)[0], []).append(x['so'])
    for nh in ('CÓ LỢI THẾ', 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', 'LỢI THẾ YẾU', 'KHÔNG CÓ LỢI THẾ'):
        if nhom.get(nh):
            ra.append('• %s (%d): %s' % (nh.capitalize(), len(nhom[nh]), ', '.join(str(s) for s in nhom[nh])))
    ra.append('• Chi tiết: /baocao homqua (PDF hôm qua) · /tuvan <số> (PDF tư vấn 1 chiến lược)')
    return ra, kl


def tao_pdf(goc=None, duong_dan=None, bay_gio=None, tuan=False, coins=None, hinh=True, _lq=None, _bo_anh=None):
    """-> (duong dan, chu kem theo, ten tep)."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.tin import lavita_bao_cao_pdf as BCP
    from lavita.tin import lavita_ban_tin_gop as BG
    from lavita.tin import lavita_ban_tin as BT
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    coins = coins or BT._watchlist(goc)
    lt = time.localtime(bay_gio / 1000)
    p = os.path.join(goc, 'data', 'btc.sqlite')
    c = sqlite3.connect('file:%s?mode=ro' % p.replace('\\', '/'), uri=True, timeout=30) if os.path.isfile(p) else None
    try:
        tt = _goi(BG.muc_tom_tat, c, goc, coins, bay_gio) if c else []
        kg = _goi(BG.muc_khoang_gia, c, goc) if c else []
        xh = _goi(BG.muc_xu_huong, goc)
        muc = [('GIÁ VÀ XU HƯỚNG BTC', gon_muc(tt) + gon_muc(xh)),
               ('KHOẢNG GIÁ BTC THEO DỰ BÁO', gon_muc(kg)),
               ('SỰ KIỆN 10 NGÀY TỚI', gon_muc(_goi(BG.muc_su_kien, bay_gio)) or ['• Không có sự kiện vĩ mô lớn.']),
               ('BTC SO VỚI ĐÁY VÀ ĐỈNH', gon_muc(_goi(BG.muc_day_dinh, goc))),
               ('ĐIỀU ĐÁNG CHÚ Ý', gon_muc(_goi(BG.muc_dang_chu_y, c, goc, coins, bay_gio))),
               ('CÁC COIN ĐANG THEO DÕI (xếp theo 24 giờ)', gon_muc(_goi(BG.muc_coin, c, goc, coins, bay_gio))),
               ('TOP 50 COIN VỐN HÓA LỚN (ngoài danh sách theo dõi)', gon_muc(_goi(BG.muc_top, c, goc, coins) if c else [])),
               ('DỰ BÁO GẦN ĐÂY ĐÚNG ĐẾN ĐÂU', gon_muc(_goi(BG.muc_do_tin_cay, c) if c else []))]
        try:
            cl, kl_cl = muc_chien_luoc_moi(goc, bay_gio, _lq)
        except Exception:                                                    # noqa: BLE001
            cl, kl_cl = [], None
        muc.append(('36 CHIẾN LƯỢC BTC', cl))
        dm = _goi(BT.muc_danh_muc, goc)
        if dm:
            muc.append(('DANH MỤC', gon_muc(dm)))
        if tuan and c:
            muc.append(('TUẦN QUA', gon_muc(_goi(BT.muc_tuan, c, goc, coins, bay_gio))))
        sk = _goi(BT.muc_suc_khoe, goc, bay_gio)
        if sk and '⚠' in sk[0]:
            muc.append(('HỆ THỐNG', [d for d in sk if d.strip()]))
    finally:
        if c:
            c.close()
    # o ket luan: lay tu so lieu da co
    kl = []
    b = [d.strip()[2:] for d in gon_muc(tt) if d.strip().startswith('•')]
    kl += [x for x in b if x.startswith('BTC đang ở') or x.startswith('Xu hướng BTC') or x.startswith('Tâm lý')][:3]
    for d in gon_muc(kg):
        m = re.search(r'1 ngày tới: ([^(]+)\(70%\).*?±([\d,]+%)', d)
        if m:
            kl.append('Ngày bình thường BTC dao động khoảng ±%s (vùng 70%%: %s).' % (m.group(2), m.group(1).strip()))
    sk10 = [d.strip()[2:] for d in gon_muc(_goi(BG.muc_su_kien, bay_gio)) if d.strip().startswith('•')]
    if sk10:
        kl.append('Sự kiện gần nhất: ' + sk10[0])
    if kl_cl:
        kl.append(kl_cl)
    BCP._font()
    duong_dan = duong_dan or os.path.join(goc, 'reports', 'ban_tin_sang.pdf')
    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    tieu = 'BẢN TIN %s – %s %s' % ('TUẦN' if tuan else 'SÁNG', BT.THU[lt.tm_wday], time.strftime('%d/%m/%Y', lt))
    tam = duong_dan + '.tam.pdf'
    BCP.Trang.dem = 0
    with PdfPages(tam, metadata={'Title': tieu, 'Author': 'LAVITA'}) as pdf:
        T = BCP.Trang(pdf, tieu)
        T.chu(tieu, co=14, dam=True, mau=BCP.MAU['nhan'])
        T.chu('Lập lúc %s · số liệu trên máy + giá Binance' % time.strftime('%H:%M %d/%m/%Y', lt), co=7.5, mau=BCP.MAU['mo'])
        T.cach(0.06)
        T.ket_luan(kl or ['Chưa đủ số liệu để tóm tắt.'])
        so = 0
        for ten, dong in muc:
            if not dong:
                continue
            so += 1
            T.can(0.75)                                      # tieu de muc khong nam tro troi cuoi trang
            T.ke()
            T.chu('%d) %s' % (so, ten), co=9.6, dam=True, mau=BCP.MAU['nhan'])
            for d in dong:
                s = d.strip()
                if s.startswith('⚠'):                        # Arial khong co ky tu ⚠
                    s = 'LƯU Ý: ' + s[1:].strip()
                thut = 0.12 if s.startswith('•') else 0.3
                mau = BCP.MAU['do'] if s.startswith('LƯU Ý') else None
                T.chu(s, co=7.9, thut=thut, mau=mau, dam=s.startswith('LƯU Ý'))
        if hinh:
            try:
                ds = (_bo_anh or __import__('lavita_hinh').bo_anh)(goc, coins)
            except Exception:                                                # noqa: BLE001
                ds = []
            if ds:
                import matplotlib.image as mpimg
                T.ke()
                so += 1
                T.chu('%d) HÌNH' % so, co=9.6, dam=True, mau=BCP.MAU['nhan'])
                for x in ds:
                    try:
                        anh = mpimg.imread(io.BytesIO(x['anh']), format='png')
                    except Exception:                                        # noqa: BLE001
                        continue
                    w = BCP.RONG - BCP.LE_TRAI - BCP.LE_PHAI
                    cao = min(w * anh.shape[0] / anh.shape[1], 6.0)

                    def ve(ax, a=anh):
                        ax.imshow(a)
                        ax.axis('off')
                    T.hinh(ve, cao)
                    if x.get('chu'):
                        T.chu(x['chu'].split('\n')[0][:300], co=7.2, mau=BCP.MAU['mo'])
                    T.cach(0.1)
        T.xong()
    os.replace(tam, duong_dan)
    chu = '%s. %s' % (tieu, (kl[0] + ' ' if kl else '') + MIEN_TRU)
    return duong_dan, chu, 'ban_tin_%s_%s.pdf' % ('tuan' if tuan else 'sang', time.strftime('%Y%m%d', lt))


if __name__ == '__main__':
    a = [s for s in sys.argv[1:] if not s.startswith('--')]
    print(tao_pdf(GOC, a[0] if a else None, tuan='--tuan' in sys.argv))
