"""
J.A.R.V.I.S. HUD Interface
Animated Jarvis-style holographic UI built with Tkinter.
"""

import math
import queue
import tkinter as tk
import tkinter.font as tkfont
import datetime
from PIL import Image, ImageDraw, ImageTk
from config import (
    BG_COLOR, PRIMARY_COLOR, SECONDARY_COLOR, TEXT_COLOR, ACCENT_COLOR,
    WINDOW_WIDTH, WINDOW_HEIGHT
)


class JarvisUI:
    # ─── State colors ─────────────────────────────────────────────────────────
    STATE_COLORS = {
        "idle":        ("#001122", "#002244", "#004488", "#0088cc"),
        "standby":     ("#001a2a", "#003355", "#0055aa", "#00aaff"),
        "calibrating": ("#1a1a00", "#333300", "#666600", "#cccc00"),
        "listening":   ("#001a00", "#003300", "#005500", "#00cc66"),
        "thinking":    ("#1a0011", "#330022", "#660044", "#cc00aa"),
        "speaking":    ("#001122", "#002244", "#0044aa", "#00d4ff"),
        "tool":        ("#110a00", "#221500", "#553300", "#ff8800"),
        "error":       ("#1a0000", "#330000", "#660000", "#ff3333"),
    }

    STATE_LABELS = {
        "idle":        "IDLE",
        "standby":     "READY",
        "calibrating": "CALIBRATING",
        "listening":   "LISTENING",
        "thinking":    "PROCESSING",
        "speaking":    "SPEAKING",
        "tool":        "EXECUTING",
        "error":       "ERROR",
    }

    STATE_HINTS = {
        "idle":        "",
        "standby":     'Say "Jarvis..." to activate',
        "calibrating": "Calibrating microphone...",
        "listening":   "Speak your command...",
        "thinking":    "Processing request...",
        "speaking":    "Playing response...",
        "tool":        "Running tool...",
        "error":       "An error occurred.",
    }

    def __init__(self, root: tk.Tk, on_text_command=None, on_clear=None, on_quit=None, on_settings=None, voice_engine=None):
        self.root = root
        self.on_text_command = on_text_command
        self.on_clear = on_clear
        self.on_quit = on_quit
        self.on_settings   = on_settings
        self._voice_engine = voice_engine

        self._state = "idle"
        self._frame = 0
        self._queue = queue.Queue()

        self._build()
        self._build_dust()
        self._animate()
        self._poll_queue()

    # ─── Build UI ─────────────────────────────────────────────────────────────

    def _build(self):
        r = self.root
        r.title("J.A.R.V.I.S.  ·  Just A Rather Very Intelligent System")
        r.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        r.minsize(700, 700)
        r.configure(bg=BG_COLOR)

        # Window icon
        try:
            import os
            ico = os.path.join(os.path.dirname(__file__), "jarvis.ico")
            r.iconbitmap(ico)
        except Exception:
            pass

        # Dark title bar (Windows 10/11 DWM API)
        try:
            import ctypes, sys
            if sys.platform == "win32":
                r.update()
                hwnd = ctypes.windll.user32.GetParent(r.winfo_id())
                dwmapi = ctypes.WinDLL("dwmapi")
                # Enable dark mode for title bar
                dark = ctypes.c_int(1)
                dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
                # Caption (title bar background) color — #050d1a in BGR
                caption_color = ctypes.c_int(0x1a0d05)
                dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption_color), ctypes.sizeof(caption_color))
                # Caption text color — #00d4ff in BGR
                text_color = ctypes.c_int(0xffd400)
                dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text_color), ctypes.sizeof(text_color))
                # Border color — #004d80 in BGR
                border_color = ctypes.c_int(0x804d00)
                dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_color), ctypes.sizeof(border_color))
        except Exception:
            pass

        # Fonts
        self._f_title  = tkfont.Font(family="Consolas", size=13, weight="bold")
        self._f_status = tkfont.Font(family="Consolas", size=11, weight="bold")
        self._f_log    = tkfont.Font(family="Consolas", size=10)
        self._f_small  = tkfont.Font(family="Consolas", size=8)
        self._f_hint   = tkfont.Font(family="Consolas", size=9)

        # ── Header ──────────────────────────────────────────────────────────
        hdr = tk.Frame(r, bg=BG_COLOR)
        hdr.pack(fill=tk.X, padx=16, pady=(10, 0))

        tk.Label(hdr, text="◈ J.A.R.V.I.S.", font=self._f_title,
                 fg=PRIMARY_COLOR, bg=BG_COLOR).pack(side=tk.LEFT)
        tk.Label(hdr, text="  STARK TECH  v2.0", font=self._f_small,
                 fg=SECONDARY_COLOR, bg=BG_COLOR).pack(side=tk.LEFT, pady=3)

        self._lbl_online = tk.Label(hdr, text="● ONLINE", font=self._f_small,
                                    fg="#00ff88", bg=BG_COLOR)
        self._lbl_online.pack(side=tk.RIGHT)

        tk.Button(hdr, text="⚙ SETTINGS", font=self._f_small,
                  fg=PRIMARY_COLOR, bg="#081828",
                  activebackground="#0d2d48", activeforeground=PRIMARY_COLOR,
                  relief=tk.FLAT, cursor="hand2", padx=8, pady=3, bd=0,
                  command=self._do_settings).pack(side=tk.RIGHT, padx=8)

        self._lbl_clock = tk.Label(hdr, text="", font=self._f_small,
                                   fg=SECONDARY_COLOR, bg=BG_COLOR)
        self._lbl_clock.pack(side=tk.RIGHT, padx=14)

        # Divider
        tk.Frame(r, bg=SECONDARY_COLOR, height=1).pack(fill=tk.X, padx=16, pady=4)

        # ── Body ────────────────────────────────────────────────────────────
        body = tk.Frame(r, bg=BG_COLOR)
        body.pack(fill=tk.BOTH, expand=True, padx=16)

        # Top — visualiser centered + status labels below it
        top = tk.Frame(body, bg=BG_COLOR)
        top.pack(fill=tk.X)

        self._canvas = tk.Canvas(top, width=260, height=260,
                                 bg=BG_COLOR, highlightthickness=0)
        self._canvas.pack(pady=(80, 2))

        self._lbl_status = tk.Label(top, text="IDLE",
                                    font=self._f_status, fg=SECONDARY_COLOR, bg=BG_COLOR)
        self._lbl_status.pack()

        self._lbl_hint = tk.Label(top, text="",
                                  font=self._f_hint, fg="#334455", bg=BG_COLOR)
        self._lbl_hint.pack(pady=(0, 2))

        self._lbl_sysinfo = tk.Label(top, text="",
                                     font=self._f_log, fg="#4a8ab0", bg=BG_COLOR,
                                     justify=tk.CENTER)
        self._lbl_sysinfo.pack(pady=(0, 6))

        # Bottom — log (no divider)
        log_frame = tk.Frame(body, bg=BG_COLOR)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self._log = tk.Text(log_frame, font=self._f_log,
                            bg="#04101e", fg=TEXT_COLOR,
                            insertbackground=PRIMARY_COLOR,
                            selectbackground="#0a3060",
                            relief=tk.FLAT, wrap=tk.WORD,
                            state=tk.DISABLED,
                            padx=10, pady=8,
                            spacing1=2, spacing3=4)
        self._log.pack(fill=tk.BOTH, expand=True)

        # Log tags
        self._log.tag_config("ts",     foreground="#1a3344",  font=self._f_small)
        self._log.tag_config("user",   foreground="#66aaff",  font=("Consolas", 10, "bold"))
        self._log.tag_config("jarvis", foreground="#00ffaa",  font=("Consolas", 10))
        self._log.tag_config("tool",   foreground=ACCENT_COLOR, font=("Consolas", 9, "italic"))
        self._log.tag_config("system", foreground="#334466",  font=("Consolas", 9, "italic"))
        self._log.tag_config("error",  foreground="#ff4444")

        # ── Footer ──────────────────────────────────────────────────────────
        tk.Frame(r, bg=SECONDARY_COLOR, height=1).pack(fill=tk.X, padx=16, pady=4)

        foot = tk.Frame(r, bg=BG_COLOR)
        foot.pack(fill=tk.X, padx=16, pady=(0, 8))

        tk.Label(foot, text="▷", font=self._f_status,
                 fg=PRIMARY_COLOR, bg=BG_COLOR).pack(side=tk.LEFT)

        self._entry = tk.Entry(foot, font=self._f_log,
                               bg="#04101e", fg=TEXT_COLOR,
                               insertbackground=PRIMARY_COLOR,
                               relief=tk.FLAT,
                               highlightthickness=1,
                               highlightcolor=PRIMARY_COLOR,
                               highlightbackground="#1a3a55")
        self._entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6, ipady=5)
        self._entry.bind("<Return>", self._submit_text)

        for txt, cmd in [("SEND", self._submit_text),
                         ("CLEAR", self._do_clear),
                         ("EXIT", self._do_quit)]:
            tk.Button(foot, text=txt, font=self._f_small,
                      fg=PRIMARY_COLOR, bg="#081828",
                      activebackground="#0d2d48", activeforeground=PRIMARY_COLOR,
                      relief=tk.FLAT, cursor="hand2", padx=8, pady=4, bd=0,
                      command=cmd).pack(side=tk.LEFT, padx=2)

        # Status bar
        self._lbl_bar = tk.Label(r, text="Ctrl+Q exit  |  Ctrl+S settings  |  Type a command or say 'Jarvis'",
                                 font=self._f_small, fg="#1a3344", bg=BG_COLOR)
        self._lbl_bar.pack(pady=(0, 4))

        # Keybinds
        r.bind("<Control-q>", lambda e: self._do_quit())
        r.bind("<Control-c>", lambda e: self._do_clear())
        r.bind("<Control-s>", lambda e: self._do_settings())
        r.focus_set()

        # Dark title bar matching Jarvis theme (Windows 10/11)
        r.update()
        self._apply_dark_titlebar(r)

    # ─── Dark title bar ──────────────────────────────────────────────────────

    @staticmethod
    def _apply_dark_titlebar(root: tk.Tk):
        """Apply dark title bar with Jarvis colours using Windows DWM API."""
        try:
            import ctypes
            hwnd = root.winfo_id()
            dwm  = ctypes.windll.dwmapi

            def _colorref(hex_color: str) -> ctypes.c_int:
                """Convert #RRGGBB to Windows COLORREF (0x00BBGGRR)."""
                h = hex_color.lstrip('#')
                r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
                return ctypes.c_int(b << 16 | g << 8 | r)

            # Enable immersive dark mode (attribute 20 on Win11, 19 on Win10)
            dark = ctypes.c_int(1)
            if dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), 4) != 0:
                dwm.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(dark), 4)

            # Caption (title bar) background — deep navy #050d1a
            caption_color = _colorref(BG_COLOR)
            dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption_color), 4)

            # Caption text — cyan #00d4ff
            text_color = _colorref(PRIMARY_COLOR)
            dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text_color), 4)

            # Border / accent — dark blue #004d80
            border_color = _colorref(SECONDARY_COLOR)
            dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_color), 4)

        except Exception:
            pass   # Silently ignore if DWM not available

    # ─── Dust particle data ───────────────────────────────────────────────────

    def _build_dust(self):
        """Pre-generate fine dust particles — tiny 1px motes, no blobs."""
        import random
        rng = random.Random(42)

        # 2200 fine motes: (theta, cos_phi, max_alpha, drift)
        # drift ≈ 1.0 → rotate with sphere; slight spread creates turbulence
        self._dust = []
        for _ in range(2200):
            theta = rng.uniform(0, 2 * math.pi)
            cphi  = rng.uniform(-0.99, 0.99)
            alpha = rng.randint(18, 210)
            drift = rng.uniform(0.88, 1.12)
            self._dust.append((theta, cphi, alpha, drift))

        # 130 bright sparks (front-only highlight motes)
        self._sparks = []
        for _ in range(130):
            theta = rng.uniform(0, 2 * math.pi)
            cphi  = rng.uniform(-0.92, 0.92)
            drift = rng.uniform(0.92, 1.08)
            self._sparks.append((theta, cphi, drift))

    # ─── Animation ────────────────────────────────────────────────────────────

    def _animate(self):
        self._frame += 1
        self._draw()
        self._update_clock()
        self.root.after(7, self._animate)   # ~144 fps

    def _draw(self):
        # ── Setup ─────────────────────────────────────────────────────────────
        SCALE = 3
        W  = 260
        SW = W * SCALE
        cx = cy = SW // 2
        S  = SCALE
        SR = 126 * S            # sphere radius

        t   = self._frame * 0.04
        rot = t * 0.45          # globe Y-axis rotation (radians)
        col = self.STATE_COLORS.get(self._state, self.STATE_COLORS["idle"])
        bg  = self._hex_rgb(BG_COLOR)
        c2  = self._hex_rgb(col[2])
        c3  = self._hex_rgb(col[3])

        # Precompute HUD colors — boosted so they're always visible on dark bg
        hud_c0 = self._hex_rgb(col[1])   # dim (was col[0] — nearly invisible)
        hud_c1 = self._hex_rgb(col[2])   # mid
        hud_c2 = self._hex_rgb(col[3])   # bright
        # Extra-bright variant: clamp to 255
        hud_c3 = tuple(min(255, v + 60) for v in hud_c2)

        # ── SINGLE content layer: all inside-sphere drawing here ──────────────
        # Starting with an opaque sphere fill guarantees putalpha works correctly
        content = Image.new("RGBA", (SW, SW), (0, 0, 0, 0))
        d       = ImageDraw.Draw(content)

        # Helper lambdas (capture d)
        def oval(x, y, r, outline=None, fill=None, width=1):
            x, y, r = int(x), int(y), max(1, int(r))
            d.ellipse([x-r, y-r, x+r, y+r], outline=outline, fill=fill, width=width)

        def arc(x, y, r, start_deg, extent_deg, color, width=2):
            x, y, r = int(x), int(y), max(1, int(r))
            ps = (-start_deg - extent_deg) % 360
            pe = (-start_deg) % 360
            d.arc([x-r, y-r, x+r, y+r], ps, pe, fill=color, width=width)

        # ── 1. Sphere background (opaque) ─────────────────────────────────────
        d.ellipse([cx-SR, cy-SR, cx+SR, cy+SR], fill=(*bg, 255))

        # Radial depth: dark at edge, bg at centre (covers outer ~20% of radius)
        for i in range(48):
            frac = i / 48
            r    = SR - int(frac * SR * 0.20)
            dark = int(80 * (1 - frac) ** 2.5)
            fc   = (max(0, bg[0]-dark), max(0, bg[1]-dark), max(0, bg[2]-dark))
            d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(*fc, 255))

        # Soft inner glow (upper-left light source)
        lx = cx - int(SR * 0.25)
        ly = cy - int(SR * 0.25)
        for i in range(25):
            frac   = i / 25
            r      = int(SR * 0.65 * (1 - frac))
            bright = int(22 * (1 - frac) ** 1.5)
            fc     = (min(255, bg[0]+bright), min(255, bg[1]+bright), min(255, bg[2]+bright))
            d.ellipse([lx-r, ly-r, lx+r, ly+r], fill=(*fc, 255))

        # ── 2. Dusty sphere — back hemisphere (behind HUD) ───────────────────
        _RS = int(SR * 0.97)   # motes sit on the sphere surface

        for theta0, cphi, alpha, drift in self._dust:
            angle = theta0 + rot * drift
            sphi  = math.sqrt(max(0.0, 1.0 - cphi * cphi))
            x3    = sphi * math.sin(angle)
            z3    = sphi * math.cos(angle)
            if z3 >= 0:
                continue
            depth = (z3 + 1) * 0.5   # 0 (far back) → 0.5 (equator)
            al    = int(alpha * depth * 0.65)
            if al < 5:
                continue
            sx = cx + int(_RS * x3)
            sy = cy - int(_RS * cphi)
            d.ellipse([sx-2, sy-2, sx+2, sy+2], fill=(*c2, al))

        # ── 3. Jarvis HUD elements (drawn on opaque sphere background) ─────────

        # Outer tick ring
        for i in range(72):
            a     = math.radians(i * 5)
            major = i % 9 == 0
            r_in  = (112 if major else 116) * S
            r_out = 121 * S
            x1 = cx + r_in  * math.cos(a);  y1 = cy + r_in  * math.sin(a)
            x2 = cx + r_out * math.cos(a);  y2 = cy + r_out * math.sin(a)
            tick_col = (*hud_c2, 220) if major else (*hud_c1, 150)
            d.line([(x1, y1), (x2, y2)], fill=tick_col, width=S if major else max(1, S-1))

        # Voice level for speaking animation
        vl = 0.0
        if self._state == "speaking":
            if self._voice_engine is not None:
                vl = getattr(self._voice_engine, 'voice_level', 0.0)
            # Fallback baseline so animation is always visible when speaking
            vl = max(vl, 0.25 + 0.20 * abs(math.sin(t * 4.5)))

        # Concentric rings (bright, clearly visible)
        ring_colors = [(*hud_c1, 180), (*hud_c2, 200), (*hud_c2, 160)]
        for idx, radius in enumerate([110, 96, 82]):
            if self._state == "speaking":
                # Rings stay inside sphere — vary WIDTH and ALPHA with voice level
                # (scaling radius clips against sphere mask and rings disappear)
                r_px   = radius * S
                rw     = (S * 2 + int(S * 4 * vl)) if idx == 0 else (S + int(S * 2 * vl))
                alpha  = min(255, 160 + int(95 * vl))
                d.ellipse([cx-r_px, cy-r_px, cx+r_px, cy+r_px],
                          outline=(*hud_c2, alpha), width=rw)
            else:
                pulse = 1.0
                if self._state == "listening":
                    pulse = 1 + 0.07 * math.sin(t * 3 + idx)
                elif self._state == "thinking":
                    pulse = 1 + 0.04 * math.sin(t * 5 + idx * 1.2)
                r_px = int(radius * pulse * S)
                d.ellipse([cx-r_px, cy-r_px, cx+r_px, cy+r_px],
                          outline=ring_colors[idx], width=S*2 if idx == 0 else S)

        # Rotating arc segments
        n_arcs    = 8 if self._state == "thinking" else 6
        rot_speed = 25 if self._state == "thinking" else (8 + 10 * vl)
        for i in range(n_arcs):
            angle   = (360 / n_arcs * i) + t * rot_speed
            bright  = 0.5 + 0.5 * math.sin(t * 2 + i)
            span    = 35 if self._state == "thinking" else (22 + int(28 * vl))
            arc_w   = 2*S + int(S * 2 * vl) if self._state == "speaking" else 2*S
            arc_col = (*hud_c3, 230) if bright > 0.5 else (*hud_c2, 180)
            arc(cx, cy, 75*S, angle, span, arc_col, width=arc_w)

        # Hexagon (3 nested, rotating)
        hr        = 50 * S
        hex_pulse = 1 + (0.06 + 0.18 * vl) * abs(math.sin(
            t * (5 if self._state in ("listening","speaking") else 2)))
        hex_colors = [(*hud_c3, 220), (*hud_c2, 180), (*hud_c1, 160)]
        for sc_idx, (sc, direction) in enumerate([(1.0, 1), (0.6, -1), (0.35, 1)]):
            pts = [
                (cx + hr*sc*hex_pulse*math.cos(math.radians(60*i + direction*t*6)),
                 cy + hr*sc*hex_pulse*math.sin(math.radians(60*i + direction*t*6)))
                for i in range(6)
            ]
            lw = 2*S if sc == 1.0 else S
            for j in range(6):
                d.line([pts[j], pts[(j+1)%6]], fill=hex_colors[sc_idx], width=lw)

        # Centre glow
        glow_r = 14 + 6 * abs(math.sin(
            t * (4 if self._state in ("listening","speaking") else 2)))
        if self._state == "speaking":
            glow_r += 16 * vl   # expand with voice amplitude
        glow_layers = [
            (glow_r+12, (*hud_c0, 120)),
            (glow_r+6,  (*hud_c1, 160)),
            (glow_r+2,  (*hud_c2, 200)),
            (glow_r-2,  (*hud_c3, 240)),
        ]
        for step, fc in glow_layers:
            if step > 0:
                oval(cx, cy, int(step*S), fill=fc)
        # Bright white centre dot
        oval(cx, cy, 7*S, outline=(255, 255, 255, 200), fill=(*hud_c3, 240), width=S)

        # Curved brackets — arc segments following the sphere rim
        br = int(SR * 0.91)
        for angle_center in [315, 45, 135, 225]:
            d.arc([cx-br, cy-br, cx+br, cy+br],
                  angle_center - 14, angle_center + 14,
                  fill=(*hud_c2, 200), width=S*2)

        # ── 4. Dusty sphere — front hemisphere (over HUD) ────────────────────
        for theta0, cphi, alpha, drift in self._dust:
            angle = theta0 + rot * drift
            sphi  = math.sqrt(max(0.0, 1.0 - cphi * cphi))
            x3    = sphi * math.sin(angle)
            z3    = sphi * math.cos(angle)
            if z3 < 0:
                continue
            depth = (z3 + 1) * 0.5   # 0.5 (equator) → 1 (front)
            al    = int(alpha * depth)
            if al < 5:
                continue
            sx = cx + int(_RS * x3)
            sy = cy - int(_RS * cphi)
            d.ellipse([sx-2, sy-2, sx+2, sy+2], fill=(*c2, al))

        # Bright sparks — front only
        for theta0, cphi, drift in self._sparks:
            angle = theta0 + rot * drift
            sphi  = math.sqrt(max(0.0, 1.0 - cphi * cphi))
            x3    = sphi * math.sin(angle)
            z3    = sphi * math.cos(angle)
            if z3 < 0.08:
                continue
            depth = (z3 + 1) * 0.5
            sx = cx + int(_RS * x3)
            sy = cy - int(_RS * cphi)
            d.ellipse([sx-1, sy-1, sx+1, sy+1], fill=(*c3, int(225 * depth)))

        # ── Clip content to sphere ─────────────────────────────────────────────
        mask = Image.new("L", (SW, SW), 0)
        ImageDraw.Draw(mask).ellipse([cx-SR, cy-SR, cx+SR, cy+SR], fill=255)
        content.putalpha(mask)

        # ── Glass layer (Fresnel rim + tint — separate so HUD isn't buried) ────
        glass = Image.new("RGBA", (SW, SW), (0, 0, 0, 0))
        gd    = ImageDraw.Draw(glass)

        # Fresnel rim — edge darkening
        for i in range(32):
            r     = SR - i * S
            alpha = int(220 * ((1 - i/32) ** 2.2))
            gd.ellipse([cx-r, cy-r, cx+r, cy+r],
                       outline=(0, 3, 10, alpha), width=S)

        # Coloured rim glow (animated)
        rim_strength = 0.18 + (0.35 * vl if self._state == "speaking" else 0)
        rim_p = 1 + rim_strength * abs(math.sin(
            t * (3 if self._state in ("listening","speaking","thinking") else 1)))
        for i in range(16):
            r     = SR - i * S
            alpha = int(90 * rim_p * (1 - i/16))
            gd.ellipse([cx-r, cy-r, cx+r, cy+r],
                       outline=(*c2, alpha), width=S)

        # Subtle glass body tint
        gd.ellipse([cx-SR+S*5, cy-SR+S*5, cx+SR-S*5, cy+SR-S*5],
                   fill=(140, 215, 255, 6))

        # Bottom caustic
        by  = cy + int(SR*0.65)
        brx, bry = int(SR*0.30), int(SR*0.09)
        for i in range(8):
            frac  = i/8
            alpha = int(26*(1-frac))
            rx    = int(brx*(1-frac*0.4))
            ry    = int(bry*(1-frac*0.4))
            if rx > 0 and ry > 0:
                gd.ellipse([cx-rx, by-ry, cx+rx, by+ry], fill=(*c3, alpha))

        # ── Composite ─────────────────────────────────────────────────────────
        result = Image.new("RGBA", (SW, SW), (*bg, 255))
        result = Image.alpha_composite(result, content)   # sphere + HUD
        result = Image.alpha_composite(result, glass)     # glass surface

        result = result.convert("RGB").resize((W, W), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(result)

        c = self._canvas
        c.delete("all")
        c.create_image(0, 0, image=self._photo, anchor="nw")

    @staticmethod
    def _hex_rgb(hex_color: str) -> tuple:
        h = hex_color.lstrip('#')
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

    def _update_clock(self):
        now = datetime.datetime.now().strftime("%H:%M:%S  %d.%m.%Y")
        self._lbl_clock.config(text=now)

    # ─── State ────────────────────────────────────────────────────────────────

    def set_state(self, state: str):
        """Thread-safe state update."""
        self._queue.put(("state", state))

    def _apply_state(self, state: str):
        self._state = state
        col = self.STATE_COLORS.get(state, self.STATE_COLORS["idle"])
        self._lbl_status.config(text=self.STATE_LABELS.get(state, state.upper()),
                                fg=col[3])
        self._lbl_hint.config(text=self.STATE_HINTS.get(state, ""))

    # ─── Log ─────────────────────────────────────────────────────────────────

    def log(self, text: str, role: str = "system"):
        """Thread-safe log append."""
        self._queue.put(("log", text, role))

    def _append_log(self, text: str, role: str):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self._log.config(state=tk.NORMAL)
        self._log.insert(tk.END, f"\n[{ts}] ", "ts")

        prefix_map = {
            "user":   ("YOU ❯ ",    "user"),
            "jarvis": ("JARVIS ❯ ", "jarvis"),
            "tool":   ("TOOL ❯ ",   "tool"),
            "error":  ("ERR ❯ ",    "error"),
            "system": ("// ",       "system"),
        }
        prefix, tag = prefix_map.get(role, ("", "system"))
        self._log.insert(tk.END, prefix, tag)
        self._log.insert(tk.END, text + "\n", tag)
        self._log.config(state=tk.DISABLED)
        self._log.see(tk.END)

    def clear_log(self):
        self._queue.put(("clear",))

    def _do_clear_log(self):
        self._log.config(state=tk.NORMAL)
        self._log.delete("1.0", tk.END)
        self._log.config(state=tk.DISABLED)

    # ─── System info ─────────────────────────────────────────────────────────

    def update_sysinfo(self, cpu: float, ram: float, bat=None, gpu=None):
        self._queue.put(("sysinfo", cpu, ram, bat, gpu))

    def _apply_sysinfo(self, cpu, ram, bat, gpu):
        parts = [f"CPU {cpu:.0f}%", f"RAM {ram:.0f}%"]
        if gpu is not None:
            parts.append(f"GPU {gpu:.0f}%")
        if bat is not None:
            parts.append(f"BAT {bat:.0f}%")
        self._lbl_sysinfo.config(text="  |  ".join(parts))

    # ─── Queue poll ──────────────────────────────────────────────────────────

    def _poll_queue(self):
        try:
            while True:
                msg = self._queue.get_nowait()
                if msg[0] == "state":
                    self._apply_state(msg[1])
                elif msg[0] == "log":
                    self._append_log(msg[1], msg[2])
                elif msg[0] == "clear":
                    self._do_clear_log()
                elif msg[0] == "sysinfo":
                    self._apply_sysinfo(msg[1], msg[2], msg[3], msg[4])
        except queue.Empty:
            pass
        self.root.after(40, self._poll_queue)

    # ─── Input handlers ──────────────────────────────────────────────────────

    def _submit_text(self, _=None):
        text = self._entry.get().strip()
        if text and self.on_text_command:
            self._entry.delete(0, tk.END)
            self.on_text_command(text)

    def _do_clear(self):
        self.clear_log()
        if self.on_clear:
            self.on_clear()

    def _do_settings(self):
        if self.on_settings:
            self.on_settings()

    def _do_quit(self):
        if self.on_quit:
            self.on_quit()
