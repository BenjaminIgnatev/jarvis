"""
J.A.R.V.I.S. System Tools
All functions Jarvis can execute on the computer.
"""

import subprocess
import os
import sys
import webbrowser
import datetime
import ctypes
import threading
import json
import tempfile
import shutil
from pathlib import Path


# ─── Applications ────────────────────────────────────────────────────────────

# Desktop applications: name → executable
_APP_MAP = {
    "браузер": "chrome", "хром": "chrome", "google chrome": "chrome",
    "firefox": "firefox",
    "edge": "msedge", "майкрософт едж": "msedge",
    "блокнот": "notepad", "notepad": "notepad",
    "калькулятор": "calc", "calculator": "calc",
    "paint": "mspaint", "паинт": "mspaint",
    "проводник": "explorer", "explorer": "explorer",
    "командная строка": "cmd", "cmd": "cmd", "терминал": "cmd",
    "powershell": "powershell",
    "spotify": "spotify",
    "discord": "discord",
    "vs code": "code", "vscode": "code", "visual studio code": "code",
    "диспетчер задач": "taskmgr", "task manager": "taskmgr",
    "панель управления": "control", "control panel": "control",
    "параметры": "ms-settings:", "настройки": "ms-settings:",
    "word": "winword", "excel": "excel", "powerpoint": "powerpnt",
    "telegram": "telegram",
    "steam": "steam",
    "obs": "obs64",
    "vlc": "vlc",
}

# Websites: name → URL (opened in default browser)
_WEBSITE_MAP = {
    # Video
    "youtube": "https://www.youtube.com",
    "ютуб": "https://www.youtube.com",
    "ютьюб": "https://www.youtube.com",
    "twitch": "https://www.twitch.tv",
    "твич": "https://www.twitch.tv",
    "netflix": "https://www.netflix.com",
    "нетфликс": "https://www.netflix.com",
    "кинопоиск": "https://www.kinopoisk.ru",
    # Social
    "вконтакте": "https://vk.com",
    "вк": "https://vk.com",
    "vk": "https://vk.com",
    "instagram": "https://www.instagram.com",
    "инстаграм": "https://www.instagram.com",
    "twitter": "https://twitter.com",
    "твиттер": "https://twitter.com",
    "x": "https://x.com",
    "facebook": "https://www.facebook.com",
    "фейсбук": "https://www.facebook.com",
    "reddit": "https://www.reddit.com",
    "реддит": "https://www.reddit.com",
    "tiktok": "https://www.tiktok.com",
    "тикток": "https://www.tiktok.com",
    # Search & tools
    "google": "https://www.google.com",
    "гугл": "https://www.google.com",
    "yandex": "https://www.yandex.ru",
    "яндекс": "https://www.yandex.ru",
    "gmail": "https://mail.google.com",
    "гмейл": "https://mail.google.com",
    "почта": "https://mail.google.com",
    "яндекс почта": "https://mail.yandex.ru",
    "wikipedia": "https://ru.wikipedia.org",
    "википедия": "https://ru.wikipedia.org",
    "github": "https://github.com",
    "гитхаб": "https://github.com",
    # Chat / AI
    "chatgpt": "https://chat.openai.com",
    "claude": "https://claude.ai",
    "клод": "https://claude.ai",
    # Shopping
    "ozon": "https://www.ozon.ru",
    "озон": "https://www.ozon.ru",
    "wildberries": "https://www.wildberries.ru",
    "вайлдберриз": "https://www.wildberries.ru",
    "aliexpress": "https://www.aliexpress.com",
    "алиэкспресс": "https://www.aliexpress.com",
    "amazon": "https://www.amazon.com",
    "амазон": "https://www.amazon.com",
    # Music
    "spotify": "https://open.spotify.com",
    "яндекс музыка": "https://music.yandex.ru",
    "soundcloud": "https://soundcloud.com",
}


def open_application(app_name: str) -> str:
    """Открыть приложение или сайт на компьютере."""
    name = app_name.lower().strip()

    # 1. Check websites first
    if name in _WEBSITE_MAP:
        url = _WEBSITE_MAP[name]
        webbrowser.open(url)
        return f"Opening {app_name}, sir."

    # 2. Check desktop apps
    cmd = _APP_MAP.get(name, app_name)
    try:
        if cmd.startswith("ms-"):
            os.startfile(cmd)
        else:
            subprocess.Popen(cmd, shell=True)
        return f"Opening {app_name}, sir."
    except Exception as e:
        return f"Could not open '{app_name}': {e}"


