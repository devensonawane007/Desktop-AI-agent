"""
JARVIS Speech-to-Text (faster-whisper)
Offline, low-latency speech recognition with real-time amplitude feedback.
"""

import threading
import time
import struct
import numpy as np
from typing import Callable, Optional, List, Tuple
from utils.logger import setup_logger
from config import config

log = setup_logger("voice.stt")


class SpeechToText:
    """Microphone-based speech recognition using faster-whisper."""

    def __init__(self):
        self._model = None
        self._listening = False
        self._thread: Optional[threading.Thread] = None
        self._callback: Optional[Callable[[str], None]] = None
        self._amplitude_callback: Optional[Callable[[float], None]] = None
        self._state_callback: Optional[Callable[[str], None]] = None
        self._initialized = False
        self._pyaudio = None
        self._stream = None

    def _init_engine(self) -> bool:
        """Initialize faster-whisper model and PyAudio."""
        if self._initialized:
            return True
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            msg = "faster-whisper is not installed. Run: pip install faster-whisper"
            log.error(msg)
            if self._state_callback:
                self._state_callback("error")
            raise RuntimeError(msg)

        try:
            import pyaudio
        except ImportError:
            msg = "PyAudio is not installed. Run: pip install pyaudio"
            log.error(msg)
            if self._state_callback:
                self._state_callback("error")
            raise RuntimeError(msg)

        try:
            log.info(f"Loading whisper model: {config.voice.whisper_model} "
                     f"(compute_type={config.voice.whisper_compute_type})")
            self._model = WhisperModel(
                config.voice.whisper_model,
                device="cpu",
                compute_type=config.voice.whisper_compute_type,
            )

            self._pyaudio = pyaudio.PyAudio()

            self._initialized = True
            log.info("Speech recognition initialized (faster-whisper)")
            return True
        except Exception as e:
            log.error(f"Failed to init speech recognition: {e}")
            if self._state_callback:
                self._state_callback("error")
            return False

    def set_amplitude_callback(self, callback: Callable[[float], None]):
        """Set callback to receive real-time audio amplitude (0.0-1.0)."""
        self._amplitude_callback = callback

    def set_state_callback(self, callback: Callable[[str], None]):
        """Set callback for state changes (listening, processing, idle, error)."""
        self._state_callback = callback

    def list_microphones(self) -> List[Tuple[int, str]]:
        """List available microphone devices."""
        devices = []
        try:
            import pyaudio
            pa = pyaudio.PyAudio()
            for i in range(pa.get_device_count()):
                info = pa.get_device_info_by_index(i)
                if info.get("maxInputChannels", 0) > 0:
                    devices.append((i, info["name"]))
            pa.terminate()
        except Exception as e:
            log.error(f"Failed to list microphones: {e}")
        return devices

    def _record_audio(self, timeout: float = 10.0) -> Optional[np.ndarray]:
        """Record audio until silence is detected or timeout is reached.
        
        Returns numpy array of audio samples (float32, 16kHz mono).
        """
        import pyaudio

        sample_rate = config.voice.audio_sample_rate
        chunk_size = config.voice.audio_chunk_size
        silence_threshold = config.voice.silence_threshold
        silence_duration = config.voice.silence_duration

        device_index = config.voice.mic_device_index
        if device_index < 0:
            device_index = None  # Use default device

        try:
            stream = self._pyaudio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=sample_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=chunk_size,
            )
        except OSError as e:
            # Common: no microphone connected or device index invalid
            available = self.list_microphones()
            if available:
                names = ", ".join(f"{idx}: {name}" for idx, name in available[:5])
                log.error(f"Failed to open mic (device={device_index}): {e}. "
                          f"Available: [{names}]")
            else:
                log.error(f"No microphone detected: {e}")
            if self._state_callback:
                self._state_callback("error")
            return None
        except Exception as e:
            log.error(f"Failed to open microphone: {e}")
            if self._state_callback:
                self._state_callback("error")
            return None

        frames = []
        silent_chunks = 0
        chunks_for_silence = int(silence_duration * sample_rate / chunk_size)
        max_chunks = int(timeout * sample_rate / chunk_size)
        has_speech = False

        try:
            for _ in range(max_chunks):
                if not self._listening:
                    break

                data = stream.read(chunk_size, exception_on_overflow=False)
                audio_chunk = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
                amplitude = float(np.abs(audio_chunk).mean())

                # Send amplitude for waveform visualization
                if self._amplitude_callback:
                    self._amplitude_callback(amplitude)

                frames.append(audio_chunk)

                if amplitude > silence_threshold:
                    has_speech = True
                    silent_chunks = 0
                else:
                    silent_chunks += 1

                # Stop after detecting silence following speech
                if has_speech and silent_chunks >= chunks_for_silence:
                    break
        finally:
            stream.stop_stream()
            stream.close()

        if not frames or not has_speech:
            return None

        return np.concatenate(frames)

    def listen_once(self) -> Optional[str]:
        """Listen for a single phrase and return transcribed text."""
        if not self._init_engine():
            return None

        self._listening = True
        if self._state_callback:
            self._state_callback("listening")

        try:
            log.debug("Listening for speech...")
            audio_data = self._record_audio(
                timeout=config.voice.stt_phrase_time_limit
            )

            if audio_data is None:
                log.debug("No speech detected")
                return None

            if self._state_callback:
                self._state_callback("processing")

            log.debug("Transcribing audio...")
            segments, info = self._model.transcribe(
                audio_data,
                beam_size=3,
                language="en",
                vad_filter=True,
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    speech_pad_ms=200,
                ),
            )

            text = " ".join(seg.text.strip() for seg in segments).strip()

            if text:
                log.info(f"Recognized: {text}")
                return text
            else:
                log.debug("Transcription was empty")
                return None

        except Exception as e:
            log.error(f"Speech recognition error: {e}")
            if self._state_callback:
                self._state_callback("error")
            return None
        finally:
            self._listening = False
            if self._state_callback:
                self._state_callback("idle")

    def start_continuous(self, callback: Callable[[str], None]):
        """Start continuous background listening."""
        if not self._init_engine():
            return

        self._callback = callback
        self._listening = True
        self._thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._thread.start()
        log.info("Continuous listening started")

    def _listen_loop(self):
        """Background listening loop."""
        while self._listening:
            try:
                text = self.listen_once()
                if text and self._callback:
                    self._callback(text)
                # Small pause between listens
                time.sleep(0.1)
            except Exception as e:
                log.debug(f"Listen loop error: {e}")
                time.sleep(0.5)
                continue

    def stop_continuous(self):
        """Stop continuous listening."""
        self._listening = False
        if self._thread:
            self._thread.join(timeout=3)
        log.info("Continuous listening stopped")

    @property
    def is_listening(self) -> bool:
        return self._listening

    def cleanup(self):
        """Release audio resources."""
        self.stop_continuous()
        if self._pyaudio:
            try:
                self._pyaudio.terminate()
            except Exception:
                pass


speech_to_text = SpeechToText()
