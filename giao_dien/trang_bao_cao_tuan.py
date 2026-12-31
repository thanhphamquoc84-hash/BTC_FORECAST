# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG "BAO CAO TUAN" (P4, 20/11/2026) - module trang mau cho khung moi (tu nap vi ten trang_*.py).

Bao cao 1 trang A4: gia 7 / 30 ngay cac coin theo doi, du bao moi nhat (vung 70% / 90%), do trung tuan qua + toan bo,
suc khoe mo hinh (kiem dinh lui), xu huong (neu module xu_huong cua P1 co ham bao_cao_tuan_html()).
Chi so lieu that trong data\btc.sqlite / reports\kiem_dinh_lui.json - khong co so lieu thi ghi "chua co".
PDF: in bang Microsoft Edge / Chrome co san tren may (che do headless --print-to-pdf) -> KHONG can cai thu vien.
  Luu: reports\bao_cao_tuan\bao_cao_tuan_YYMMDD.html + .pdf.  Gui Telegram (sendDocument) khi anh bam nut (token trong Credential Manager).
Tham khao, khong phai khuyen nghi dau tu.
"""
import glob, html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trang_coin as T   # noqa: E402

THU_MUC_RA = lambda: os.path.join(T.GOC, 'reports', 'bao_cao_tuan')    # noqa: E731  (T.GOC doi duoc trong test)
NGAY = 86400000
TRINH_DUYET = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
               r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']
e = html.escape


def _g(x):
    """Dinh dang gia kieu Viet Nam (1.234,56)."""
    if x is None:
        return '–'
    a = abs(x)
    s = '{:,.0f}'.format(x) if a >= 1000 else '{:,.2f}'.format(x) if a >= 1 else '{:.4g}'.format(x)
    return s.replace(',', '#').replace('.', ',').replace('#', '.')


def _p(x, dau=False):
    if x is None:
        return '–'
    return ('+' if dau and x > 0 else '') + ('%.1f' % (x * 100)).replace('.', ',') + '%'


def _tuan(do_trung, den):
    """Gop do trung cac du bao den han trong 7 ngay truoc 'den' -> {khung: dict(n, hit70, hit90, huong)}."""
    out = {}
    for h, ds in (do_trung.get('ngay') or {}).items():
        n = a = b = c = 0
        for ms, k, h70, h90, hg in ds:
            if den - 7 * NGAY <= ms <= den:
                n += k; a += h70 * k; b += h90 * k; c += hg * k
        if n:
            out[h] = dict(n=n, hit70=a / n, hit90=b / n, huong=c / n)
    return out


def _doi(ls, ngay):
    if not ls or len(ls) < 2:
        return None
    cuoi = ls[-1]
    truoc = [p for p in ls if p[0] <= cuoi[0] - ngay * NGAY]
    return cuoi[1] / truoc[-1][1] - 1 if truoc and truoc[-1][1] else None


def _spark(ls, w=120, h=28):
    ls = (ls or [])[-30:]
    if len(ls) < 2:
        return ''
    ys = [p[1] for p in ls]
    lo, hi = min(ys), max(ys)
    pts = ' '.join('%.1f,%.1f' % (i * w / (len(ys) - 1), h - 2 - (y - lo) / ((hi - lo) or 1) * (h - 4)) for i, y in enumerate(ys))
    mau = '#1f8a56' if ys[-1] >= ys[0] else '#c0392b'
    return '<svg width="%d" height="%d" viewBox="0 0 %d %d"><polyline points="%s" fill="none" stroke="%s" stroke-width="1.5"/></svg>' % (w, h, w, h, pts, mau)


def du_lieu():
    """Gom so lieu that cho bao cao (moi phan loi -> None, khong bia)."""
    def thu(f):
        try:
            return f()
        except Exception as ex:          # 1 phan loi khong lam hong ca bao cao
            return dict(_loi=str(ex))
    db = thu(lambda: T.du_bao({}))
    dt = thu(lambda: T.do_trung({}))
    sk = thu(lambda: T.suc_khoe({}))
    xh = None
    try:
        import xu_huong as XH          # P1 (neu da gop): ham bao_cao_tuan_html() -> doan HTML
        if hasattr(XH, 'bao_cao_tuan_html'):
            xh = XH.bao_cao_tuan_html()
    except ImportError:
        xh = None
    except Exception as ex:
        xh = '<p class="mu">Lỗi lấy xu hướng: %s</p>' % e(str(ex))
    return dict(du_bao=db, do_trung=dt, suc_khoe=sk, xu_huong=xh, luc=int(time.time() * 1000))


CSS = '''@page{size:A4;margin:12mm}body{font:11px/1.45 "Segoe UI",Arial,sans-serif;color:#18202c;margin:0}
h1{font-size:18px;margin:0}h2{font-size:13px;margin:14px 0 6px;border-bottom:2px solid #b6342a;padding-bottom:2px}
table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #e1e5eb;padding:3px 5px;text-align:left;vertical-align:top}th{color:#6b7585;font-weight:600}
.mu{color:#6b7585}.ok{color:#1f8a56}.er{color:#c0392b}.wa{color:#b7791f}.r{text-align:right}.nw{white-space:nowrap}
.dau{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:1px solid #ccd;padding-bottom:6px}
.chu{margin-top:14px;padding:6px 8px;background:#fdf3e1;border-radius:6px;font-size:10px}'''


def lam_html(dl):
    den = dl['luc']
    tu = den - 7 * NGAY
    ng = lambda ms: time.strftime('%d/%m/%Y', time.localtime(ms / 1000))   # noqa: E731
    h = ['<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>Báo cáo tuần %s</title><style>%s</style></head><body>' % (ng(den), CSS)]
    h.append('<div class="dau"><div><h1>Dự báo coin – báo cáo tuần</h1><div class="mu">Tuần %s – %s · lập lúc %s</div></div>'
             '<div class="mu r">Tham khảo,<br>không phải khuyến nghị đầu tư</div></div>' % (ng(tu), ng(den), time.strftime('%H:%M %d/%m/%Y', time.localtime(den / 1000))))
    db = dl['du_bao'] or {}
    # 1. gia
    h.append('<h2>1. Giá các coin theo dõi</h2>')
    if db.get('co'):
        ls = db.get('lich_su') or {}
        h.append('<table><tr><th>Coin</th><th class="r">Giá lúc dự báo</th><th class="r">7 ngày</th><th class="r">30 ngày</th><th>30 ngày qua</th></tr>')
        for w in db['watch']:
            s = w['symbol']
            d7, d30 = _doi(ls.get(s), 7), _doi(ls.get(s), 30)
            cl = lambda v: '' if v is None else ('ok' if v > 0 else 'er')   # noqa: E731
            h.append('<tr><td><b>%s</b></td><td class="r">%s</td><td class="r %s">%s</td><td class="r %s">%s</td><td>%s</td></tr>'
                     % (e(s.replace('USDT', '')), _g(w['gia']), cl(d7), _p(d7, 1), cl(d30), _p(d30, 1), _spark(ls.get(s))))
        h.append('</table><div class="mu">Giá đóng cửa ngày từ dữ liệu đã tải (nến 1 giờ), đến lúc lập dự báo %s.</div>'
                 % time.strftime('%H:%M %d/%m', time.localtime(db['tao_luc'] / 1000)))
    else:
        h.append('<p class="mu">Chưa có dự báo / dữ liệu giá.</p>')
    # 2. du bao
    h.append('<h2>2. Dự báo mới nhất (vùng giá cuối khung)</h2>')
    if db.get('co'):
        kh = [k for k in T.KHUNG if any(any(z['hz'] == k for z in w['khung']) for w in db['watch'])]
        h.append('<table><tr><th>Coin</th>' + ''.join('<th>%s</th>' % e(T.TEN_KHUNG[k]) for k in kh) + '</tr>')
        for w in db['watch']:
            m = {z['hz']: z for z in w['khung']}
            o = []
            for k in kh:
                z = m.get(k)
                if not z:
                    o.append('<td class="mu">–</td>')
                    continue
                hg = ('tăng %s' % _p(z['p_up'])) if z.get('hien_xs') else ('hướng: không đoán được' if z.get('xs_dat') is False else 'hướng: chưa kiểm định')
                o.append('<td class="nw">%s – %s <span class="mu">70%%</span><br>%s – %s <span class="mu">90%%</span><br><span class="mu">%s</span></td>'
                         % (_g(z['q15']), _g(z['q85']), _g(z['q05']), _g(z['q95']), e(hg)))
            h.append('<tr><td><b>%s</b></td>%s</tr>' % (e(w['symbol'].replace('USDT', '')), ''.join(o)))
        h.append('</table><div class="mu">Vùng 70% / 90%: xác suất giá cuối khung nằm trong vùng. Xác suất tăng chỉ ghi khi đạt kiểm định lùi.</div>')
    else:
        h.append('<p class="mu">Chưa có dự báo.</p>')
    # 3. do trung
    dt = dl['do_trung'] or {}
    h.append('<h2>3. Độ trúng (dự báo đã đến hạn, chấm bằng giá thật)</h2>')
    if dt.get('co') and dt.get('tong'):
        tuan = _tuan(dt, den)
        mau = lambda v, ch: '' if v is None else ('ok' if abs(v - ch) <= .08 else 'er' if v < ch - .15 else 'wa')   # noqa: E731
        h.append('<table><tr><th>Khung</th><th class="r">Tuần qua: n</th><th class="r">trúng 70%</th><th class="r">trúng 90%</th><th class="r">đúng hướng</th>'
                 '<th class="r">Toàn bộ: n</th><th class="r">trúng 70%</th><th class="r">trúng 90%</th></tr>')
        for k in T.KHUNG:
            a, t = tuan.get(k), dt['tong'].get(k)
            if not a and not t:
                continue
            g = lambda x, key, ch: ('<td class="r %s">%s</td>' % (mau(x[key], ch), _p(x[key]))) if x else '<td class="r mu">–</td>'   # noqa: E731
            h.append('<tr><td>%s</td><td class="r">%s</td>%s%s%s<td class="r">%s</td>%s%s</tr>' % (
                e(T.TEN_KHUNG[k]), a['n'] if a else 0, g(a, 'hit70', .7), g(a, 'hit90', .9), g(a, 'huong', .5),
                t['n'] if t else 0, g(t, 'hit70', .7), g(t, 'hit90', .9)))
        h.append('</table><div class="mu">Mục tiêu: trúng 70%% ≈ 70%%, trúng 90%% ≈ 90%%; đúng hướng ≈ 50%% = không hơn tung đồng xu. Dự báo đang chờ đến hạn: %s.</div>'
                 % (sum((dt.get('cho') or {}).values())))
    else:
        h.append('<p class="mu">Chưa có dự báo nào đến hạn để chấm.</p>')
    # 4. suc khoe
    sk = dl['suc_khoe'] or {}
    h.append('<h2>4. Sức khỏe mô hình (kiểm định lùi + độ trúng 30 ngày)</h2>')
    if sk.get('co'):
        ten_mau = {'xanh': ('ok', 'tốt'), 'vang': ('wa', 'theo dõi'), 'do': ('er', 'kém'), 'xam': ('mu', 'chưa đủ')}
        kh = [k for k in T.KHUNG if any(k in (sk['o'].get(s) or {}) for s in sk['coin'])]
        h.append('<table><tr><th>Coin</th>' + ''.join('<th>%s</th>' % e(T.TEN_KHUNG[k]) for k in kh) + '</tr>')
        for s in sk['coin']:
            if s not in sk['o']:
                continue
            o = []
            for k in kh:
                c = sk['o'][s].get(k)
                if not c:
                    o.append('<td class="mu">–</td>')
                    continue
                cl, tx = ten_mau.get(c['mau'], ('mu', c['mau']))
                kd = (c.get('kd') or {}).get('chon') or {}
                o.append('<td class="%s">%s%s</td>' % (cl, tx, (' <span class="mu">%s/%s</span>' % (_p(kd.get('hit70')), _p(kd.get('hit90')))) if kd.get('n') else ''))
            h.append('<tr><td><b>%s</b></td>%s</tr>' % (e(s.replace('USDT', '')), ''.join(o)))
        h.append('</table>')
        if sk.get('canh_bao'):
            h.append('<div class="er">⚠ ' + '<br>⚠ '.join(e(x) for x in sk['canh_bao']) + '</div>')
        if sk.get('kiem_dinh') and sk['kiem_dinh'].get('tao_luc'):
            h.append('<div class="mu">Kiểm định lùi lập %s. Số trong ô: trúng vùng 70%% / 90%% khi kiểm định lùi.</div>' % ng(sk['kiem_dinh']['tao_luc']))
    else:
        h.append('<p class="mu">Chưa có kết quả kiểm định lùi.</p>')
    # 5. xu huong
    h.append('<h2>5. Xu hướng</h2>')
    h.append(dl['xu_huong'] if dl.get('xu_huong') else '<p class="mu">Chưa có (phần Xu hướng đa khung chưa được gộp vào phần mềm).</p>')
    h.append('<div class="chu">Báo cáo tự lập từ dữ liệu thị trường công khai đã tải về máy. Vùng giá là ước lượng xác suất, có thể sai; '
             'độ trúng ở mục 3–4 cho biết mô hình đúng đến đâu. <b>Chỉ để tham khảo, không phải khuyến nghị đầu tư.</b></div></body></html>')
    return ''.join(h)


# ------------------------------------------------------------------ PDF + lenh trang
def tim_trinh_duyet():
    for p in TRINH_DUYET:
        if os.path.isfile(p):
            return p
    return shutil.which('msedge') or shutil.which('chrome')


def in_pdf(p_html, p_pdf, trinh=None):
    trinh = trinh or tim_trinh_duyet()
    if not trinh:
        raise RuntimeError('Không thấy Microsoft Edge / Chrome để in PDF – mở bản HTML rồi bấm In → Lưu PDF.')
    tam = tempfile.mkdtemp(prefix='cn_pdf_')
    try:
        if os.path.exists(p_pdf):
            os.remove(p_pdf)
        r = subprocess.run([trinh, '--headless', '--disable-gpu', '--no-first-run', '--disable-extensions', '--user-data-dir=' + tam,
                            '--no-pdf-header-footer', '--print-to-pdf-no-header', '--print-to-pdf=' + p_pdf,
                            'file:///' + os.path.abspath(p_html).replace('\\', '/')],
                           capture_output=True, timeout=120, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        for _ in range(20):                            # Edge co the tra ve truoc khi ghi xong
            if os.path.isfile(p_pdf) and os.path.getsize(p_pdf) > 0:
                break
            time.sleep(0.25)
        if not (os.path.isfile(p_pdf) and os.path.getsize(p_pdf) > 0):
            raise RuntimeError('In PDF không thành công (mã %s)' % r.returncode)
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    return p_pdf


def _ds():
    out = []
    for p in sorted(glob.glob(os.path.join(THU_MUC_RA(), 'bao_cao_tuan_*.pdf')), reverse=True):
        out.append(dict(ten=os.path.basename(p), kb=round(os.path.getsize(p) / 1024),
                        luc=time.strftime('%d/%m/%Y %H:%M', time.localtime(os.path.getmtime(p)))))
    return out


def ds(q=None):
    return dict(ds=_ds(), co_trinh_duyet=bool(tim_trinh_duyet()), tg=T.BM.trang_thai().get('da_luu', False))


def xem(q=None):
    return dict(html=lam_html(du_lieu()))


def tao_pdf(d=None):
    os.makedirs(THU_MUC_RA(), exist_ok=True)
    ten = 'bao_cao_tuan_' + time.strftime('%y%m%d')
    p_html = os.path.join(THU_MUC_RA(), ten + '.html')
    with open(p_html, 'w', encoding='utf-8') as f:
        f.write(lam_html(du_lieu()))
    p_pdf = in_pdf(p_html, os.path.join(THU_MUC_RA(), ten + '.pdf'))
    return dict(thong_bao='Đã tạo %s.pdf (%d KB)' % (ten, round(os.path.getsize(p_pdf) / 1024)), ten=ten + '.pdf', ds=_ds())


def _tep_hop_le(ten):
    ten = os.path.basename(ten or '')
    if not re.fullmatch(r'bao_cao_tuan_\d{6}\.pdf', ten) or not os.path.isfile(os.path.join(THU_MUC_RA(), ten)):
        raise ValueError('Không có báo cáo này')
    return os.path.join(THU_MUC_RA(), ten)


def tai(q):
    p = _tep_hop_le(q.get('ten'))
    with open(p, 'rb') as f:
        return dict(_tep=(f.read(), 'application/pdf', os.path.basename(p)))


def gui_tg(d):
    """Gui PDF qua Telegram (sendDocument). Token chi doc trong Credential Manager, khong tra ve / ghi nhat ky."""
    if T.BM.tg_tat():
        raise RuntimeError(T.BM.TB_TAT)
    p = _tep_hop_le(d.get('ten'))
    token, chat = T.BM.doc()
    if not token or not chat:
        raise RuntimeError('Chưa lưu token Telegram – vào Cài đặt / Chạy để lưu.')
    ranh = uuid.uuid4().hex
    with open(p, 'rb') as f:
        noi = f.read()
    cap = 'Báo cáo tuần dự báo coin – tham khảo, không phải khuyến nghị đầu tư'
    phan = []
    for k, v in (('chat_id', chat), ('caption', cap)):
        phan.append(('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (ranh, k, v)).encode('utf-8'))
    phan.append(('--%s\r\nContent-Disposition: form-data; name="document"; filename="%s"\r\nContent-Type: application/pdf\r\n\r\n'
                 % (ranh, os.path.basename(p))).encode('utf-8') + noi + b'\r\n')
    phan.append(('--%s--\r\n' % ranh).encode('utf-8'))
    rq = urllib.request.Request('https://api.telegram.org/bot%s/sendDocument' % token, data=b''.join(phan),
                                headers={'Content-Type': 'multipart/form-data; boundary=' + ranh})
    try:
        with urllib.request.urlopen(rq, timeout=60) as r:
            kq = json.loads(r.read().decode('utf-8'))
    except Exception as ex:
        raise RuntimeError('Gửi Telegram lỗi: ' + str(ex).replace(token, T.BM.che(token)))
    if not kq.get('ok'):
        raise RuntimeError('Telegram từ chối: %s' % kq.get('description', ''))
    return dict(thong_bao='Đã gửi %s qua Telegram' % os.path.basename(p))


HTML = r'''<section class="page" id="p-bao-cao-tuan">
 <div class="top"><div><h1>Báo cáo tuần</h1><div class="sub">Tóm tắt dự báo, độ trúng, sức khỏe mô hình, xu hướng – xuất PDF (in bằng Edge có sẵn trên máy). Tham khảo, không phải khuyến nghị đầu tư.</div></div>
  <span class="sp"></span><button class="btn sm" id="bcXem">Xem trước</button><button class="btn sm pri" id="bcTao">Tạo PDF</button></div>
 <div class="wrap">
  <div class="card"><h2>Các bản đã tạo</h2><div id="bcDS" class="sm"><span class="mu">…</span></div>
   <div class="hint sm">Lưu trong <code>reports\bao_cao_tuan\</code> (cả bản HTML). Gửi Telegram dùng token đã lưu ở trang Cài đặt / Chạy.</div></div>
  <div class="card"><h2>Xem trước</h2><iframe id="bcKhung" title="Xem trước báo cáo tuần" style="width:100%;height:70vh;border:1px solid var(--bd);border-radius:8px;background:#fff"></iframe></div>
 </div>
</section>'''

JS = r'''
async function bcDS(){try{const d=await api('/api/mr/bao-cao-tuan?lenh=ds');
 $('#bcDS').innerHTML=(d.co_trinh_duyet?'':'<div style="color:var(--wa)">Không thấy Edge / Chrome để in PDF – dùng "Xem trước" rồi In → Lưu PDF.</div>')+
  (d.ds.length?'<table><thead><tr><th>Tệp</th><th>Lập lúc</th><th>Cỡ</th><th></th></tr></thead><tbody>'+d.ds.map(x=>`<tr><td>${esc(x.ten)}</td><td class="mu nowrap">${esc(x.luc)}</td><td class="mu">${x.kb} KB</td><td class="nowrap"><button class="btn sm" data-bct="${esc(x.ten)}">Tải</button> ${d.tg?`<button class="btn sm" data-bcg="${esc(x.ten)}">Gửi Telegram</button>`:''}</td></tr>`).join('')+'</tbody></table>':'<span class="mu">Chưa có bản nào – bấm "Tạo PDF".</span>')}
 catch(e){$('#bcDS').innerHTML='<span style="color:var(--er)">'+esc(e.message)+'</span>'}}
async function bcXem(){try{const d=await api('/api/mr/bao-cao-tuan?lenh=xem');$('#bcKhung').srcdoc=d.html}catch(e){toast(e.message,1)}}
$('#bcXem').onclick=bcXem;
$('#bcTao').onclick=async()=>{const b=$('#bcTao');b.disabled=true;b.textContent='Đang tạo…';try{const r=await api('/api/mr/bao-cao-tuan',{lenh:'tao_pdf'});toast(r.thong_bao);bcDS();bcXem()}catch(e){toast(e.message,1)}b.disabled=false;b.textContent='Tạo PDF'};
$('#bcDS').addEventListener('click',async e=>{const t=e.target.closest('[data-bct]'),g=e.target.closest('[data-bcg]');
 if(t)try{await taiTep('/api/mr/bao-cao-tuan?lenh=tai&ten='+encodeURIComponent(t.dataset.bct),t.dataset.bct)}catch(x){toast(x.message,1)}
 if(g)hoi('Gửi báo cáo qua Telegram?','Gửi '+g.dataset.bcg+' tới chat Telegram đã lưu.',async()=>{try{const r=await api('/api/mr/bao-cao-tuan',{lenh:'gui_tg',ten:g.dataset.bcg});toast(r.thong_bao)}catch(x){toast(x.message,1)}})});
'''

TRANG = dict(
    ma='bao-cao-tuan', ten='Báo cáo tuần', thu_tu=75, html=HTML, js=JS, khi_mo='bcDS();if(!$("#bcKhung").srcdoc)bcXem()',
    icon='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
         '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/></svg>',
    get=dict(ds=ds, xem=xem, tai=tai),
    post=dict(tao_pdf=tao_pdf, gui_tg=gui_tg),
)
