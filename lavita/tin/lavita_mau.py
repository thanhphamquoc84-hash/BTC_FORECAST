# -*- coding: utf-8 -*-
r"""LAVITA - MAU TRINH BAY CHUNG (chot 19/12/2026) cho moi tin Telegram va moi bao cao PDF.
Tin chu:  dong 1 TIEU DE IN HOA – hh:mm dd/mm · dong 2 "KẾT LUẬN: ..." · cac muc "1) TEN MUC" · gach dau dong "•" · dong cuoi "Số liệu hh:mm · <MIEN_TRU>".
PDF:      tieu de + lap luc + gio so lieu · o KET LUAN dau trang 1 · muc danh so ngan bang gach ke · xanh la = thang / co loi, do = thua / bat loi,
          xanh duong = tieu de / dang mo · chan trang MIEN_TRU + so trang.
"""
import re
import time

MIEN_TRU = 'Số liệu tham khảo, không phải khuyến nghị đầu tư.'
MAU = dict(chu='#1f2328', mo='#5b6370', xanh='#1a7f37', do='#cf222e', nen='#f3f4f6', vien='#d0d7de', nhan='#0b5cad')


def gio(ms=None, kieu='%H:%M %d/%m'):
    return time.strftime(kieu, time.localtime((ms if ms is not None else time.time() * 1000) / 1000))


def pt(v, so=2):
    """Phan tram co dau, dau phay thap phan, dau tru that: +1,25% / −0,40%."""
    if v is None:
        return '–'
    return ('%+.*f%%' % (so, v * 100)).replace('.', ',').replace('-', '−')


def gia(v):
    """Gia: dau cham hang nghin (46.935); duoi 100 giu 2-4 so le."""
    if v is None:
        return '–'
    if abs(v) >= 100:
        return '{:,.0f}'.format(v).replace(',', '.')
    return ('%.4g' % v).replace('.', ',')


def tin(tieu_de, ket_luan, muc, luc=None, luc_so_lieu=None, ghi=None, mien_tru=True):
    """Lap 1 tin chu theo mau.
    muc: list (ten_muc, [dong ...]) - dong khong bat dau bang khoang trang -> them '   • '. ghi: dong giai thich ngay tren dong cuoi.
    mien_tru=False: tin he thong (khong noi ve gia) -> dong cuoi chi con gio kiem tra. -> str."""
    ra = ['%s – %s' % (tieu_de.upper(), gio(luc)), 'KẾT LUẬN: ' + ket_luan.rstrip('.') + '.']
    for i, (ten, dong) in enumerate(muc, 1):
        ra += ['', '%d) %s' % (i, ten.upper())]
        ra += [d if d.startswith(' ') else '   • ' + d.lstrip('•– ') for d in dong]
    ra.append('')
    if ghi:
        ra += ghi if isinstance(ghi, list) else [ghi]
    cuoi = ('Số liệu %s' % gio(luc_so_lieu, '%H:%M')) if luc_so_lieu else ''
    ra.append(' · '.join(x for x in (cuoi, MIEN_TRU if mien_tru else '') if x) or ('Kiểm tra lúc %s' % gio(luc, '%H:%M')))
    return '\n'.join(ra)


def _la_muc(d):
    d0 = d.split('(')[0].strip()
    return bool(d0) and not d.startswith((' ', '•', '–', '↳', '▶')) and d0 == d0.upper() and any(c.isalpha() for c in d0) and not any(c in d0 for c in '▲▼▬')


def chuan_hoa(text, luc=None, luc_so_lieu=None, ket_luan=None, nhan=''):
    """B5 (19/12/2026): dua 1 tin chu cu ve mau chung ma khong viet lai noi dung:
    tieu de IN HOA – hh:mm dd/mm · KET LUAN (mac dinh = dong • dau tien) · muc in hoa -> "n) MUC" · gach dau dong thut 3 · bo cau mien tru cu -> "So lieu hh:mm · MIEN_TRU"."""
    dong = text.split('\n')
    td = re.sub(r'\s+–\s+(thứ|chủ nhật|Thứ|Chủ nhật).*$', '', dong[0]).upper()
    than = [d for d in dong[1:] if 'khuyến nghị đầu tư' not in d]
    while than and not than[-1].strip():
        than.pop()
    bl = [d.lstrip('• ').strip() for d in than if d.startswith('•')]
    kl = ket_luan or '; '.join([x.rstrip('.') for x in bl[:1]] + [b[:1].lower() + b[1:].rstrip('.') for b in bl[1:] if b.startswith('Xu hướng BTC')][:1])
    ra, n = ['%s%s – %s' % (td, (' (%s)' % nhan.upper()) if nhan else '', gio(luc)), 'KẾT LUẬN: ' + kl.rstrip('.') + '.'], 0
    for d in than:
        if _la_muc(d):
            n += 1
            ra.append('%d) %s' % (n, d))
        elif d.startswith(('•', '  ', '↳', '▶')):
            ra.append('   ' + d)
        else:
            ra.append(d)
    while len(ra) > 2 and not ra[2].strip() and len(ra) > 3 and not ra[3].strip():
        del ra[2]
    if len(ra) > 2 and ra[2].strip():
        ra.insert(2, '')
    return '\n'.join(ra + ['%s%s' % (('Số liệu %s · ' % gio(luc_so_lieu, '%H:%M')) if luc_so_lieu else '', MIEN_TRU)])


