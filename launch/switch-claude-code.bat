@echo off
setlocal
rem ============================================================
rem  Switch ~/.claude/settings.json between the cloud endpoint and
rem  the local NInfer engine.
rem
rem  This machine now has CurrentUser ExecutionPolicy = RemoteSigned, so
rem  switch-claude-code.ps1 can also be run directly:
rem      .\switch-claude-code.ps1 -Mode status
rem
rem  The -ExecutionPolicy Bypass below is kept as a fallback: it only affects
rem  THIS child process, so the script still works if the policy is ever
rem  tightened back to Restricted.
rem
rem  Usage:
rem    switch-claude-code.bat -Mode status
rem    switch-claude-code.bat -Mode ninfer -Effort low
rem    switch-claude-code.bat -Mode restore
rem ============================================================

set "PS1=%~dp0switch-claude-code.ps1"

if not exist "%PS1%" (
  echo [ERROR] not found: %PS1%
  pause & exit /b 1
)

if "%~1"=="" (
  echo Usage:
  echo   switch-claude-code.bat --help
  echo   switch-claude-code.bat -Mode status
  echo   switch-claude-code.bat -Mode ninfer [-Effort none^|low^|medium^|xhigh] [-Port 8080] [-Model bonsai2.5-27b]
  echo   switch-claude-code.bat -Mode restore
  echo.
  echo Current state:
  powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" -Mode status
  pause & exit /b 0
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo [ERROR] switch failed with code %RC%
)
pause
exit /b %RC%
