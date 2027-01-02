@echo off
rem Opens the page for rewriting the questions of group G. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_benchmark.question_page page --sheet nhan\nhom-g.csv
pause
