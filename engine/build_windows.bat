@echo off
setlocal enabledelayedexpansion
rem Rebuild the engine (only needed after changing C++ sources).
rem Toolchain: VS Build Tools 2022 (MSVC 14.51) + CUDA 13.3 + Ninja.
rem Toolchain discovery uses vcvars environment or VCVARS / CUDA_PATH overrides.
set "ROOT=%~dp0.."
call "%ROOT%\src\cranebw\build_env.cmd"
if errorlevel 1 exit /b 1
set "VSLANG=1033"

cmake -S "%ROOT%\src\cranebw" -B "%ROOT%\build\b1" -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DCMAKE_CUDA_ARCHITECTURES=120a ^
  -DCMAKE_CUDA_COMPILER="%CUDA_PATH%/bin/nvcc.exe" ^
  -DNINFER_BUILD_APPS=ON ^
  -DNINFER_BUILD_BENCHMARKS=OFF
if errorlevel 1 (
  echo CONFIGURE FAILED
  if not defined NINFER_NO_PAUSE pause
  exit /b 1
)

set "PREV="
for /L %%R in (1,1,40) do (
  ninja -C "%ROOT%\build\b1" -j 8 -k 0
  set "RC=!ERRORLEVEL!"
  echo ROUND %%R RC=!RC!
  if "!RC!"=="0" ( echo BUILD OK & goto :done )
  if "!RC!"=="!PREV!" ( echo STALLED at RC=!RC! & goto :done )
  set "PREV=!RC!"
)
:done
if not defined NINFER_NO_PAUSE pause
