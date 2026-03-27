"""
JARVIS Wake Word Detection
"Hey Jarvis" wake word detection with Porcupine (premium) or simple whisper-based fallback.
"""

import threading
import time
from typing import Callable, Optional
from config import config
from utils.logger import setup_logger

log = setup_logger("voice.wake_word")


class WakeWordDetector:
    """Detects the "Hey Jarvis" wake word to activate listening.
    
    Uses Porcupine if configured (requires access key).
    Falls back to simple keyword spotting via short whisper clips.
    """

    def __init__(self):
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable] = None
        self._use_porcupine = bool(config.voice.porcupine_access_key)

    def start(self, callback: Callable):
        """Start wake word detection in background.
        
        Args:
            callback: Function to call when wake word is detected.
        """
        self._callback = callback
        self._running = True

        if self._use_porcupine:
            self._thread = threading.Thread(
                target=self._porcupine_loop, daemon=True
            )
        else:
            # Use whisper-based fallback
            self._thread = threading.Thread(
                target=self._whisper_fallback_loop, daemon=True
            )

        self._thread.start()
        log.info("Wake word detection started" + (" (Porcupine)" if self._use_porcupine else " (whisper fallback)"))

    def _porcupine_loop(self):
        """Porcupine-based wake word detection loop."""
        try:
            import pvporcupine
            import pyaudio
            import struct

            porcupine = pvporcupine.create(
                access_key=config.voice.porcupine_access_key,
                keywords=["jarvis"]
            )

            pa = pyaudio.PyAudio()
            stream = pa.open(
                rate=porcupine.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=porcupine.frame_length
            )

            log.info("Porcupine wake word detection active")

            while self._running:
                pcm = stream.read(porcupine.frame_length, exception_on_overflow=False)
                pcm_unpacked = struct.unpack_from(
                    "h" * porcupine.frame_length, pcm
                )

                result = porcupine.process(pcm_unpacked)
                if result >= 0:
                    log.info("Wake word detected: 'Jarvis'")
                    if self._callback:
                        self._callback()

            stream.close()
            pa.terminate()
            porcupine.delete()

        except ImportError:
            log.warning("pvporcupine not installed. Install with: pip install pvporcupine")
        except Exception as e:
            log.error(f"Porcupine error: {e}")

    def _whisper_fallback_loop(self):
        """Simple wake word detection using short whisper clips.
        Listens for brief audio segments and checks for 'jarvis' keyword.
        """
        try:
            import pyaudio
            import numpy as np

            pa = pyaudio.PyAudio()
            stream = pa.open(
                rate=16000,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=4096
            )

            log.info("Whisper-based wake word detection active (say 'Hey Jarvis')")
            audio_buffer = []
            silence_count = 0
            recording = False

            while self._running:
                try:
                    data = stream.read(4096, exception_on_overflow=False)
                    audio_data = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                    amplitude = np.abs(audio_data).mean()

                    if amplitude > 0.02:  # Voice detected
                        recording = True
                        silence_count = 0
                        audio_buffer.append(audio_data)
                    elif recording:
                        silence_count += 1
                        audio_buffer.append(audio_data)

                        if silence_count > 8:  # ~0.5s of silence → process
                            if len(audio_buffer) > 4:
                                full_audio = np.concatenate(audio_buffer)
                                # Only process short segments (< 3 seconds)
                                if len(full_audio) < 16000 * 3:
                                    self._check_wake_word(full_audio)
                            audio_buffer.clear()
                            recording = False
                            silence_count = 0
                    else:
                        # Prevent buffer from growing indefinitely
                        if len(audio_buffer) > 16:
                            audio_buffer.clear()
                except Exception as e:
                    log.debug(f"Wake word audio read error: {e}")
                    time.sleep(0.1)

            stream.close()
            pa.terminate()

        except ImportError as e:
            log.warning(f"Wake word fallback requires pyaudio: {e}")
        except Exception as e:
            log.error(f"Wake word fallback error: {e}")

    def _check_wake_word(self, audio: 'np.ndarray'):
        """Run whisper on short audio to check for 'jarvis' keyword."""
        try:
            from faster_whisper import WhisperModel

            model = WhisperModel("tiny.en", compute_type="int8")
            segments, _ = model.transcribe(audio, beam_size=1, language="en")
            text = " ".join(seg.text for seg in segments).lower().strip()

            if "jarvis" in text:
                log.info(f"Wake word detected via whisper: '{text}'")
                if self._callback:
                    self._callback()
        except Exception as e:
            log.debug(f"Wake word whisper check failed: {e}")

    def stop(self):
        """Stop wake word detection."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)
        log.info("Wake word detection stopped")

    @property
    def is_active(self) -> bool:
        return self._running


wake_word_detector = WakeWordDetector()
