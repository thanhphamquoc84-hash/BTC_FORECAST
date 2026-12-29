# -*- coding: utf-8 -*-
"""Goi Google Gemini (giao_dien/trang_nen_truc_tiep.py): model qua tai / het han muc / ngung cap -> thu model ke tiep,
ghi ten model da tra loi vao nguon, nho model tot de lan sau goi truoc. Khong goi mang that."""
import io, json, os, sys, unittest, urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'giao_dien'))
import trang_nen_truc_tiep as NT   # noqa: E402


class _TraLoi(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def gia_mang(ket_qua):
    """ket_qua: dict model -> ma HTTP (int) hoac van ban tra ve (str)."""
    goi = []

    def urlopen(req, timeout=None):
        model = req.full_url.split('/models/')[1].split(':')[0]
        goi.append(model)
        kq = ket_qua.get(model, 404)
        if isinstance(kq, int):
            raise urllib.error.HTTPError(req.full_url, kq, 'loi', {}, io.BytesIO(b'{}'))
        return _TraLoi(json.dumps({'candidates': [{'content': {'parts': [{'text': kq}]}}]}).encode('utf-8'))
    return urlopen, goi


class TestGoiGemini(unittest.TestCase):
    def setUp(self):
        NT._GEMINI_TOT['model'] = None

    def test_khong_con_model_dong_2_5(self):
        self.assertFalse([m for m in NT.GEMINI_MODELS if m.startswith('gemini-2')])

    def test_bo_qua_model_qua_tai_va_ghi_ten_model(self):
        m = NT.GEMINI_MODELS
        urlopen, goi = gia_mang({m[0]: 503, m[1]: 429, m[2]: 404, m[3]: 'xin chào'})
        with mock.patch.object(NT.urllib.request, 'urlopen', urlopen):
            txt, nguon = NT._goi_gemini_nguon('k', 'p')
            self.assertEqual((txt, nguon), ('xin chào', 'Google Gemini (%s)' % m[3]))
            self.assertEqual(goi, list(m[:4]))
            del goi[:]
            self.assertEqual(NT._goi_gemini('k', 'p'), 'xin chào')          # lan sau goi model tot truoc
            self.assertEqual(goi, [m[3]])

    def test_loi_khac_dung_ngay_va_het_model_bao_loi(self):
        urlopen, goi = gia_mang({NT.GEMINI_MODELS[0]: 400})
        with mock.patch.object(NT.urllib.request, 'urlopen', urlopen):
            with self.assertRaises(RuntimeError) as e:
                NT._goi_gemini_nguon('k', 'p')
            self.assertEqual(len(goi), 1)
            self.assertIn('HTTP 400', str(e.exception))
        urlopen, goi = gia_mang({})
        with mock.patch.object(NT.urllib.request, 'urlopen', urlopen):
            with self.assertRaises(RuntimeError) as e:
                NT._goi_gemini_nguon('k', 'p')
            self.assertEqual(len(goi), len(NT.GEMINI_MODELS))
            self.assertIn('thử lại', str(e.exception))


if __name__ == '__main__':
    unittest.main()
