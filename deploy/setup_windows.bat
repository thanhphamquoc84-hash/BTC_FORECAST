@echo off
REM Cai dat lan dau tren Windows. Chay file nay trong thu muc btc_forecast.
cd /d %~dp0\..
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
if not exist .env copy .env.example .env
echo.
echo === Mo file .env, dien TELEGRAM_BOT_TOKEN va TELEGRAM_CHAT_ID, roi nhan phim bat ky ===
pause
python run.py selftest
python run.py init
python run.py train
python run.py forecast
echo.
echo Xong. Chay deploy\run_daemon_windows.bat de he thong chay 24/7.
pause
