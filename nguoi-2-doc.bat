@echo off
rem Second reader: the 230 items of group V in another order. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet nhan\nguoi-2\nhom-v.csv --translation nhan\nhom-v-dich.json --port 8774
pause
