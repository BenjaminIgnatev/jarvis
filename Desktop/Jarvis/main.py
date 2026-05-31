"""
J.A.R.V.I.S. — Just A Rather Very Intelligent System
Main entry point.

Usage:
    python main.py
"""

import os
import sys
import threading
import time
import datetime
import tkinter as tk
from tkinter import simpledialog, messagebox
from pathlib import Path

# ─── ensure project dir on path ──────────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

from config import ANTHROPIC_API_KEY, WINDOW_WIDTH, WINDOW_HEIGHT
from ui import JarvisUI
from voice_engine import VoiceEngine
from jarvis_core import JarvisCore
from settings_dialog import SettingsDialog, load_settings, apply_to_config


class Jarvis:
    def __init__(self):
        # ── Tkinter root ──────────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)

        # ── Apply saved settings before anything else ─────────────────────────
        apply_to_config(load_settings())

        # ── UI ────────────────────────────────────────────────────────────────
        self.ui = JarvisUI(
            self.root,
            on_text_command=self.handle_command,
            on_clear=lambda: None,
            on_quit=self.quit,
            on_settings=self.open_settings,
        )

        # ── API key ───────────────────────────────────────────────────────────
        self.api_key = ANTHROPIC_API_KEY or self._ask_api_key()
        if not self.api_key:
            messagebox.showerror(
                "J.A.R.V.I.S.",
                "API ключ не указан.\n\n"
                "Получите ключ на console.anthropic.com\n"
                "и сохраните его в файл api_key.txt рядом с main.py"
            )
            sys.exit(1)

        # ── Core ──────────────────────────────────────────────────────────────
        self.core = JarvisCore(
            api_key=self.api_key,
            on_status=self._on_core_status,
            on_tool_use=self._on_tool_use,
        )

        # ── Voice ─────────────────────────────────────────────────────────────
        self.voice = VoiceEngine(
            on_wake_word=self._on_wake_word,
            on_command=self.handle_command,
            on_status=self.ui.set_state,
        )
        self.ui._voice_engine = self.voice   # wire amplitude for sphere animation

        self._busy = False  # prevent concurrent requests

        # ── System info updater ───────────────────────────────────────────────
        threading.Thread(target=self._sysinfo_loop, daemon=True, name="SysInfo").start()

        # ── Startup sequence ─────────────────────────────────────────────────
        self.root.after(800, self._startup)

    # ─── Startup ─────────────────────────────────────────────────────────────

    def _ask_api_key(self) -> str:
        key = simpledialog.askstring(
            "J.A.R.V.I.S. — Настройка",
            "Введите Anthropic API ключ:\n(console.anthropic.com → API Keys)",
            show="*",
            parent=self.root,
        )
        if key and key.strip():
            key = key.strip()
            Path(__file__).parent.joinpath("api_key.txt").write_text(key)
            return key
        return ""

    def _startup(self):

        hour = datetime.datetime.now().hour
        if 5 <= hour < 12:
            greeting = "Good morning"
        elif 12 <= hour < 18:
            greeting = "Good afternoon"
        elif 18 <= hour < 23:
            greeting = "Good evening"
        else:
            greeting = "Good evening"

        msg = (f"{greeting}, sir. J.A.R.V.I.S. is fully initialised and online. "
               "All systems are operating within normal parameters. "
               "How may I be of service?")

        self.ui.log("J.A.R.V.I.S. system online — all systems nominal", "system")
        self.ui.log(msg, "jarvis")

        # Speak in background, then start voice thread
        def _greet():
            self.voice.speak(msg)
            time.sleep(0.5)
            self._start_voice()

        threading.Thread(target=_greet, daemon=True, name="Greeting").start()

    def _start_voice(self):
        threading.Thread(
            target=self.voice.listen_loop,
            daemon=True,
            name="VoiceLoop"
        ).start()
        # Don't force "standby" here — listen_loop sets it when not speaking

    # ─── Command handling ─────────────────────────────────────────────────────

    def _on_wake_word(self):
        self.ui.set_state("listening")
        self.ui.log("Слово-активатор обнаружено", "system")

    def handle_command(self, text: str):
        """Process a text or voice command."""
        if self._busy:
            self.ui.log("Ещё занят предыдущей командой, сэр.", "system")
            return
        self._busy = True
        self.ui.log(text, "user")
        self.ui.set_state("thinking")

        threading.Thread(
            target=self._run_command,
            args=(text,),
            daemon=True,
            name="CmdWorker"
        ).start()

    def _run_command(self, text: str):
        try:
            response = self.core.process(text)
        except Exception as e:
            response = f"Критическая ошибка: {e}"
            self.ui.set_state("error")

        self.ui.log(response, "jarvis")
        self.ui.set_state("speaking")
        self.voice.speak(response)
        self._busy = False

    # ─── Status callbacks ─────────────────────────────────────────────────────

    def _on_core_status(self, status: str):
        if status.startswith("tool:"):
            self.ui.set_state("tool")
            tool_name = status.split(":", 1)[1]
            self.ui.log(f"Выполняю: {tool_name}", "tool")
        else:
            self.ui.set_state(status)

    def _on_tool_use(self, tool_name: str, result: str):
        # Show first 120 chars of result in log
        preview = result[:120].replace("\n", " ") + ("…" if len(result) > 120 else "")
        self.ui.log(f"{tool_name} → {preview}", "tool")

    # ─── System info loop ─────────────────────────────────────────────────────

    def _sysinfo_loop(self):
        while True:
            try:
                import psutil
                cpu = psutil.cpu_percent(interval=2)
                ram = psutil.virtual_memory().percent
                bat = psutil.sensors_battery()
                gpu = None
                try:
                    import subprocess
                    result = subprocess.run(
                        ['nvidia-smi', '--query-gpu=utilization.gpu',
                         '--format=csv,noheader,nounits'],
                        capture_output=True, text=True, timeout=3,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                    if result.returncode == 0:
                        gpu = float(result.stdout.strip().split('\n')[0])
                except Exception:
                    pass
                self.ui.update_sysinfo(cpu, ram, bat.percent if bat else None, gpu)
            except Exception:
                pass
            time.sleep(4)

    # ─── Lifecycle ────────────────────────────────────────────────────────────

    def open_settings(self):
        def on_save(data):
            # Update voice engine thresholds live
            import config
            self.voice.recognizer.energy_threshold         = config.MIC_ENERGY_THRESHOLD
            self.voice.recognizer.dynamic_energy_threshold = config.MIC_DYNAMIC_THRESHOLD
            self.voice.recognizer.pause_threshold          = config.MIC_PAUSE_THRESHOLD
            # Update Claude model
            self.core.client = __import__('anthropic').Anthropic(api_key=config.ANTHROPIC_API_KEY)
            self.ui.log("Settings saved and applied, sir.", "system")

        SettingsDialog(self.root, on_save=on_save)

    def quit(self):
        try:
            self.voice.stop()
        except Exception:
            pass
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)

    def run(self):
        self.root.mainloop()


# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = Jarvis()
    app.run()
