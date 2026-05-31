"""
J.A.R.V.I.S. Settings Dialog
Tabbed settings window: Voice, API, Interface, About
"""

import json
import tkinter as tk
import tkinter.font as tkfont
import tkinter.ttk as ttk
from pathlib import Path

SETTINGS_FILE = Path(__file__).parent / "settings.json"

# ─── Defaults (mirrors config.py) ────────────────────────────────────────────
DEFAULTS = {
    "api_key":              "",
    "tts_voice":            "en-GB-RyanNeural",
    "tts_pitch":            "-8Hz",
    "tts_rate":             "-4%",
    "tts_volume":           "+5%",
    "mic_energy_threshold": 150,
    "mic_dynamic":          False,
    "mic_pause":            0.6,
    "recognition_language": "ru-RU",
    "response_language":    "english",
    "wake_words":           "джарвис, jarvis, жарвис",
    "claude_model":         "claude-sonnet-4-6",
}

VOICES = [
    ("en-GB-RyanNeural",   "Ryan  — British Male  (Movie Jarvis)"),
    ("en-GB-OliverNeural", "Oliver — British Male"),
    ("en-GB-ThomasNeural", "Thomas — British Male"),
    ("en-US-GuyNeural",    "Guy    — American Male"),
    ("en-US-DavisNeural",  "Davis  — American Male"),
    ("ru-RU-DmitryNeural", "Dmitry — Russian Male"),
]

MODELS = [
    "claude-sonnet-4-6",
    "claude-opus-4-6",
    "claude-haiku-4-5-20251001",
]

REC_LANGS = [
    ("ru-RU", "Russian"),
    ("en-US", "English (US)"),
    ("en-GB", "English (UK)"),
]


# ─── Load / Save ─────────────────────────────────────────────────────────────

def load_settings() -> dict:
    s = dict(DEFAULTS)
    if SETTINGS_FILE.exists():
        try:
            s.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    # also pull api_key from file if not in settings
    key_file = Path(__file__).parent / "api_key.txt"
    if not s["api_key"] and key_file.exists():
        s["api_key"] = key_file.read_text().strip()
    return s


def save_settings(data: dict):
    SETTINGS_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    # also keep api_key.txt in sync
    if data.get("api_key"):
        (Path(__file__).parent / "api_key.txt").write_text(data["api_key"])


# ─── Apply to live config ─────────────────────────────────────────────────────

def apply_to_config(data: dict):
    """Push saved settings into the running config module."""
    import config
    config.ANTHROPIC_API_KEY    = data["api_key"]
    config.TTS_VOICE            = data["tts_voice"]
    config.TTS_PITCH            = data["tts_pitch"]
    config.TTS_RATE             = data["tts_rate"]
    config.TTS_VOLUME           = data["tts_volume"]
    config.MIC_ENERGY_THRESHOLD = int(data["mic_energy_threshold"])
    config.MIC_DYNAMIC_THRESHOLD= bool(data["mic_dynamic"])
    config.MIC_PAUSE_THRESHOLD  = float(data["mic_pause"])
    config.RECOGNITION_LANGUAGE = data["recognition_language"]
    config.CLAUDE_MODEL         = data["claude_model"]
    config.WAKE_WORDS           = [w.strip().lower() for w in data["wake_words"].split(",") if w.strip()]

    lang = data["response_language"]
    if lang == "russian":
        config.SYSTEM_PROMPT = (
            "Ты — ДЖАРВИС (J.A.R.V.I.S.), персональный ИИ-помощник. "
            "Отвечай на русском языке, кратко и по делу. Обращайся «сэр». "
            "Когда выполняешь задачу — сначала скажи что делаешь, затем используй инструмент."
        )
    else:
        config.SYSTEM_PROMPT = (
            "You are J.A.R.V.I.S., Tony Stark's advanced AI assistant. "
            "Respond exclusively in English — calm, precise, slightly witty. "
            "Address the user as 'sir'. Keep responses concise. "
            "When performing a task, briefly state what you are doing, then use the tool."
        )


