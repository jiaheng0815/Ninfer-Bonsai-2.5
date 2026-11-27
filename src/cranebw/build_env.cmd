@echo off
rem Resolve the MSVC, CUDA, CMake, and Ninja environment without user-specific paths.
rem Required values can also be supplied explicitly through VCVARS and CUDA_PATH.

if not defined VCVARS (
    set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
    if exist "%VSWHERE%" (
        for /f "usebackq delims=" %%I in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do (
            if not defined VSROOT set "VSROOT=%%I"
        )
    )
    if defined VSROOT set "VCVARS=%VSROOT%\VC\Auxiliary\Build\vcvars64.bat"
)

if not defined VCVARS (
    echo [ERROR] Visual Studio C++ build tools were not found. 1>&2
    echo         Set VCVARS to the vcvars64.bat path. 1>&2
    exit /b 1
)
if not exist "%VCVARS%" (
    echo [ERROR] VCVARS does not exist: %VCVARS% 1>&2
    exit /b 1
)

call "%VCVARS%" >nul
if errorlevel 1 (
    echo [ERROR] Failed to initialize the MSVC environment. 1>&2
    exit /b 1
)

if not defined VSROOT (
    for %%I in ("%VCVARS%") do set "VCVARS_DIR=%%~dpI"
    for %%I in ("%VCVARS_DIR%..\..\..") do set "VSROOT=%%~fI"
)
if exist "%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja" (
    set "PATH=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
)
if exist "%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin" (
    set "PATH=%VSROOT%\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin;%PATH%"
)

if not defined CUDA_PATH if defined CUDA_HOME set "CUDA_PATH=%CUDA_HOME%"
if not defined CUDA_PATH (
    for /f "delims=" %%I in ('where nvcc.exe 2^>nul') do (
        if not defined NVCC_PATH set "NVCC_PATH=%%I"
    )
)
if not defined CUDA_PATH if defined NVCC_PATH (
    for %%I in ("%NVCC_PATH%") do set "CUDA_BIN=%%~dpI"
    for %%I in ("%CUDA_BIN%..") do set "CUDA_PATH=%%~fI"
)
if not defined CUDA_PATH (
    echo [ERROR] CUDA was not found. Set CUDA_PATH to the CUDA Toolkit directory. 1>&2
    exit /b 1
)

where cmake.exe >nul 2>nul
if errorlevel 1 (
    echo [ERROR] cmake.exe is not on PATH. 1>&2
    exit /b 1
)
where ninja.exe >nul 2>nul
if errorlevel 1 (
    echo [ERROR] ninja.exe is not on PATH. 1>&2
    exit /b 1
)

exit /b 0
