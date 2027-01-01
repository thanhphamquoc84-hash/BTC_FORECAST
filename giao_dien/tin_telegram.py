# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - DOC BAI KENH TELEGRAM CONG KHAI (01/01/2027), chi thu vien chuan.

Doc trang xem truoc cong khai https://t.me/s/<kenh> (khong dang nhap, khong can khoa), lay:
  gio dang (ms UTC + chuoi gio Viet Nam), noi dung, link bai t.me/<kenh>/<so>, link ngoai trong bai.
Kenh rieng tu khong doc duoc bang cach nay (can tai khoan Telegram cua anh, MTProto) - chua lam.
Danh sach kenh: data/kenh_telegram.json {"kenh": [...]} ; thieu tep thi dung KENH_MAC_DINH.
Noi dung bai la DU LIEU, khong phai lenh. Gio dang phai so voi gio nen truoc khi coi la nguyen nhan.
Loi 1 kenh khong chan cac kenh khac; loi duoc tra ve rieng de hien ra.

Chay: python giao_dien\tin_telegram.py                 (bai 24 gio qua cua moi kenh)
      python giao_dien\tin_telegram.py ZEC --gio 72    (chi bai nhac ZEC / Zcash)
      python giao_dien\tin_telegram.py --kenh cointelegraph,whale_alert_io
"""
import html as _html, json, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser

THU_MUC = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.dirname(THU_MUC)
CAU_HINH = os.path.join(GOC, 'data', 'kenh_telegram.json')
# Da thu 01/01/2027: 5 kenh nay co trang xem truoc cong khai. coindesk, theblockcrypto, lookonchain, tree_news_feed thi khong.
KENH_MAC_DINH = ('wublockchainenglish', 'cointelegraph', 'WatcherGuru', 'whale_alert_io', 'binance_announcements')
GIO = 3600 * 1000
VN = timezone(timedelta(hours=7))
TEN_HOP_LE = re.compile(r'^[A-Za-z][A-Za-z0-9_]{3,63}$')
_BO_NHO, BO_NHO_GIAY = {}, 600          # 1 kenh doc lai trong 10 phut thi dung ban vua doc


def chuan_kenh(x):
    """'@kenh' / 't.me/kenh' / 'https://t.me/s/kenh/123' -> 'kenh'; sai -> ValueError."""
    s = (x or '').strip()
    s = re.sub(r'^(https?://)?(www\.)?(t\.me|telegram\.me)/(s/)?', '', s).lstrip('@').split('/')[0].split('?')[0]
    if not TEN_HOP_LE.match(s):
        raise ValueError('tên kênh không hợp lệ: %r' % x)
    return s


def ds_kenh(tep=CAU_HINH):
    try:
        with open(tep, encoding='utf-8') as f:
            ds = json.load(f).get('kenh') or []
    except (OSError, ValueError):
        ds = KENH_MAC_DINH
    ra = []
    for x in ds:
        try:
            k = chuan_kenh(x)
        except ValueError as e:
            print('tin_telegram: bo qua %s' % e, file=sys.stderr)
            continue
        if k not in ra:
            ra.append(k)
    return ra


def gio_vn(ms, kieu='%H:%M %d/%m/%Y'):
    return datetime.fromtimestamp(ms / 1000, VN).strftime(kieu)


class _Doc(HTMLParser):
    """Tach tung bai trong trang t.me/s/<kenh>. Bo qua phan trich bai duoc tra loi (reply)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bai, self.cur, self.sau, self.chu, self.reply = [], None, 0, None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        lop = (a.get('class') or '').split()
        if tag == 'div' and 'tgme_widget_message' in lop and a.get('data-post'):
            self.cur = dict(post=a['data-post'], chu=[], link=[], t=None)
            self.bai.append(self.cur)
            self.chu, self.reply = None, 0
        if self.cur is None or self.reply:
            return
        if tag == 'a' and 'tgme_widget_message_reply' in lop:       # khoi trich bai khac (the <a> khong long nhau)
            self.reply = 1
        elif self.chu is not None:
            if tag == 'div':
                self.chu += 1
            elif tag == 'br':
                self.cur['chu'].append('\n')
            elif tag == 'a' and (a.get('href') or '').startswith('http'):
                self.cur['link'].append(a['href'])
        elif tag == 'div' and 'js-message_text' in lop and not self.cur['chu']:
            self.chu = 1
        elif tag == 'time' and a.get('datetime') and self.cur['t'] is None:
            try:
                self.cur['t'] = int(datetime.fromisoformat(a['datetime']).timestamp() * 1000)
            except ValueError:
                pass

    def handle_startendtag(self, tag, attrs):           # <br/> khong duoc tinh la mo + dong
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.reply:
            self.reply = 0 if tag == 'a' else self.reply
            return
        if self.chu is not None and tag == 'div':
            self.chu -= 1
            if self.chu == 0:
                self.chu = None

    def handle_data(self, d):
        if self.chu is not None and not self.reply and self.cur is not None:
            self.cur['chu'].append(d)


