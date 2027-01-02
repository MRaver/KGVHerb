@echo off
rem Opens the page for typing plant names from a book. Works without internet. Close this window to stop.
cd /d "%~dp0"
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
venv\Scripts\python.exe -B -m vietherb_enrichment.book_page
pause
