@echo off
REM BTC_FORECAST - xem Du bao coin tren dien thoai trong MANG NHA (chi xem, can mat khau). Dong cua so nay = tat.
REM Cong rieng 8767; giao dien thuong 8766 (CHAY_GIAO_DIEN.bat) van chi may nay, khong doi.
REM Rui ro: HTTP khong ma hoa -> chi dung Wi-Fi nha tin cay. Chi tiet: docs\P4_GIAO_DIEN.md
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set PY=_python\python.exe
if not exist "%PY%" set PY=.venv\Scripts\python.exe
if not exist "%PY%" (
  echo Chua co Python: can thu muc _python\ hoac .venv\ trong %~dp0
  pause
  exit /b 1
)
if not exist "data\mang_noi_bo.json" (
  echo Lan dau: dat mat khau de dien thoai dang nhap.
  "%PY%" giao_dien\khung.py --dat_mat_khau
  if errorlevel 1 ( pause & exit /b 1 )
)
echo Lan dau Windows co the hoi cho phep qua tuong lua: chi tick "Private networks" (mang rieng), KHONG tick "Public".
"%PY%" giao_dien\khung.py --mang_noi_bo --cong 8767 --khong_mo
pause