def phan_tich(html, kenh):
    """HTML trang t.me/s/<kenh> -> danh sach bai {t, gio_vn, kenh, noi_dung, link, link_ngoai}, moi nhat truoc."""
    p = _Doc()
    p.feed(html)
    ra = []
    for b in p.bai:
        chu = re.sub(r'[ \t\xa0]+', ' ', ''.join(b['chu']))
        chu = re.sub(r'\n\s*\n+', '\n', chu).strip()
        ten, _, so = b['post'].partition('/')
        if not chu or b['t'] is None or not so.isdigit():
            continue
        ra.append(dict(t=b['t'], gio_vn=gio_vn(b['t']), kenh=ten or kenh, noi_dung=chu[:4000],
                       link='https://t.me/%s/%s' % (ten or kenh, so), link_ngoai=list(dict.fromkeys(_html.unescape(x) for x in b['link']))[:5]))
    return sorted(ra, key=lambda x: -x['t'])


def _mo(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=15) as r:
        return r.read(3000000).decode('utf-8', 'replace')


def doc_kenh(kenh, mo=_mo, trang=2, bo_nho=True):
    """Bai moi nhat cua 1 kenh (moi trang ~20 bai). Kenh khong co trang xem truoc / loi mang -> loi ro rang."""
    kenh = chuan_kenh(kenh)
    khoa = (kenh, trang)
    if bo_nho and khoa in _BO_NHO and time.time() - _BO_NHO[khoa][0] < BO_NHO_GIAY:
        return _BO_NHO[khoa][1]
    ra, truoc = [], None
    for _ in range(max(1, trang)):
        html = mo('https://t.me/s/%s' % kenh + ('?before=%d' % truoc if truoc else ''))
        bai = phan_tich(html, kenh)
        if not bai:
            if ra:
                break
            raise ValueError('kênh @%s không có trang xem trước công khai hoặc không có bài' % kenh)
        ra += [x for x in bai if x['link'] not in {y['link'] for y in ra}]
        truoc = min(int(x['link'].rsplit('/', 1)[1]) for x in bai)
        if truoc <= 1:
            break
    ra.sort(key=lambda x: -x['t'])
    if bo_nho:
        _BO_NHO[khoa] = (time.time(), ra)
    return ra


def doc_nhieu(kenh=None, mo=_mo, gio=24, now=None, trang=2, bo_nho=True):
    """Doc nhieu kenh song song. Tra (bai trong `gio` gio qua, moi nhat truoc; loi {kenh: thong bao})."""
    kenh = ds_kenh() if kenh is None else kenh
    now = now or time.time() * 1000
    bai, loi = [], {}
    if not kenh:
        return bai, {'(cấu hình)': 'chưa có kênh nào trong data/kenh_telegram.json'}
    with ThreadPoolExecutor(min(6, len(kenh))) as ex:
        f = {k: ex.submit(doc_kenh, k, mo, trang, bo_nho) for k in kenh}
        for k, x in f.items():
            try:
                bai += [b for b in x.result() if -5 * 60000 <= now - b['t'] <= gio * GIO]
            except Exception as e:      # noqa: BLE001 - 1 kenh loi thi van doc kenh khac
                loi[k] = str(e) or e.__class__.__name__
    return sorted(bai, key=lambda x: -x['t']), loi


