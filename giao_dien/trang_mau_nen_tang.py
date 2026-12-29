# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG NGHIEN CUU CHUYEN SAU 18 MAU HINH NEN TANG (chi thu vien chuan)

Noi dung:
  1. Thu vien 18 mau hinh nen tang (1 nen, 2 nen, 3 nen, 5 nen) kem hinh ve SVG minh hoa,
     quy tac toan hoc theo ATR, tam ly cung cau, diem vao / cat lo (SL) / xac nhan & phu dinh.
  2. So lieu kiem thu lich su tren BTCUSDT that (doc reports/nghien_cuu/mau_hinh_nen.json cho 5m/15m/1h
     va tu dong do them khung 4h/1d tu data/btc.sqlite che do chi doc mode=ro, co cache theo mtime).
  3. Bo quet truc tiep (Live Scanner) cac mau hinh nen tang vua xuat hien tu Binance Spot.
  4. Bang xep hang so sanh va 5 nguyen tac thuc chien.
"""
import os, sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M5 19V9"/><rect x="3" y="11" width="4" height="5" rx="1"/><path d="M12 17V6"/><rect x="10" y="8" width="4" height="6" rx="1"/><path d="M19 14V4"/><rect x="17" y="6" width="4" height="5" rx="1"/><path d="M3 21h18"/>'


# Thong tin chuyen sau cho 18 mau hinh nen tang (khop ma trong giao_dien/mau_hinh_nen.py)
CHI_TIET_TANG = {
    'doji_chuon_chuon': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Thân ≤ 10% biên độ, râu dưới ≥ 60% biên độ, râu trên ≤ 10%, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Chờ nến sau đóng xanh vượt đỉnh nến Doji chuồn chuồn; tránh bắt trước khi đóng nến.',
        cat_lo='Đặt SL ngay dưới đáy râu dưới (cộng đệm 0,2–0,3 ATR).',
        luu_y='Độ tin cậy tăng mạnh khi xuất hiện sát hỗ trợ 24 nến hoặc đáy khung lớn kèm khối lượng cao.',
    ),
    'bua': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Râu dưới ≥ 2× thân, râu trên ≤ 25% biên độ, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Vào khi nến sau đóng vượt giá đóng của nến Búa (trạng thái Đã xác nhận).',
        cat_lo='Bắt buộc đặt SL dưới đáy râu nến Búa — số đo 1h cho thấy win cao (55%) nhưng thua lớn nếu không cắt lỗ.',
        luu_y='Không bắt dao rơi khi giá đang xả kèm khối lượng đột biến mà không có hỗ trợ rõ.',
    ),
    'bua_nguoc': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Râu trên ≥ 2× thân, râu dưới ≤ 25% biên độ, biên độ ≥ 0,3 ATR; sau nhịp giảm 5 nến ≥ 1 ATR.',
        diem_vao='Vào khi nến kế tiếp đóng xanh vượt thân (tốt nhất vượt nửa râu trên) của nến Búa ngược.',
        cat_lo='SL dưới đáy nến Búa ngược.',
        luu_y='Một trong những mẫu có tỷ lệ thắng ổn định nhất ở nhóm mẫu lớn trên 1h (~59,6% trên 584 lần).',
    ),
    'marubozu_tang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến xanh thân ≥ 90% biên độ, biên độ ≥ 0,8 ATR, hầu như không có râu trên/dưới.',
        diem_vao='Tránh mua đuổi ngay giá đóng cửa; ưu tiên chờ giá hồi test lại 30–50% thân nến Marubozu.',
        cat_lo='SL dưới giá mở cửa (đáy) nến Marubozu.',
        luu_y='Mua đuổi ngay sau Marubozu có tỷ lệ thắng thấp (~48%) do dễ gặp nhịp chốt lời ngắn hạn.',
    ),
    'rau_duoi': dict(
        loai='dao_chieu',
        ten_loai='Rút chân (tín hiệu yếu)',
        quy_tac='Râu dưới ≥ 2× thân, râu trên ≤ 25% biên độ nhưng KHÔNG nằm ở cuối nhịp giảm rõ.',
        diem_vao='Không giao dịch độc lập; chỉ dùng làm yếu tố phụ khi giá chạm hỗ trợ ngang hoặc EMA.',
        cat_lo='SL dưới đáy râu nến.',
        luu_y='Rất nhiễu khi thị trường đi ngang; luôn cần xác nhận từ cấu trúc giá và khối lượng.',
    ),
    'nhan_chim_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ (thân ≥ 0,1 ATR), nến 2 xanh có thân lớn hơn và bao trọn thân nến 1; sau nhịp giảm ≥ 1 ATR.',
        diem_vao='Vào khi giá hồi về vùng 50% thân nến xanh hoặc phá nhẹ đỉnh nến 2 kèm xác nhận.',
        cat_lo='SL dưới đáy thấp nhất của cụm 2 nến.',
        luu_y='Hiệu quả cao hơn nhiều khi thân nến 2 có khối lượng gấp ≥ 1,5 lần TB20 và ở sát vùng hỗ trợ.',
    ),
    'harami_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR), nến 2 xanh thân nhỏ (≤ 50% thân nến 1) nằm gọn trong thân nến 1; sau nhịp giảm.',
        diem_vao='Điểm vào sát đáy khi nến 3 đóng vượt đỉnh nến 2 (chính là mẫu Ba nến trong tăng).',
        cat_lo='SL dưới đáy nến 1 (nến mẹ đỏ).',
        luu_y='Đứng top nhóm mẫu lớn trên 1h (win ~58,2% trên 397 lần) vì chưa bị đuổi giá xa đáy.',
    ),
    'xuyen_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR), nến 2 xanh mở sát/dưới giá đóng nến 1 và đóng cửa vượt quá 50% thân nến 1.',
        diem_vao='Vào khi nến 3 đóng cao hơn giá đóng nến 2, xác nhận phe mua giữ được thành quả.',
        cat_lo='SL dưới đáy thấp nhất của 2 nến.',
        luu_y='Nếu nến 2 chỉ đóng vừa qua 50% nhưng râu trên quá dài, lực bán phía trên vẫn còn mạnh.',
    ),
    'day_nhip': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ, nến 2 xanh (thân đều ≥ 0,2 ATR) có đáy gần bằng nhau (chênh ≤ 0,1 ATR); sau nhịp giảm.',
        diem_vao='Vào sau khi nến 2 đóng xanh vững vàng hoặc khi nến 3 phá đỉnh nến 2.',
        cat_lo='SL ngay dưới vùng đáy kép của 2 nến.',
        luu_y='Tỷ lệ thắng tốt trên 1h (~55,3% trên 434 lần), rất phù hợp giao dịch tại vùng hỗ trợ cứng.',
    ),
    'outside_tang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến 2 xanh (biên độ ≥ 0,8 ATR) quét cả đỉnh và đáy nến 1 rồi đóng cửa vượt đỉnh nến 1.',
        diem_vao='Chờ nhịp kéo ngược nhẹ (retest) quanh đỉnh nến 1 thay vì mua đuổi ngay đỉnh nến 2.',
        cat_lo='SL dưới đáy nến Outside Bar (hoặc dưới 50% thân nếu nến quá dài).',
        luu_y='Nến quá dài khiến khoảng cách SL rộng và dễ dính nhịp hồi kỹ thuật ngắn hạn.',
    ),
    'duong_sat_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Hai nến thân dài ≥ 0,8 ATR (đỏ rồi xanh), thân chiếm ≥ 65% biên độ, tỷ lệ thân 0,75–1,33; sau nhịp giảm.',
        diem_vao='Vào khi nến xanh đóng cửa hoàn chỉnh hoặc retest nhẹ vùng nửa trên thân nến xanh.',
        cat_lo='SL dưới đáy cụm 2 nến.',
        luu_y='Hiếm gặp nhưng sắc nét: dẫn đầu lợi nhuận sau phí trên khung 1h (+0,221%, win 59,4% trên 32 lần).',
    ),
    'sao_mai': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nến 1 đỏ dài (≥ 0,6 ATR) → nến 2 thân nhỏ (≤ 35% nến 1) ở vùng đáy → nến 3 xanh đóng vượt nửa thân nến 1.',
        diem_vao='Vào ngay khi nến 3 đóng cửa xác nhận hoặc chờ test lại 1/3 thân nến 3.',
        cat_lo='SL dưới đáy thấp nhất của nến giữa (nến 2).',
        luu_y='Cấu trúc 3 bước (bán mạnh → cân bằng → mua áp đảo) rất đáng tin cậy ở khung 1h, 4h, 1d.',
    ),
    'sao_mai_doji': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Giống Sao mai nhưng nến giữa là Doji (thân ≤ 10% biên độ), thể hiện sự cạn kiệt lực bán rõ rệt.',
        diem_vao='Vào khi nến 3 đóng cửa vượt quá 50% thân nến đỏ đầu tiên.',
        cat_lo='SL dưới đáy râu của nến Doji giữa.',
        luu_y='Đạt lợi nhuận dương sau phí trên khung 1h (+0,112%, win 54,1% trên 37 lần).',
    ),
    'ba_linh_trang': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='3 nến xanh thân dài liên tiếp (≥ 0,5 ATR), râu trên ≤ 30% thân, mỗi nến mở trong thân trước và đóng cao hơn.',
        diem_vao='KHÔNG mua đuổi ngay cây thứ 3 (dễ chỉnh ngắn hạn); chờ 1–2 nến hồi nhẹ giữ trên đáy cây 2.',
        cat_lo='SL dưới đáy nến xanh đầu tiên hoặc đáy cây 2.',
        luu_y='Báo hiệu xu hướng trung hạn mạnh lên, nhưng vào ngay sau nến 3 chỉ đạt win ~43% trong 4 nến kế tiếp.',
    ),
    'ba_trong_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Cụm Harami tăng (nến 1–2) kèm nến 3 xanh đóng cửa vượt giá mở của nến đỏ đầu tiên; sau nhịp giảm.',
        diem_vao='Vào khi nến 3 đóng cửa (mẫu đã tự chứa bước xác nhận).',
        cat_lo='SL dưới đáy nến 1.',
        luu_y='Đạt lợi nhuận dương sau phí trên 1h (+0,076% trên 34 lần) nhờ biên độ chạy tốt khi đúng hướng.',
    ),
    'ba_ngoai_tang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đáy',
        quy_tac='Nhấn chìm tăng (nến 1–2) kèm nến 3 xanh đóng cao hơn giá đóng nến 2; sau nhịp giảm.',
        diem_vao='Vì giá đã đi xa 2 cây xanh liên tiếp, ưu tiên chờ nhịp test lại đỉnh nến 1 thay vì mua đuổi.',
        cat_lo='SL dưới đáy cụm nến 1–2.',
        luu_y='Xác nhận đảo chiều rõ nhưng điểm vào ngay sau nến 3 thường hơi trễ trên khung ngắn.',
    ),
    'fakey_tang': dict(
        loai='pha_vo',
        ten_loai='Bẫy giá / Phá giả',
        quy_tac='Inside Bar (nến 1–2, nến mẹ ≥ 0,6 ATR) rồi nến 3 quét râu thủng đáy nến 2 bẫy phe bán và rút chân đóng xanh ≥ giữa nến 2.',
        diem_vao='Vào khi nến 3 đóng xanh hoặc khi giá vượt đỉnh nến 2.',
        cat_lo='SL ngay dưới đáy râu quét của nến 3.',
        luu_y='Hiệu quả cao nhất khi xuất hiện ở biên dưới vùng tích lũy hoặc trùng hỗ trợ khung lớn (quét thanh khoản).',
    ),
    'ba_nhip_tang': dict(
        loai='tiep_dien',
        ten_loai='Tiếp diễn xu hướng tăng',
        quy_tac='Nến 1 xanh dài (≥ 0,8 ATR) → 3 nến nhỏ (thân ≤ 65% nến 1) điều chỉnh gọn trong biên nến 1 → nến 5 xanh (≥ 0,6 ATR) đóng phá đỉnh nến 1.',
        diem_vao='Vào theo đà phá vỡ khi nến 5 đóng cửa vượt đỉnh nến 1.',
        cat_lo='SL dưới đáy thấp nhất của 3 nến nghỉ giữa.',
        luu_y='Mẫu tiếp diễn kinh điển trong xu hướng tăng mạnh; dương nhẹ sau phí trên khung 1h (+0,009%, win 55,6%).',
    ),
}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mau_nen_chung as C  # noqa: E402

HUONG = 1
# Noi dung giao dien rieng cua trang (dien vao [[KHOA]] trong khuon mau_nen_chung.HTML_MAU / JS_MAU)
CHU = {
    'PHU_DE': 'Nghiên cứu cấu tạo, tâm lý cung cầu, số liệu kiểm thử BTCUSDT thật và quét trực tiếp Binance',
    'VIEN_QUET': 'var(--in)',
    'VIEN_QT': 'var(--ok)',
    'CHIEU_NGOAC': 'Thắng sau phí ',
    'GIU_NEN': 'Giữ 4 nến',
    'KEM_SO_LIEU': 'gần nhất.',
    'KIEM_CHUNG': 'kiểm chứng</span>',
    'DAO_CHIEU': 'Đảo chiều đáy',
    'O_TIM': '<input id="mntTim" type="search" placeholder="Tìm nhanh (vd: búa, sao mai, harami, fakey…)" style="max-width:280px;margin-left:auto" oninput="mntVe()">',
    'CMT_QT': 'thuc chien -->',
    'TIEU_DE_QT': '<h2>5 nguyên tắc thực chiến rút ra từ dữ liệu lịch sử BTC</h2>',
    'QUY_TAC': r'''<div class="mnt-rule"><b>1. Tránh đánh đơn lẻ ở khung 5m / 15m</b>Toàn bộ 18 mẫu nến tăng ở 5m và 15m đều âm sau phí 0,12% vì biên độ 4 nến quá hẹp. Hãy ưu tiên khung 1h, 4h, 1d.</div>
        <div class="mnt-rule"><b>2. Ưu tiên mẫu nén sát đáy</b>Búa ngược, Harami tăng, Đáy nhíp có tỷ lệ thắng ổn định hơn nhóm đuổi giá vì điểm vào gần vùng hỗ trợ.</div>
        <div class="mnt-rule"><b>3. Tránh FOMO theo mẫu đã chạy xa</b>Ba chàng lính trắng, Marubozu tăng, Outside Bar tăng dễ gặp nhịp chốt lời ngay sau khi hình thành; nên chờ nhịp hồi test lại.</div>
        <div class="mnt-rule"><b>4. Bắt buộc cắt lỗ dưới đáy mẫu</b>Nến Búa có tỷ lệ thắng cao (~55% trên 1h) nhưng vẫn lỗ trung bình nếu gặp cú sập mạnh — luôn đặt SL dưới râu dưới.</div>
        <div class="mnt-rule"><b>5. Luôn chờ xác nhận &amp; hội tụ 4 lớp</b>Chỉ ưu tiên khi: sát hỗ trợ 24 nến + nến sau đóng vượt giá đóng mẫu + Vol ≥ 1,5× TB20 + RSI chưa quá mua (&lt; 70).</div>''',
    'MA': 'mau-nen-tang',
    'TEN_HUONG': 'tăng',
    'MUI_TEN': 'const arr = \'<path d="M5 10 L15 24" stroke="#93a0b2" stroke-width="1.3" stroke-dasharray="2,2"/>\';',
    'SVG_MAP': r'''    doji_chuon_chuon: arr + C(44, 15, 13, 49, 14, 14),
    bua:              arr + C(44, 21, 13, 49, 15, 13),
    bua_nguoc:        arr + C(44, 46, 10, 49, 39, 13),
    marubozu_tang:    C(40, 47, 47, 10, 10, 15),
    rau_duoi:         C(40, 22, 14, 48, 17, 13),
    nhan_chim_tang:   arr + C(32, 22, 18, 40, 35, 11) + C(50, 41, 10, 45, 13, 13),
    harami_tang:      arr + C(31, 11, 8, 48, 45, 13) + C(50, 34, 21, 38, 24, 10),
    xuyen_tang:       arr + C(31, 12, 9, 44, 41, 12) + C(50, 46, 18, 49, 22, 12),
    day_nhip:         arr + C(31, 15, 12, 47, 42, 11) + C(50, 42, 14, 47, 18, 11),
    outside_tang:     C(30, 23, 19, 38, 34, 10) + C(50, 42, 8, 48, 11, 13),
    duong_sat_tang:   arr + C(30, 11, 9, 47, 45, 12) + C(51, 45, 9, 47, 11, 12),
    sao_mai:          arr + C(22, 12, 9, 40, 37, 10) + C(40, 44, 37, 49, 41, 9) + C(58, 39, 13, 42, 16, 10),
    sao_mai_doji:     arr + C(22, 12, 9, 40, 37, 10) + C(40, 44, 38, 49, 43.5, 10) + C(58, 39, 13, 42, 16, 10),
    ba_linh_trang:    C(20, 48, 33, 50, 35, 10) + C(40, 39, 21, 42, 23, 10) + C(60, 27, 9, 30, 11, 10),
    ba_trong_tang:    arr + C(22, 14, 11, 46, 43, 10) + C(40, 35, 23, 38, 26, 9) + C(58, 26, 8, 29, 10, 10),
    ba_ngoai_tang:    arr + C(22, 25, 22, 41, 38, 9) + C(40, 42, 18, 45, 20, 10) + C(58, 22, 8, 25, 10, 10),
    fakey_tang:       C(22, 15, 12, 40, 37, 10) + C(40, 33, 21, 37, 25, 9) + C(58, 36, 14, 49, 18, 10),
    ba_nhip_tang:     C(12, 46, 15, 48, 18, 8) + C(26, 22, 19, 31, 28, 7) + C(39, 27, 24, 36, 33, 7) + C(52, 32, 29, 41, 38, 7) + C(67, 36, 8, 40, 10, 9),''',
    'SVG_MD': '40, 40, 12, 48, 16, 14',
    'SHORT': 'ok">',
    'NEU': 'nếu ',
    'QUY_TAC_DO': 'Quy tắc đo: vào giá mở nến sau mẫu, giữ',
    'GIU': '· giữ',
    'XH_TAG': "const xhTag = x.can_xh === 'giam' ? 'Cần sau nhịp giảm' : (x.can_xh === 'tang' ? 'Trong nhịp tăng' : 'Mọi bối cảnh');",
    'PILL': 'ok',
    'LA_TANG': 'true',
    'DIEM_VAO': 'Điểm vào:',
    'CHIEU': 'Long',
    'BOX': "box('",
}

_tai_nen_binance = C.tai_nen_binance     # kiem thu thay ham nay bang nen gia lap


def _do_khung_lon(goc=None):
    return C.do_khung_lon(HUONG, goc)


def api_du_lieu(q):
    return C.api_du_lieu(q, HUONG, CHI_TIET_TANG, 'Đảo chiều đáy')


def api_quet(q):
    return C.api_quet(q, HUONG, CHI_TIET_TANG, _tai_nen_binance)


def api_ai_nhan_dinh(q):
    return C.api_ai_nhan_dinh(q, _tai_nen_binance)


TRANG = C.tao_trang(
    ma='mau-nen-tang', ten='Mẫu hình nến tăng', icon=ICON, thu_tu=12, tien_to='mnt', chu=CHU,
    get={'du_lieu': api_du_lieu, 'quet': api_quet, 'ai_nhan_dinh': api_ai_nhan_dinh},
)
