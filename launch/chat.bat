@echo off
setlocal
rem Terminal chat (start the server first). Usage:
rem   chat.bat                     -> bonsai2.5-27b
rem   chat.bat <model-id>           -> explicit server model id
chcp 65001 >nul
cd /d "%~dp0"
python chat.py %1
pause
