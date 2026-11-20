@echo off
REM BTC_FORECAST - chay TOAN BO kiem thu: unittest (thu muc tests) + cac selftest du lieu gia. Khong can mang, khong dung CSDL that.
REM   CHAY_TEST.bat         : day du (them "run.py selftest" huan luyen 3 coin x 6 khung, tong ~40 phut)
REM   CHAY_TEST.bat nhanh   : bo qua "run.py selftest" (~20 phut)
REM Log tung buoc: logs\test_*.log ; cuoi cung in bang tom tat DAT / TRUOT. Ma thoat = so buoc truot.
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
if not exist logs mkdir logs

REM Python cho unittest: _python (thu vien chuan) -> .venv -> LAVITA_COIN_PY
REM Python co pandas cho selftest: bien LAVITA_COIN_PY -> .venv
if "%LAVITA_COIN_PY%"=="" if exist ".venv\Scripts\python.exe" set "LAVITA_COIN_PY=%~dp0.venv\Scripts\python.exe"
set "PY=_python\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=%LAVITA_COIN_PY%"
if not exist "%PY%" goto :khong_py

set DAT=0
set TRUOT=0
set BO=0
set "TOM=logs\test_tom_tat.txt"
if exist "%TOM%" del "%TOM%"

call :buoc unittest "unittest thu muc tests" "%PY%" -m unittest discover -s tests -v

if "%LAVITA_COIN_PY%"=="" goto :khong_venv
if not exist "%LAVITA_COIN_PY%" goto :khong_venv
call :buoc trendselftest "run.py trendselftest" "%LAVITA_COIN_PY%" run.py trendselftest
call :buoc rsselftest "run.py rsselftest" "%LAVITA_COIN_PY%" run.py rsselftest
call :buoc reboundselftest "run.py reboundselftest" "%LAVITA_COIN_PY%" run.py reboundselftest
call :buoc liqselftest "run.py liqselftest" "%LAVITA_COIN_PY%" run.py liqselftest
call :buoc kiem_dinh_lui "lavita_kiem_dinh_lui.py --tu_kiem" "%LAVITA_COIN_PY%" lavita_kiem_dinh_lui.py --tu_kiem
call :buoc mo_phong "lavita_mo_phong.py --tu_kiem" "%LAVITA_COIN_PY%" lavita_mo_phong.py --tu_kiem
if /i "%~1"=="nhanh" goto :bo_selftest
call :buoc selftest "run.py selftest - toan he thong" "%LAVITA_COIN_PY%" run.py selftest
goto :tong

:bo_selftest
echo.
echo [BO QUA] run.py selftest - che do nhanh
echo   [BO QUA] run.py selftest - che do nhanh>> "%TOM%"
set /a BO+=1
goto :tong

:khong_venv
echo.
echo [BO QUA] cac selftest can pandas: chua co .venv va chua dat LAVITA_COIN_PY
echo   [BO QUA] selftest can pandas - chua co .venv>> "%TOM%"
set /a BO+=1
goto :tong

:khong_py
echo Chua co Python: can _python\ hoac .venv\ trong %~dp0 - hoac dat bien LAVITA_COIN_PY
endlocal & exit /b 99

:tong
echo.
echo ================= TOM TAT =================
type "%TOM%"
echo -------------------------------------------
echo DAT: %DAT%   TRUOT: %TRUOT%   BO QUA: %BO%
if "%TRUOT%"=="0" echo KET QUA: TAT CA DAT
if not "%TRUOT%"=="0" echo KET QUA: CO BUOC TRUOT - xem logs\test_*.log
echo ===========================================
endlocal & exit /b %TRUOT%

:buoc
REM %1 = ma (ten file log), %2 = ten hien thi, %3.. = lenh
set "LOG=logs\test_%~1.log"
set "TEN=%~2"
set "T0=%TIME%"
echo.
echo ^>^>^> %TEN% ...
"%~3" %4 %5 %6 %7 %8 %9 > "%LOG%" 2>&1
set MA=%ERRORLEVEL%
if "%MA%"=="0" goto :buoc_dat
set /a TRUOT+=1
echo     TRUOT - ma %MA% - log %LOG% - 15 dong cuoi:
powershell -NoProfile -Command "Get-Content -Tail 15 -Encoding UTF8 '%LOG%'"
echo   [TRUOT] %TEN% - ma %MA% - %LOG%>> "%TOM%"
exit /b 0
:buoc_dat
set /a DAT+=1
echo     DAT - bat dau %T0% xong %TIME% - log %LOG%
echo   [DAT]   %TEN%>> "%TOM%"
exit /b 0
