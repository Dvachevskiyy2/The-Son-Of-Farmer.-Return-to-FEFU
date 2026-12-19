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
        self.damage = 1
        self.hits = set()
        self.formula = None if hostile else random.randrange(4)

    def advance(self):
        self.move(self.velocity)
        return self.rect.colliderect(0, 0, SIZE, SIZE)


class Player(Moving):
    def __init__(self):
        super().__init__((SIZE // 2, SIZE // 2), (PLAYER_SIZE, PLAYER_SIZE))
        self.lives = self.max_lives = LIVES
        self.items = []
        self.revived = False
        self.dash_ticks = self.dash_wait = self.burst = 0
        self.pulse_wait = 0
        self.volleys = 0
        self.heading = Vector2(1, 0)
        self.protection = PROTECTION
        self.cooldown = 0

    def equip(self, key):
        if key in self.items:
            return
        self.items.append(key)
        if key == "bag":
            self.max_lives += 1
            self.lives += 1
        if key == "shoes":
            self.dash_wait = min(self.dash_wait, HZ)
        if key == "battery":
            self.pulse_wait //= 2

    def update(self, movement, aim, bounds, shots, dash=False):
        self.cooldown = max(0, self.cooldown - 1)
        self.dash_wait = max(0, self.dash_wait - 1)
        self.pulse_wait = max(0, self.pulse_wait - 1)
        self.burst = max(0, self.burst - 1)
        if movement and not self.dash_ticks:
            self.heading = direction(movement)
        if dash and not self.dash_wait:
            self.dash_ticks = 9
            self.dash_wait = HZ if "shoes" in self.items else 2 * HZ
            self.protection = max(self.protection, 14)
            if "infinity" in self.items:
                self.burst = HZ
                self.cooldown = 0
        if self.dash_ticks:
            self.move(self.heading * 16, bounds)
            self.dash_ticks -= 1
        else:
            speed = PLAYER_SPEED * (1.3 if "coffee" in self.items else 1)
            self.move(direction(movement) * speed, bounds)
        if aim and not self.cooldown:
            self.volleys += 1
            damage = 2 if "notes" in self.items else 1
            if "crit" in self.items and self.volleys % 3 == 0:
                damage *= 2
            velocity = direction(aim) * SHOT_SPEED
            for offset in ((-12, 12) if "phone" in self.items else (0,)):
                shot = Bullet(self.pos + direction(aim).rotate(90) * offset, velocity)
                shot.damage = damage
                shots.append(shot)
            self.cooldown = 20 if "calculator" in self.items else SHOT_DELAY
            if self.burst:
                self.cooldown //= 4

    def hit(self):
        if not self.protection:
            self.lives -= 1
            self.protection = PROTECTION
            if self.lives == 0 and "id" in self.items and not self.revived:
                self.lives = 1
                self.revived = True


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
