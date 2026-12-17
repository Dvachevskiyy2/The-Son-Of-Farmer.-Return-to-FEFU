"""Игрок, снаряды и поведение противников."""

import random

import pygame
from pygame import Vector2

from .config import (
    ENEMY_SHOT_SPEED, HZ, LIVES, PLAYER_SIZE, PLAYER_SPEED, PROTECTION,
    SHOT_DELAY, SHOT_SPEED, SIZE,
)


def direction(vector):
    return vector.normalize() if vector else Vector2()


class Moving:
    def __init__(self, center, size):
        self.rect = pygame.Rect((0, 0), size)
        self.rect.center = center
        self.pos = Vector2(self.rect.center)
        self.left = False

    def move(self, delta, bounds=None):
        self.pos += delta
        if bounds is not None:
            half_w, half_h = self.rect.w // 2, self.rect.h // 2
            self.pos.x = max(bounds.left + half_w, min(bounds.right - self.rect.w + half_w, self.pos.x))
            self.pos.y = max(bounds.top + half_h, min(bounds.bottom - self.rect.h + half_h, self.pos.y))
        self.rect.center = round(self.pos.x), round(self.pos.y)
        if delta.x:
            self.left = delta.x < 0


class Bullet(Moving):
    def __init__(self, center, velocity, hostile=False):
        super().__init__(center, (12, 12) if hostile else (64, 32))
        self.velocity = velocity
        self.formula = None if hostile else random.randrange(4)

    def advance(self):
        self.move(self.velocity)
        return self.rect.colliderect(0, 0, SIZE, SIZE)


class Player(Moving):
    def __init__(self):
        super().__init__((SIZE // 2, SIZE // 2), (PLAYER_SIZE, PLAYER_SIZE))
        self.lives = LIVES
        self.protection = PROTECTION
        self.cooldown = 0

    def update(self, movement, aim, bounds, shots):
        self.cooldown = max(0, self.cooldown - 1)
        self.move(direction(movement) * PLAYER_SPEED, bounds)
        if aim and not self.cooldown:
            shots.append(Bullet(self.rect.center, direction(aim) * SHOT_SPEED))
            self.cooldown = SHOT_DELAY

    def hit(self):
        if not self.protection:
            self.lives -= 1
            self.protection = PROTECTION


class Enemy(Moving):
    speed = 0
    shot_delay = 0
    dash_delay = 0
    wave_delay = 0

    def __init__(self, center):
        super().__init__(center, self.size)
        self.hp = self.max_hp
        self.shot_timer = self.shot_delay
        self.dash_timer = self.dash_delay
        self.dash_left = 0
        self.wave_timer = self.wave_delay + 2 * HZ

    def update(self, player, bounds, shots):
        if self.dash_left:
            self.move(self.dash, bounds)
            self.dash_left -= 1
            return
        aim = direction(player.pos - self.pos)
        self.move(aim * self.speed, bounds)
        if self.shot_delay:
            self.shot_timer -= 1
            if self.shot_timer <= 0 and aim:
                shots.append(Bullet(self.rect.center, aim * ENEMY_SHOT_SPEED, True))
                self.shot_timer = self.shot_delay
        if self.dash_delay:
            self.dash_timer -= 1
            if self.dash_timer <= 0 and aim:
                self.dash = aim * self.dash_speed
                self.dash_left = self.dash_duration
                self.dash_timer = self.dash_delay
        if self.wave_delay:
            self.wave_timer -= 1
            if self.wave_timer <= 0:
                for angle in range(0, 360, 30):
                    velocity = Vector2(ENEMY_SHOT_SPEED, 0).rotate(angle)
                    shots.append(Bullet(self.rect.center, velocity, True))
                self.wave_timer = self.wave_delay


class Chicken(Enemy):
    name = "chicken"
    size = (48, 48)
    max_hp = 1

    def __init__(self, center):
        super().__init__(center)
        self.jump_timer = random.randint(0, 18)

    def update(self, player, bounds, shots):
        self.jump_timer -= 1
        if self.jump_timer <= 0:
            jump = Vector2(random.randint(30, 80), 0).rotate(random.uniform(0, 360))
            self.move(jump, bounds)
            self.jump_timer = random.randint(15, 30)


class Pig(Enemy):
    name = "pig"
    size = (80, 59)
    max_hp = 3
    speed = 1.2


class Goat(Enemy):
    name = "goat"
    size = (120, 78)
    max_hp = 1
    speed = 1
    shot_delay = 2 * HZ

    def __init__(self, center):
        super().__init__(center)
        self.shot_timer += random.randint(0, HZ)


class Cow(Enemy):
    name = "cow"
    size = (120, 88)
    max_hp = 2
    speed = 0.8
    dash_delay = 3 * HZ
    dash_duration = 24
    dash_speed = 12


class Boss(Enemy):
    name = "father"
    size = (86, 86)
    max_hp = 45
    speed = 1.5
    shot_delay = 72
    dash_delay = 5 * HZ
    dash_duration = HZ // 2
    dash_speed = 11
    wave_delay = 6 * HZ
