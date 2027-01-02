@echo off
rem Second reader: 10 items to practise on. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet nhan\nguoi-2\tap.csv --translation nhan\nguoi-2\tap-dich.json --port 8773
pause
