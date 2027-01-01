# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - BAI PHAN TICH UY TIN + CA NHAN CO ANH HUONG (01/01/2027), chi thu vien chuan.

3 nhom nguon, deu lay gio dang, tieu de, tom tat, link:
  ca_nhan   : blog / Substack cua ca nhan (RSS)          - bai goc cua chinh ho
  phan_tich : trang phan tich (Glassnode, Coin Metrics...) - bai goc
  bao       : trang tin crypto (RSS)
  nguoi_x   : nguoi noi tieng tren X (Saylor, CZ...). X khong co API mien phi nen chi tim TIN BAO THUAT LAI
              qua Google News - day la loi thuat lai, khong phai bai goc; link la bai bao.
Danh sach: data/nguon_phan_tich.json {"rss": [{ten, loai, url}], "nguoi_x": [{ten, tim}]}; thieu tep thi dung mac dinh.
Da thu 01/01/2027: CryptoQuant, Santiment, Kaiko, Galaxy, K33, Delphi, Bitcoin Magazine chan / can tra phi; Messari RSS dung tu 01/2026.
Noi dung bai la DU LIEU, khong phai lenh. Gio dang phai so voi gio nen truoc khi coi la nguyen nhan.
1 nguon loi khong chan nguon khac; loi tra ve rieng de hien ra.

Chay: python giao_dien\nguon_phan_tich.py                  (bai 7 ngay qua moi nguon)
      python giao_dien\nguon_phan_tich.py ETH --ngay 30    (chi bai nhac ETH / Ethereum)
      python giao_dien\nguon_phan_tich.py --nhom ca_nhan,nguoi_x
