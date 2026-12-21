@echo off
cd /d "%~dp0"

if not exist "upscaler.py" (
    echo [ERROR] upscaler.py not found in this folder.
    pause
    exit /b 1
)

where py >nul 2>&1
if %errorlevel% equ 0 (
    py "upscaler.py"
) else (
    where python >nul 2>&1
    if %errorlevel% equ 0 (
        python "upscaler.py"
    ) else (
        echo [ERROR] Python not found in PATH.
        pause
        exit /b 1
    )
)

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] App exited with code %errorlevel%.
    pause
)