def close_application(app_name: str) -> str:
    """Закрыть приложение по имени процесса."""
    try:
        result = subprocess.run(
            f'taskkill /F /IM "{app_name}.exe"',
            shell=True, capture_output=True, text=True
        )
        if result.returncode == 0:
            return f"Приложение «{app_name}» закрыто."
        return f"Процесс «{app_name}» не найден."
    except Exception as e:
        return f"Ошибка: {e}"


# ─── Web ──────────────────────────────────────────────────────────────────────

def search_web(query: str, engine: str = "google") -> str:
    """Поиск в интернете."""
    engines = {
        "google": f"https://www.google.com/search?q={query}",
        "yandex": f"https://yandex.ru/search/?text={query}",
        "youtube": f"https://www.youtube.com/results?search_query={query}",
        "wikipedia": f"https://ru.wikipedia.org/wiki/Special:Search/{query}",
    }
    url = engines.get(engine.lower(), engines["google"])
    webbrowser.open(url)
    return f"Ищу «{query}» в интернете, сэр."


def open_url(url: str) -> str:
    """Открыть URL в браузере."""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    webbrowser.open(url)
    return f"Открываю {url}"


# ─── System Info ─────────────────────────────────────────────────────────────

def get_system_info() -> dict:
    """Получить информацию о системе."""
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage('C:\\')
        battery = psutil.sensors_battery()
        boot_time = datetime.datetime.fromtimestamp(psutil.boot_time())
        uptime = datetime.datetime.now() - boot_time

        return {
            "cpu_percent": cpu,
            "ram_percent": ram.percent,
            "ram_used_gb": round(ram.used / (1024**3), 1),
            "ram_total_gb": round(ram.total / (1024**3), 1),
            "disk_free_gb": round(disk.free / (1024**3), 1),
            "disk_total_gb": round(disk.total / (1024**3), 1),
            "disk_percent": disk.percent,
            "battery_percent": round(battery.percent) if battery else None,
            "battery_charging": battery.power_plugged if battery else None,
            "uptime_hours": round(uptime.total_seconds() / 3600, 1),
            "current_time": datetime.datetime.now().strftime("%H:%M:%S"),
            "current_date": datetime.datetime.now().strftime("%d.%m.%Y"),
            "platform": sys.platform,
        }
    except Exception as e:
        return {"error": str(e), "current_time": datetime.datetime.now().strftime("%H:%M")}


def get_running_processes(top_n: int = 15) -> str:
    """Список запущенных процессов с использованием CPU."""
    try:
        import psutil
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
            try:
                procs.append(p.info)
            except Exception:
                pass
        procs.sort(key=lambda x: x.get('cpu_percent', 0) or 0, reverse=True)
        lines = [f"{p['name']} (PID:{p['pid']}, CPU:{p.get('cpu_percent', 0):.1f}%)" for p in procs[:top_n]]
        return "\n".join(lines)
    except Exception as e:
        return f"Ошибка: {e}"


def kill_process(process_name: str) -> str:
    """Завершить процесс по имени."""
    try:
        import psutil
        killed = []
        for proc in psutil.process_iter(['pid', 'name']):
            if process_name.lower() in proc.info['name'].lower():
                proc.kill()
                killed.append(proc.info['name'])
        return f"Завершено: {', '.join(killed)}" if killed else f"Процесс «{process_name}» не найден."
    except Exception as e:
        return f"Ошибка: {e}"


# ─── Shell ───────────────────────────────────────────────────────────────────

def run_shell_command(command: str) -> str:
    """Выполнить команду в Windows PowerShell."""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, timeout=30, encoding='utf-8', errors='replace'
        )
        output = (result.stdout or result.stderr or "").strip()
        return output[:1500] if output else "Команда выполнена без вывода."
    except subprocess.TimeoutExpired:
        return "Команда превысила время ожидания (30 сек)."
    except Exception as e:
        return f"Ошибка: {e}"


# ─── Files ───────────────────────────────────────────────────────────────────

def open_file(path: str) -> str:
    """Открыть файл или папку."""
    expanded = os.path.expandvars(os.path.expanduser(path))
    if not os.path.exists(expanded):
        return f"Путь не найден: {expanded}"
    try:
        os.startfile(expanded)
        return f"Открываю: {expanded}"
    except Exception as e:
        return f"Ошибка: {e}"


