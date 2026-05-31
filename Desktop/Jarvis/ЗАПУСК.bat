@echo off
chcp 65001 > nul
title J.A.R.V.I.S.
color 0B

echo.
echo  Запуск J.A.R.V.I.S....
echo.

REM Try PATH first, then known install locations
where python >nul 2>&1
if %errorlevel% == 0 (
    set PYTHON=python
) else if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    set PYTHON=%LOCALAPPDATA%\Programs\Python\Python311\python.exe
) else if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    set PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe
) else if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (
    set PYTHON=%LOCALAPPDATA%\Programs\Python\Python310\python.exe
) else (
    echo  OSHIBKA: Python ne nayden!
    echo  Zapustite USTANOVKA.bat
    pause
    exit /b 1
)

%PYTHON% main.py

if %errorlevel% neq 0 (
    echo.
    echo  Oshibka zapuska. Proverite USTANOVKA.bat
    pause
)
