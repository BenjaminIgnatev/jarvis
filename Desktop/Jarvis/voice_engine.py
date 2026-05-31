"""
J.A.R.V.I.S. Voice Engine
Speech recognition (Google) + Text-to-speech (Edge TTS neural / pyttsx3 fallback)
"""

import asyncio
import io as _io
import math
import os
import queue
import re
import tempfile
import threading
import time

import speech_recognition as sr

from config import (
    WAKE_WORDS, RECOGNITION_LANGUAGE,
    TTS_VOICE, TTS_PITCH, TTS_RATE, TTS_VOLUME,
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

        # Init pygame audio
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
            self._pygame_ok = True
        except Exception:
            self._pygame_ok = False

        # Start TTS worker thread
        threading.Thread(target=self._tts_worker, daemon=True, name="TTS").start()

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
        try:
            self._tts_edge(text)
        except Exception as e:
            print(f"[TTS] Edge-TTS failed ({type(e).__name__}) — switching to offline neural voice")
            try:
                self._tts_kokoro(text)
            except Exception as e2:
                print(f"[TTS] Kokoro failed ({type(e2).__name__}) — falling back to system voice")
                try:
                    self._tts_david(text)
                except Exception as e3:
                    print(f"[TTS] All voices failed: {e3}")
                    print(f"[JARVIS] {text}")
        finally:
            self._speaking   = False
            self.voice_level = 0.0
            self.on_status("standby")

    # ─── Edge TTS (online, neural) ────────────────────────────────────────────

    def _tts_edge(self, text: str):
        """
        Microsoft Edge TTS — en-GB-RyanNeural, British male.
        Retries once on network error.
        """
        import edge_tts, pygame

        async def _generate(attempt: int) -> bytes:
            communicate = edge_tts.Communicate(
                text,
                TTS_VOICE,
                pitch=TTS_PITCH,
                rate=TTS_RATE,
                volume=TTS_VOLUME,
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
                audio_bytes = loop.run_until_complete(_generate(attempt))
                loop.close()

                if not audio_bytes:
                    raise ValueError("Edge-TTS returned empty audio")

                # Save to temp MP3 and play via pygame
                tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
                tmp.write(audio_bytes)
                tmp.close()

                try:
                    pygame.mixer.music.load(tmp.name)
                    pygame.mixer.music.play()
                    _t0 = time.time()
                    while pygame.mixer.music.get_busy():
                        _e = time.time() - _t0
                        # speech-like amplitude: mix of syllable + word + phoneme rhythms
                        self.voice_level = min(1.0,
                            0.40 * abs(math.sin(_e * 4.5)) +
                            0.35 * abs(math.sin(_e * 2.3 + 0.8)) +
                            0.25 * abs(math.sin(_e * 7.1 + 1.5))
                        )
                        pygame.time.wait(7)
                finally:
                    try:
                        os.unlink(tmp.name)
                    except Exception:
                        pass
                return  # success

            except Exception as e:
                last_exc = e
                if attempt == 0:
                    print(f"[TTS] Edge attempt 1 failed ({type(e).__name__}), retrying...")
                    time.sleep(0.5)

        raise last_exc  # both attempts failed → trigger fallback

    # ─── Offline neural TTS: Kokoro (British male — bm_george) ──────────────

    def _tts_kokoro(self, text: str):
        """
        Fully offline neural TTS via Kokoro.
        Voice: bm_george — British male, closest to movie Jarvis quality.
        Install: pip install kokoro soundfile
        Models (~300 MB) download automatically from HuggingFace on first call.
        """
        import wave
        import numpy as np
        import pygame

        # Lazy-load pipeline (cached after first call)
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
        for _, _, audio in self._kokoro_pipeline(text, voice='bm_george', speed=0.95):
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
                            audio, language=RECOGNITION_LANGUAGE
                        ).lower()
                    except (sr.UnknownValueError, sr.RequestError):
                        continue

                    # Wake word check
                    if any(w in text for w in WAKE_WORDS):
                        self.on_wake_word()
                        print(f"[Voice] Wake word detected in: {text!r}")

                        # Check if the command was spoken in the SAME phrase as the wake word
                        # e.g. "Джарвис открой YouTube" → command = "открой YouTube"
                        inline_command = text
                        for w in WAKE_WORDS:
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
                                    cmd_audio, language=RECOGNITION_LANGUAGE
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
