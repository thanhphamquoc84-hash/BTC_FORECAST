@echo off
REM BTC_FORECAST - mo giao dien Du bao coin (http://127.0.0.1:8766). Dong cua so nay de tat.
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set PY=_python\python.exe
if not exist "%PY%" set PY=.venv\Scripts\python.exe
if not exist "%PY%" (
  echo Chua co Python: can thu muc _python\ hoac .venv\ trong %~dp0
  pause
  exit /b 1
)
"%PY%" giao_dien\khung.py %*
