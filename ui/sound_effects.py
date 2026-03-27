"""
JARVIS Sound Effects
Activation sounds, mic toggle, and command confirmation using generated tones.
"""

import threading
from utils.logger import setup_logger

log = setup_logger("ui.sound_effects")

# Pre-computed activation tone parameters
_ACTIVATE_FREQ = 880      # Hz - A5 note
_DEACTIVATE_FREQ = 440    # Hz - A4 note
_MIC_ON_FREQ = 660        # Hz
_MIC_OFF_FREQ = 330       # Hz
_DURATION = 0.12          # seconds


def _play_tone(frequency: float, duration: float = _DURATION, volume: float = 0.3):
    """Generate and play a sine wave tone using pygame."""
    try:
        import numpy as np
        import pygame

        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=512)

        sample_rate = 44100
        n_samples = int(sample_rate * duration)
        t = np.linspace(0, duration, n_samples, dtype=np.float32)

        # Generate sine wave with fade-in/out envelope
        wave = np.sin(2 * np.pi * frequency * t)
        fade_len = int(n_samples * 0.15)
        envelope = np.ones(n_samples, dtype=np.float32)
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)

        wave = (wave * envelope * volume * 32767).astype(np.int16)
        sound = pygame.sndarray.make_sound(wave)
        sound.play()

    except Exception as e:
        log.debug(f"Sound effect skipped: {e}")


def play_activate():
    """Play activation sound (UI expand)."""
    threading.Thread(target=_play_tone, args=(_ACTIVATE_FREQ, 0.1, 0.25), daemon=True).start()


def play_deactivate():
    """Play deactivation sound (UI collapse)."""
    threading.Thread(target=_play_tone, args=(_DEACTIVATE_FREQ, 0.08, 0.2), daemon=True).start()


def play_mic_on():
    """Play mic-on sound."""
    threading.Thread(target=_play_tone, args=(_MIC_ON_FREQ, 0.08, 0.2), daemon=True).start()


def play_mic_off():
    """Play mic-off sound."""
    threading.Thread(target=_play_tone, args=(_MIC_OFF_FREQ, 0.08, 0.15), daemon=True).start()


def play_command_confirm():
    """Play command execution confirmation."""
    def _double_tone():
        _play_tone(660, 0.06, 0.2)
        import time
        time.sleep(0.08)
        _play_tone(880, 0.08, 0.25)
    threading.Thread(target=_double_tone, daemon=True).start()
