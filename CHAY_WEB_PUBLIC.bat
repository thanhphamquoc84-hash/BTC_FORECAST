@echo off
REM BTC_FORECAST - Chay Web App Public (cong 8778) + mo Cloudflare Tunnel HTTPS cho dien thoai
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
where cloudflared >nul 2>&1
if errorlevel 1 (
  if exist "C:\Program Files (x86)\cloudflared\cloudflared.exe" set "CF=C:\Program Files (x86)\cloudflared\cloudflared.exe"
  if exist "C:\Program Files\cloudflared\cloudflared.exe" set "CF=C:\Program Files\cloudflared\cloudflared.exe"
)

echo ============================================================
echo  BTC_FORECAST - WEB APP PUBLIC (Google Sign-In + Admin duyet)
echo  - Quan tri / duyet user tai may nay: http://127.0.0.1:8778/#nguoi-dung
echo ============================================================
echo.

if not exist "%CF%" (
  where cloudflared >nul 2>&1
  if errorlevel 1 (
    echo [Canh bao] Chua thay cloudflared - chi chay may chu cuc bo cong 8778.
    "%PY%" giao_dien\khung.py --public --cong 8778 --khong_mo %*
    pause
    exit /b 0
  )
)

echo [1/2] Khoi dong may chu Web App Public o cong 8778...
start "BTC_FORECAST_WEB_PUBLIC" /min "%PY%" giao_dien\khung.py --public --cong 8778 --khong_mo %*
timeout /t 2 /nobreak >nul

echo [2/2] Mo Cloudflare Tunnel HTTPS (copy link https://...trycloudflare.com mo tren dien thoai):
echo       (Nho them link do vao Authorized JavaScript origins trong Google Cloud Console!)
echo.
"%CF%" tunnel --url http://127.0.0.1:8778
pause
endlocal
