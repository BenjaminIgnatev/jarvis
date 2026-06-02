@echo off
chcp 65001 > nul

set "JARVIS_DIR=%~dp0"
set "PYTHONW=%LOCALAPPDATA%\Programs\Python\Python311\pythonw.exe"

if not exist "%PYTHONW%" (
    set "PYTHONW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
)
if not exist "%PYTHONW%" (
    set "PYTHONW=%LOCALAPPDATA%\Programs\Python\Python310\pythonw.exe"
)
if not exist "%PYTHONW%" (
    echo Python не найден. Запустите УСТАНОВКА.bat
    pause
    exit /b 1
)

start "" "%PYTHONW%" "%JARVIS_DIR%main.py"
