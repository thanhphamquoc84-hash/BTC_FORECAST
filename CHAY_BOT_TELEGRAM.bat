@echo off
REM BTC_FORECAST - bot Telegram CHI DOC (/btc, /xuhuong, /canhbao, /suckhoe) + giam sat may/lich. Dong cua so nay de tat.
REM Thu ket noi truoc:  CHAY_BOT_TELEGRAM.bat --kiem
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
set PY=.venv\Scripts\python.exe
if not exist "%PY%" set PY=_python\python.exe
if not exist "%PY%" (
  echo Chua co Python: can thu muc .venv\ hoac _python\ trong %~dp0
  pause
  exit /b 1
)
"%PY%" lavita_bot_telegram.py %*
if not "%1"=="" pause
