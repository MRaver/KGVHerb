@echo off
rem Opens the page for reading the 40 papers of type V3. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.text_lists page --sheet nhan\nhom-v3.csv --translation nhan\nhom-v3-dich.json
pause
