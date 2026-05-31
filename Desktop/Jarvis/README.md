# J.A.R.V.I.S.
**Just A Rather Very Intelligent System** — AI desktop assistant powered by Claude API.

## Features
- Voice activation ("Jarvis..." wake word)
- Text and voice input
- Animated holographic HUD with dusty sphere
- Sphere pulses in sync with Jarvis's voice
- Real-time CPU / RAM / GPU / Battery monitor
- 26 system tools: apps, browser, files, volume, screenshots, and more
- Offline TTS fallback (Kokoro → Microsoft David)

## Stack
| Component | Technology |
|---|---|
| AI Core | Anthropic Claude (`claude-sonnet-4-6`) |
| UI | Tkinter + Pillow (animated HUD, 144 fps) |
| Voice Input | SpeechRecognition + Google Speech API |
| Voice Output | Edge TTS (`en-GB-RyanNeural`) → Kokoro → pyttsx3 |
| Audio | pygame |

## Setup

### 1. Install dependencies
```bash
УСТАНОВКА.bat
```
Or manually:
```bash
pip install -r requirements.txt
```

### 2. Add API key
Create `api_key.txt` in the project folder and paste your [Anthropic API key](https://console.anthropic.com):
```
sk-ant-...
```

### 3. Run
```bash
ЗАПУСК.bat
```
Or:
```bash
python main.py
```

## Usage
- **Voice:** Say *"Jarvis"* to activate, then speak your command
- **Text:** Type a command in the input field and press Enter or SEND
- **Settings:** Click ⚙ SETTINGS or press `Ctrl+S`
- **Exit:** Press `Ctrl+Q` or click EXIT

## Project Structure
```
main.py           — Entry point
jarvis_core.py    — Claude API integration (26 tools)
ui.py             — Animated Tkinter HUD
voice_engine.py   — Speech recognition + TTS
system_tools.py   — System control tools
config.py         — Configuration
settings_dialog.py — Settings UI
```
