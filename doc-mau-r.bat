@echo off
rem Opens the page for the random sample of plant and paper pairs. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet nhan\nhom-r.csv --translation nhan\nhom-r-dich.json --port 8772
pause
