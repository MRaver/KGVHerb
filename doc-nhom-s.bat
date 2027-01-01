@echo off
rem Opens the page for the 107 short items about wrong citations. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet nhan\nhom-s.csv --translation nhan\nhom-s-dich.json --port 8770
pause
