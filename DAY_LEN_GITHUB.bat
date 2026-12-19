@echo off
REM BTC_FORECAST - Day nhanh main len GitHub (se bat cua so dang nhap GitHub neu chua dang nhap)
setlocal
cd /d "%~dp0"
echo Dang day nhanh main len https://github.com/thanhphamquoc84-hash/BTC_FORECAST ...
echo (Neu cua so dang nhap GitHub hien len, bam "Sign in with your browser")
echo.
git push -u origin main
echo.
if errorlevel 1 (
  echo [LOI] Push chua thanh cong - xem thong bao loi o tren.
) else (
  echo [OK] Da day code len GitHub thanh cong! Bay gio co the chay lai O 1 tren Google Colab.
)
pause
endlocal