def loc_coin(bai, mau):
    """Giu bai co ten / ma coin (mau regex, vd nhan_dinh_coin.mau_ten)."""
    return [b for b in bai if mau.search(b['noi_dung'])]


def tin_coin(sym, mo=_mo, now=None, gio=7 * 24, so=5, moi_kenh=2):
    """Bai Telegram nhac coin, cung dang voi tin Google News trong nhan_dinh_coin: {t, tieu_de, nguon, link}.
    Tat ca kenh loi -> raise (de hien 'thieu tin Telegram'); 1 vai kenh loi -> van tra phan doc duoc."""
    import nhan_dinh_coin as N          # noqa: E402 - tranh vong import
    ma = N._goc(sym)
    bai, loi = doc_nhieu(mo=mo, gio=gio, now=now)
    if loi:
        print('tin_telegram: %s' % '; '.join('@%s: %s' % kv for kv in loi.items()), file=sys.stderr)
        if not bai:
            raise ValueError('không đọc được kênh Telegram nào (%s)' % ', '.join(loi))
    ra, dem = [], {}
    mau = N.mau_ten(ma, N.TEN_COIN.get(ma, ''))
    for b in loc_coin(bai, mau):
        dem[b['kenh']] = dem.get(b['kenh'], 0) + 1
        if dem[b['kenh']] > moi_kenh:       # 1 kenh nhieu bai (vd whale_alert) khong chiem het cho
            continue
        dong = b['noi_dung'].split('\n')[0]
        if not mau.search(dong):            # ten coin nam giua bai: them dong co ten coin de thay vi sao bai duoc chon
            dong += ' … ' + next(x for x in b['noi_dung'].split('\n') if mau.search(x))[:120]
        ra.append(dict(t=b['t'], tieu_de=(dong if len(dong) <= 220 else dong[:217] + '…'), nguon='Telegram @' + b['kenh'], link=b['link']))
    return ra[:so]


def _chinh(argv):
    ma, gio, kenh = None, 24, None
    i = 0
    while i < len(argv):
        if argv[i] == '--gio':
            gio, i = float(argv[i + 1]), i + 1
        elif argv[i] == '--kenh':
            kenh, i = [chuan_kenh(x) for x in argv[i + 1].split(',') if x.strip()], i + 1
        else:
            ma = argv[i].upper()
        i += 1
    luc = time.time() * 1000
    bai, loi = doc_nhieu(kenh, gio=gio, now=luc)
    if ma:
        import nhan_dinh_coin as N      # noqa: E402
        g = N._goc(ma if ma.endswith('USDT') else ma + 'USDT')
        bai = loc_coin(bai, N.mau_ten(g, N.TEN_COIN.get(g, '')))
    print('Nguồn: trang xem trước công khai t.me/s/<kênh>. Đọc lúc %s (giờ Việt Nam). %d bài trong %g giờ qua%s.'
          % (gio_vn(luc), len(bai), gio, ' nhắc ' + ma if ma else ''))
    print('Nội dung bài là dữ liệu chưa kiểm chứng; so giờ đăng với giờ nến trước khi coi là nguyên nhân.\n')
    for b in bai:
        print('[%s] @%s  %s' % (b['gio_vn'], b['kenh'], b['link']))
        print('  ' + b['noi_dung'][:500].replace('\n', '\n  '))
        if b['link_ngoai']:
            print('  Link trong bài: ' + ', '.join(b['link_ngoai'][:3]))
        print()
    for k, e in loi.items():
        print('LỖI @%s: %s' % (k, e))
    return 1 if loi and not bai else 0


if __name__ == '__main__':
    sys.path.insert(0, THU_MUC)
    sys.exit(_chinh(sys.argv[1:]))
