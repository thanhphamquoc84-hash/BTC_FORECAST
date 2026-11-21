# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - SO SANH NHIEU QUY TAC TREN CUNG DU LIEU QUA KHU (Q5, 21/11/2026)

Nhan JSON {"ds": [cau hinh quy tac, ...]} (2-5 quy tac, cung dang lavita_mo_phong) qua stdin, in JSON bang so sanh.
Kiem ngoai mau: chia doi giai doan - xep hang theo NUA DAU (nhu khi anh chon quy tac), roi xem NUA SAU (du lieu quy tac chua "thay").
Quy tac dung dau nua dau ma tut hang / lo o nua sau = dau hieu khop qua khu. Chi doc data\btc.sqlite. Khong noi san, khong dat lenh.
Chay: .venv\Scripts\python.exe lavita_so_sanh.py [--db duong_dan] < ds.json
"""
import json, sys

import lavita_mo_phong as MP

TOI_DA = 5


def ten_quy_tac(ch):
    vao = MP.VAO[ch['vao']].split(' (')[0].replace('N giờ', '%d giờ' % ch['vao_n']).replace('X%', '%g%%' % ch['vao_pct'])
    if 'vùng' in vao:
        vao += ' %d%% khung %s' % (ch['vung'], MP.KHUNG_VUNG[ch['vung_khung']])
    p = ['%s: %s' % (ch['coin'][:-4], vao)]
    if ch['ra_cat_lo']:
        p.append('cắt lỗ %g%%' % ch['ra_cat_lo'])
    if ch['ra_chot_loi']:
        p.append('chốt lời %g%%' % ch['ra_chot_loi'])
    p.append('giữ tối đa %d giờ' % ch['ra_giu'])
    return ', '.join(p)


def tom(kq):
    """Rut 1 ket qua mo phong thanh 1 dong so sanh."""
    q, nn, nua = kq['quy_tac'], kq.get('ngau_nhien'), kq['nua']
    return dict(ten=ten_quy_tac(kq['cau_hinh']), cau_hinh=kq['cau_hinh'], tu=kq['tu'], den=kq['den'], so_lenh=q['so_lenh'], lai=q['lai'], sut_giam=q['sut_giam'],
                ty_le_thang=q['ty_le_thang'], mua_giu=kq['mua_giu']['lai'], hon_mua_giu=q['lai'] - kq['mua_giu']['lai'],
                hon_ngau_nhien=nn['phan_vi'] if nn else None, nua_dau=nua[0]['lai'], nua_sau=nua[1]['lai'],
                lenh_nua_dau=nua[0]['so_lenh'], lenh_nua_sau=nua[1]['so_lenh'], canh_bao=kq['canh_bao'])


def nhan_xet(ds):
    """Ket luan ngoai mau + canh bao thu nhieu quy tac."""
    out = []
    co = [x for x in ds if x.get('co')]
    if len(co) < 2:
        return ['Cần ít nhất 2 quy tắc chạy được để so sánh.']
    dau = max(co, key=lambda x: x['nua_dau'])
    sau = max(co, key=lambda x: x['nua_sau'])
    if dau['so_lenh'] < 30 or not dau['lenh_nua_sau']:
        out.append('Quy tắc đứng đầu ở nửa đầu ("%s") chỉ có %d lệnh (nửa sau %d lệnh) – KHÔNG đủ để kết luận gì về việc thứ hạng có giữ được không.'
                   % (dau['ten'], dau['so_lenh'], dau['lenh_nua_sau']))
    elif dau is sau:
        out.append('Quy tắc đứng đầu ở nửa đầu ("%s") vẫn đứng đầu ở nửa sau – tín hiệu tốt nhưng mới là 1 lần thử.' % dau['ten'])
    else:
        out.append('Quy tắc đứng đầu ở nửa đầu ("%s") KHÔNG còn đứng đầu ở nửa sau (nửa sau: %+.1f%%; đứng đầu nửa sau là "%s") – '
                   'thứ hạng trong quá khứ không giữ được.' % (dau['ten'], dau['nua_sau'] * 100, sau['ten']))
    if dau['so_lenh'] >= 30 and dau['lenh_nua_sau'] and dau['nua_dau'] > 0 >= dau['nua_sau']:
        out.append('Quy tắc đó lãi ở nửa đầu nhưng lỗ / hòa ở nửa sau – dấu hiệu khớp quá khứ.')
    yeu = [x['ten'] for x in co if x['hon_ngau_nhien'] is not None and x['hon_ngau_nhien'] < 0.95]
    if len(yeu) == len(co):
        out.append('Không quy tắc nào hơn được 95% số lần vào lệnh ngẫu nhiên cùng tần suất – chưa quy tắc nào chứng minh được hơn may rủi.')
    thua = [x['ten'] for x in co if x['hon_mua_giu'] <= 0]
    if thua:
        out.append('%d/%d quy tắc thua "mua rồi giữ" trong cùng giai đoạn.' % (len(thua), len(co)))
    it = [x['ten'] for x in co if x['so_lenh'] < 30]
    if it:
        out.append('%d quy tắc có dưới 30 lệnh – quá ít để tin.' % len(it))
    out.append('So %d quy tắc rồi chọn cái tốt nhất luôn cho kết quả đẹp hơn thực tế; càng thử nhiều càng dễ gặp quy tắc "may". Tham khảo, không phải khuyến nghị đầu tư.' % len(co))
    return out


def so_sanh(d, db_path=None, chay=None):
    ds_ch = d.get('ds')
    if not isinstance(ds_ch, list) or not 2 <= len(ds_ch) <= TOI_DA:
        raise ValueError('Cần 2 đến %d quy tắc để so sánh' % TOI_DA)
    chay = chay or MP.chay
    ds = []
    for i, ch in enumerate(ds_ch, 1):
        try:
            x = tom(chay(ch, db_path))
            x['co'] = True
        except ValueError as e:
            x = dict(co=False, ten='Quy tắc %d' % i, loi=str(e))
        x['so'] = i
        ds.append(x)
    return dict(co=True, ds=ds, nhan_xet=nhan_xet(ds))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, ValueError):
        pass
    try:
        kq = so_sanh(json.loads(sys.stdin.read() or '{}'), argv[argv.index('--db') + 1] if '--db' in argv else None)
    except ValueError as e:
        kq = dict(co=False, loi=str(e))
    sys.stdout.write(json.dumps(kq, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