def list_files(path: str = "Desktop") -> str:
    """Список файлов в папке."""
    try:
        if path.lower() in ("рабочий стол", "desktop"):
            path = str(Path.home() / "Desktop")
        elif path.lower() in ("документы", "documents"):
            path = str(Path.home() / "Documents")
        elif path.lower() in ("загрузки", "downloads"):
            path = str(Path.home() / "Downloads")

        p = Path(os.path.expandvars(path))
        if not p.exists():
            return f"Папка не найдена: {path}"

        items = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        lines = []
        for item in items[:30]:
            icon = "[ПАПКА]" if item.is_dir() else "[ФАЙЛ] "
            try:
                size = "" if item.is_dir() else f" ({item.stat().st_size // 1024} КБ)"
            except Exception:
                size = ""
            lines.append(f"{icon} {item.name}{size}")

        return f"Содержимое {p}:\n" + "\n".join(lines) if lines else "Папка пуста."
    except Exception as e:
        return f"Ошибка: {e}"


def create_file(path: str, content: str = "") -> str:
    """Создать файл с содержимым."""
    try:
        p = Path(os.path.expandvars(os.path.expanduser(path)))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding='utf-8')
        return f"Файл создан: {p}"
    except Exception as e:
        return f"Ошибка: {e}"


def read_file(path: str, max_chars: int = 2000) -> str:
    """Прочитать содержимое текстового файла."""
    try:
        p = Path(os.path.expandvars(os.path.expanduser(path)))
        if not p.exists():
            return f"Файл не найден: {path}"
        content = p.read_text(encoding='utf-8', errors='replace')
        if len(content) > max_chars:
            content = content[:max_chars] + f"\n... (ещё {len(content) - max_chars} символов)"
        return content
    except Exception as e:
        return f"Ошибка: {e}"


def delete_file(path: str) -> str:
    """Удалить файл (переместить в корзину)."""
    try:
        p = Path(os.path.expandvars(os.path.expanduser(path)))
        if not p.exists():
            return f"Файл не найден: {path}"
        # Move to trash instead of permanent delete
        trash = Path.home() / "Desktop" / "Trash_Jarvis"
        trash.mkdir(exist_ok=True)
        shutil.move(str(p), str(trash / p.name))
        return f"Файл перемещён в корзину Джарвиса: {p.name}"
    except Exception as e:
        return f"Ошибка: {e}"


# ─── Screenshot ──────────────────────────────────────────────────────────────

def take_screenshot(filename: str = None) -> str:
    """Сделать скриншот экрана."""
    try:
        import pyautogui
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        name = filename or f"screenshot_{ts}.png"
        path = str(Path.home() / "Desktop" / name)
        screenshot = pyautogui.screenshot()
        screenshot.save(path)
        return f"Скриншот сохранён на рабочий стол: {name}"
    except Exception as e:
        return f"Ошибка скриншота: {e}"


# ─── Volume ──────────────────────────────────────────────────────────────────

def set_volume(level: int) -> str:
    """Установить громкость системы (0–100)."""
    level = max(0, min(100, level))
    script = f"""
    $obj = New-Object -ComObject WScript.Shell
    $currentVol = [int](Get-Volume | Select-Object -ExpandProperty Volume) * 100
    Set-Volume -Volume ($([Math]::Round({level} / 100.0, 2)))
    """
    # Simpler approach using nircmd-style via PowerShell audio API
    ps = f"""
    Add-Type -TypeDefinition '
    using System.Runtime.InteropServices;
    [Guid("5CDF2C82-841E-4546-9722-0CF74078229A"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IAudioEndpointVolume {{ int a();int b();int c();int d();
      int SetMasterVolumeLevelScalar(float f, System.Guid g);
      int e(); int GetMasterVolumeLevelScalar(out float f);
    }}
    [Guid("D666063F-1587-4E43-81F1-B948E807363F"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMMDevice {{ int Activate(ref System.Guid id, int ctx, int p, out IAudioEndpointVolume v); }}
    [Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    interface IMMDeviceEnumerator {{ int f(); int GetDefaultAudioEndpoint(int d, int r, out IMMDevice dev); }}
    [ComImport, Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class MMDEObj {{}}
    public class Vol {{
      public static void Set(float v) {{
        var e = new MMDEObj() as IMMDeviceEnumerator;
        IMMDevice d; e.GetDefaultAudioEndpoint(0,1,out d);
        IAudioEndpointVolume vol; var id = typeof(IAudioEndpointVolume).GUID;
        d.Activate(ref id, 23, 0, out vol); vol.SetMasterVolumeLevelScalar(v, System.Guid.Empty);
      }}
    }}'
    [Vol]::Set({level / 100.0:.2f})
    """
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, timeout=5)
        return f"Громкость установлена на {level}%, сэр."
    except Exception as e:
        return f"Не удалось изменить громкость: {e}"