# ─── Dialog ──────────────────────────────────────────────────────────────────

class SettingsDialog(tk.Toplevel):
    BG    = "#050d1a"
    BG2   = "#08162a"
    FG    = "#b8d8f0"
    ACCENT= "#00d4ff"
    DIM   = "#004d80"
    RED   = "#ff4444"

    def __init__(self, parent, on_save=None):
        super().__init__(parent)
        self.on_save = on_save
        self.data    = load_settings()

        self.title("J.A.R.V.I.S. — Settings")
        self.geometry("640x520")
        self.resizable(False, False)
        self.configure(bg=self.BG)
        self.grab_set()                 # modal
        self.focus_set()

        # Fonts
        self._fh = tkfont.Font(family="Consolas", size=11, weight="bold")
        self._fb = tkfont.Font(family="Consolas", size=10, weight="bold")
        self._fn = tkfont.Font(family="Consolas", size=9)
        self._fs = tkfont.Font(family="Consolas", size=8)

        self._build()
        self._load_into_widgets()

    # ── Layout ───────────────────────────────────────────────────────────────

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=self.BG)
        hdr.pack(fill=tk.X, padx=18, pady=(14, 0))
        tk.Label(hdr, text="◈ SETTINGS  J.A.R.V.I.S.", font=self._fh,
                 fg=self.ACCENT, bg=self.BG).pack(side=tk.LEFT)
        tk.Frame(self, bg=self.DIM, height=1).pack(fill=tk.X, padx=18, pady=6)

        # Custom tab bar (tk buttons — works reliably on Windows)
        self._tab_frames  = {}
        self._tab_buttons = {}
        self._active_tab  = None

        self._tab_bar = tk.Frame(self, bg=self.BG)
        self._tab_bar.pack(fill=tk.X, padx=18)

        tk.Frame(self, bg=self.DIM, height=1).pack(fill=tk.X, padx=18)

        self._content_area = tk.Frame(self, bg=self.BG2)
        self._content_area.pack(fill=tk.BOTH, expand=True, padx=18)

        self._tab_voice()
        self._tab_mic()
        self._tab_api()
        self._tab_interface()

        # Footer buttons
        tk.Frame(self, bg=self.DIM, height=1).pack(fill=tk.X, padx=18, pady=6)
        foot = tk.Frame(self, bg=self.BG)
        foot.pack(fill=tk.X, padx=18, pady=(0, 14))

        tk.Button(foot, text="SAVE", font=self._fb,
                  fg=self.BG, bg=self.ACCENT,
                  activebackground="#009bb8", activeforeground=self.BG,
                  relief=tk.FLAT, cursor="hand2", padx=14, pady=5,
                  command=self._save).pack(side=tk.RIGHT, padx=(6, 0))

        tk.Button(foot, text="CANCEL", font=self._fn,
                  fg=self.FG, bg=self.BG2,
                  activebackground="#0d2a44", activeforeground=self.FG,
                  relief=tk.FLAT, cursor="hand2", padx=14, pady=5,
                  command=self.destroy).pack(side=tk.RIGHT)

        tk.Button(foot, text="RESET", font=self._fn,
                  fg=self.RED, bg=self.BG2,
                  activebackground="#0d2a44", activeforeground=self.RED,
                  relief=tk.FLAT, cursor="hand2", padx=14, pady=5,
                  command=self._reset).pack(side=tk.LEFT)

    # ── Tab: Voice ───────────────────────────────────────────────────────────

    def _tab_voice(self):
        f = self._frame("🔊 Voice")

        self._label(f, "Voice engine (Edge TTS):")
        self._voice_var = tk.StringVar()
        for val, lbl in VOICES:
            rb = tk.Radiobutton(f, text=lbl, variable=self._voice_var, value=val,
                                font=self._fn, fg=self.FG, bg=self.BG2,
                                selectcolor=self.BG, activebackground=self.BG2,
                                activeforeground=self.ACCENT,
                                indicatoron=True, cursor="hand2")
            rb.pack(anchor=tk.W, padx=16, pady=1)

        pad = tk.Frame(f, bg=self.BG2, height=8); pad.pack()

        row1 = tk.Frame(f, bg=self.BG2); row1.pack(fill=tk.X, padx=16, pady=2)
        self._label(row1, "Pitch:", side=tk.LEFT, width=16)
        self._pitch_var = tk.StringVar()
        self._entry(row1, self._pitch_var, width=10)
        self._label(row1, "  e.g. -8Hz, +5Hz", side=tk.LEFT, dim=True)

        row2 = tk.Frame(f, bg=self.BG2); row2.pack(fill=tk.X, padx=16, pady=2)
        self._label(row2, "Rate:", side=tk.LEFT, width=16)
        self._rate_var = tk.StringVar()
        self._entry(row2, self._rate_var, width=10)
        self._label(row2, "  e.g. -5%, +10%", side=tk.LEFT, dim=True)

        row3 = tk.Frame(f, bg=self.BG2); row3.pack(fill=tk.X, padx=16, pady=2)
        self._label(row3, "Volume:", side=tk.LEFT, width=16)
        self._vol_var = tk.StringVar()
        self._entry(row3, self._vol_var, width=10)
        self._label(row3, "  e.g. +5%, +20%", side=tk.LEFT, dim=True)

    # ── Tab: Microphone ──────────────────────────────────────────────────────

    def _tab_mic(self):
        f = self._frame("🎤 Mic")

        self._label(f, "Sensitivity (energy threshold):")
        sens_row = tk.Frame(f, bg=self.BG2); sens_row.pack(fill=tk.X, padx=16, pady=4)

        self._energy_var = tk.IntVar()
        self._energy_lbl = tk.Label(sens_row, text="150", font=self._fb,
                                    fg=self.ACCENT, bg=self.BG2, width=5)
        self._energy_lbl.pack(side=tk.RIGHT)

        slider = tk.Scale(sens_row, from_=30, to=2000, orient=tk.HORIZONTAL,
                          variable=self._energy_var,
                          command=lambda v: self._energy_lbl.config(text=str(int(float(v)))),
                          bg=self.BG2, fg=self.FG, troughcolor=self.DIM,
                          highlightthickness=0, sliderrelief=tk.FLAT,
                          activebackground=self.ACCENT, font=self._fs,
                          showvalue=False, length=340)
        slider.pack(side=tk.LEFT, fill=tk.X, expand=True)

        hints = tk.Frame(f, bg=self.BG2); hints.pack(fill=tk.X, padx=16)
        self._label(hints, "← Quiet / sensitive", side=tk.LEFT, dim=True)
        self._label(hints, "Loud / robust →", side=tk.RIGHT, dim=True)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=10)

        dyn_row = tk.Frame(f, bg=self.BG2); dyn_row.pack(fill=tk.X, padx=16, pady=2)
        self._dynamic_var = tk.BooleanVar()
        tk.Checkbutton(dyn_row, text="Auto-adjust threshold (dynamic threshold)",
                       variable=self._dynamic_var,
                       font=self._fn, fg=self.FG, bg=self.BG2,
                       selectcolor=self.DIM, activebackground=self.BG2,
                       activeforeground=self.ACCENT, cursor="hand2").pack(anchor=tk.W)
        self._label(f, "Disable if Jarvis cannot hear you in a quiet room.", dim=True, padx=22)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=10)

        pause_row = tk.Frame(f, bg=self.BG2); pause_row.pack(fill=tk.X, padx=16, pady=2)
        self._label(pause_row, "End-of-phrase pause (sec):", side=tk.LEFT, width=26)
        self._pause_var = tk.StringVar()
        self._entry(pause_row, self._pause_var, width=6)
        self._label(pause_row, "  (0.4 – 1.5)", side=tk.LEFT, dim=True)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=10)

        wake_row = tk.Frame(f, bg=self.BG2); wake_row.pack(fill=tk.X, padx=16, pady=2)
        self._label(wake_row, "Wake words:", side=tk.LEFT, width=20)
        self._wake_var = tk.StringVar()
        self._entry(wake_row, self._wake_var, width=28)
        self._label(f, "Comma-separated: jarvis, джарвис, hey jarvis", dim=True, padx=22)

    # ── Tab: API ─────────────────────────────────────────────────────────────

    def _tab_api(self):
        f = self._frame("🔑 API")

        self._label(f, "Anthropic API Key:")
        key_row = tk.Frame(f, bg=self.BG2); key_row.pack(fill=tk.X, padx=16, pady=4)
        self._key_var  = tk.StringVar()
        self._key_show = tk.BooleanVar(value=False)
        self._key_entry = tk.Entry(key_row, textvariable=self._key_var,
                                   show="•", font=self._fn,
                                   bg="#04101e", fg=self.FG,
                                   insertbackground=self.ACCENT,
                                   relief=tk.FLAT, highlightthickness=1,
                                   highlightcolor=self.ACCENT,
                                   highlightbackground=self.DIM,
                                   width=44)
        self._key_entry.pack(side=tk.LEFT, ipady=5, padx=(0, 6))

        def toggle_show():
            self._key_entry.config(show="" if self._key_show.get() else "•")
        tk.Checkbutton(key_row, text="Show", variable=self._key_show,
                       command=toggle_show, font=self._fs,
                       fg=self.FG, bg=self.BG2, selectcolor=self.DIM,
                       activebackground=self.BG2, cursor="hand2").pack(side=tk.LEFT)

        self._label(f, "Get yours at: console.anthropic.com → API Keys", dim=True, padx=22)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=14)

        self._label(f, "Claude Model:")
        model_row = tk.Frame(f, bg=self.BG2); model_row.pack(fill=tk.X, padx=16, pady=4)
        self._model_var = tk.StringVar()
        model_box = ttk.Combobox(model_row, textvariable=self._model_var,
                                 values=MODELS, state="readonly",
                                 font=self._fn, width=38)
        model_box.pack(side=tk.LEFT)
        style = ttk.Style()
        style.configure("TCombobox", fieldbackground="#04101e",
                        background=self.BG2, foreground=self.FG,
                        selectbackground=self.DIM)

        self._label(f, "claude-sonnet-4-6 — best balance of speed & quality (recommended)", dim=True, padx=22)
        self._label(f, "claude-opus-4-6   — highest quality, slower", dim=True, padx=22)
        self._label(f, "claude-haiku-4-5  — fastest, simpler responses", dim=True, padx=22)

    # ── Tab: Interface ───────────────────────────────────────────────────────

    def _tab_interface(self):
        f = self._frame("⚙ Interface")

        self._label(f, "Jarvis response language:")
        self._lang_var = tk.StringVar()
        for val, lbl, hint in [
            ("english", "English  (as in the movie — British accent)", ""),
            ("russian", "Russian  (responds in Russian)", ""),
        ]:
            row = tk.Frame(f, bg=self.BG2); row.pack(fill=tk.X, padx=16, pady=2)
            tk.Radiobutton(row, text=lbl, variable=self._lang_var, value=val,
                           font=self._fn, fg=self.FG, bg=self.BG2,
                           selectcolor=self.BG, activebackground=self.BG2,
                           activeforeground=self.ACCENT, cursor="hand2").pack(anchor=tk.W)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=12)

        self._label(f, "Voice recognition language:")
        self._reclang_var = tk.StringVar()
        for val, lbl in REC_LANGS:
            tk.Radiobutton(f, text=lbl, variable=self._reclang_var, value=val,
                           font=self._fn, fg=self.FG, bg=self.BG2,
                           selectcolor=self.BG, activebackground=self.BG2,
                           activeforeground=self.ACCENT, cursor="hand2").pack(anchor=tk.W, padx=16, pady=1)

        tk.Frame(f, bg=self.DIM, height=1).pack(fill=tk.X, padx=16, pady=12)

        self._label(f, "About:")
        for line in [
            "J.A.R.V.I.S. v2.0  —  Stark Industries AI",
            "Python 3.11  ·  Claude Sonnet 4.6  ·  Edge TTS",
            "Built with Claude Code  ·  Anthropic",
        ]:
            self._label(f, line, dim=True, padx=22)

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _frame(self, title: str) -> tk.Frame:
        btn = tk.Button(
            self._tab_bar, text=f"  {title}  ", font=self._fn,
            fg=self.FG, bg=self.BG2,
            activebackground=self.BG, activeforeground=self.ACCENT,
            relief=tk.FLAT, cursor="hand2", pady=6, bd=0,
            command=lambda t=title: self._show_tab(t),
        )
        btn.pack(side=tk.LEFT, padx=(0, 1))
        self._tab_buttons[title] = btn

        frame = tk.Frame(self._content_area, bg=self.BG2)
        self._tab_frames[title] = frame

        if not self._active_tab:
            self._show_tab(title)

        return frame

    def _show_tab(self, title: str):
        for f in self._tab_frames.values():
            f.place_forget()
        for t, b in self._tab_buttons.items():
            b.config(fg=self.FG, bg=self.BG2)
        self._tab_frames[title].place(relx=0, rely=0, relwidth=1, relheight=1)
        self._tab_buttons[title].config(fg=self.ACCENT, bg=self.BG)
        self._active_tab = title

    def _label(self, parent, text, side=None, width=None, dim=False, padx=16):
        lbl = tk.Label(parent, text=text, font=self._fs if dim else self._fn,
                       fg="#334466" if dim else self.FG, bg=self.BG2,
                       width=width, anchor=tk.W)
        if side:
            lbl.pack(side=side)
        else:
            lbl.pack(anchor=tk.W, padx=padx, pady=1)
        return lbl

    def _entry(self, parent, var, width=20):
        e = tk.Entry(parent, textvariable=var, font=self._fn,
                     bg="#04101e", fg=self.FG,
                     insertbackground=self.ACCENT,
                     relief=tk.FLAT, highlightthickness=1,
                     highlightcolor=self.ACCENT,
                     highlightbackground=self.DIM,
                     width=width)
        e.pack(side=tk.LEFT, ipady=4)
        return e

    # ── Data ─────────────────────────────────────────────────────────────────

    def _load_into_widgets(self):
        d = self.data
        self._voice_var.set(d["tts_voice"])
        self._pitch_var.set(d["tts_pitch"])
        self._rate_var.set(d["tts_rate"])
        self._vol_var.set(d["tts_volume"])
        self._energy_var.set(int(d["mic_energy_threshold"]))
        self._energy_lbl.config(text=str(int(d["mic_energy_threshold"])))
        self._dynamic_var.set(bool(d["mic_dynamic"]))
        self._pause_var.set(str(d["mic_pause"]))
        self._wake_var.set(d["wake_words"])
        self._key_var.set(d["api_key"])
        self._model_var.set(d["claude_model"])
        self._lang_var.set(d["response_language"])
        self._reclang_var.set(d["recognition_language"])

    def _collect(self) -> dict:
        return {
            "api_key":              self._key_var.get().strip(),
            "tts_voice":            self._voice_var.get(),
            "tts_pitch":            self._pitch_var.get().strip(),
            "tts_rate":             self._rate_var.get().strip(),
            "tts_volume":           self._vol_var.get().strip(),
            "mic_energy_threshold": self._energy_var.get(),
            "mic_dynamic":          self._dynamic_var.get(),
            "mic_pause":            float(self._pause_var.get() or 0.6),
            "wake_words":           self._wake_var.get(),
            "claude_model":         self._model_var.get(),
            "response_language":    self._lang_var.get(),
            "recognition_language": self._reclang_var.get(),
        }

    def _save(self):
        data = self._collect()
        save_settings(data)
        apply_to_config(data)
        if self.on_save:
            self.on_save(data)
        self.destroy()

    def _reset(self):
        self.data = dict(DEFAULTS)
        self._load_into_widgets()
