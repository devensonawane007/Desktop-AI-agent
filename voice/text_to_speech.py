"""
JARVIS Text-to-Speech (edge-tts)
Neural voice synthesis with async playback and pyttsx3 fallback.
"""

import os
import threading
import queue
import tempfile
from typing import Optional, Callable
from config import config
from utils.logger import setup_logger

log = setup_logger("voice.tts")


class TextToSpeech:
    """Text-to-speech engine using edge-tts (neural) with pyttsx3 fallback."""

    def __init__(self):
        self._queue: queue.Queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._speaking = False
        self._on_speaking_started: Optional[Callable] = None
        self._on_speaking_finished: Optional[Callable] = None
        self._use_edge_tts = config.voice.tts_engine == "edge-tts"
        self._pygame_initialized = False
        self._pyttsx3_engine = None

    def set_speaking_callbacks(
        self,
        on_start: Optional[Callable] = None,
        on_finish: Optional[Callable] = None,
    ):
        """Set callbacks for speech start/finish events."""
        self._on_speaking_started = on_start
        self._on_speaking_finished = on_finish

    def _init_pygame(self) -> bool:
        """Initialize pygame mixer for audio playback."""
        if self._pygame_initialized:
            return True
        try:
            import pygame
            pygame.mixer.init()
            self._pygame_initialized = True
            log.info("pygame mixer initialized for TTS playback")
            return True
        except Exception as e:
            log.warning(f"pygame init failed: {e}")
            return False

    def _init_pyttsx3(self):
        """Initialize pyttsx3 as fallback (must be called from worker thread)."""
        if self._pyttsx3_engine is not None:
            return
        try:
            import pyttsx3
            self._pyttsx3_engine = pyttsx3.init()
            self._pyttsx3_engine.setProperty("rate", config.voice.tts_rate)
            self._pyttsx3_engine.setProperty("volume", config.voice.tts_volume)

            voices = self._pyttsx3_engine.getProperty("voices")
            for voice in voices:
                if "david" in voice.name.lower() or "english" in voice.name.lower():
                    self._pyttsx3_engine.setProperty("voice", voice.id)
                    break

            log.info("pyttsx3 fallback engine initialized")
        except Exception as e:
            log.error(f"pyttsx3 init failed: {e}")
            self._pyttsx3_engine = None

    def start(self):
        """Start the TTS worker thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()
        log.info("TTS worker started")

    def _worker(self):
        """Worker thread that processes speech queue."""
        # Pre-initialize fallback
        if not self._use_edge_tts:
            self._init_pyttsx3()

        while self._running:
            try:
                text = self._queue.get(timeout=1)
                if text is None:
                    break

                self._speaking = True
                if self._on_speaking_started:
                    try:
                        self._on_speaking_started()
                    except Exception:
                        pass

                log.debug(f"Speaking: {text[:80]}...")

                # Try edge-tts first
                if self._use_edge_tts:
                    success = self._speak_edge_tts(text)
                    if not success:
                        # Fallback to pyttsx3
                        log.warning("edge-tts failed, falling back to pyttsx3")
                        self._speak_pyttsx3(text)
                else:
                    self._speak_pyttsx3(text)

                self._speaking = False
                if self._on_speaking_finished:
                    try:
                        self._on_speaking_finished()
                    except Exception:
                        pass

                self._queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                log.error(f"TTS error: {e}")
                self._speaking = False

    def _speak_edge_tts(self, text: str) -> bool:
        """Synthesize and play speech using edge-tts + pygame."""
        try:
            import asyncio
            import edge_tts

            # Create a fresh event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            voice = config.voice.tts_voice
            tmp_path = os.path.join(tempfile.gettempdir(), "jarvis_tts.mp3")

            async def _synthesize():
                communicate = edge_tts.Communicate(text, voice)
                await communicate.save(tmp_path)

            loop.run_until_complete(_synthesize())
            loop.close()

            # Play with pygame
            if not self._init_pygame():
                return False

            import pygame
            pygame.mixer.music.load(tmp_path)
            pygame.mixer.music.play()

            # Wait for playback to finish
            while pygame.mixer.music.get_busy():
                pygame.time.wait(50)

            # Cleanup temp file
            try:
                os.remove(tmp_path)
            except Exception:
                pass

            return True

        except ImportError as e:
            log.warning(f"edge-tts not available: {e}")
            return False
        except Exception as e:
            log.error(f"edge-tts synthesis error: {e}")
            return False

    def _speak_pyttsx3(self, text: str):
        """Speak using pyttsx3 fallback."""
        if self._pyttsx3_engine is None:
            self._init_pyttsx3()
        if self._pyttsx3_engine:
            try:
                self._pyttsx3_engine.say(text)
                self._pyttsx3_engine.runAndWait()
            except Exception as e:
                log.error(f"pyttsx3 error: {e}")

    def speak(self, text: str):
        """Queue text for speech output (non-blocking)."""
        if not text:
            return
        self._queue.put(text)
        log.debug(f"Queued speech: {text[:60]}")

    def stop(self):
        """Stop the TTS worker."""
        self._running = False
        self._queue.put(None)  # Poison pill
        if self._thread:
            self._thread.join(timeout=3)

        # Stop any playing audio
        if self._pygame_initialized:
            try:
                import pygame
                pygame.mixer.music.stop()
                pygame.mixer.quit()
            except Exception:
                pass

        if self._pyttsx3_engine:
            try:
                self._pyttsx3_engine.stop()
            except Exception:
                pass

        log.info("TTS stopped")

    @property
    def is_speaking(self) -> bool:
        return self._speaking


text_to_speech = TextToSpeech()
