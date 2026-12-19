@echo off
REM BTC_FORECAST - Dong bo an toan data/ va models/ len Google Drive cho Google Colab
REM   Bam dup (mac dinh)      : dong bo btc.sqlite + file .json + models/ (~1.45 GB)
REM   DONG_BO_DRIVE.bat daydu : dong bo them nen_ngan.sqlite (~2.38 GB, cho nghien cuu nen 5/15 phut)
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

set "DICH=C:\Users\PC\My Drive\BTC_FORECAST_DATA"
if not exist "C:\Users\PC\My Drive" (
  echo [LOI] Khong tim thay thu muc Google Drive: C:\Users\PC\My Drive
  echo Kiem tra Google Drive for Desktop da bat chua, hoac sua bien DICH trong file nay.
  pause
  exit /b 1
)

set "PY=_python\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [LOI] Khong tim thay Python: can _python\ hoac .venv\.
  pause
  exit /b 1
)

if not exist "%DICH%\data" mkdir "%DICH%\data"
if not exist "%DICH%\models" mkdir "%DICH%\models"

echo ========================================================
echo  DONG BO DU LIEU BTC_FORECAST LEN GOOGLE DRIVE
echo  Dich: %DICH%
echo ========================================================
echo.

echo [1/3] Sao luu an toan btc.sqlite (khong xung dot khi lich dang chay)...
"%PY%" -c "import os, shutil, sqlite3, tempfile; src=r'data\btc.sqlite'; dst=r'%DICH%\data\btc.sqlite'; tmp=os.path.join(tempfile.gettempdir(),'btcf_sync_btc.sqlite'); (os.path.exists(tmp) and os.remove(tmp)); c1=sqlite3.connect(src, timeout=30); c2=sqlite3.connect(tmp); c1.backup(c2); c2.close(); c1.close(); shutil.copy2(tmp, dst); os.remove(tmp); print('  OK ->', dst, round(os.path.getsize(dst)/1048576, 1), 'MB')"
if errorlevel 1 (
  echo [LOI] Khong sao luu duoc btc.sqlite.
  pause
  exit /b 1
)

if /i not "%~1"=="daydu" (
  echo   Bo qua nen_ngan.sqlite 2.4 GB - chay "DONG_BO_DRIVE.bat daydu" neu can tren Colab
  goto :sau_nen
)
if not exist "data\nen_ngan.sqlite" goto :sau_nen
echo [1b/3] Sao luu an toan nen_ngan.sqlite ^(chi copy neu co thay doi^)...
"%PY%" -c "import os, shutil, sqlite3, sys, tempfile; src=r'data\nen_ngan.sqlite'; dst=r'%DICH%\data\nen_ngan.sqlite'; (os.path.exists(dst) and abs(os.path.getmtime(src)-os.path.getmtime(dst))<2 and os.path.getsize(src)==os.path.getsize(dst)) and (print('  Bo qua (khong doi)'), sys.exit(0)); tmp=os.path.join(tempfile.gettempdir(),'btcf_sync_nen.sqlite'); (os.path.exists(tmp) and os.remove(tmp)); c1=sqlite3.connect(src, timeout=30); c2=sqlite3.connect(tmp); c1.backup(c2); c2.close(); c1.close(); shutil.copy2(tmp, dst); shutil.copystat(src, dst); os.remove(tmp); print('  OK ->', dst, round(os.path.getsize(dst)/1048576, 1), 'MB')"
:sau_nen

echo.
echo [2/3] Dong bo cac file JSON trong data\...
robocopy "data" "%DICH%\data" *.json /NFL /NDL /NJH /NJS /NC /NS
if %ERRORLEVEL% GEQ 8 (
  echo [LOI] Robocopy data\*.json that bai - ma %ERRORLEVEL%.
  pause
  exit /b 1
)

echo [3/3] Dong bo thu muc models\ (chi copy file moi/thay doi)...
robocopy "models" "%DICH%\models" /E /XF desktop.ini /NFL /NDL /NJH /NJS /NC /NS
if %ERRORLEVEL% GEQ 8 (
  echo [LOI] Robocopy models\ that bai - ma %ERRORLEVEL%.
  pause
  exit /b 1
)

echo.
echo ========================================================
echo  XONG! Google Drive tren may se tu tai len dam may.
echo  Tren Colab mount tai: /content/drive/MyDrive/BTC_FORECAST_DATA
echo ========================================================
if /i not "%~2"=="khong_dung" pause
endlocal & exit /b 0
