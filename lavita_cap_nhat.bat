@echo off
REM LAVITA - cap nhat du bao coin 1 lan (Lich Windows "LAVITA_DU_BAO_COIN" goi file nay moi gio). Bat / tat tren trang "Du bao coin".
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
".venv\Scripts\python.exe" lavita_cap_nhat.py >nul 2>&1
