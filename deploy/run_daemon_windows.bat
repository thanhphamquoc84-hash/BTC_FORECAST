@echo off
REM Chay he thong 24/7, tu khoi dong lai neu loi.
REM Tu chay khi bat may: Task Scheduler > Create Task > Trigger "At startup" > Action: file nay.
cd /d %~dp0\..
call .venv\Scripts\activate
:loop
python run.py daemon
echo Daemon dung, khoi dong lai sau 30 giay...
timeout /t 30
goto loop
