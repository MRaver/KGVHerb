@echo off
rem Opens the page for reading the abstracts of group V. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet nhan\nhom-v.csv --translation nhan\nhom-v-dich.json --port 8767
pause
