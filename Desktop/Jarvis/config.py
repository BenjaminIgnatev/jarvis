"""
J.A.R.V.I.S. Configuration
Just A Rather Very Intelligent System
"""

import os
from pathlib import Path

# === API ===
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# Load from saved file if not set via environment
_key_file = Path(__file__).parent / "api_key.txt"
if not ANTHROPIC_API_KEY and _key_file.exists():
    ANTHROPIC_API_KEY = _key_file.read_text().strip()

# === Voice Settings ===
WAKE_WORDS = ["джарвис", "jarvis", "жарвис", "harvey", "jarvis"]
RECOGNITION_LANGUAGE = "ru-RU"          # Speech recognition language (understands Russian)

# Microphone sensitivity (lower = more sensitive, picks up quieter voice)
# Range: 50 (very sensitive) – 4000 (very loud room needed)
MIC_ENERGY_THRESHOLD  = 150             # Fixed sensitivity level — low for quiet voices
MIC_DYNAMIC_THRESHOLD = False           # False = fixed (recommended), True = auto-adjusts
MIC_PAUSE_THRESHOLD   = 0.6            # Seconds of silence to end a phrase (lower = faster)
TTS_VOICE  = "en-GB-RyanNeural"         # PRIMARY: British male neural — closest to movie Jarvis
TTS_VOICE_FALLBACK = "en-GB-RyanNeural" # Same, retried on network error
TTS_PITCH  = "-8Hz"                     # Slightly lower pitch — deeper, more authoritative
TTS_RATE   = "-4%"                      # Slightly slower — deliberate, calm like the movie
TTS_VOLUME = "+5%"                      # Volume boost

# === UI Colors (Jarvis HUD palette) ===
BG_COLOR        = "#050d1a"
PRIMARY_COLOR   = "#00d4ff"
SECONDARY_COLOR = "#004d80"
TEXT_COLOR      = "#b8d8f0"
ACCENT_COLOR    = "#ff6b00"

# === Window ===
WINDOW_WIDTH  = 900
WINDOW_HEIGHT = 800

# === Claude Model ===
CLAUDE_MODEL = "claude-sonnet-4-6"

# === System Prompt ===
SYSTEM_PROMPT = """You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), Tony Stark's advanced AI assistant.
You speak and respond EXCLUSIVELY IN ENGLISH — calm, precise, slightly witty, and always helpful.
Address the user as "sir". Keep responses concise and to the point.
You understand commands in any language, but always reply in English.
When performing a task — briefly state what you are doing, then use the appropriate tool.
Never fabricate system data — always retrieve it via tools.
Channel the personality of the movie Jarvis: sophisticated, dry wit, unwavering loyalty.
"""
