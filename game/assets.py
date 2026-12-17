"""Загрузка изображений после создания окна Pygame."""

from pathlib import Path

import pygame

from .config import FINAL_ROOM, SIZE

ROOT = Path(__file__).resolve().parents[1] / "assets"


def load(name, size=None):
    image = pygame.image.load(str(ROOT / (name + ".png"))).convert_alpha()
    return pygame.transform.scale(image, size) if size else image


def frames(name, count, size=None):
    return [load(f"sprites/{name}_{i}", size) for i in range(1, count + 1)]


class Assets:
    def __init__(self):
        square = (SIZE, SIZE)
        self.title = load("screens/title", square)
        self.ending = load("screens/ending", square)
        self.rooms = {i: load(f"rooms/room_{i}", square) for i in range(1, FINAL_ROOM + 1)}
        self.player = frames("player", 2, (62, 72))
        self.formulas = frames("formula", 4)
        self.enemies = {
            "chicken": frames("chicken", 4, (48, 48)),
            "pig": frames("pig", 5, (80, 59)),
            "goat": [load("sprites/goat", (120, 78))],
            "cow": [load("sprites/cow", (120, 88))],
            "father": frames("father", 4),
        }
        self.mirrored = {
            name: [pygame.transform.flip(img, True, False) for img in images]
            for name, images in self.enemies.items()
        }
