# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - KHUNG GIAO DIEN RIENG (20/11/2026)

Tach khoi LAVITA (truoc day trang "Du bao coin" chay trong giao dien LAVITA v47 cong 8765).
Khung nho, chi thu vien chuan: 1 trang (trang_coin.TRANG), API giong v47 de JS trang giu nguyen:
  GET  /api/mr/coin?lenh=...     -> TRANG['get'][lenh](q)
  POST /api/mr/coin {"lenh":...} -> TRANG['post'][lenh](d)
Chi nghe 127.0.0.1 (may nay), kiem Host + header X-Lavita nhu v46; khong dang nhap / phan quyen.
Chay: CHAY_GIAO_DIEN.bat  (hoac python giao_dien\khung.py [--cong 8766] [--khong_mo])
"""
import json, os, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

THU_MUC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, THU_MUC)
import trang_coin as T  # noqa: E402

CONG = 8766

JS_CHUNG = r'''
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function api(p,b){const o={headers:{'X-Lavita':'1'}};if(b!==undefined){o.method='POST';o.headers['Content-Type']='application/json';o.body=JSON.stringify(b)}
 const r=await fetch(p,o);let j={};try{j=await r.json()}catch(e){}if(!r.ok)throw new Error(j.loi||('Lỗi '+r.status));return j}
function toast(m,er){const d=document.createElement('div');d.textContent=m;if(er)d.className='er';$('#toast').append(d);setTimeout(()=>d.remove(),er?7000:3500)}
function hoi(t,p,ok){$('#mT').textContent=t;$('#mP').textContent=p;$('#modal').classList.add('on');$('#mOk').onclick=()=>{$('#modal').classList.remove('on');ok()};$('#mNo').onclick=()=>$('#modal').classList.remove('on')}
let trang='coin';
'''


def trang_html():
    tr = T.TRANG
    with open(os.path.join(THU_MUC, 'khung.css'), encoding='utf-8') as f:
        css = f.read()
    sec = tr['html'].replace('class="page"', 'class="page on"', 1)
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            '<title>Dự báo coin</title>\n<style>\n' + css + '\n</style></head><body>\n<main>\n' + sec + '\n</main>\n'
            '<div class="modal" id="modal"><div class="box"><h3 id="mT"></h3><p id="mP"></p><div class="row" style="justify-content:flex-end">'
            '<button class="btn" id="mNo">Hủy</button><button class="btn pri" id="mOk">Đồng ý</button></div></div></div>\n'
            '<div class="toast" id="toast"></div>\n<script>' + JS_CHUNG + tr.get('js', '') + '\n' + (tr.get('khi_mo') or '') +
            ';\n</script></body></html>')


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gui(self, code, body, ctype='application/json; charset=utf-8'):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        try:
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True

    def _hop_le(self):
        return (self.headers.get('Host') or '').split(':')[0] in ('127.0.0.1', 'localhost')

    def _api_hop_le(self, p):
        return self._hop_le() and self.headers.get('X-Lavita') == '1' and p == '/api/mr/' + T.TRANG['ma']

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == '/':
            if not self._hop_le():
                return self._gui(403, {'loi': 'forbidden'})
            return self._gui(200, HTML.encode('utf-8'), 'text/html; charset=utf-8')
        if not self._api_hop_le(u.path):
            return self._gui(404 if self._hop_le() else 403, {'loi': 'Không có'})
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        h = T.TRANG.get('get', {}).get(q.get('lenh', ''))
        if not h:
            return self._gui(404, {'loi': 'Không có lệnh này'})
        try:
            return self._gui(200, h(q))
        except Exception as e:
            return self._gui(400, {'loi': str(e)})

    def do_POST(self):
        p = urlparse(self.path).path
        if not self._api_hop_le(p):
            return self._gui(404 if self._hop_le() else 403, {'loi': 'Không có'})
        n = int(self.headers.get('Content-Length') or 0)
        try:
            d = json.loads(self.rfile.read(n) or b'{}')
        except ValueError:
            d = {}
        h = T.TRANG.get('post', {}).get(d.get('lenh', ''))
        if not h:
            return self._gui(404, {'loi': 'Không có lệnh này'})
        try:
            return self._gui(200, h(d))
        except Exception as e:
            return self._gui(400, {'loi': str(e)})


HTML = ''


def main(argv=None):
    global HTML
    argv = list(sys.argv[1:] if argv is None else argv)
    cong = int(argv[argv.index('--cong') + 1]) if '--cong' in argv else CONG
    HTML = trang_html()
    url = 'http://127.0.0.1:%d/' % cong
    try:
        may = ThreadingHTTPServer(('127.0.0.1', cong), H)
    except OSError:                                   # dang chay roi -> chi mo trinh duyet
        if '--khong_mo' not in argv:
            webbrowser.open(url)
        return
    print('Du bao coin tai %s (dong cua so nay de tat)' % url)
    if '--khong_mo' not in argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        may.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
