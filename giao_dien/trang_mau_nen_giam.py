# -*- coding: utf-8 -*-
r"""
BTC_FORECAST - TRANG NGHIEN CUU CHUYEN SAU 18 MAU HINH NEN GIAM (chi thu vien chuan)

Noi dung:
  1. Thu vien 18 mau hinh nen giam (1 nen, 2 nen, 3 nen, 5 nen) kem hinh ve SVG minh hoa,
     quy tac toan hoc theo ATR, tam ly cung cau, diem vao Short / cat lo (SL) / xac nhan & phu dinh.
  2. So lieu kiem thu lich su chieu Short tren BTCUSDT that (doc reports/nghien_cuu/mau_hinh_nen.json
     cho toan lich su 5m/15m/1h, tu do 4h/1d toan lich su va tach rieng 2025 / 2026 / Gop 25-26
     cho 15m/1h/4h/1d tu data/btc.sqlite & data/nen_ngan.sqlite che do chi doc mode=ro, co cache mtime).
  3. Bo quet truc tiep (Live Scanner) cac mau hinh nen giam vua xuat hien tu Binance Spot,
     gan truc tiep so lieu 2025 / 2026 / Gop 25-26, PF va diem vao/SL vao tung mau.
  4. Bang xep hang so sanh va 5 nguyen tac thuc chien chieu Short.
"""
import os, sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">%s</svg>'
ICON = SVG % '<path d="M5 4v10"/><rect x="3" y="6" width="4" height="5" rx="1"/><path d="M12 6v11"/><rect x="10" y="8" width="4" height="6" rx="1"/><path d="M19 9v10"/><rect x="17" y="11" width="4" height="5" rx="1"/><path d="M3 21h18"/>'