# ====================== ANH (nhom C, 19/12/2026) ======================
def anh_khung(fig, tieu_de, ket_luan, luc_so_lieu=None, ghi=''):
    """Dat mau chung len 1 hinh matplotlib: TIEU DE IN HOA – hh:mm dd/mm (dam, trai) · dong KET LUAN ngay duoi (tu xuong dong)
    · chan hinh "ghi · Số liệu hh:mm · MIEN_TRU". Goi TRUOC tight_layout; tra ve rect de truyen cho fig.tight_layout(rect=...)."""
    import textwrap
    w, h = fig.get_size_inches()
    kl = textwrap.wrap('KẾT LUẬN: ' + ket_luan.rstrip('.') + '.', max(40, int(w * 13)))[:3]
    o = 0.30 / h                                                         # 1 dong ~ 0.30 inch
    fig.text(0.01, 1 - 0.12 / h, '%s – %s' % (tieu_de.upper(), gio(luc_so_lieu)), ha='left', va='top', fontsize=12.5, fontweight='bold', color=MAU['nhan'])
    fig.text(0.01, 1 - 0.12 / h - o, '\n'.join(kl), ha='left', va='top', fontsize=9.5, color=MAU['chu'], linespacing=1.35)
    cuoi = ' · '.join(x for x in (ghi, ('Số liệu %s' % gio(luc_so_lieu, '%H:%M')) if luc_so_lieu else '', MIEN_TRU) if x)
    fig.text(0.99, 0.008, cuoi, ha='right', va='bottom', fontsize=7, color=MAU['mo'])
    return (0, 0.035 + 0.05 / h, 1, 1 - (0.12 + 0.30 + 0.21 * len(kl) + 0.08) / h)


def chu_thich(tieu_de, ket_luan, cach_doc, chi_tiet='', luc_so_lieu=None, them=None):
    """Chu thich Telegram cua 1 anh: TIEU DE – gio · KET LUAN · (them) · Cách đọc · Chi tiết · dong cuoi chuan. Gioi han caption 1024 ky tu."""
    ra = ['%s – %s' % (tieu_de.upper(), gio(luc_so_lieu)), 'KẾT LUẬN: ' + ket_luan.rstrip('.') + '.']
    ra += list(them or [])
    ra.append('Cách đọc: ' + cach_doc.rstrip('.') + '.')
    if chi_tiet:
        ra.append('Chi tiết: ' + chi_tiet)
    ra.append('%s%s' % (('Số liệu %s · ' % gio(luc_so_lieu, '%H:%M')) if luc_so_lieu else '', MIEN_TRU))
    s = '\n'.join(ra)
    return s if len(s) <= 1024 else s[:1000].rsplit('\n', 1)[0] + '\n' + ra[-1]


def nhan_phai(ax, ds, x, dinh_dang=None, khoang=0.04):
    """Ghi gia tri o mep phai cua tung duong (ngoai khung ve), tu gian nhan sat nhau va noi bang vach mo.
    ds: [(y, ten_ngan, mau)]; x: toa do x cua diem cuoi duong."""
    dinh_dang = dinh_dang or gia
    lo, hi = ax.get_ylim()
    d = (hi - lo) * khoang
    ds = sorted((v for v in ds if v[0] is not None and lo <= v[0] <= hi), key=lambda v: v[0])
    yy = []
    for y, _, _ in ds:
        yy.append(max(y, yy[-1] + d) if yy else y)
    tran = yy[-1] - (hi - d / 2) if yy else 0
    if tran > 0:                                                         # day ca cot xuong neu vuot dinh khung
        yy = [y - tran for y in yy]
        for i in range(len(yy) - 2, -1, -1):
            yy[i] = min(yy[i], yy[i + 1] - d)
    for (y, ten, mau), y2 in zip(ds, yy):
        lech = abs(y2 - y) >= d * 0.05
        dy = (y2 - y) / (hi - lo) * ax.bbox.height * 72 / ax.figure.dpi
        ax.annotate('%s %s' % (dinh_dang(y), ten), xy=(x, y), xytext=(10, dy if lech else 0), textcoords='offset points', ha='left', va='center',
                    fontsize=7.5, color=mau, annotation_clip=False,
                    arrowprops=dict(arrowstyle='-', color=mau, lw=0.5, alpha=0.6) if lech else None)


def diem_gia(ax, x, ds, ben='trai'):
    """Cham diem + gia tai 1 moc thoi gian (vd 1 ngay toi). ds: [(y, mau)]."""
    for y, mau in ds:
        if y is None:
            continue
        ax.scatter([x], [y], s=14, color=mau, zorder=4)
        ax.annotate(gia(y), xy=(x, y), xytext=(-4 if ben == 'trai' else 4, 0), textcoords='offset points', ha='right' if ben == 'trai' else 'left',
                    va='center', fontsize=7, color=mau, bbox=dict(facecolor='white', edgecolor='none', alpha=0.75, pad=0.4))