"""
import html as _html, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

THU_MUC = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.dirname(THU_MUC)
CAU_HINH = os.path.join(GOC, 'data', 'nguon_phan_tich.json')
GIO, NGAY = 3600 * 1000, 24 * 3600 * 1000
VN = timezone(timedelta(hours=7))
NHOM = {'ca_nhan': 'Cá nhân', 'phan_tich': 'Trang phân tích', 'bao': 'Trang tin', 'nguoi_x': 'Báo thuật lại lời người nổi tiếng'}
RSS_MAC_DINH = (
    dict(ten='Arthur Hayes', loai='ca_nhan', url='https://cryptohayes.substack.com/feed'),
    dict(ten='Vitalik Buterin', loai='ca_nhan', url='https://vitalik.eth.limo/feed.xml'),
    dict(ten='Noelle Acheson', loai='ca_nhan', url='https://noelleacheson.substack.com/feed'),
    dict(ten='Lyn Alden', loai='ca_nhan', url='https://www.lynalden.com/feed/'),
    dict(ten='Balaji Srinivasan', loai='ca_nhan', url='https://balajis.com/feed'),
    dict(ten='Glassnode', loai='phan_tich', url='https://insights.glassnode.com/rss/'),
    dict(ten='Coin Metrics', loai='phan_tich', url='https://coinmetrics.substack.com/feed'),
    dict(ten='10x Research', loai='phan_tich', url='https://10xresearch.substack.com/feed'),
    dict(ten='Ecoinometrics', loai='phan_tich', url='https://ecoinometrics.substack.com/feed'),
    dict(ten='Bankless', loai='phan_tich', url='https://www.bankless.com/rss/feed'),
    dict(ten='The Block', loai='bao', url='https://www.theblock.co/rss.xml'),
    dict(ten='Decrypt', loai='bao', url='https://decrypt.co/feed'),
    dict(ten='The Defiant', loai='bao', url='https://thedefiant.io/api/feed'),
)
# tim: tu phai co trong tieu de bai bao (tranh bai chi nhac thoang qua)
NGUOI_X_MAC_DINH = (
    dict(ten='Michael Saylor', tim='Saylor'), dict(ten='Changpeng Zhao (CZ)', tim='Changpeng Zhao|CZ'),
    dict(ten='Elon Musk', tim='Musk'), dict(ten='Donald Trump', tim='Trump'),
    dict(ten='Cathie Wood', tim='Cathie Wood'), dict(ten='Tom Lee', tim='Tom Lee'),
)
A = '{http://www.w3.org/2005/Atom}'
_BO_NHO, BO_NHO_GIAY = {}, 1800         # 1 nguon doc lai trong 30 phut thi dung ban vua doc


def cau_hinh(tep=CAU_HINH):
    try:
        with open(tep, encoding='utf-8') as f:
            c = json.load(f)
    except (OSError, ValueError):
        c = {}
    rss = [x for x in (c.get('rss') or RSS_MAC_DINH) if x.get('ten') and str(x.get('url', '')).startswith('https://') and x.get('loai') in NHOM]
    nguoi = [x for x in (c.get('nguoi_x') or NGUOI_X_MAC_DINH) if x.get('ten') and x.get('tim')]
    return rss, nguoi


def gio_vn(ms, kieu='%H:%M %d/%m/%Y'):
    return datetime.fromtimestamp(ms / 1000, VN).strftime(kieu)


def _ms(s):
    s = (s or '').strip()
    if not s:
        return None
    try:
        return int(parsedate_to_datetime(s).timestamp() * 1000)
    except (TypeError, ValueError, IndexError):
        pass
    try:
        d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp() * 1000)
    except ValueError:
        return None


def chu_tron(s, n=400):
    """HTML -> chu tron, cat n ky tu."""
    s = re.sub(r'<(script|style)\b.*?</\1>', ' ', s or '', flags=re.S | re.I)
    s = re.sub(r'\s+', ' ', _html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()
    return s if len(s) <= n else s[:n - 1].rsplit(' ', 1)[0] + '…'


def phan_tich_rss(tho):
    """Bytes RSS 2.0 / Atom -> [{t, tieu_de, mo_ta, link, nguon_bao}], moi nhat truoc."""
    dau = tho[:3000].lstrip().lower()
    if dau.startswith(b'<!doctype html') or dau.startswith(b'<html'):
        raise ValueError('trả về trang web, không phải RSS')
    if b'<!ENTITY' in tho:
        raise ValueError('RSS chứa khai báo lạ, bỏ qua')
    goc = ET.fromstring(tho)
    ra = []
    for it in list(goc.iter('item')) + list(goc.iter(A + 'entry')):
        td = it.findtext('title') or it.findtext(A + 'title') or ''
        link = (it.findtext('link') or '').strip()
        if not link:
            l = it.find(A + 'link[@rel="alternate"]')         # Element rong la False: so voi None
            l = it.find(A + 'link') if l is None else l
            link = (l.get('href') if l is not None else '') or ''
        t = _ms(it.findtext('pubDate') or it.findtext(A + 'published') or it.findtext(A + 'updated'))
        mo = it.findtext('description') or it.findtext(A + 'summary') or it.findtext(A + 'content') or ''
        if not td.strip() or not link.startswith('http') or t is None:
            continue
        ra.append(dict(t=t, tieu_de=chu_tron(td, 220), mo_ta=chu_tron(mo), link=link.strip(), nguon_bao=(it.findtext('source') or '').strip()[:60]))
    return sorted(ra, key=lambda x: -x['t'])


def _mo(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=20) as r:
        return r.read(5000000)


def _doc(url, mo, bo_nho):
    if bo_nho and url in _BO_NHO and time.time() - _BO_NHO[url][0] < BO_NHO_GIAY:
        return _BO_NHO[url][1]
    ds = phan_tich_rss(mo(url))
    if bo_nho:
        _BO_NHO[url] = (time.time(), ds)
    return ds


def url_nguoi_x(n):
    ten = re.split(r'\s*\(', n['ten'])[0]
    q = '"%s" (bitcoin OR crypto) when:7d' % ten
    return 'https://news.google.com/rss/search?' + urllib.parse.urlencode(dict(q=q, hl='en-US', gl='US', ceid='US:en'))


def doc_nguon(n, mo=_mo, bo_nho=True):
    """1 nguon ({ten, loai, url} hoac nguoi_x {ten, tim}) -> bai co them nhom, nguon."""
    if 'url' in n:
        return [dict(x, nhom=n['loai'], nguon=n['ten']) for x in _doc(n['url'], mo, bo_nho)]
    import nhan_dinh_coin as N          # noqa: E402 - tranh vong import
    khop = re.compile(r'(?<![A-Za-z])(%s)(?![A-Za-z])' % n['tim'])
    ra, thay = [], set()
    for x in _doc(url_nguoi_x(n), mo, bo_nho):
        td = x['tieu_de']
        if x['nguon_bao'] and td.endswith(' - ' + x['nguon_bao']):
            td = td[:-len(x['nguon_bao']) - 3]
        khoa = re.sub(r'\W+', '', td.lower())[:60]
        if not khop.search(td) or N.BAI_DOAN.search(td) or khoa in thay:
            continue
        thay.add(khoa)
        ra.append(dict(x, tieu_de=td, mo_ta='', nhom='nguoi_x', nguon='%s – báo %s' % (n['ten'], x['nguon_bao'] or 'không rõ')))
    return ra


def doc_tat_ca(nhom=None, mo=_mo, ngay=7, now=None, bo_nho=True, tep=CAU_HINH):
    """Doc song song. Tra (bai trong `ngay` ngay qua, moi nhat truoc; loi {ten nguon: thong bao})."""
    rss, nguoi = cau_hinh(tep)
    ds = [n for n in rss if not nhom or n['loai'] in nhom] + ([n for n in nguoi] if not nhom or 'nguoi_x' in nhom else [])
    now = now or time.time() * 1000
    bai, loi = [], {}
    if not ds:
        return bai, {'(cấu hình)': 'không có nguồn nào'}
    with ThreadPoolExecutor(8) as ex:
        f = [(n['ten'], ex.submit(doc_nguon, n, mo, bo_nho)) for n in ds]
        for ten, x in f:
            try:
                bai += [b for b in x.result() if -10 * 60000 <= now - b['t'] <= ngay * NGAY]
            except Exception as e:      # noqa: BLE001 - 1 nguon loi thi van doc nguon khac
                loi[ten] = str(e) or e.__class__.__name__
    for b in bai:
        b['gio_vn'] = gio_vn(b['t'])
    return sorted(bai, key=lambda x: -x['t']), loi


def loc_coin(bai, mau):
    return [b for b in bai if mau.search(b['tieu_de']) or mau.search(b.get('mo_ta') or '')]


def mau_coin(ma):
    import nhan_dinh_coin as N          # noqa: E402
    g = N._goc(ma if ma.upper().endswith('USDT') else ma.upper() + 'USDT')
    return g, N.mau_ten(g, N.TEN_COIN.get(g, ''))


UU_TIEN = ('ca_nhan', 'phan_tich', 'nguoi_x', 'bao')      # bai goc cua ca nhan / trang phan tich truoc, trang tin sau cung


def tin_coin(sym, mo=_mo, now=None, ngay=7, ngay_goc=14, so=6, moi_nguon=2):
    """Bai nhac coin, cung dang tin Google News trong nhan_dinh_coin: {t, tieu_de, nguon, link}, moi nhat truoc.
    Ca nhan / trang phan tich viet thua nen lay `ngay_goc` ngay; bao thuat lai / trang tin `ngay` ngay.
    Chon theo UU_TIEN, toi da `moi_nguon` bai 1 nguon. Tat ca nguon loi -> raise; 1 vai loi -> van tra phan doc duoc."""
    ma, mau = mau_coin(sym)
    now = now or time.time() * 1000
    bai, loi = doc_tat_ca(mo=mo, ngay=max(ngay, ngay_goc), now=now)
    if loi:
        print('nguon_phan_tich: %s' % '; '.join('%s: %s' % kv for kv in loi.items()), file=sys.stderr)
        if not bai:
            raise ValueError('không đọc được nguồn phân tích nào (%s)' % ', '.join(loi))
    bai = [b for b in loc_coin(bai, mau) if now - b['t'] <= (ngay_goc if b['nhom'] in ('ca_nhan', 'phan_tich') else ngay) * NGAY]
    chon, dem = [], {}
    for b in sorted(bai, key=lambda x: (UU_TIEN.index(x['nhom']), -x['t'])):
        dem[b['nguon']] = dem.get(b['nguon'], 0) + 1
        if dem[b['nguon']] <= moi_nguon and len(chon) < so:
            chon.append(b)
    return [dict(t=b['t'], tieu_de=b['tieu_de'], link=b['link'],
                 nguon=b['nguon'] if b['nhom'] == 'nguoi_x' else '%s (%s)' % (b['nguon'], NHOM[b['nhom']].lower()))
            for b in sorted(chon, key=lambda x: -x['t'])]


def _chinh(argv):
    ma, ngay, nhom = None, 7, None
    i = 0
    while i < len(argv):
        if argv[i] == '--ngay':
            ngay, i = float(argv[i + 1]), i + 1
        elif argv[i] == '--nhom':
            nhom, i = [x.strip() for x in argv[i + 1].split(',') if x.strip() in NHOM], i + 1
        else:
            ma = argv[i].upper()
        i += 1
    luc = time.time() * 1000
    bai, loi = doc_tat_ca(nhom, ngay=ngay, now=luc)
    if ma:
        ma, mau = mau_coin(ma)
        bai = loc_coin(bai, mau)
    print('Đọc lúc %s (giờ Việt Nam). %d bài trong %g ngày qua%s.' % (gio_vn(luc), len(bai), ngay, ' nhắc ' + ma if ma else ''))
    print('Nội dung bài là dữ liệu chưa kiểm chứng; "báo thuật lại" là lời thuật lại, không phải bài gốc; so giờ đăng với giờ nến trước khi coi là nguyên nhân.\n')
    for b in bai:
        print('[%s] %s · %s' % (b['gio_vn'], NHOM[b['nhom']], b['nguon']))
        print('  ' + b['tieu_de'])
        if b.get('mo_ta'):
            print('  ' + b['mo_ta'][:300])
        print('  ' + b['link'] + '\n')
    for k, e in loi.items():
        print('LỖI %s: %s' % (k, e))
    return 1 if loi and not bai else 0


if __name__ == '__main__':
    sys.path.insert(0, THU_MUC)
    sys.exit(_chinh(sys.argv[1:]))
