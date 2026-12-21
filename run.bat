@echo off
cd /d "%~dp0"

if not exist "upscaler.py" (
    echo [ERROR] upscaler.py not found in this folder.
    pause
    exit /b 1
)

where pyw >nul 2>&1
if %errorlevel% equ 0 (
    start "" pyw "upscaler.py"
) else (
    where pythonw >nul 2>&1
    if %errorlevel% equ 0 (
        start "" pythonw "upscaler.py"
    ) else (
        echo [ERROR] Python not found in PATH.
        pause
        exit /b 1
    )
)
exit /b 0
