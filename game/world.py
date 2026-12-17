"""Состояние забега. Один вызов step соответствует 1/60 секунды игры."""

import random

import pygame
from pygame import Vector2

from .actors import Boss, Chicken, Cow, Goat, Pig, Player
from .config import (
    DOOR_DEPTH, DOOR_WIDTH, FINAL_ROOM, HEAL_CHANCE, LIVES, PROTECTION,
    ROOM_MARGINS, SIZE,
)

WAVES = (
    (Chicken,) * 5,
    (Chicken,) * 4 + (Pig,) * 2,
    (Chicken,) * 3 + (Pig, Goat) * 2,
    (Chicken, Pig, Goat, Cow) * 2,
)
OPPOSITE = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}


def doorway(bounds, side):
    size = (DOOR_WIDTH, DOOR_DEPTH) if side in ("top", "bottom") else (DOOR_DEPTH, DOOR_WIDTH)
    rect = pygame.Rect((0, 0), size)
    rect.center = bounds.center
    setattr(rect, side, getattr(bounds, side))
    return rect


class World:
    def __init__(self):
        self.player = Player()
        self.enter(1)

    def enter(self, room, entry=None):
        self.room = room
        margin = ROOM_MARGINS[room - 1]
        self.bounds = pygame.Rect(margin, margin, SIZE - 2 * margin, SIZE - 2 * margin)
        self.exit_side = None
        self.door = None
        self.shots = []
        self.hostile = []
        self.pickups = []
        self.ticks = 0
        self.player.protection = PROTECTION
        self.player.cooldown = 0
        if entry:
            inner = self.bounds.inflate(-2 * (DOOR_DEPTH + 10), -2 * (DOOR_DEPTH + 10))
            self.player.rect.center = inner.center
            setattr(self.player.rect, entry, getattr(inner, entry))
            self.player.pos.update(self.player.rect.center)
        self.enemies = []
        if room == FINAL_ROOM:
            self.enemies.append(Boss((SIZE // 2, self.bounds.top + 20 + Boss.size[1] // 2)))
        else:
            for kind in WAVES[room - 1]:
                self.enemies.append(kind(self.spawn_position(kind.size)))

    def spawn_position(self, size):
        rect = pygame.Rect((0, 0), size)
        best = None
        best_score = -float("inf")
        for _ in range(100):
            rect.x = random.randint(self.bounds.left, self.bounds.right - rect.w)
            rect.y = random.randint(self.bounds.top, self.bounds.bottom - rect.h)
            distance = self.player.pos.distance_to(rect.center)
            overlaps = sum(rect.colliderect(enemy.rect) for enemy in self.enemies)
            if distance > 200 and not overlaps:
                return rect.center
            score = min(distance, 200) - 100 * overlaps
            if score > best_score:
                best, best_score = rect.center, score
        return best

    def resolve_shots(self):
        for shot in self.shots[:]:
            for enemy in self.enemies:
                if not shot.rect.colliderect(enemy.rect):
                    continue
                self.shots.remove(shot)
                enemy.hp -= 1
                if enemy.hp == 0:
                    self.enemies.remove(enemy)
                    if isinstance(enemy, Boss):
                        self.hostile.clear()
                    elif random.random() < HEAL_CHANCE:
                        pickup = pygame.Rect(0, 0, 24, 24)
                        pickup.center = enemy.rect.center
                        self.pickups.append(pickup)
                break

    def open_exit(self):
        if self.room == FINAL_ROOM:
            self.exit_side = "top"
        elif self.room == FINAL_ROOM - 1:
            # Вход в комнату босса не должен совпадать с его позицией сверху.
            self.exit_side = random.choice(("left", "right", "top"))
        else:
            self.exit_side = random.choice(tuple(OPPOSITE))
        self.door = doorway(self.bounds, self.exit_side)

    def step(self, movement, aim):
        self.ticks += 1
        player = self.player
        player.update(movement, aim, self.bounds, self.shots)
        self.shots = [b for b in self.shots if b.advance()]
        self.hostile = [b for b in self.hostile if b.advance()]
        for enemy in self.enemies:
            enemy.update(player, self.bounds, self.hostile)
        self.resolve_shots()

        if any(e.rect.colliderect(player.rect) for e in self.enemies):
            player.hit()
        for bullet in self.hostile[:]:
            if bullet.rect.colliderect(player.rect):
                self.hostile.remove(bullet)
                player.hit()
        if player.lives <= 0:
            return "dead"
        for pickup in self.pickups[:]:
            if player.lives < LIVES and pickup.colliderect(player.rect):
                player.lives += 1
                self.pickups.remove(pickup)
        player.protection = max(0, player.protection - 1)

        if not self.enemies and self.door is None:
            self.open_exit()
        if self.door is not None and player.rect.colliderect(self.door):
            if self.room == FINAL_ROOM:
                return "win"
            self.enter(self.room + 1, OPPOSITE[self.exit_side])
            return "transition"
        return None


def controls(keys):
    movement = Vector2(keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
    aim = Vector2(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT], keys[pygame.K_DOWN] - keys[pygame.K_UP])
    return movement, aim
