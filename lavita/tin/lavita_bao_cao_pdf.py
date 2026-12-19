# -*- coding: utf-8 -*-
r"""LAVITA N6 (19/12/2026) - BAO CAO PDF CHIEN LUOC BTC: trang 1 tong quan 36 chien luoc, moi chien luoc 1 trang (tran sang trang sau neu dai):
cach vao / ra, tong ket sau phi, so voi vao ngau nhien, duong lai cong don, theo xu huong / bien dong, QUY LUAT DUNG / SAI
(lavita_quy_luat_lenh: ~22 chi so luc vao, tim tren 60% lenh dau, kiem tren 40% lenh sau, so voi muc may rui) va 10 lenh gan nhat
kem chi so nao dang o vung tot / xau cua chien luoc.
Nguon: reports\nghien_cuu\chien_luoc_giai_doan.json + quy_luat_lenh.json (do lai Chu nhat). Chi doc. Can matplotlib (.venv).
Bot gui moi :00 / :30 (moi_vong): trang tong quan ghi tin hieu 30 phut qua cua CA 36 chien luoc + trang phan tich cua chien luoc CO tin hieu.
Dau ngay (moi_ngay, tu "gio_ngay" mac dinh 07:00): BAO CAO NGAY HOM TRUOC - chien luoc nao thang / thua, tung lenh (dung cach thoat cua chien luoc,
sau phi; dang mo = tam tinh) kem chi so vung tot / xau; tong hop quy luat trong ngay. Lenh bot: /baocao homqua.
Bat / tat: data\\bao_cao_pdf.json {"bat": false} (30 phut), {"bat_ngay": false} (bao cao ngay), {"gio_ngay": 7}. Gio yen lang: van gui nhung khong chuong.
Chay thu: .venv\Scripts\python.exe -m lavita.tin.lavita_bao_cao_pdf [duong_dan.pdf] [--tatca]
"""
import os, sys, textwrap, time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)

RONG, CAO = 8.27, 11.69                    # A4 (inch)
LE_TRAI, LE_PHAI, LE_TREN, LE_DUOI = 0.55, 0.45, 0.55, 0.55
CO_CHU = 8.2
DONG = CO_CHU * 1.45 / 72                  # inch / dong
KY_TU_DONG = 118                           # ky tu toi da / dong o co chu chuan
from lavita.tin.lavita_mau import MAU, MIEN_TRU      # noqa: E402  mau trinh bay chung (chot 19/12/2026)
GHI_CHU = MIEN_TRU


