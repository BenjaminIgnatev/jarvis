@echo off
chcp 65001 > nul
title J.A.R.V.I.S. — Установка
color 0B
echo.
echo  ============================================================
echo   J.A.R.V.I.S.  —  Установка зависимостей
echo   Just A Rather Very Intelligent System
echo  ============================================================
echo.

REM ── Step 1: Check Python ──────────────────────────────────────────────────
echo  [1/4] Проверка Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo  Python не найден. Устанавливаем через winget...
    winget install Python.Python.3.11 --silent --accept-source-agreements --accept-package-agreements
    echo.
    echo  Python установлен. Перезапустите этот файл после установки!
    pause
    exit /b
) else (
    python --version
    echo  Python найден.
)
echo.

REM ── Step 2: Upgrade pip ───────────────────────────────────────────────────
echo  [2/4] Обновление pip...
python -m pip install --upgrade pip --quiet
echo  pip обновлён.
echo.

REM ── Step 3: Install pyaudio (special handling on Windows) ─────────────────
echo  [3/4] Установка PyAudio...
python -m pip install pyaudio --quiet
if %errorlevel% neq 0 (
    echo  Стандартная установка не сработала, пробуем pipwin...
    python -m pip install pipwin --quiet
    python -m pipwin install pyaudio --quiet
)
echo  PyAudio установлен.
echo.

REM ── Step 4: Install all requirements ─────────────────────────────────────
echo  [4/5] Установка остальных зависимостей...
python -m pip install -r requirements.txt --quiet
echo.

REM ── Step 5: Pre-download Kokoro voice model ───────────────────────────────
echo  [5/5] Загрузка голосовой модели Kokoro (~300 МБ, один раз)...
python -c "from kokoro import KPipeline; KPipeline(lang_code='b')"
echo  Голосовая модель готова.
echo.
echo  ============================================================
echo   Все зависимости установлены!
echo.
echo   Следующий шаг:
echo   1. Установите Ollama с сайта: https://ollama.com
echo   2. Скачайте модель (в терминале):
echo        ollama pull qwen2.5:7b
echo   3. Запустите ЗАПУСК.bat
echo.
echo   Ollama запустится автоматически при первом использовании.
echo  ============================================================
echo.
pause
