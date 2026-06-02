"""
J.A.R.V.I.S. Voice Engine
Speech recognition (Google) + Text-to-speech (Edge TTS neural / pyttsx3 fallback)
"""

import asyncio
import hashlib
import io as _io
import math
import os
import queue
import re
import tempfile
import threading
import time
from pathlib import Path

import speech_recognition as sr

import config as _cfg
from config import (
    WAKE_WORDS, RECOGNITION_LANGUAGE,
    MIC_ENERGY_THRESHOLD, MIC_DYNAMIC_THRESHOLD, MIC_PAUSE_THRESHOLD,
)

# Microsoft David Desktop — offline English male fallback voice
_DAVID_VOICE_ID = (
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens"
    r"\TTS_MS_EN-US_DAVID_11.0"
)


class VoiceEngine:
    def __init__(self, on_wake_word=None, on_command=None, on_status=None):
        self.on_wake_word = on_wake_word or (lambda: None)
        self.on_command   = on_command   or (lambda t: None)
        self.on_status    = on_status    or (lambda s: None)

        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold        = MIC_ENERGY_THRESHOLD
        self.recognizer.dynamic_energy_threshold = MIC_DYNAMIC_THRESHOLD
        self.recognizer.pause_threshold         = MIC_PAUSE_THRESHOLD
        self.recognizer.phrase_threshold        = 0.2   # start recording faster
        self.recognizer.non_speaking_duration   = 0.4   # trim silence at edges

        self._stop      = False
        self._speaking  = False
        self._tts_queue = queue.Queue()
        self.voice_level = 0.0   # real-time amplitude 0.0–1.0, read by UI

        # TTS audio cache directory
        self._cache_dir = Path(__file__).parent / "tts_cache"
        self._cache_dir.mkdir(exist_ok=True)
        self._kokoro_lock = threading.Lock()

        # Init pygame audio
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
            self._pygame_ok = True
        except Exception:
            self._pygame_ok = False

        # Start TTS worker thread
        threading.Thread(target=self._tts_worker, daemon=True, name="TTS").start()

        # Pre-warm Kokoro so it's ready before the first speech call
        threading.Thread(target=self._prewarm_kokoro, daemon=True, name="KokoroWarm").start()

    # ─── Public API ──────────────────────────────────────────────────────────

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        """Strip symbols and markdown so TTS speaks only words."""
        # Replace acronym before stripping dots
        text = re.sub(r'J\.A\.R\.V\.I\.S\.?', 'Jarvis', text, flags=re.IGNORECASE)
        # Remove markdown formatting
        text = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', text)   # **bold**, *italic*
        text = re.sub(r'_{1,2}(.*?)_{1,2}', r'\1', text)      # __bold__, _italic_
        text = re.sub(r'`{1,3}.*?`{1,3}', '', text, flags=re.DOTALL)  # `code`
        text = re.sub(r'#+\s*', '', text)                      # ## headings
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)  # [text](url)
        # Remove symbols that TTS reads aloud
        text = re.sub(r'[◈●►▷❯→←↑↓•\-–—|/\\@#$%^&*_+=<>~`]', ' ', text)
        # Remove remaining punctuation except sentence-ending marks
        text = re.sub(r'[(){}\[\]"\']+', '', text)
        # Collapse extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def speak(self, text: str):
        """Queue text for TTS playback. Non-blocking."""
        if text and text.strip():
            self._tts_queue.put(self._clean_for_speech(text))

    def stop(self):
        self._stop = True

    def clear_tts_cache(self):
        """Delete all cached TTS audio files."""
        deleted = 0
        for f in self._cache_dir.glob("*.mp3"):
            try:
                f.unlink()
                deleted += 1
            except Exception:
                pass
        print(f"[TTS] Cache cleared: {deleted} files removed.")
        return deleted

    # ─── Kokoro pre-warm ─────────────────────────────────────────────────────

    def _prewarm_kokoro(self):
        """Download and cache Kokoro models at startup so first speech is instant."""
        try:
            with self._kokoro_lock:
                if not hasattr(self, '_kokoro_pipeline'):
                    from kokoro import KPipeline
                    print("[TTS] Pre-warming Kokoro neural voice...")
                    self._kokoro_pipeline = KPipeline(lang_code='b')
                    print("[TTS] Kokoro ready.")
        except Exception as e:
            print(f"[TTS] Kokoro pre-warm failed: {e}")

    # ─── TTS worker ──────────────────────────────────────────────────────────

    def _tts_worker(self):
        while not self._stop:
            try:
                text = self._tts_queue.get(timeout=0.2)
                self._speak_now(text)
                self._tts_queue.task_done()
            except queue.Empty:
                continue

    def _speak_now(self, text: str):
        self._speaking = True
        self.on_status("speaking")
        voice = _cfg.TTS_VOICE
        # Kokoro voice IDs: bm_*, bf_*, am_*, af_*  — Edge TTS IDs look like en-GB-RyanNeural
        use_kokoro = not ("-" in voice and voice.startswith("en"))
        try:
            if use_kokoro:
                self._tts_kokoro(text, voice)
            else:
                self._tts_edge(text)
        except Exception as e:
            # Fallback to the other engine
            print(f"[TTS] Primary TTS failed ({type(e).__name__}), trying fallback...")
            try:
                if use_kokoro:
                    self._tts_edge(text)
                else:
                    self._tts_kokoro(text, "bm_george")
            except Exception as e2:
                print(f"[TTS] Fallback TTS also failed ({type(e2).__name__}) — skipping audio")
        finally:
            self._speaking   = False
            self.voice_level = 0.0
            self.on_status("standby")

    # ─── Edge TTS cache helpers ───────────────────────────────────────────────

    def _cache_key(self, text: str) -> Path:
        """Return path to cached MP3 for this text + current voice settings."""
        key = f"{_cfg.TTS_VOICE}|{_cfg.TTS_PITCH}|{_cfg.TTS_RATE}|{_cfg.TTS_VOLUME}|{text}"
        h = hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]
        return self._cache_dir / f"{h}.mp3"

    def _play_mp3(self, path: str):
        """Play an MP3 file via pygame with animated voice level."""
        import pygame
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        _t0 = time.time()
        while pygame.mixer.music.get_busy():
            _e = time.time() - _t0
            self.voice_level = min(1.0,
                0.40 * abs(math.sin(_e * 4.5)) +
                0.35 * abs(math.sin(_e * 2.3 + 0.8)) +
                0.25 * abs(math.sin(_e * 7.1 + 1.5))
            )
            pygame.time.wait(7)

    # ─── Edge TTS (online, neural + offline cache) ────────────────────────────

    def _tts_edge(self, text: str):
        """
        Microsoft Edge TTS — en-GB-RyanNeural, British male.
        Audio is cached to disk on first use; subsequent calls play from cache
        without any network connection.
        """
        cache_file = self._cache_key(text)

        # ── Cache hit: play instantly, no network needed ──────────────────────
        if cache_file.exists():
            print(f"[TTS] Cache hit → {cache_file.name}")
            self._play_mp3(str(cache_file))
            return

        # ── Cache miss: fetch from Edge TTS, save, then play ─────────────────
        import edge_tts

        async def _generate() -> bytes:
            communicate = edge_tts.Communicate(
                text,
                _cfg.TTS_VOICE,
                pitch=_cfg.TTS_PITCH,
                rate=_cfg.TTS_RATE,
                volume=_cfg.TTS_VOLUME,
            )
            data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    data += chunk["data"]
            return data

        last_exc = None
        for attempt in range(2):          # retry once on network glitch
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                audio_bytes = loop.run_until_complete(_generate())
                loop.close()

                if not audio_bytes:
                    raise ValueError("Edge-TTS returned empty audio")

                # Save to cache
                cache_file.write_bytes(audio_bytes)
                print(f"[TTS] Cached → {cache_file.name}")

                self._play_mp3(str(cache_file))
                return  # success

            except Exception as e:
                last_exc = e
                if attempt == 0:
                    print(f"[TTS] Edge attempt 1 failed ({type(e).__name__}), retrying...")
                    time.sleep(0.5)

        raise last_exc  # both attempts failed → trigger Kokoro fallback

    # ─── Offline neural TTS: Kokoro (British male — bm_george) ──────────────

    def _tts_kokoro(self, text: str, voice: str = "bm_george"):
        """
        Fully offline neural TTS via Kokoro.
        Voice: bm_george — British male, closest to movie Jarvis quality.
        Install: pip install kokoro soundfile
        Models (~300 MB) download automatically from HuggingFace on first call.
        """
        import wave
        import numpy as np
        import pygame

        # Lazy-load pipeline (cached after first call, thread-safe)
        with self._kokoro_lock:
            if not hasattr(self, '_kokoro_pipeline'):
                try:
                    from kokoro import KPipeline
                except ImportError:
                    raise RuntimeError(
                        "Kokoro not installed. Run: pip install kokoro soundfile"
                    )
                print("[TTS] Initialising Kokoro offline neural voice "
                      "(first run downloads ~300 MB — please wait)...")
                self._kokoro_pipeline = KPipeline(lang_code='b')  # British English
                print("[TTS] Kokoro offline voice ready.")

        # Synthesise
        chunks = []
        for _, _, audio in self._kokoro_pipeline(text, voice=voice, speed=0.95):
            chunks.append(audio)

        if not chunks:
            raise ValueError("Kokoro returned empty audio")

        samples     = np.concatenate(chunks)
        sample_rate = 24000   # Kokoro output sample rate
        pcm = (samples * 32767).astype(np.int16)

        # ── Real amplitude envelope (10 ms buckets) ───────────────────────
        chunk_size = max(1, int(sample_rate * 0.010))
        amp_env = []
        for i in range(0, len(samples), chunk_size):
            rms = float(np.sqrt(np.mean(samples[i:i+chunk_size].astype(np.float32) ** 2)))
            amp_env.append(min(1.0, rms * 6))

        # ── Play from in-memory WAV (no temp file needed) ─────────────────
        wav_buf = _io.BytesIO()
        with wave.open(wav_buf, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm.tobytes())
        wav_buf.seek(0)

        sound    = pygame.mixer.Sound(wav_buf)
        channel  = sound.play()
        duration = sound.get_length()
        _t0      = time.time()

        while channel.get_busy():
            elapsed = time.time() - _t0
            if amp_env and duration > 0:
                idx = min(len(amp_env) - 1, int((elapsed / duration) * len(amp_env)))
                self.voice_level = amp_env[idx]
            pygame.time.wait(7)

    # ─── Offline fallback: Microsoft David (Windows built-in) ────────────────

    def _tts_david(self, text: str):
        """
        Offline fallback using Microsoft David Desktop (English male, built-in to Windows).
        Rate 165 wpm, slightly lower pitch to sound more authoritative.
        """
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 160)     # words per minute — deliberate pace
        engine.setProperty('volume', 1.0)

        # Select David (English male)
        voices = engine.getProperty('voices')
        for v in voices:
            if 'david' in v.name.lower():
                engine.setProperty('voice', v.id)
                break

        # Oscillate voice_level in background while pyttsx3 blocks this thread
        def _oscillate():
            t0 = time.time()
            while self._speaking:
                e = time.time() - t0
                self.voice_level = min(1.0,
                    0.40 * abs(math.sin(e * 4.5)) +
                    0.35 * abs(math.sin(e * 2.3 + 0.8)) +
                    0.25 * abs(math.sin(e * 7.1 + 1.5))
                )
                time.sleep(0.007)
            self.voice_level = 0.0

        threading.Thread(target=_oscillate, daemon=True).start()
        engine.say(text)
        engine.runAndWait()
        engine.stop()

    # ─── Speech recognition loop ─────────────────────────────────────────────

    def listen_loop(self):
        """
        Continuously listens for the wake word 'Jarvis', then captures
        the full command and fires on_command callback.
        """
        print("[Voice] Starting microphone listener...")
        try:
            with sr.Microphone() as mic:
                if not self._speaking:
                    self.on_status("calibrating")
                # Short ambient sample just to warm up the mic stream,
                # but we keep our fixed energy_threshold (not overridden).
                self.recognizer.adjust_for_ambient_noise(mic, duration=1)
                # Restore fixed threshold after calibration
                self.recognizer.energy_threshold        = MIC_ENERGY_THRESHOLD
                self.recognizer.dynamic_energy_threshold = MIC_DYNAMIC_THRESHOLD
                print(f"[Voice] Ready — energy_threshold={MIC_ENERGY_THRESHOLD}, dynamic={MIC_DYNAMIC_THRESHOLD}")

                while not self._stop:
                    if self._speaking:
                        time.sleep(0.1)
                        continue

                    self.on_status("standby")

                    try:
                        audio = self.recognizer.listen(
                            mic, timeout=None, phrase_time_limit=4
                        )
                    except sr.WaitTimeoutError:
                        continue
                    except Exception as e:
                        print(f"[Voice] Listen error: {e}")
                        time.sleep(1)
                        continue

                    # Recognise
                    try:
                        text = self.recognizer.recognize_google(
                            audio, language=_cfg.RECOGNITION_LANGUAGE
                        ).lower()
                    except (sr.UnknownValueError, sr.RequestError):
                        continue

                    # Wake word check
                    if any(w in text for w in _cfg.WAKE_WORDS):
                        self.on_wake_word()
                        print(f"[Voice] Wake word detected in: {text!r}")

                        # Check if the command was spoken in the SAME phrase as the wake word
                        # e.g. "Джарвис открой YouTube" → command = "открой YouTube"
                        inline_command = text
                        for w in _cfg.WAKE_WORDS:
                            inline_command = inline_command.replace(w, "").strip(" ,.")

                        if inline_command:
                            # Command was in the same phrase — use it directly
                            print(f"[Voice] Inline command: {inline_command!r}")
                            self.on_command(inline_command)
                        else:
                            # Wake word only — listen for separate command phrase
                            self.on_status("listening")
                            try:
                                cmd_audio = self.recognizer.listen(
                                    mic, timeout=5, phrase_time_limit=20
                                )
                                command = self.recognizer.recognize_google(
                                    cmd_audio, language=_cfg.RECOGNITION_LANGUAGE
                                )
                                if command.strip():
                                    print(f"[Voice] Command: {command}")
                                    self.on_command(command)
                            except sr.WaitTimeoutError:
                                print("[Voice] No command received after wake word.")
                            except sr.UnknownValueError:
                                self.speak("I didn't quite catch that, sir. Please try again.")
                            except Exception as e:
                                print(f"[Voice] Command error: {e}")

        except Exception as e:
            print(f"[Voice] Fatal microphone error: {e}")
            self.on_status("error")