# Thong tin chuyen sau cho 18 mau hinh nen giam (khop ma trong giao_dien/mau_hinh_nen.py)
CHI_TIET_GIAM = {
    'doji_bia_mo': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Thân ≤ 10% biên độ, râu trên ≥ 60% biên độ, râu dưới ≤ 10%, biên độ ≥ 0,3 ATR; sau nhịp tăng 5 nến ≥ 1 ATR.',
        diem_vao='Chờ nến sau đóng đỏ dưới đáy thân Doji bia mộ (xác nhận phe bán kiểm soát).',
        cat_lo='Đặt SL ngay trên đỉnh râu trên (cộng đệm 0,2–0,3 ATR).',
        luu_y='Rất sắc nét khi xuất hiện sát kháng cự 24 nến hoặc vùng quá mua (RSI > 70) kèm khối lượng lớn.',
    ),
    'nguoi_treo_co': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Sau nhịp tăng ≥ 1 ATR, râu dưới dài ≥ 2× thân, râu trên ≤ 25% biên độ, biên độ ≥ 0,3 ATR.',
        diem_vao='BẮT BUỘC chờ nến sau đóng đỏ dưới giá đóng nến Người treo cổ mới xem xét Short.',
        cat_lo='SL trên đỉnh cao nhất của nến Người treo cổ.',
        luu_y='Dễ gây bẫy nếu vào sớm trong uptrend mạnh vì râu dưới cũng có thể là lực mua đỡ tiếp.',
    ),
    'sao_bang': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Sau nhịp tăng ≥ 1 ATR, râu trên dài ≥ 2× thân, râu dưới ≤ 25% biên độ, biên độ ≥ 0,3 ATR.',
        diem_vao='Short khi nến sau đóng thấp hơn giá đóng Sao băng hoặc đặt limit retest 30–50% râu trên.',
        cat_lo='SL ngay trên đỉnh râu trên của nến Sao băng.',
        luu_y='Mẫu đảo chiều đỉnh kinh điển; cực hiệu quả khi quét thanh khoản vượt nhẹ kháng cự rồi rút râu xả mạnh.',
    ),
    'marubozu_giam': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến đỏ thân ≥ 90% biên độ, biên độ ≥ 0,8 ATR, hầu như không có râu trên/dưới.',
        diem_vao='Tránh Short đuổi ngay đáy nến; ưu tiên chờ giá hồi kỹ thuật về 30–50% thân nến đỏ.',
        cat_lo='SL trên giá mở cửa (đỉnh) nến Marubozu giảm.',
        luu_y='Short đuổi ngay sau cây nến xả dài dễ bị giật hồi (short squeeze) trong ngắn hạn.',
    ),
    'rau_tren': dict(
        loai='dao_chieu',
        ten_loai='Râu trên (tín hiệu yếu)',
        quy_tac='Râu trên ≥ 2× thân, râu dưới ≤ 25% biên độ nhưng KHÔNG nằm ở cuối nhịp tăng rõ.',
        diem_vao='Không đánh độc lập; chỉ dùng làm tín hiệu phụ khi giá chạm kháng cự ngang hoặc EMA50/EMA200.',
        cat_lo='SL trên đỉnh râu trên.',
        luu_y='Nhiều tín hiệu nhiễu khi thị trường đi ngang; luôn cần thêm yếu tố kháng cự và khối lượng.',
    ),
    'nhan_chim_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh (thân ≥ 0,1 ATR), nến 2 đỏ có thân lớn hơn và bao trọn thân nến 1; sau nhịp tăng ≥ 1 ATR.',
        diem_vao='Vào Short khi giá hồi test 30–50% thân nến đỏ hoặc phá nhẹ đáy nến 2.',
        cat_lo='SL trên đỉnh cao nhất của cụm 2 nến.',
        luu_y='Độ tin cậy tăng mạnh khi nến 2 có khối lượng ≥ 1,5× TB20 và xuất hiện trong xu hướng giảm khung lớn.',
    ),
    'harami_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR), nến 2 đỏ thân nhỏ (≤ 50% thân nến 1) nằm gọn trong thân nến 1; sau nhịp tăng.',
        diem_vao='Vào Short sát đỉnh khi nến 3 phá đáy nến 2 (hình thành Ba nến trong giảm).',
        cat_lo='SL trên đỉnh nến 1 (nến mẹ xanh).',
        luu_y='Điểm dừng lỗ gọn sát đỉnh, phù hợp rình đảo chiều khi đà tăng hụt hơi.',
    ),
    'may_den': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR), nến 2 đỏ mở sát/trên giá đóng nến 1 và đóng dưới 50% thân nến 1; sau nhịp tăng.',
        diem_vao='Vào Short khi nến 3 xác nhận đóng thấp hơn nến 2 hoặc hồi nhẹ về vùng 50% thân nến 1.',
        cat_lo='SL trên đỉnh cao nhất của 2 nến.',
        luu_y='Đối xứng với Xuyên tăng; cảnh báo sớm phe bán đã áp đảo tại vùng đỉnh cục bộ.',
    ),
    'dinh_nhip': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh, nến 2 đỏ (thân đều ≥ 0,2 ATR) có đỉnh gần bằng nhau (chênh ≤ 0,1 ATR); sau nhịp tăng.',
        diem_vao='Vào Short sau khi nến 2 đóng đỏ dứt khoát hoặc nến 3 phá đáy nến 2.',
        cat_lo='SL ngay trên vùng đỉnh kép của 2 nến.',
        luu_y='Rất rõ ràng khi trùng vùng kháng cự cũ — giá bị từ chối 2 lần liên tiếp tại cùng mức.',
    ),
    'outside_giam': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='Nến 2 đỏ (biên độ ≥ 0,8 ATR) quét cả đỉnh và đáy nến 1 rồi đóng cửa thủng đáy nến 1.',
        diem_vao='Chờ hồi test lại vùng đáy nến 1 bị phá rồi vào Short để tối ưu tỷ lệ R:R.',
        cat_lo='SL trên đỉnh nến Outside Bar (hoặc trên 50% thân nếu nến quá dài).',
        luu_y='Thể hiện cú đảo chiều thanh khoản rất mạnh; hiệu quả cao trên khung 4h/1d trong pha giảm.',
    ),
    'duong_sat_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Hai nến thân dài ≥ 0,8 ATR (xanh rồi đỏ), thân ≥ 65% biên độ, tỷ lệ thân 0,75–1,33; sau nhịp tăng.',
        diem_vao='Vào Short khi nến đỏ đóng cửa hoàn chỉnh hoặc hồi nhẹ về nửa dưới thân nến đỏ.',
        cat_lo='SL trên đỉnh cụm 2 nến.',
        luu_y='Đảo chiều chữ V ngược rất dứt khoát, cho thấy cú bứt phá trước đó bị phủ nhận hoàn toàn.',
    ),
    'sao_hom': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nến 1 xanh dài (≥ 0,6 ATR) → nến 2 thân nhỏ (≤ 35% nến 1) ở vùng đỉnh → nến 3 đỏ đóng dưới nửa thân nến 1.',
        diem_vao='Vào Short khi nến 3 đóng cửa xác nhận hoặc chờ hồi nhẹ 1/3 thân nến 3.',
        cat_lo='SL trên đỉnh cao nhất của nến giữa (nến 2).',
        luu_y='Cấu trúc phân phối 3 bước kinh điển; đáng tin cậy nhất ở khung 1h, 4h, 1d.',
    ),
    'sao_hom_doji': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Giống Sao hôm nhưng nến giữa là Doji (thân ≤ 10% biên độ), báo hiệu lực mua cạn kiệt hẳn ở đỉnh.',
        diem_vao='Vào Short ngay khi nến 3 đóng dưới 50% thân nến xanh đầu tiên.',
        cat_lo='SL trên đỉnh râu nến Doji giữa.',
        luu_y='Biến thể sắc nét hơn Sao hôm thường, đặc biệt mạnh khi xuất hiện tại kháng cự khung lớn.',
    ),
    'ba_qua_den': dict(
        loai='tiep_dien',
        ten_loai='Động lượng / Phá vỡ',
        quy_tac='3 nến đỏ thân dài liên tiếp (≥ 0,5 ATR), râu dưới ≤ 30% thân, mỗi nến mở trong thân trước và đóng thấp hơn.',
        diem_vao='Tránh Short đuổi ngay sau cây thứ 3 (dễ nảy hồi kỹ thuật); chờ 1–2 nến hồi giữ dưới đỉnh cây 2.',
        cat_lo='SL trên đỉnh cây đỏ đầu tiên hoặc đỉnh cây 2.',
        luu_y='Xác nhận phe bán nắm thế chủ động rõ rệt, nhưng điểm vào đẹp nhất là sau nhịp hồi đầu tiên.',
    ),
    'ba_trong_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Cụm Harami giảm (nến 1–2) kèm nến 3 đỏ đóng cửa thấp hơn giá mở của nến xanh đầu tiên; sau nhịp tăng.',
        diem_vao='Vào Short khi nến 3 đóng cửa (mẫu đã tự tích hợp nến xác nhận).',
        cat_lo='SL trên đỉnh nến 1.',
        luu_y='Cấu trúc chắc chắn hơn Harami giảm đơn lẻ vì phe bán đã phá vỡ hoàn toàn nến xanh đầu.',
    ),
    'ba_ngoai_giam': dict(
        loai='dao_chieu',
        ten_loai='Đảo chiều đỉnh',
        quy_tac='Nhấn chìm giảm (nến 1–2) kèm nến 3 đỏ đóng thấp hơn giá đóng nến 2; sau nhịp tăng.',
        diem_vao='Ưu tiên chờ hồi test vùng đáy nến 1 để có điểm Short tốt hơn thay vì đuổi sau 2 nến đỏ.',
        cat_lo='SL trên đỉnh cụm nến 1–2.',
        luu_y='Xác nhận xu hướng giảm ngắn hạn rõ ràng, hiệu quả tốt hơn khi thuận xu hướng 4h/1d.',
    ),
    'fakey_giam': dict(
        loai='pha_vo',
        ten_loai='Bẫy giá / Phá giả',
        quy_tac='Inside Bar (nến 1–2, nến mẹ ≥ 0,6 ATR) rồi nến 3 quét râu vượt đỉnh nến 2 bẫy phe mua và rút xuống đóng đỏ ≤ giữa nến 2.',
        diem_vao='Vào Short khi nến 3 đóng đỏ hoặc khi giá phá đáy nến 2.',
        cat_lo='SL ngay trên đỉnh râu quét của nến 3.',
        luu_y='Cực hiệu quả khi bẫy bò (bull trap) xảy ra ngay tại kháng cự hoặc biên trên vùng đi ngang.',
    ),
    'ba_nhip_giam': dict(
        loai='tiep_dien',
        ten_loai='Tiếp diễn xu hướng giảm',
        quy_tac='Nến 1 đỏ dài (≥ 0,8 ATR) → 3 nến nhỏ (thân ≤ 65% nến 1) hồi gọn trong biên nến 1 → nến 5 đỏ (≥ 0,6 ATR) đóng phá đáy nến 1.',
        diem_vao='Vào Short thuận đà khi nến 5 đóng cửa thủng đáy nến 1.',
        cat_lo='SL trên đỉnh cao nhất của 3 nến hồi giữa.',
        luu_y='Mẫu tiếp diễn xu hướng giảm kinh điển — đặc biệt lợi hại trong thị trường gấu như năm 2026.',
    ),
}


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mau_nen_chung as C  # noqa: E402

