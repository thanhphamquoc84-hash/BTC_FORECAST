# -*- coding: utf-8 -*-
"""Chay tu thu muc goc: python .claude/skills/nhan-dinh-coin/xuat.py ID
Ghi ho so NotebookLM cua coin va xuat infographic cua ban nhan dinh ID ra reports/infographic/."""
import os, sys
GOC = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(GOC, 'giao_dien'))
import ho_so_coin as HS  # noqa: E402
import mau_infographic as MI  # noqa: E402
import nhan_dinh_coin as N  # noqa: E402

i = int(sys.argv[1])
try:
    print('Ho so:', HS.luu(N.xem(i)['sym'])['ten'])
except Exception as e:      # noqa: BLE001 - Drive loi thi van xuat infographic
    print('HO SO LOI:', e)
ten, html = MI.lap(i)
thu_muc = os.path.join(GOC, 'reports', 'infographic')
os.makedirs(thu_muc, exist_ok=True)
with open(os.path.join(thu_muc, ten), 'w', encoding='utf-8') as f:
    f.write(html)
print('Infographic:', os.path.join(thu_muc, ten))
