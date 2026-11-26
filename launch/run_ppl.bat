@echo off
setlocal
rem Perplexity sanity check. Verdict: single digit = OK, hundreds = broken.
rem Result is model-specific; this script defaults to the Bonsai 2.5 artifact.
set "ROOT=%~dp0.."
set "ARTIFACT=%ROOT%\artifacts\bonsai2.5-27b-pruned.ninfer"
if not "%~1"=="" set "ARTIFACT=%~1"
"%ROOT%\build\b1\apps\ninfer-perplexity.exe" "%ARTIFACT%" ^
  --text "%ROOT%\eval\ppl_sample.txt" --context 512 --stride 256 --kv-dtype fp8
echo.
pause
