"""Короткие звуки, синтезируемые при запуске."""

from array import array
from math import sin, tau

import pygame


class Audio:
    def __init__(self):
        self.enabled = bool(pygame.mixer.get_init())
        self.clips = {}
        if not self.enabled:
            return
        rate, fmt, channels = pygame.mixer.get_init()
        if fmt != -16:
            self.enabled = False
            return
        for key, start, end, ms in (
            ("shoot", 740, 330, 75), ("hit", 200, 80, 95),
            ("hurt", 280, 46, 290), ("dash", 190, 700, 120),
            ("pulse", 880, 90, 460), ("heal", 470, 940, 230),
            ("coin", 1046, 1568, 140), ("buy", 659, 1318, 190),
            ("reward", 392, 1047, 340), ("phase", 260, 55, 650),
        ):
            samples = array("h")
            size = rate * ms // 1000
            phase = 0
            for i in range(size):
                t = i / size
                phase += tau * (start + (end - start) * t) / rate
                value = int(4700 * (1 - t) ** 2 * sin(phase))
                samples.extend([value] * channels)
            self.clips[key] = pygame.mixer.Sound(buffer=samples)

    def play(self, key):
        if self.enabled and key in self.clips:
            self.clips[key].play()

    def cue(self, final=False):
        """Короткая заставка из собственных нот, без внешних аудиофайлов."""
        if not self.enabled or not self.clips:
            return
        key = "ending" if final else "chapter"
        if key not in self.clips:
            rate, _, channels = pygame.mixer.get_init()
            melody = (392, 494, 587, 659, 784, 988, 1175, 784) if final else (330, 392, 494, 659)
            samples = array("h")
            for n, note in enumerate(melody):
                size = int(rate * (0.46 if n == len(melody)-1 else 0.12))
                for i in range(size):
                    phase = tau * note * i / rate
                    envelope = min(i/120, 1) * (1-i/size)**1.5
                    value = int(3600 * envelope * (sin(phase) + 0.35*sin(phase/2)))
                    samples.extend([value] * channels)
            self.clips[key] = pygame.mixer.Sound(buffer=samples)
        self.play(key)