HUONG = -1
# Noi dung giao dien rieng cua trang (dien vao [[KHOA]] trong khuon mau_nen_chung.HTML_MAU / JS_MAU)
CHU = {
    'PHU_DE': 'Nghiên cứu đảo chiều đỉnh &amp; tiếp diễn giảm, kiểm nghiệm chiều Short trên BTCUSDT thật và quét trực tiếp Binance',
    'VIEN_QUET': 'var(--er)',
    'VIEN_QT': 'var(--er)',
    'CHIEU_NGOAC': 'Thắng sau phí (Short) ',
    'GIU_NEN': 'Short giữ 4 nến',
    'KEM_SO_LIEU': 'gần nhất kèm số liệu kiểm nghiệm 2025–2026.',
    'KIEM_CHUNG': 'kiểm chứng (chiều Short)</span>',
    'DAO_CHIEU': 'Đảo chiều đỉnh',
    'O_TIM': '<input id="mntTim" type="search" placeholder="Tìm nhanh (vd: sao băng, sao hôm, nhấn chìm, quạ đen…)" style="max-width:290px;margin-left:auto" oninput="mntVe()">',
    'CMT_QT': 'thuc chien chieu Short -->',
    'TIEU_DE_QT': '<h2>5 nguyên tắc thực chiến khi giao dịch mẫu hình nến giảm</h2>',
    'QUY_TAC': r'''<div class="mnt-rule"><b>1. Thuận xu hướng khung lớn là yếu tố số 1</b>Mẫu nến giảm phát huy sức mạnh vượt trội khi khung 4h/1d đang giảm (như năm 2026); ngược lại dễ bị quét SL khi đứng ngược uptrend mạnh.</div>
        <div class="mnt-rule"><b>2. Tránh Short đơn lẻ ở khung 5m / 15m</b>Biên độ 4 nến khung nhỏ thường không đủ bù phí + trượt giá 0,12%. Hãy lấy tín hiệu từ khung 1h, 4h, 1d rồi mới xuống khung nhỏ tối ưu giá vào.</div>
        <div class="mnt-rule"><b>3. Không Short đuổi sau nến xả quá dài</b>Sau Marubozu giảm hoặc Ba con quạ đen, giá thường giật hồi kỹ thuật (short squeeze). Hãy kiên nhẫn chờ hồi test 30–50% thân nến rồi mới vào.</div>
        <div class="mnt-rule"><b>4. Luôn đặt SL trên đỉnh mẫu nến</b>Crypto có biên độ giật râu quét thanh khoản rất gắt; mọi lệnh Short theo Sao băng, Nhấn chìm giảm hay Fakey giảm đều bắt buộc đặt SL ngay trên đỉnh mẫu.</div>
        <div class="mnt-rule"><b>5. Ưu tiên hội tụ kháng cự + quá mua</b>Tín hiệu đẹp nhất khi mẫu nến giảm xuất hiện sát đỉnh 24 nến / vùng kháng cự cũ, kèm Vol ≥ 1,5× TB20 và RSI đang vùng cao (&gt; 65–70).</div>''',
    'MA': 'mau-nen-giam',
    'TEN_HUONG': 'giảm',
    'MUI_TEN': 'const arr = \'<path d="M5 46 L15 32" stroke="#93a0b2" stroke-width="1.3" stroke-dasharray="2,2"/>\';',
    'SVG_MAP': r'''    doji_bia_mo:    arr + C(44, 42, 7, 45, 43, 14),
    sao_bang:       arr + C(44, 37, 7, 46, 43, 13),
    nguoi_treo_co:  arr + C(44, 14, 10, 49, 20, 13),
    marubozu_giam:  C(40, 10, 10, 47, 47, 15),
    rau_tren:       C(40, 36, 8, 46, 42, 13),
    nhan_chim_giam: arr + C(32, 34, 18, 39, 21, 11) + C(50, 13, 9, 47, 43, 13),
    harami_giam:    arr + C(31, 45, 8, 48, 11, 13) + C(50, 22, 18, 36, 33, 10),
    may_den:        arr + C(31, 44, 10, 47, 14, 12) + C(50, 10, 8, 38, 35, 12),
    dinh_nhip:      arr + C(31, 41, 9, 44, 14, 11) + C(50, 14, 9, 43, 39, 11),
    outside_giam:   C(30, 34, 18, 38, 22, 10) + C(50, 12, 8, 48, 44, 13),
    duong_sat_giam: arr + C(30, 45, 9, 47, 11, 12) + C(51, 11, 9, 47, 45, 12),
    sao_hom:        arr + C(22, 44, 16, 47, 19, 10) + C(40, 12, 7, 20, 16, 9) + C(58, 18, 15, 44, 41, 10),
    sao_hom_doji:   arr + C(22, 44, 16, 47, 19, 10) + C(40, 13, 7, 19, 13.5, 10) + C(58, 18, 15, 44, 41, 10),
    ba_qua_den:     C(20, 10, 8, 24, 22, 10) + C(40, 18, 16, 36, 34, 10) + C(60, 30, 28, 49, 46, 10),
    ba_trong_giam:  arr + C(22, 43, 11, 46, 14, 10) + C(40, 22, 19, 34, 31, 9) + C(58, 30, 27, 48, 46, 10),
    ba_ngoai_giam:  arr + C(22, 33, 15, 36, 18, 9) + C(40, 14, 11, 39, 36, 10) + C(58, 34, 31, 49, 47, 10),
    fakey_giam:     C(22, 42, 16, 45, 19, 10) + C(40, 34, 20, 36, 24, 9) + C(58, 21, 7, 42, 39, 10),
    ba_nhip_giam:   C(12, 10, 8, 41, 39, 8) + C(26, 35, 26, 38, 29, 7) + C(39, 30, 21, 33, 24, 7) + C(52, 25, 16, 28, 19, 7) + C(67, 20, 17, 49, 46, 9),''',
    'SVG_MD': '40, 14, 10, 48, 42, 14',
    'SHORT': 'ok">Short ',
    'NEU': 'nếu short ',
    'QUY_TAC_DO': 'Quy tắc đo chiều Short: bán tại giá mở nến sau mẫu, đóng sau',
    'GIU': '· Short',
    'XH_TAG': "const xhTag = x.can_xh === 'tang' ? 'Cần sau nhịp tăng' : (x.can_xh === 'giam' ? 'Trong nhịp giảm' : 'Mọi bối cảnh');",
    'PILL': 'er',
    'LA_TANG': 'false',
    'DIEM_VAO': 'Điểm vào (Short):',
    'CHIEU': 'Short',
    'BOX': "box('Short ",
}

_tai_nen_binance = C.tai_nen_binance     # kiem thu thay ham nay bang nen gia lap


def _do_khung_lon(goc=None):
    return C.do_khung_lon(HUONG, goc)


def api_du_lieu(q):
    return C.api_du_lieu(q, HUONG, CHI_TIET_GIAM, 'Đảo chiều đỉnh')


def api_quet(q):
    return C.api_quet(q, HUONG, CHI_TIET_GIAM, _tai_nen_binance)


def api_ai_nhan_dinh(q):
    return C.api_ai_nhan_dinh(q, _tai_nen_binance)


TRANG = C.tao_trang(
    ma='mau-nen-giam', ten='Mẫu hình nến giảm', icon=ICON, thu_tu=13, tien_to='mng', chu=CHU,
    get={'du_lieu': api_du_lieu, 'quet': api_quet, 'ai_nhan_dinh': api_ai_nhan_dinh},
)
