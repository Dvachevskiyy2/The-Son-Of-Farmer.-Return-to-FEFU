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
        self.cover = ()
        self.crushing = False
        self.blocked = False

    def move(self, delta, bounds=None):
        self.blocked = False
        if self.cover:
            # Разделение по осям позволяет скользить вдоль стенок ящика.
            for axis, coord in enumerate(("centerx", "centery")):
                if not delta[axis]:
                    continue
                self.pos[axis] += delta[axis]
                setattr(self.rect, coord, round(self.pos[axis]))
                for block in self.cover:
                    if block.hp <= 0 or not self.rect.colliderect(block.rect):
                        continue
                    if self.crushing:
                        block.hp = 0
                        continue
                    self.blocked = True
                    near, far = ("left", "right") if axis == 0 else ("top", "bottom")
                    if delta[axis] < 0:
                        near, far = far, near
                    setattr(self.rect, far, getattr(block.rect, near))
                    self.pos[axis] = getattr(self.rect, coord)
        else:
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
        self.kind = "normal"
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
        self.money = 0
        self.armor = self.power = self.guard = 0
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
        if key == "armor":
            self.armor += 1
            return
        if key == "power":
            self.power += 20 * HZ
            return
        if key == "rush":
            self.burst += 10 * HZ
            return
        if key == "guard":
            self.guard += 8 * HZ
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
                self.burst = max(HZ // 2, self.burst)
                self.cooldown = min(self.cooldown, 5)
        if self.dash_ticks:
            self.move(self.heading * 16, bounds)
            self.dash_ticks -= 1
        else:
            speed = PLAYER_SPEED * (1.3 if "coffee" in self.items else 1)
            self.move(direction(movement) * speed, bounds)
        if aim and not self.cooldown:
            self.volleys += 1
            damage = 1 + int("notes" in self.items) + int(self.power > 0)
            if "crit" in self.items and self.volleys % 3 == 0:
                damage *= 2
            velocity = direction(aim) * SHOT_SPEED
            for offset in ((-12, 12) if "phone" in self.items else (0,)):
                shot = Bullet(self.pos + direction(aim).rotate(90) * offset, velocity)
                shot.damage = damage
                shots.append(shot)
            self.cooldown = 20 if "calculator" in self.items else SHOT_DELAY
            if self.burst:
                self.cooldown = 9 if 'calculator' in self.items else 14

    def hit(self):
        if not self.protection and not self.guard:
            if self.armor:
                self.armor -= 1
                self.protection = PROTECTION
                return
            self.lives -= 1
            self.protection = PROTECTION
            if self.lives == 0 and "id" in self.items and not self.revived:
                self.lives = 1
                self.revived = True


class Enemy(Moving):
    speed = 0
    shot_delay = 0
    dash_delay = 0

    def __init__(self, center):
        super().__init__(center, self.size)
        self.hp = self.max_hp
        self.shot_timer = self.shot_delay
        self.dash_timer = self.dash_delay
        self.dash_left = 0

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


class Rabbit(Enemy):
    name = "rabbit"
    size = (58, 52)
    max_hp = 2
    speed = 1.65


class Kit(Rabbit):
    name = "kit"
    size = (34, 30)
    max_hp = 1
    speed = 2.45


class Hive(Enemy):
    name = "hive"
    size = (66, 64)
    max_hp = 3

    def __init__(self, center):
        super().__init__(center)
        self.spawn_timer = 2 * HZ


class Bee(Enemy):
    name = "bee"
    size = (32, 24)
    max_hp = 1
    speed = 2.35


class Charger(Enemy):
    """Фиксирует направление рывка во время замаха."""

    windup = 36
    chain = 1
    crush = False

    def __init__(self, center):
        super().__init__(center)
        self.locked = None
        self.remaining = self.chain

    def charge(self, player, bounds):
        if self.dash_left:
            self.crushing = self.crush
            self.move(self.dash, bounds)
            self.crushing = False
            self.dash_left -= 1
            if self.blocked:
                self.dash_left = 0
            return
        aim = direction(player.pos - self.pos)
        self.dash_timer -= 1
        if self.dash_timer > self.windup:
            self.move(aim * self.speed, bounds)
            return
        if self.locked is None:
            self.locked = aim or Vector2(1, 0)
            self.left = self.locked.x < 0
        if self.dash_timer <= 0:
            self.dash = self.locked * self.dash_speed
            self.locked = None
            self.dash_left = self.dash_duration
            self.remaining -= 1
            self.dash_timer = self.windup if self.remaining else self.dash_delay
            if not self.remaining:
                self.remaining = self.chain

    def update(self, player, bounds, shots):
        self.charge(player, bounds)


class Rooster(Charger):
    name = "rooster"
    size = (58, 58)
    max_hp = 2
    speed = 1.25
    dash_delay = 3 * HZ
    dash_duration = 12
    dash_speed = 14
    windup = 24
    chain = 2


class Ram(Charger):
    name = "ram"
    size = (92, 68)
    max_hp = 4
    speed = 0.65
    dash_delay = 4 * HZ
    dash_duration = 34
    dash_speed = 13
    windup = 48
    crush = True


class Boss(Charger):
    name = "father"
    size = (86, 86)
    max_hp = 45
    speed = 1.5
    shot_delay = 72
    dash_delay = 5 * HZ
    dash_duration = HZ // 2
    dash_speed = 11

    def __init__(self, center):
        super().__init__(center)
        self.phase = 1
        self.phase_time = 0
        self.wave_timer = 6 * HZ

    def change_phase(self):
        phase = 3 if self.hp <= 13 else 2 if self.hp <= 31 else 1
        if phase == self.phase:
            return False
        self.phase = phase
        self.phase_time = 0
        self.dash_left = 0
        self.locked = None
        self.shot_timer = HZ
        if phase == 3:
            self.crush = True
            self.speed = 2
            self.dash_speed = 16
            self.dash_duration = 38
            self.dash_delay = 2 * HZ
            self.windup = 48
            self.wave_timer = 90
        self.dash_timer = self.dash_delay
        return True

    def update(self, player, bounds, shots):
        self.phase_time += 1
        if self.phase == 2:
            self.move(direction(player.pos - self.pos) * 0.9, bounds)
        else:
            self.charge(player, bounds)
        if self.phase == 3:
            self.wave_timer -= 1
            if self.wave_timer <= 0:
                for angle in range(0, 360, 30):
                    shots.append(Bullet(self.rect.center, Vector2(5, 0).rotate(angle), True))
                self.wave_timer = 3 * HZ
            return
        self.shot_timer -= 1
        aim = direction(player.pos - self.pos)
        if self.shot_timer <= 0 and aim and not self.dash_left and self.locked is None:
            for angle in ((0,) if self.phase == 1 else (-22, 0, 22)):
                shot = Bullet(self.rect.center, aim.rotate(angle) * ENEMY_SHOT_SPEED, True)
                shot.kind = "potato" if self.phase == 1 else "fork"
                shots.append(shot)
            self.shot_timer = 86 if self.phase == 1 else 122
