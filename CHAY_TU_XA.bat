@echo off
REM BTC_FORECAST - Mo phan mem tren dien thoai o bat ky dau (4G/Wi-Fi khac), dang nhap bang MAT KHAU RIENG (khong dung Google)
REM May chu chi nghe 127.0.0.1 cong 8778; Cloudflare Tunnel dua link https://...trycloudflare.com ra ngoai.
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

set "PY=_python\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [LOI] Khong tim thay Python: can _python\ hoac .venv\.
  pause
  exit /b 1
)

set "CF=cloudflared"
if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" set "CF=C:\Program Files (x86)\cloudflared\cloudflared.exe"
if exist "C:\Program Files\cloudflared\cloudflared.exe" set "CF=C:\Program Files\cloudflared\cloudflared.exe"

if not exist "data\mang_noi_bo.json" (
  echo Lan dau: dat mat khau de vao tu dien thoai (it nhat 10 ky tu, go khong hien chu^).
  "%PY%" giao_dien\khung.py --dat_mat_khau
  if not exist "data\mang_noi_bo.json" (
    echo [LOI] Chua dat duoc mat khau.
    pause
    exit /b 1
  )
)

echo ============================================================
echo  BTC_FORECAST - TRUY CAP TU XA (mat khau rieng)
echo  Doi mat khau: "%PY%" giao_dien\khung.py --dat_mat_khau
echo ============================================================
echo [1/2] Khoi dong may chu cong 8778...
start "BTC_FORECAST_TU_XA" /min "%PY%" giao_dien\khung.py --tu_xa --cong 8778 --khong_mo %*
timeout /t 2 /nobreak >nul

echo [2/2] Mo Cloudflare Tunnel. Tim dong co link https://....trycloudflare.com ben duoi va mo tren dien thoai:
echo.
"%CF%" tunnel --no-autoupdate --url http://127.0.0.1:8778
pause
endlocal
