# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - HO SO NGHIEN CUU TUNG COIN cho NotebookLM (30/12/2026).

Ghi 1 tep HO_SO_<COIN>.md vao thu muc Google Drive tren may (Google Drive for desktop tu tai len - khong can khoa API).
NotebookLM tu cap nhat nguon Google Docs / Sheets / Slides lay tu Drive, khong tu cap nhat tep .md. Muon tu dong hoan toan:
cai 1 lan docs/NOTEBOOKLM_apps_script.gs trong tai khoan Google cua anh Thanh (chep noi dung .md sang Google Docs cung ten).

Cau hinh: data/notebook_drive.json {"thu_muc": "G:\\My Drive\\BTC_FORECAST_NotebookLM"}. Khong co tep -> tinh nang tat.
Ghi chu rieng cua nguoi dung va moi thong tin tai khoan / vi the KHONG dua vao ho so.
Chay: python giao_dien\ho_so_coin.py ZEC | --tat_ca
"""
import json, os, re, sys, threading, time

import manh_hon_btc as M
import nhan_dinh_coin as N

CAU_HINH = os.path.join(N.GOC, 'data', 'notebook_drive.json')
SO_LAN, SO_NGAY = 30, 120
HUONG = {'tang': 'tăng', 'giam': 'giảm', 'lan': 'lẫn lộn'}
_KHOA = threading.Lock()

CAU_HOI = '''# Bộ câu hỏi nghiên cứu coin cho NotebookLM

Dùng cho sổ của từng coin. Thay [COIN] bằng tên coin. Nên thêm vào sổ: whitepaper, trang tài liệu chính thức, báo cáo nguồn cung, lịch mở khóa token.

1. [COIN] giải quyết vấn đề gì, ai đang thật sự dùng? Nêu nguồn cho từng ý.
2. Nguồn cung: tổng cung, đang lưu hành, lịch mở khóa 12 tháng tới, ai nắm giữ nhiều nhất?
3. Dự án có doanh thu hay phí không? Phần nào chảy về người giữ token?
4. Các mốc nâng cấp hoặc sự kiện sắp tới, kèm ngày và mức độ chắc chắn.
5. Rủi ro lớn nhất: pháp lý, bảo mật, tập trung quyền lực, cạnh tranh?
6. Trong hồ sơ phần mềm, những lần nhận định nào đúng, lần nào sai sau 24 giờ và 7 ngày? Lần sai có điểm gì chung?
7. Các nguyên nhân biến động đã ghi có được tài liệu khác trong sổ xác nhận hay bác bỏ không?
8. Những điểm nào các nguồn mâu thuẫn nhau, và điểm nào chưa có nguồn?

Yêu cầu NotebookLM: chỉ trả lời theo nguồn trong sổ, không có thì nói không có. Không đưa ra khuyến nghị mua bán.
'''


def thu_muc():
    try:
        with open(CAU_HINH, encoding='utf-8') as f:
            return json.load(f).get('thu_muc') or None
    except (OSError, ValueError, AttributeError):
        return None


def _kq(x):
    return 'chưa đến hạn' if not x else '%s (%s)' % (N.pt(x['doi']), 'không chấm' if x['dung'] is None else 'đúng hướng' if x['dung'] else 'sai hướng')


def _doan(chu):
    """Van ban nhieu dong -> doan; khong de dong nao vo tinh thanh tieu de Markdown."""
    return '\n\n'.join(re.sub(r'^#+\s*', '', x.strip()) for x in (chu or '').splitlines() if x.strip())


def _nguyen_nhan(n):
    d = ['%s. %s' % ('Có nguyên nhân được báo nêu' if n['ket_luan'] == 'co' else 'Chưa rõ nguyên nhân', n['tom_tat']),
         'Claude kiểm lại: ' + _doan(n['kiem_lai']) if n['kiem_lai'] else 'Chưa được kiểm lại, chỉ nên coi là gợi ý.']
    return '\n\n'.join(d) + ''.join('\n- %s (%s, %s): %s' % (b['tieu_de'], b['nguon'], N.gio(b['t'], '%d/%m/%Y'), b['url']) for b in n['bai'])


def dung(sym, db=None, get=M._get):
    """-> van ban Markdown ho so 1 coin."""
    nk = N.nhat_ky(sym, db, SO_LAN)
    if not nk['ds']:
        raise ValueError('Coin này chưa có bản nhận định nào trong nhật ký')
    ten, moi = nk['ds'][0]['ten'], N.xem(nk['ds'][0]['id'], db)
    tk = lambda x: '%d/%d' % (x['dung'], x['n']) if x['n'] else 'chưa có'
    d = ['# Hồ sơ nghiên cứu %s (%s)' % (ten, sym),
         'Cập nhật %s bởi phần mềm BTC_FORECAST. Nguồn số liệu: Binance Futures. %s' % (N.gio(time.time() * 1000, '%H:%M %d/%m/%Y'), N.MIEN_TRU),
         'Giờ trong hồ sơ là giờ Việt Nam. Nhận định là mô tả theo quy tắc, chưa phải dự báo đã được kiểm chứng.',
         '## 1. Nhận định mới nhất (%s)' % N.gio(moi['luc'], '%H:%M %d/%m/%Y'), '\n'.join('- ' + x for x in moi['ket_luan'])]
    if moi['canh_bao']:
        d += ['### Cần thận trọng', '\n'.join('- ' + x for x in moi['canh_bao'])]
    if moi['tong_hop']:
        d += ['### Tổng hợp của Claude', _doan(moi['tong_hop'])]
    if moi['ai']:
        d += ['### Bản viết độc lập của %s' % moi['ai']['nguon'], _doan(moi['ai']['text'])]
    if moi['kich_ban']:
        d += ['### Kịch bản', '\n'.join('- %s: %s; vùng kế tiếp %s; hết hiệu lực khi %s.' % (x['ten'], x['dk'], x['toi'], x['huy']) for x in moi['kich_ban'])]
    d += ['### Số liệu gốc', _doan(N.so_lieu_cho_ai(moi))]
    d += ['## 2. Nguyên nhân biến động đã tra']
    nn = [(x['luc'], N.xem(x['id'], db)['nguyen_nhan']) for x in nk['ds'][:10]]
    nn = [(t, n) for t, n in nn if n]
    d += ['### Lần nhận định %s\n\n%s' % (N.gio(t, '%H:%M %d/%m/%Y'), _nguyen_nhan(n)) for t, n in nn] or ['Chưa tra lần nào.']
    d += ['## 3. Nhật ký nhận định và kết quả',
          'Đúng hướng sau 24 giờ: phần mềm %s, Google AI %s. Sau 7 ngày: phần mềm %s. Các lần sát nhau chỉ tính một lần.' % (tk(nk['tk_24h']), tk(nk['tk_ai_24h']), tk(nk['tk_7d'])),
          '\n'.join('- %s: giá %s USD, phần mềm nhận định %s (điểm %s/%s), Google AI %s; sau 24 giờ %s; sau 7 ngày %s.' % (
              N.gio(x['luc'], '%H:%M %d/%m/%Y'), N.gia(x['gia']), HUONG[x['nghieng']], N.so(x['diem'], 1), N.so(x['toi_da'], 1), HUONG.get(x['ai'], 'chưa viết'), _kq(x['sau_24h']), _kq(x['sau_7d'])) for x in nk['ds'])]
    import top_100 as T
    s = lambda v, n=2: 'thiếu' if v is None else N.so(v, n)
    d += ['## 4. OI và long/short, lần đo cuối mỗi ngày', '\n'.join('- %s: giá %s USD; OI %s; long/short %s; top trader %s; funding %s%%.' % (
        N.gio(t, '%H:%M %d/%m/%Y'), N.gia(g), N.usd(o or 0), s(l), s(p), s(f, 4)) for t, g, o, l, p, f in T.lich_su_ngay(sym)) or 'Chưa có số đo.']
    d.append('## 5. Giá đóng cửa ngày, %d ngày gần nhất' % SO_NGAY)
    try:
        k = [x for x in get('/fapi/v1/klines?symbol=%s&interval=1d&limit=%d' % (sym, SO_NGAY + 1)) if int(x[6]) < time.time() * 1000]
        d.append('Mỗi dòng: ngày, giá đóng cửa USD, thay đổi trong ngày, khối lượng.\n\n' + '\n'.join('- %s: %s; %s; %s' % (
            N.gio(int(x[0]), '%d/%m/%Y'), N.gia(float(x[4])), N.pt((float(x[4]) / float(x[1]) - 1) * 100), N.usd(float(x[7]))) for x in k[-SO_NGAY:]))
    except Exception:       # noqa: BLE001 - thieu gia van co ho so
        d.append('Không lấy được giá lần này.')
    return '\n\n'.join(d) + '\n'


def _ghi(tep, chu):
    if os.path.exists(tep):                           # ghi de tai cho de Google Drive giu nguyen tep (cung ID), khong tao tep moi
        with open(tep, encoding='utf-8') as f:
            if f.read() == chu:
                return
    with open(tep, 'w', encoding='utf-8', newline='\n') as f:
        f.write(chu)


def _muc(muc=None):
    muc = muc or thu_muc()
    if not muc:
        raise RuntimeError('Chưa đặt thư mục Google Drive (data/notebook_drive.json)')
    goc = os.path.dirname(os.path.abspath(muc))
    if not os.path.isdir(goc):
        raise RuntimeError('Không thấy %s – hãy mở Google Drive trên máy rồi thử lại' % goc)
    return muc


def luu_tep(ten, lay_chu, muc=None):
    """Ghi 1 tep .md bat ky cho NotebookLM. Tinh nang tat / Drive loi -> None + bao ra nhat ky, khong lam hong viec chinh."""
    if not (muc or thu_muc()):
        return None
    try:
        muc = _muc(muc)
        with _KHOA:
            os.makedirs(muc, exist_ok=True)
            _ghi(os.path.join(muc, ten), lay_chu())
        return os.path.join(muc, ten)
    except Exception as e:      # noqa: BLE001
        print('ho_so_coin: chua luu duoc %s len Google Drive: %s' % (ten, e), file=sys.stderr)


def luu(sym, db=None, get=M._get, muc=None):
    muc = _muc(muc)
    chu = dung(sym, db, get)
    with _KHOA:
        os.makedirs(muc, exist_ok=True)
        ten = 'HO_SO_%s.md' % re.sub(r'[^A-Z0-9]', '', N._goc(sym).upper())
        _ghi(os.path.join(muc, ten), chu)
        _ghi(os.path.join(muc, 'CAU_HOI_NGHIEN_CUU.md'), CAU_HOI)
    return dict(ten=ten, thu_muc=muc, luc=int(time.time() * 1000), dai=len(chu))


def tu_luu(i, db=None):
    """Goi sau khi co ban moi. Tinh nang tat hoac Drive loi -> bao ra nhat ky may chu, khong lam hong nhan dinh."""
    if thu_muc():
        try:
            return luu(N.xem(i, db)['sym'], db)
        except Exception as e:      # noqa: BLE001
            print('ho_so_coin: chua luu duoc len Google Drive: %s' % e, file=sys.stderr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    ds = N.nhat_ky()['coin'] if '--tat_ca' in sys.argv else [x for x in sys.argv[1:] if not x.startswith('--')]
    ma = N.ds_ma()
    for x in ds:
        r = luu(N.chuan_ma(x, ma))
        print('%s -> %s (%d ký tự)' % (x, os.path.join(r['thu_muc'], r['ten']), r['dai']))