def _font():
    import matplotlib
    from matplotlib import font_manager
    for p in (r'C:\Windows\Fonts\arial.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if os.path.isfile(p):
            font_manager.fontManager.addfont(p)
            ten = font_manager.FontProperties(fname=p).get_name()
            b = p.replace('arial.ttf', 'arialbd.ttf')
            if b != p and os.path.isfile(b):
                font_manager.fontManager.addfont(b)
            matplotlib.rcParams['font.family'] = ten
            return ten
    return None


def _pt(v, so=2):
    if v is None:
        return '–'
    return ('%+.*f%%' % (so, v * 100)).replace('.', ',').replace('-', '−')


def _ty(v):
    return '–' if v is None else '%.0f%%' % (v * 100)


def _gia_tri(ma, v):
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    if v is None:
        return '–'
    k = QL.KIEU_CS.get(ma, 'x')
    if k == 'pt':
        return _pt(v, 1)
    if k == 'pt3':
        return _pt(v, 3)
    if k == 'so':
        return '%.0f' % v
    return ('%.2f' % v).replace('.', ',')


def _khoang(ma, o):
    if o['tu'] is None:
        return '< %s' % _gia_tri(ma, o['den'])
    if o['den'] is None:
        return '≥ %s' % _gia_tri(ma, o['tu'])
    return '%s … %s' % (_gia_tri(ma, o['tu']), _gia_tri(ma, o['den']))


def _ngay(ms, kieu='%d/%m/%Y'):
    return time.strftime(kieu, time.localtime(ms / 1000))


class Trang:
    """Viet chu tu tren xuong, tu sang trang moi khi het cho."""

    def __init__(self, pdf, tieu_de_dau=''):
        self.pdf, self.tieu = pdf, tieu_de_dau
        self.fig = None
        self.so_trang = 0
        self.moi()

    def moi(self):
        import matplotlib.pyplot as plt
        if self.fig is not None:
            self.xong()
        self.fig = plt.figure(figsize=(RONG, CAO))
        self.so_trang += 1
        self.y = CAO - LE_TREN
        if self.tieu and self.so_trang > 1:
            self.chu(self.tieu + ' (tiếp)', co=7.5, mau=MAU['mo'])

    def xong(self):
        import matplotlib.pyplot as plt
        self.fig.text(LE_TRAI / RONG, 0.3 / CAO, GHI_CHU, fontsize=6.5, color=MAU['mo'])
        Trang.dem = getattr(Trang, 'dem', 0) + 1
        self.fig.text(1 - LE_PHAI / RONG, 0.3 / CAO, 'LAVITA · trang %d' % Trang.dem, fontsize=6.5, color=MAU['mo'], ha='right')
        self.pdf.savefig(self.fig)
        plt.close(self.fig)
        self.fig = None

    def can(self, inch):
        if self.y - inch < LE_DUOI:
            self.moi()

    def chu(self, s, co=CO_CHU, dam=False, mau=None, thut=0.0, gian=1.0, rong=None):
        rong = rong or int(KY_TU_DONG * CO_CHU / co * (1 - thut / (RONG - LE_TRAI - LE_PHAI)))
        for d in (textwrap.wrap(s, rong, subsequent_indent='   ') or ['']):
            h = DONG * co / CO_CHU * gian
            self.can(h)
            self.fig.text((LE_TRAI + thut) / RONG, self.y / CAO, d, fontsize=co, fontweight='bold' if dam else 'normal',
                          color=mau or MAU['chu'], va='top')
            self.y -= h

    def ket_luan(self, dong, tieu='KẾT LUẬN', co=8.6):
        """O KET LUAN dau trang (mau chung): khung nen nhat, tieu de dam, moi dong 1 gach dau dong. dong: list str hoac (str, mau)."""
        from matplotlib.patches import FancyBboxPatch
        rong = int(KY_TU_DONG * CO_CHU / co * 0.95)
        hang = [(tieu, MAU['nhan'], True)]
        for d in dong:
            s, m = d if isinstance(d, tuple) else (d, None)
            for i, w in enumerate(textwrap.wrap('• ' + s, rong, subsequent_indent='   ')):
                hang.append((w, m or MAU['chu'], False))
        h = DONG * co / CO_CHU * 1.05
        cao = h * len(hang) + 0.16
        self.can(cao + 0.1)
        x0, w = LE_TRAI, RONG - LE_TRAI - LE_PHAI
        self.fig.add_artist(FancyBboxPatch((x0 / RONG, (self.y - cao) / CAO), w / RONG, cao / CAO, boxstyle='round,pad=0.002,rounding_size=0.006',
                                           transform=self.fig.transFigure, facecolor='#eef4fb', edgecolor=MAU['nhan'], lw=0.8))
        y = self.y - 0.08
        for s, m, dam in hang:
            self.fig.text((x0 + 0.12) / RONG, y / CAO, s, fontsize=co + (0.6 if dam else 0), fontweight='bold' if dam else 'normal', color=m, va='top')
            y -= h
        self.y -= cao + 0.12

    def cach(self, inch=0.08):
        self.y -= inch

    def ke(self):
        self.can(0.1)
        self.fig.add_artist(__import__('matplotlib').lines.Line2D([LE_TRAI / RONG, 1 - LE_PHAI / RONG], [self.y / CAO] * 2, color=MAU['vien'], lw=0.6))
        self.y -= 0.08

    def bang(self, cot, hang, rong_cot, co=7.3, mau_hang=None):
        """cot: tieu de; hang: list list chu; rong_cot: ti le (tong 1)."""
        h = DONG * co / CO_CHU * 1.05
        x0, w = LE_TRAI, RONG - LE_TRAI - LE_PHAI
        xs = [x0 + w * sum(rong_cot[:i]) for i in range(len(rong_cot))]

        def ve(dong, dam, mau):
            self.can(h)
            for x, s, r in zip(xs, dong, rong_cot):
                toi_da = max(4, int(r * w * 72 / (co * 0.57)))
                s = str(s)
                self.fig.text(x / RONG, self.y / CAO, s if len(s) <= toi_da else s[:toi_da - 1] + '…', fontsize=co,
                              fontweight='bold' if dam else 'normal', color=mau or MAU['chu'], va='top')
            self.y -= h
        ve(cot, True, MAU['mo'])
        for i, d in enumerate(hang):
            ve(d, False, (mau_hang or [None] * len(hang))[i])

    def hinh(self, ve_ham, cao_inch):
        self.can(cao_inch + 0.05)
        ax = self.fig.add_axes([LE_TRAI / RONG, (self.y - cao_inch) / CAO, (RONG - LE_TRAI - LE_PHAI) / RONG, cao_inch / CAO])
        ve_ham(ax)
        self.y -= cao_inch + 0.3


def _ve_cong_don(x):
    import numpy as np

    def ve(ax):
        L = np.array(x.get('lenh') or [], dtype=float).reshape(-1, 3)
        if not len(L):
            ax.axis('off')
            return
        import matplotlib.dates as mdates
        t = (L[:, 0] / 86400000.0)
        cd = np.cumsum(L[:, 1]) * 100
        ax.plot(t, cd, color=MAU['nhan'], lw=1.0)
        ax.fill_between(t, 0, cd, where=cd >= 0, color=MAU['xanh'], alpha=0.08, lw=0)
        ax.fill_between(t, 0, cd, where=cd < 0, color=MAU['do'], alpha=0.08, lw=0)
        ax.axhline(0, color=MAU['mo'], lw=0.5)
        moc = t[-1] - 365
        ax.axvspan(moc, t[-1], color=MAU['nen'], lw=0)
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
        ax.tick_params(labelsize=6.5, colors=MAU['mo'])
        for s in ax.spines.values():
            s.set_color(MAU['vien'])
        ax.set_ylabel('cộng dồn %', fontsize=6.5, color=MAU['mo'])
        ax.text(0.005, 0.95, 'Lãi cộng dồn sau phí (mỗi lệnh cùng vốn) · nền xám = 12 tháng gần nhất', transform=ax.transAxes, fontsize=6.5, color=MAU['mo'], va='top')
    return ve


def _ket_luan_ql(ql):
    if not ql:
        return 'Dưới 40 lệnh – chưa đủ để tìm quy luật.'
    g, m, m95 = ql['so_giu'], ql['may'], ql['may_95']
    if g > m95:
        return ('Giữ được %d/%d chỉ số, nhiều hơn mức do may (trung bình %.1f, 95%% lần xáo ≤ %.0f) → CÓ dấu hiệu quy luật thật; '
                'ưu tiên các dòng "giữ được" bên dưới.' % (g, ql['so_cs'], m, m95)).replace('.', ',', 1)
    return ('Giữ được %d/%d chỉ số, không vượt mức do may (trung bình %.1f, 95%% lần xáo ≤ %.0f) → CHƯA thấy quy luật đáng tin; '
            'các khoảng tốt / xấu bên dưới nhiều khả năng là ngẫu nhiên.' % (g, ql['so_cs'], m, m95))


def trang_chien_luoc(pdf, x, q, th=None):
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    tieu = 'CHIẾN LƯỢC %d: %s' % (x['so'], x['ten'])
    T = Trang(pdf, tieu)
    T.chu(tieu, co=11, dam=True, mau=MAU['nhan'])
    nhom = {'trong_ngay': 'Trong ngày', 'loc_ls': 'Giữ 3 ngày'}.get(x['nhom'], 'Vài ngày – 1 tuần')
    T.chu('%s · %s · %s · lệnh từ %s đến %s' % (nhom, x['khung'], x['phi'], _ngay(x['tu'], '%m/%Y'), _ngay(x['den'], '%m/%Y')), co=7.5, mau=MAU['mo'])
    T.cach(0.04)
    from lavita.tin import lavita_tu_van as TV                     # nhom D (19/12/2026): o KET LUAN dau trang theo mau chung
    nhan, ly = TV.danh_gia(x)
    ql0 = (q or {}).get('ql')
    kl = [('%s – %s' % (nhan, ly.rstrip('.')), MAU['xanh'] if nhan == 'CÓ LỢI THẾ' else (MAU['do'] if nhan == 'KHÔNG CÓ LỢI THẾ' else MAU['chu']))]
    if th is not None:
        from lavita.tin import lavita_tin_hieu_moi as TM
        d = TM.dong(th, x['so'])
        kl.append(('Tín hiệu 30 phút qua: ' + d, MAU['do'] if d.startswith('CÓ') else MAU['chu']))
    elif x.get('hien_tai'):
        kl.append('Lúc này: ' + ('ĐANG THỎA điều kiện vào lệnh' if x['hien_tai']['dat'] else 'chưa thỏa điều kiện vào lệnh'))
    kl.append('Quy luật đúng / sai: ' + ('chưa đủ lệnh để tìm' if not ql0 else ('CÓ dấu hiệu thật (giữ được %d/%d chỉ số)' % (ql0['so_giu'], ql0['so_cs'])
                                                                              if ql0['so_giu'] > ql0['may_95'] else 'chưa đáng tin (giữ được %d/%d, ngang mức do may)' % (ql0['so_giu'], ql0['so_cs']))))
    T.ket_luan(kl)
    if x.get('mo_ta'):
        T.chu('Cách vào / ra: ' + x['mo_ta'])
    ht = x.get('hien_tai') if th is None else None
    if ht:
        T.chu('Lúc này (%s): BTC 30 ngày %s, long/short %s → %s' % (_ngay(ht['t'], '%d/%m %H:%M'), _pt(ht['r30'], 1),
              '–' if ht['ls'] is None else ('%.2f' % ht['ls']).replace('.', ','), 'ĐANG THỎA điều kiện' if ht['dat'] else 'chưa thỏa điều kiện'),
              dam=True, mau=MAU['do'] if ht['dat'] else MAU['chu'])
    T.cach(0.05)
    T.chu('1) KẾT QUẢ SAU PHÍ', dam=True, mau=MAU['nhan'])
    tg, g12, nn = x['tong'], x.get('gan_12'), x.get('ngau_nhien') or {}
    hon = nn.get('hon')
    T.bang(['', 'Lệnh', 'Thắng', 'TB / lệnh', 'Cộng dồn', 'Ghi chú'],
           [['Toàn bộ', tg['so'], _ty(tg['thang']), _pt(tg['tb']), _pt(tg['tong'], 1),
             ('mua rồi giữ %s' % _pt(x['mua_giu'], 1)) if x.get('mua_giu') is not None else ''],
            ['12 tháng gần nhất'] + ([g12['so'], _ty(g12['thang']), _pt(g12['tb']), _pt(g12['tong'], 1), 'ít mẫu' if g12['it_mau'] else ''] if g12 else ['0', '', '', '', '']),
            ['Vào ngẫu nhiên', '', '', _pt(nn.get('tb')), '', ('chiến lược hơn %s số lần → %s' % (_ty(hon), 'CÓ lợi thế' if hon >= 0.95 else 'KHÔNG hơn chọn bừa')) if hon is not None else '']],
           [0.17, 0.08, 0.08, 0.11, 0.11, 0.45],
           mau_hang=[MAU['xanh'] if tg['tb'] > 0 else MAU['do'], (MAU['xanh'] if g12 and g12['tb'] > 0 else MAU['do']) if g12 else None, None])
    T.cach(0.06)
    T.hinh(_ve_cong_don(x), 1.55)
    # giai doan
    for khoa, ten in (('xu_huong', 'Theo xu hướng BTC'), ('bien_dong', 'Theo biến động 30 ngày')):
        os_ = x['theo'].get(khoa) or []
        if os_:
            T.chu('%s: ' % ten + ' · '.join('%s %d lệnh, thắng %s, %s/lệnh%s' % (o['ten'], o['so'], _ty(o['thang']), _pt(o['tb']), ' (ít mẫu)' if o['it_mau'] else '') for o in os_), co=7.5)
    T.ke()
    # quy luat
    ql = (q or {}).get('ql')
    T.chu('2) QUY LUẬT ĐÚNG / SAI – %d chỉ số lúc vào lệnh, tìm trên %s lệnh đầu, kiểm trên %s lệnh sau' % (
        len(QL.BO_CHI_SO), ql['so_tim'] if ql else '60%', ql['so_kiem'] if ql else '40%'), dam=True, mau=MAU['nhan'])
    T.chu(_ket_luan_ql(ql), co=7.8)
    if ql and ql['ds']:
        T.cach(0.03)
        hang, mau = [], []
        for z in ql['ds'][:8]:
            t, xx = z['tot'], z['xau']
            hang.append([z['ten'], _khoang(z['ma'], t), '%s→%s · %s→%s' % (_ty(t['thang_tim']), _ty(t['thang_kiem']), _pt(t['tb_tim']), _pt(t['tb_kiem'])),
                         _khoang(z['ma'], xx), '%s→%s · %s→%s' % (_ty(xx['thang_tim']), _ty(xx['thang_kiem']), _pt(xx['tb_tim']), _pt(xx['tb_kiem'])),
                         'giữ được' if z['giu'] else 'không'])
            mau.append(MAU['xanh'] if z['giu'] else MAU['mo'])
        T.bang(['Chỉ số', 'Khoảng TỐT', 'thắng tìm→kiểm · TB', 'Khoảng XẤU', 'thắng tìm→kiểm · TB', 'Kiểm'], hang,
               [0.2, 0.13, 0.22, 0.13, 0.22, 0.1], co=6.9, mau_hang=mau)
        T.chu('Mức chung: tìm thắng %s, %s/lệnh · kiểm thắng %s, %s/lệnh. "Giữ được" = ở phần kiểm, khoảng tốt vẫn hơn mức chung và khoảng xấu vẫn kém mức chung.' % (
            _ty(ql['tim']['thang']), _pt(ql['tim']['tb']), _ty(ql['kiem']['thang']), _pt(ql['kiem']['tb'])), co=6.8, mau=MAU['mo'])
    T.ke()
    # lenh gan
    gan = (q or {}).get('gan') or []
    if gan:
        T.chu('3) %d LỆNH GẦN NHẤT – lúc vào, chỉ số nào ở vùng TỐT / XẤU của chiến lược ((*) = chỉ số giữ được ở phần kiểm)' % len(gan), dam=True, mau=MAU['nhan'])
        for z in gan:
            def ds(xs):
                return ', '.join('%s %s%s' % (QL.TEN_CS[a['ma']], _gia_tri(a['ma'], a['v']), ' (*)' if a['giu'] else '') for a in xs) or 'không'
            dung = z['lai'] > 0
            T.chu('%s · %s · %s %s' % (_ngay(z['t'], '%d/%m/%Y %H:%M'), 'mua' if z['chieu'] > 0 else 'bán', 'ĐÚNG (thắng)' if dung else 'SAI (thua)', _pt(z['lai'])),
                  co=7.6, dam=True, mau=MAU['xanh'] if dung else MAU['do'])
            T.chu('vùng tốt: %s · vùng xấu: %s' % (ds(z['tot']), ds(z['xau'])), co=7.0, thut=0.15)
            cs = z['cs']
            T.chu('BTC 30 ngày %s · RSI ngày %s · cách MA50 %s · funding %s · DVOL %s · long/short %s · đổi 24 giờ %s' % (
                _gia_tri('r30', cs.get('r30')), _gia_tri('rsi_ngay', cs.get('rsi_ngay')), _gia_tri('ma50', cs.get('ma50')), _gia_tri('fund', cs.get('fund')),
                _gia_tri('dvol', cs.get('dvol')), _gia_tri('ls', cs.get('ls')), _gia_tri('r24h', cs.get('r24h'))), co=6.8, thut=0.15, mau=MAU['mo'])
        tl = [z for z in gan if z['tot'] or z['xau']]
        if tl:
            hop = sum(1 for z in tl if (len(z['tot']) > len(z['xau'])) == (z['lai'] > 0) and len(z['tot']) != len(z['xau']))
            T.cach(0.03)
            T.chu('↳ %d/%d lệnh gần nhất có kết quả khớp phía nhiều chỉ số hơn (nhiều vùng tốt → thắng, nhiều vùng xấu → thua). Chỉ là 10 lệnh – để theo dõi, chưa kết luận.' % (hop, len(gan)),
                  co=7.2, mau=MAU['mo'])
    T.xong()


def trang_tong_quan(pdf, kq, qk, bay_gio, th=None):
    """Trang 1 theo mau chung (A5, 19/12/2026): tieu de + lap luc · o KET LUAN · 1) BANG 36 CHIEN LUOC."""
    T = Trang(pdf)
    from lavita.tin import lavita_tin_hieu_moi as TM
    from lavita.tin import lavita_tu_van as TV
    dg = {x['so']: TV.danh_gia(x)[0] for x in kq['ds']}
    ten = {x['so']: x['ten'] for x in kq['ds']}
    if th is not None:
        T.chu('TÍN HIỆU CHIẾN LƯỢC BTC – 30 PHÚT QUA (%s – %s %s)' % (_ngay(th['tu'], '%H:%M'), _ngay(th['luc'], '%H:%M'), _ngay(th['luc'], '%d/%m')),
              co=13, dam=True, mau=MAU['nhan'])
    else:
        T.chu('BÁO CÁO 36 CHIẾN LƯỢC BTC – ĐÚNG / SAI VÀ QUY LUẬT', co=13, dam=True, mau=MAU['nhan'])
    nguon = (' · dữ liệu ' + ', '.join('nến %s đến %s' % ('15 phút' if k == '15m' else '1 giờ', _ngay(v, '%H:%M')) for k, v in th['nguon'].items() if v)) if th else ''
    T.chu('Lập lúc %s%s · số liệu chiến lược đo ngày %s (đo lại sáng Chủ nhật)' % (_ngay(bay_gio, '%H:%M %d/%m/%Y'), nguon, _ngay(kq['tao_luc'])), co=7.5, mau=MAU['mo'])
    T.cach(0.06)
    kl = []
    if th is not None:
        co_th = TM.co_tin_hieu(th)
        if co_th:
            kl.append(('%d chiến lược có tín hiệu: %s.' % (len(co_th), '; '.join('%d (%s)' % (so, TM.dong_ngan(th, so).replace('CÓ ', '')) for so in co_th)), MAU['nhan']))
            for nh, m in (('CÓ LỢI THẾ', MAU['xanh']), ('CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', MAU['xanh']), ('LỢI THẾ YẾU', None), ('ÍT MẪU', None), ('KHÔNG CÓ LỢI THẾ', MAU['do'])):
                ds = [so for so in co_th if dg.get(so) == nh]
                if ds:
                    kl.append(('%s: %s.' % (nh.capitalize(), ', '.join('%d %s' % (so, ten[so][:45]) for so in ds)), m))
            kl.append('Phân tích từng chiến lược có tín hiệu ở các trang sau.')
        else:
            kl.append('Không chiến lược nào có tín hiệu trong 30 phút qua.')
        if th['loi']:
            kl.append(('Lỗi dò: ' + '; '.join(th['loi']), MAU['do']))
    dem = {}
    for v in dg.values():
        dem[v] = dem.get(v, 0) + 1
    kl.append('36 chiến lược: ' + ' · '.join('%s %d' % (k.lower(), dem[k]) for k in ('CÓ LỢI THẾ', 'CÓ LỢI THẾ NHƯNG ĐANG YẾU ĐI', 'LỢI THẾ YẾU', 'ÍT MẪU', 'KHÔNG CÓ LỢI THẾ') if dem.get(k)) + '.')
    T.ket_luan(kl)
    T.ke()
    T.chu('1) BẢNG 36 CHIẾN LƯỢC', co=9.6, dam=True, mau=MAU['nhan'])
    T.chu('"TB / lệnh" = lãi trung bình mỗi lệnh theo % giá, đã trừ phí. "Ng.nhiên" = chiến lược hơn vào lệnh ngẫu nhiên ở ≥ 95% số lần thử. '
          '"Quy luật" = số chỉ số lúc vào lệnh tách được thắng / thua và giữ được khi kiểm lại; "có" = nhiều hơn mức do may. '
          '"Tín hiệu" = nến vừa đóng thỏa điều kiện vào lệnh (chưa xét lệnh đang giữ).', co=7)
    T.cach(0.08)
    hang, mau = [], []
    for x in kq['ds']:
        tg, g12, nn = x['tong'], x.get('gan_12'), x.get('ngau_nhien') or {}
        ql = ((qk or {}).get(str(x['so'])) or {}).get('ql')
        hang.append([x['so'], x['ten'], tg['so'], _ty(tg['thang']), _pt(tg['tb']), _pt(g12['tb']) if g12 else '–',
                     ('hơn' if nn['hon'] >= 0.95 else 'không') if nn.get('hon') is not None else '–',
                     ('%d/%d %s' % (ql['so_giu'], ql['so_cs'], 'có' if ql['so_giu'] > ql['may_95'] else 'chưa')) if ql else '–',
                     (TM.dong_ngan(th, x['so']) if th is not None else ('ĐANG THỎA' if (x.get('hien_tai') or {}).get('dat') else ''))])
        moi = th is not None and TM.dong(th, x['so']).startswith('CÓ')
        mau.append(MAU['nhan'] if moi else (MAU['xanh'] if tg['tb'] > 0 and (nn.get('hon') or 0) >= 0.95 else (MAU['do'] if tg['tb'] < 0 else None)))
    if th is None:
        cot, rong = ['Số', 'Chiến lược', 'Lệnh', 'Thắng', 'TB/lệnh', '12 tháng', 'So ngẫu nhiên', 'Quy luật', 'Lúc này'], [0.035, 0.43, 0.055, 0.05, 0.07, 0.07, 0.095, 0.085, 0.11]
    else:
        cot, rong = ['Số', 'Chiến lược', 'Lệnh', 'Thắng', 'TB/lệnh', '12 tháng', 'Ng.nhiên', 'Quy luật', 'Tín hiệu 30 phút qua'], [0.03, 0.40, 0.05, 0.045, 0.065, 0.065, 0.07, 0.085, 0.19]
    T.bang(cot, hang, rong, co=6.5, mau_hang=mau)
    T.cach(0.06)
    T.chu('Xanh lam = có tín hiệu 30 phút qua · xanh lá = lời sau phí và hơn vào ngẫu nhiên · đỏ = lỗ sau phí. Thử nhiều chiến lược nên vài cái "hơn" có thể do may.', co=7, mau=MAU['mo'])
    T.xong()


def tao_pdf(goc=None, duong_dan=None, bay_gio=None, chi_so=None, th=None):
    """-> duong dan PDF, hoac None neu chua co ket qua chien luoc. chi_so: list so chien luoc (mac dinh tat ca)."""
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    goc = goc or GOC
    kq = GD.doc(goc)
    if not kq or not kq.get('ds'):
        return None
    q = QL.doc(goc)
    if not q or q.get('nguon_tao_luc') != kq['tao_luc']:          # quy luat cu hon ket qua chien luoc -> tinh lai (vai giay)
        q = QL.chay(goc)
    qk = (q or {}).get('cl') or {}
    _font()
    bay_gio = bay_gio or int(time.time() * 1000)
    duong_dan = duong_dan or os.path.join(goc, 'reports', 'bao_cao_chien_luoc.pdf')
    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    tam = duong_dan + '.tam.pdf'
    Trang.dem = 0
    with PdfPages(tam, metadata={'Title': 'Báo cáo chiến lược BTC', 'Author': 'LAVITA'}) as pdf:
        trang_tong_quan(pdf, kq, qk, bay_gio, th)
        for x in kq['ds']:
            if chi_so is not None and x['so'] not in chi_so:
                continue
            trang_chien_luoc(pdf, x, qk.get(str(x['so'])), th)
    os.replace(tam, duong_dan)
    return duong_dan


# ---------- bao cao NGAY HOM TRUOC (gui dau ngay) ----------
def _cs_ngan(cs):
    return 'BTC 30 ngày %s · RSI ngày %s · cách MA50 %s · funding %s · DVOL %s · long/short %s · đổi 24 giờ %s' % (
        _gia_tri('r30', cs.get('r30')), _gia_tri('rsi_ngay', cs.get('rsi_ngay')), _gia_tri('ma50', cs.get('ma50')), _gia_tri('fund', cs.get('fund')),
        _gia_tri('dvol', cs.get('dvol')), _gia_tri('ls', cs.get('ls')), _gia_tri('r24h', cs.get('r24h')))


def _ket(z):
    if not z['dong']:
        return 'ĐANG MỞ', MAU['nhan']
    return ('THẮNG', MAU['xanh']) if z['lai'] > 0 else ('THUA', MAU['do'])


def tao_pdf_ngay(goc=None, duong_dan=None, bay_gio=None, lq=None, _nen=None):
    """PDF ve NGAY HOM TRUOC: chien luoc nao co lenh, thang / thua / dang mo, lai sau phi; tung lenh kem chi so vung tot / xau.
    lq: ket qua lavita_tin_hieu_moi.lenh_trong (mac dinh tinh cho hom qua). -> (duong dan, chu kem theo, ten file) hoac (None, ly do, '')."""
    import matplotlib
    matplotlib.use('Agg')
    import numpy as np
    from matplotlib.backends.backend_pdf import PdfPages
    from lavita.nghien_cuu import lavita_chien_luoc_giai_doan as GD
    from lavita.nghien_cuu import lavita_quy_luat_lenh as QL
    from lavita.tin import lavita_tin_hieu_moi as TM
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    kq = GD.doc(goc)
    if not kq or not kq.get('ds'):
        return None, 'Chưa có kết quả chiến lược (máy đo sáng Chủ nhật).', ''
    if lq is None:
        tu, den = TM.hom_qua(bay_gio)
        lq = TM.lenh_trong(goc, tu, den, bay_gio, _nen)
    q = QL.doc(goc)
    qk = ((q or {}).get('cl') or {}) if q and q.get('nguon_tao_luc') == kq['tao_luc'] else (((QL.chay(goc) or {}).get('cl')) or {})
    ds_l = {int(k): v for k, v in lq['ds'].items()}
    tat = [z for v in ds_l.values() for z in v]
    F = QL.bang_gio(os.path.join(goc, 'data', 'btc.sqlite')) if tat else None
    _font()
    ngay = _ngay(lq['tu'])
    duong_dan = duong_dan or os.path.join(goc, 'reports', 'bao_cao_ngay.pdf')
    os.makedirs(os.path.dirname(os.path.abspath(duong_dan)), exist_ok=True)
    thang = [z for z in tat if z['dong'] and z['lai'] > 0]
    thua = [z for z in tat if z['dong'] and z['lai'] <= 0]
    mo = [z for z in tat if not z['dong']]
    co = sorted(k for k, v in ds_l.items() if v)
    tong_hop = dict(tot_thang=0, tot_thua=0, xau_thang=0, xau_thua=0)
    nguyen = dict(thang={}, thua={})
    Trang.dem = 0
    tam = duong_dan + '.tam.pdf'
    with PdfPages(tam, metadata={'Title': 'Báo cáo chiến lược BTC ngày %s' % ngay, 'Author': 'LAVITA'}) as pdf:
        T = Trang(pdf, 'BÁO CÁO NGÀY %s' % ngay)
        T.chu('BÁO CÁO NGÀY %s – CHIẾN LƯỢC NÀO THẮNG, THUA' % ngay, co=13, dam=True, mau=MAU['nhan'])
        T.chu('Lập lúc %s · tín hiệu có nến đóng 00:00 – 24:00 ngày %s (giờ Việt Nam) · kết quả tính tới %s' % (
            _ngay(bay_gio, '%H:%M %d/%m/%Y'), ngay, _ngay(bay_gio, '%H:%M %d/%m')), co=7.5, mau=MAU['mo'])
        T.cach(0.06)
        lai_dong = sum(z['lai'] for z in thang + thua)
        for z in thang + thua:                                   # A6: dem nguyen nhan truoc de dua len o KET LUAN
            if z.get('nn'):
                for k_ in z['nn']['nhan'].split(' + '):
                    d_ = nguyen['thang' if z['lai'] > 0 else 'thua']
                    d_[k_] = d_.get(k_, 0) + 1
        ten = {x['so']: x['ten'] for x in kq['ds']}
        kl = []
        if tat:
            kl.append(('%d chiến lược có lệnh, %d lệnh: %d thắng, %d thua, %d đang mở · lệnh đã đóng cộng %s.' % (
                len(co), len(tat), len(thang), len(thua), len(mo), _pt(lai_dong)), MAU['xanh'] if lai_dong > 0 else MAU['do']))
            tong_cl = sorted(((sum(z['lai'] for z in ds_l[so] if z['dong']), so) for so in co if any(z['dong'] for z in ds_l[so])), reverse=True)
            if tong_cl and tong_cl[0][0] > 0:
                kl.append(('Thắng nhiều nhất: ' + ', '.join('%d %s (%s)' % (so, ten[so], _pt(v)) for v, so in tong_cl[:2] if v > 0) + '.', MAU['xanh']))
            if tong_cl and tong_cl[-1][0] <= 0:
                kl.append(('Thua nhiều nhất: ' + ', '.join('%d %s (%s)' % (so, ten[so], _pt(v)) for v, so in tong_cl[::-1][:2] if v <= 0) + '.', MAU['do']))
            if nguyen['thua']:
                k_, v_ = max(nguyen['thua'].items(), key=lambda kv: kv[1])
                kl.append('Thua chủ yếu do: %s (%d/%d lệnh thua).' % (k_, v_, len(thua)))
            if mo:
                kl.append(('%d lệnh đang mở: %d đang lãi, %d đang lỗ, trung bình tạm tính %s/lệnh.' % (
                    len(mo), sum(z['lai'] > 0 for z in mo), sum(z['lai'] <= 0 for z in mo), _pt(sum(z['lai'] for z in mo) / len(mo))), MAU['nhan']))
        else:
            kl.append('Hôm qua không chiến lược nào có lệnh.')
        if lq['loi']:
            kl.append(('Lỗi dò: ' + '; '.join(lq['loi']), MAU['do']))
        T.ket_luan(kl)
        T.ke()
        T.chu('1) BẢNG 36 CHIẾN LƯỢC HÔM QUA', co=9.6, dam=True, mau=MAU['nhan'])
        T.chu('Đúng cách vào / thoát của từng chiến lược (cắt lỗ, chốt lời, hết thời gian giữ, tín hiệu ra), sau phí; 1 lệnh một lúc trong ngày. '
              '"Đang mở" = tạm tính theo giá đóng gần nhất. "Thường/lệnh" = lãi TB / lệnh trong cả lịch sử.', co=7)
        T.cach(0.04)
        hang, mau = [], []
        for x in kq['ds']:
            v = ds_l.get(x['so'])
            g12 = x.get('gan_12')
            if v is None:
                hang.append([x['so'], x['ten'], 'không dò được', '', '', '', '', _pt(x['tong']['tb'])])
                mau.append(MAU['mo'])
                continue
            d1 = [z for z in v if z['dong']]
            hang.append([x['so'], x['ten'], len(v) or '–', sum(z['lai'] > 0 for z in d1) if v else '', sum(z['lai'] <= 0 for z in d1) if v else '',
                         sum(not z['dong'] for z in v) if v else '', _pt(sum(z['lai'] for z in v)) if v else '', _pt(x['tong']['tb'])])
            s = sum(z['lai'] for z in v)
            mau.append(None if not v else (MAU['xanh'] if s > 0 else MAU['do']))
        T.bang(['Số', 'Chiến lược', 'Lệnh', 'Thắng', 'Thua', 'Mở', 'Cộng hôm qua', 'Thường/lệnh'], hang,
               [0.035, 0.55, 0.06, 0.06, 0.06, 0.05, 0.1, 0.085], co=6.5, mau_hang=mau)
        T.chu('Xanh = hôm qua cộng dương · đỏ = cộng âm · đen = không có lệnh.', co=7, mau=MAU['mo'])
        if tat:
            T.can(0.8)
            T.ke()
            T.chu('2) NGUYÊN NHÂN THẮNG / THUA (lệnh đã đóng)', co=9.6, dam=True, mau=MAU['nhan'])
            for nhom, ten_ in (('thua', 'Thua'), ('thang', 'Thắng')):
                if nguyen[nhom]:
                    T.chu('%s: %s' % (ten_, '; '.join('%s: %d lệnh' % (k, v) for k, v in sorted(nguyen[nhom].items(), key=lambda kv: -kv[1]))), co=7.8,
                          mau=MAU['do'] if nhom == 'thua' else MAU['xanh'], thut=0.12)
            T.chu('Cách đọc: SAI HƯỚNG NGAY = giá chưa lúc nào đi đúng hướng quá 0,25% (tín hiệu sai bối cảnh) · ĐÚNG HƯỚNG RỒI ĐẢO CHIỀU = từng lãi ≥ 0,5% '
                  'rồi mất (cách thoát / chốt lời chưa hợp) · ĐI NGANG RỒI NGƯỢC = không có lực · BỊ QUÉT = thoát xong giá quay lại vượt giá vào (cắt lỗ quá gần) · '
                  'ĐÚNG HƯỚNG NGAY = lỗ tạm < 0,3% · THẮNG SAU KHI CHỊU LỖ TẠM = thắng nhưng rủi ro cao.', co=6.8, mau=MAU['mo'])
            T.can(0.8)
            T.ke()
            T.chu('3) CHI TIẾT TỪNG LỆNH – vì sao thắng / thua, chỉ số lúc vào ở vùng TỐT / XẤU ((*) = chỉ số giữ được khi kiểm lại)', co=9.6, dam=True, mau=MAU['nhan'])
            for so in co:
                v = ds_l[so]
                ql = (qk.get(str(so)) or {}).get('ql')
                T.cach(0.05)
                T.chu('Chiến lược %d: %s' % (so, ten.get(so, '')), co=8.6, dam=True)
                T.chu('Quy luật: ' + (('có dấu hiệu thật (giữ được %d/%d chỉ số, do may ≤ %.0f)' % (ql['so_giu'], ql['so_cs'], ql['may_95'])) if ql and ql['so_giu'] > ql['may_95']
                                      else ('chưa đáng tin (giữ được %d/%d, do may ≤ %.0f)' % (ql['so_giu'], ql['so_cs'], ql['may_95'])) if ql else 'dưới 40 lệnh, chưa tìm'),
                      co=7, mau=MAU['mo'], thut=0.15)
                X = QL.gan_chi_so(F, [z['t_vao'] for z in v])
                for i, z in enumerate(v):
                    cs = {m: (None if np.isnan(X[m].iloc[i]) else float(X[m].iloc[i])) for m in X.columns}
                    tot, xau = QL.danh_dau_lenh(cs, ql) if ql else ([], [])
                    nhan, mau_ = _ket(z)
                    T.chu('%s · %s giá %s → %s %s (%s%s)' % (_ngay(z['t_vao'], '%d/%m %H:%M'), 'mua' if z['chieu'] > 0 else 'bán', ('{:,.0f}'.format(z['gia_vao'])).replace(',', '.'),
                                                           nhan, _pt(z['lai']), z['ly_do'], (', ra %s' % _ngay(z['t_ra'], '%d/%m %H:%M')) if z['dong'] else ''),
                          co=7.6, dam=True, mau=mau_, thut=0.15)
                    nn = z.get('nn')
                    if nn:
                        T.chu('VÌ SAO: %s' % nn['nhan'], co=7.4, dam=True, thut=0.3)
                        for cau in nn['cau']:
                            T.chu('– ' + cau, co=7, thut=0.4)
                    nt0, nx0 = sum(a['giu'] for a in tot), sum(a['giu'] for a in xau)
                    if ql and (nt0 or nx0):
                        T.chu('– Chỉ số lúc vào: %d chỉ số đáng tin ở vùng tốt, %d ở vùng xấu%s.' % (
                            nt0, nx0, (' → lệnh này vào lúc điều kiện ' + ('THUẬN' if nt0 > nx0 else 'BẤT LỢI')) if nt0 != nx0 else ''), co=7, thut=0.4)

                    def ds_(xs):
                        return ', '.join('%s %s%s' % (QL.TEN_CS[a['ma']], _gia_tri(a['ma'], a['v']), ' (*)' if a['giu'] else '') for a in xs) or 'không'
                    if ql:
                        T.chu('vùng tốt: %s · vùng xấu: %s' % (ds_(tot), ds_(xau)), co=7, thut=0.3)
                    T.chu(_cs_ngan(cs), co=6.8, thut=0.3, mau=MAU['mo'])
                    nt, nx = sum(a['giu'] for a in tot), sum(a['giu'] for a in xau)
                    if z['dong'] and nt != nx:
                        k = ('tot_' if nt > nx else 'xau_') + ('thang' if z['lai'] > 0 else 'thua')
                        tong_hop[k] += 1
            T.can(0.6)
            T.ke()
            h = tong_hop
            T.chu('4) TỔNG HỢP QUY LUẬT HÔM QUA (chỉ lệnh đã đóng, đếm chỉ số (*))', co=9.6, dam=True, mau=MAU['nhan'])
            T.chu('Lệnh vào khi nhiều chỉ số (*) ở vùng TỐT hơn vùng XẤU: %d thắng / %d thua · nhiều vùng XẤU hơn: %d thắng / %d thua. '
                  'Một ngày ít lệnh nên chỉ để theo dõi dần, chưa kết luận.' % (h['tot_thang'], h['tot_thua'], h['xau_thang'], h['xau_thua']), co=7.8)
        T.xong()
    os.replace(tam, duong_dan)
    chu = '\n'.join(['BÁO CÁO CHIẾN LƯỢC BTC NGÀY %s – %s' % (ngay, _ngay(bay_gio, '%H:%M %d/%m')),             # nhom D: mau chung
                     'KẾT LUẬN: ' + (('%d chiến lược có lệnh, %d lệnh: %d thắng, %d thua, %d đang mở' % (len(co), len(tat), len(thang), len(thua), len(mo)))
                                     if tat else 'Không chiến lược nào có lệnh') + '.',
                     'Trong tệp: kết luận, bảng 36 chiến lược, nguyên nhân thắng / thua, chi tiết từng lệnh, tổng hợp quy luật.', GHI_CHU])
    return duong_dan, chu, 'chien_luoc_ngay_%s.pdf' % _ngay(lq['tu'], '%Y%m%d')


GIO_NGAY = 7                        # gio gui bao cao ngay hom truoc (doi duoc: data\bao_cao_pdf.json "gio_ngay")


def moi_ngay(goc=None, gui_tep=None, bay_gio=None, _nen=None):
    """Goi moi vong lap cua bot: tu `gio_ngay` tro di, ngay nao chua gui thi gui 1 lan bao cao ve ngay hom truoc. -> 'da_gui' / ly do."""
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    d = doc_tt(goc)
    if not d.get('bat_ngay', True):
        return 'tat'
    hom_nay = _ngay(bay_gio, '%Y%m%d')
    if d.get('ngay') == hom_nay:
        return 'da_gui_hom_nay'
    if time.localtime(bay_gio / 1000).tm_hour < int(d.get('gio_ngay', GIO_NGAY)):
        return 'chua_toi_gio'
    d['ngay'] = hom_nay
    _ghi_tt(d, goc)
    p, chu, ten = tao_pdf_ngay(goc, os.path.join(goc, 'reports', 'bao_cao_ngay.pdf'), bay_gio, _nen=_nen)
    if not p:
        return 'chua_co_ket_qua'
    gui_tep(p, ten, chu, False)
    return 'da_gui'


# ---------- gui 30 phut ----------
TRE_TOI_DA = 10                     # phut; may tat / mat mang lau hon -> bo luot, khong gui bu


def _tt_file(goc):
    return os.path.join(goc, 'data', 'bao_cao_pdf.json')


def doc_tt(goc=None):
    import json
    try:
        with open(_tt_file(goc or GOC), encoding='utf-8') as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return dict(dict(bat=True, luot=''), **d)


def _ghi_tt(d, goc):
    import json
    p = _tt_file(goc)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tam', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.replace(p + '.tam', p)


def lap(goc=None, bay_gio=None, chi_so='tin_hieu', duong_dan=None, _quet=None):
    """Do tin hieu 30 phut qua + lap PDF. chi_so: 'tin_hieu' (tong quan + chien luoc co tin hieu), 'tat_ca', hoac list so.
    -> (duong dan PDF hoac None, chu kem theo, ten file)."""
    from lavita.tin import lavita_tin_hieu_moi as TM
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    th = (_quet or TM.quet_luot)(goc, bay_gio)
    co = TM.co_tin_hieu(th)
    ds = co if chi_so == 'tin_hieu' else (None if chi_so == 'tat_ca' else list(chi_so))
    p = tao_pdf(goc, duong_dan, bay_gio, ds, th)
    if not p:
        return None, 'Chưa có kết quả chiến lược (máy đo sáng Chủ nhật).', ''
    from lavita.tin import lavita_mau as M                         # nhom D: chu kem tep theo mau chung
    kl = ('%d chiến lược có tín hiệu 30 phút qua: %s' % (len(co), ', '.join(map(str, co)))) if co else 'Không chiến lược nào có tín hiệu 30 phút qua'
    them = ['Trong tệp: trang tổng quan' + (' + trang riêng từng chiến lược' if chi_so == 'tat_ca' else
                                            (' + trang chiến lược ' + ', '.join(map(str, ds)) if ds else ''))]
    if th['loi']:
        them.append('Lỗi dò: ' + '; '.join(th['loi']))
    chu = '\n'.join(['BÁO CÁO CHIẾN LƯỢC BTC – %s' % _ngay(bay_gio, '%H:%M %d/%m'), 'KẾT LUẬN: ' + kl + '.'] + them +
                     ['Số liệu %s · %s' % (_ngay(bay_gio, '%H:%M'), GHI_CHU)])
    return p, chu, 'chien_luoc_%s.pdf' % _ngay(bay_gio, '%Y%m%d_%H%M')


def moi_vong(goc=None, gui_tep=None, bay_gio=None, _quet=None):
    """Goi moi vong lap cua bot. Moc :00 / :30 (tre <= TRE_TOI_DA phut, chua gui luot nay) -> lap PDF va gui (gio yen lang: gui khong chuong).
    gui_tep(duong_dan, ten, chu, im_lang). -> 'da_gui' / ly do khong gui."""
    from lavita.tin import lavita_ban_tin_30 as B30
    goc = goc or GOC
    bay_gio = bay_gio or int(time.time() * 1000)
    d = doc_tt(goc)
    if not d.get('bat'):
        return 'tat'
    k, tre = B30.luot(bay_gio)
    if d.get('luot') == k:
        return 'da_gui_luot_nay'
    if tre > TRE_TOI_DA:
        return 'qua_tre'
    d['luot'] = k
    _ghi_tt(d, goc)                                     # ghi truoc: loi giua chung khong lam gui lap lai ca luot
    from lavita.tin import lavita_tin_hieu_moi as TM
    if not TM.co_tin_hieu((_quet or TM.quet_luot)(goc, bay_gio)):
        return 'khong_co_tin_hieu'                      # A2 (19/12/2026): khong chien luoc nao co tin hieu -> chi ban tin chu, khong gui PDF
    p, chu, ten = lap(goc, bay_gio, duong_dan=os.path.join(goc, 'reports', 'bao_cao_chien_luoc.pdf'), _quet=_quet)
    if not p:
        return 'chua_co_ket_qua'
    try:
        import lavita_canh_bao_tm as CB
        im = bool(CB.trong_yen_lang(CB.doc(goc)['cau_hinh']['yen_lang'], bay_gio))
    except Exception:                                    # noqa: BLE001
        im = False
    gui_tep(p, ten, chu, im)
    return 'da_gui'


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    t0 = time.time()
    p, chu, _ = lap(duong_dan=sys.argv[1] if len(sys.argv) > 1 else None, chi_so='tat_ca' if '--tatca' in sys.argv else 'tin_hieu')
    print(p, chu, '(%.0fs)' % (time.time() - t0))