def mute_volume() -> str:
    """Заглушить звук."""
    ps = "(New-Object -com WScript.Shell).SendKeys([char]173)"
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
    return "Звук заглушён."


# ─── Power ───────────────────────────────────────────────────────────────────

def shutdown_computer(delay_seconds: int = 30) -> str:
    """Выключить компьютер с задержкой."""
    subprocess.run(f"shutdown /s /t {delay_seconds}", shell=True)
    return f"Компьютер выключится через {delay_seconds} секунд, сэр."


def restart_computer(delay_seconds: int = 30) -> str:
    """Перезагрузить компьютер с задержкой."""
    subprocess.run(f"shutdown /r /t {delay_seconds}", shell=True)
    return f"Перезагрузка через {delay_seconds} секунд, сэр."


def cancel_shutdown() -> str:
    """Отменить запланированное выключение."""
    subprocess.run("shutdown /a", shell=True)
    return "Выключение отменено, сэр."


def lock_computer() -> str:
    """Заблокировать компьютер."""
    ctypes.windll.user32.LockWorkStation()
    return "Компьютер заблокирован, сэр."


def sleep_computer() -> str:
    """Перевести компьютер в режим сна."""
    subprocess.run("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", shell=True)
    return "Перевожу в режим сна, сэр."


# ─── Clipboard ───────────────────────────────────────────────────────────────

def get_clipboard() -> str:
    """Получить содержимое буфера обмена."""
    try:
        ps = "Get-Clipboard"
        result = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                                capture_output=True, text=True, encoding='utf-8')
        content = result.stdout.strip()
        return content if content else "Буфер обмена пуст."
    except Exception as e:
        return f"Ошибка: {e}"


def set_clipboard(text: str) -> str:
    """Скопировать текст в буфер обмена."""
    try:
        ps = f"Set-Clipboard -Value '{text.replace(chr(39), chr(96))}'"
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True)
        return "Скопировано в буфер обмена."
    except Exception as e:
        return f"Ошибка: {e}"


# ─── Reminders ───────────────────────────────────────────────────────────────

def create_reminder(text: str, minutes: int) -> str:
    """Создать напоминание через N минут."""
    def _remind():
        import time
        time.sleep(minutes * 60)
        ctypes.windll.user32.MessageBoxW(
            0, text,
            "Напоминание от Джарвиса",
            0x40 | 0x1000  # Info icon + foreground
        )
    threading.Thread(target=_remind, daemon=True).start()
    return f"Напоминание установлено через {minutes} мин.: «{text}»"


# ─── Weather ─────────────────────────────────────────────────────────────────

def get_weather(city: str = "Москва") -> str:
    """Получить текущую погоду в городе."""
    try:
        from urllib.parse import quote
        import urllib.request, json
        url = f"https://wttr.in/{quote(city)}?format=j1"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.68.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode())
        cur = data['current_condition'][0]
        temp = cur['temp_C']
        feel = cur['FeelsLikeC']
        desc = cur['weatherDesc'][0]['value']
        humidity = cur['humidity']
        wind = cur['windspeedKmph']
        return (f"Погода в {city}: {temp}°C, ощущается как {feel}°C. "
                f"{desc}. Влажность {humidity}%, ветер {wind} км/ч.")
    except Exception as e:
        return f"Не удалось получить погоду: {e}"


# ─── Mouse & Keyboard ────────────────────────────────────────────────────────

def type_text(text: str) -> str:
    """Напечатать текст в активном окне."""
    try:
        import pyautogui, time
        time.sleep(0.5)
        pyautogui.write(text, interval=0.03)
        return f"Ввожу текст: «{text}»"
    except Exception as e:
        return f"Ошибка: {e}"


def press_key(key: str) -> str:
    """Нажать клавишу (например: enter, ctrl+c, alt+tab)."""
    try:
        import pyautogui
        if '+' in key:
            keys = [k.strip() for k in key.split('+')]
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(key)
        return f"Нажата клавиша: {key}"
    except Exception as e:
        return f"Ошибка: {e}"


def get_screen_size() -> str:
    """Получить разрешение экрана."""
    try:
        import pyautogui
        w, h = pyautogui.size()
        return f"Разрешение экрана: {w}×{h} пикселей."
    except Exception as e:
        return f"Ошибка: {e}"
