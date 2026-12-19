"""Состояние забега. Один вызов step соответствует 1/60 секунды игры."""

import random

import pygame
from pygame import Vector2

from .actors import (
    Bee, Boss, Chicken, Cow, Goat, Hive, Kit, Pig, Player, Rabbit, Ram, Rooster,
)
from .market import Secret
from .campaign import CHAPTERS, RouteBoss, Scout
from .config import (
    DOOR_DEPTH, DOOR_WIDTH, FINAL_ROOM, HEAL_CHANCE, HZ, PROTECTION,
    ROOM_MARGINS, SIZE,
)

WAVES = (
    (Chicken,) * 5,
    (Chicken, Chicken, Pig, Pig, Rabbit, Rooster),
    (Chicken, Pig, Goat, Goat, Rabbit, Rooster, Hive),
    (Chicken, Goat, Cow, Pig, Ram, Rooster, Hive, Rabbit),
)
OPPOSITE = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}


# Входы и две центральные дорожки всегда свободны.
LAYOUTS = (
    ((250, 550), (550, 250)),
    ((250, 550), (550, 250), (250, 250)),
    ((250, 250), (550, 250), (250, 550), (550, 550)),
    ((235, 305), (565, 495), (285, 565), (515, 235)),
    ((245, 245), (555, 245), (245, 555), (555, 555)),
)


class Block:
    def __init__(self, center, hay):
        self.rect = pygame.Rect(0, 0, 76, 64)
        self.rect.center = center
        self.hay = hay
        self.hp = 2 if hay else 3


def doorway(bounds, side):
    size = (DOOR_WIDTH, DOOR_DEPTH) if side in ("top", "bottom") else (DOOR_DEPTH, DOOR_WIDTH)
    rect = pygame.Rect((0, 0), size)
    rect.center = bounds.center
    setattr(rect, side, getattr(bounds, side))
    return rect


class World:
    def __init__(self):
        self.events = {}
        self.player = Player()
        self.sounds = []
        self.chapter = 0
        self.campaign = False
        self.secret_rooms = {random.choice((1, 2)): "cellar", random.choice((3, 4)): "study"}
        self.enter(1)

    def count(self, key, amount=1):
        self.events[key] = self.events.get(key, 0) + amount

    def begin_chapter(self, chapter):
        self.campaign = True
        self.chapter = chapter
        self.secret_rooms = {random.choice((1, 2)): "cellar", random.choice((3, 4)): "study"}
        self.player.lives = self.player.max_lives
        self.player.pulse_wait = self.player.dash_wait = 0
        self.enter(1, "bottom")

    def enter(self, room, entry=None):
        self.room = room
        margin = 80 if self.chapter else ROOM_MARGINS[room - 1]
        self.bounds = pygame.Rect(margin, margin, SIZE - 2 * margin, SIZE - 2 * margin)
        self.cover = [Block(pos, i % 2) for i, pos in enumerate(LAYOUTS[(room - 1 + self.chapter) % len(LAYOUTS)])]
        self.player.cover = self.cover
        self.coins = []
        self.secret = None
        self.hatch = None
        self.hidden = None
        if room in self.secret_rooms:
            self.hidden = random.choice([block for block in self.cover if not block.hay])
        self.drops = []
        self.banner = ""
        self.banner_ticks = 0
        self.exit_side = None
        self.door = None
        self.shots = []
        self.hostile = []
        self.pickups = []
        self.ticks = 0
        self.effects = []
        self.dash = self.pulse = False
        self.player.dash_ticks = 0
        self.player.heading = Vector2(1, 0)
        self.player.protection = PROTECTION
        self.player.cooldown = 0
        if entry:
            inner = self.bounds.inflate(-2 * (DOOR_DEPTH + 10), -2 * (DOOR_DEPTH + 10))
            self.player.rect.center = inner.center
            setattr(self.player.rect, entry, getattr(inner, entry))
            self.player.pos.update(self.player.rect.center)
        self.enemies = []
        if self.chapter and room == FINAL_ROOM:
            self.enemies.append(RouteBoss(self.chapter, (SIZE // 2, 150)))
        elif self.chapter:
            self.spawn_route_wave()
        elif room == FINAL_ROOM:
            self.enemies.append(Boss((SIZE // 2, self.bounds.top + 20 + Boss.size[1] // 2)))
        else:
            for kind in WAVES[room - 1]:
                self.enemies.append(kind(self.spawn_position(kind.size)))

    def spawn_route_wave(self):
        # Местные стрелки прикрывают преследователей и более тяжёлых противников.
        guests = (
            (), (Rooster, Ram, Hive, Rabbit), (Pig, Rooster, Cow, Ram),
            (Bee, Bee, Hive, Rooster), (Rabbit, Pig, Rooster, Ram),
            (Goat, Hive, Ram, Cow), (Ram, Goat, Rooster, Hive),
        )
        for kind in guests[self.chapter][:self.room]:
            actor = kind(self.spawn_position(kind.size))
            actor.max_hp += self.chapter
            actor.hp = actor.max_hp
            self.enemies.append(actor)
        for i in range(4 + self.chapter // 3):
            pos = self.spawn_position(Scout.size)
            self.enemies.append(Scout(pos, self.chapter, i < 1 + self.room // 2))

    def spawn_position(self, size):
        rect = pygame.Rect((0, 0), size)
        best = None
        best_score = -float("inf")
        for _ in range(100):
            rect.x = random.randint(self.bounds.left, self.bounds.right - rect.w)
            rect.y = random.randint(self.bounds.top, self.bounds.bottom - rect.h)
            if any(rect.colliderect(block.rect) for block in self.cover):
                continue
            distance = self.player.pos.distance_to(rect.center)
            overlaps = sum(rect.colliderect(enemy.rect) for enemy in self.enemies)
            if distance > 200 and not overlaps:
                return rect.center
            score = min(distance, 200) - 100 * overlaps
            if score > best_score:
                best, best_score = rect.center, score
        return best or self.bounds.center

    def advance_shots(self, shots):
        active = []
        for shot in shots:
            if not shot.advance():
                continue
            for block in self.cover:
                if block.hp > 0 and block.rect.colliderect(shot.rect):
                    block.hp -= shot.damage
                    self.sounds.append("hit")
                    break
            else:
                active.append(shot)
        return active

    def split_rabbit(self, enemy):
        for sign in (-1, 1):
            kit = Kit(enemy.rect.center)
            kit.cover = self.cover
            kit.move(Vector2(sign * 28, 0), self.bounds)
            self.enemies.append(kit)

    def update_enemies(self):
        for enemy in self.enemies[:]:
            enemy.update(self.player, self.bounds, self.hostile)
            if isinstance(enemy, RouteBoss) and enemy.zones:
                self.drops.extend(enemy.zones)
                enemy.zones.clear()
            if isinstance(enemy, Hive):
                enemy.spawn_timer -= 1
                if enemy.spawn_timer <= 0:
                    if sum(isinstance(e, Bee) for e in self.enemies) < 3:
                        self.enemies.append(Bee(enemy.rect.center))
                    enemy.spawn_timer = 3 * HZ
            if isinstance(enemy, Boss) and enemy.phase == 2:
                if enemy.phase_time % (6 * HZ) == 1 and len(self.enemies) < 4:
                    self.enemies.append(Chicken(self.spawn_position(Chicken.size)))
                if enemy.phase_time % (3 * HZ) == HZ:
                    self.drops.append((self.player.rect.center, HZ))

    def update_drops(self):
        for pos, delay in self.drops:
            if delay == 1:
                if self.player.pos.distance_to(pos) <= 68:
                    self.player.hit()
                self.effects.append(("burst", pos, 18, 0))
                self.sounds.append("hit")
        self.drops = [(pos, delay - 1) for pos, delay in self.drops if delay > 1]

    def update_coins(self):
        total = 0
        for coin in self.coins[:]:
            pos, value = coin
            delta = self.player.pos - pos
            if not self.enemies or delta.length() <= 45:
                total += value
                self.coins.remove(coin)
            elif delta.length() < 130:
                pos += delta.normalize() * 9
        if total:
            self.count("earned", total)
            self.player.money += total
            self.sounds.append("coin")
            self.effects.append(("coin", self.player.rect.center, 42, total))

    def near_hatch(self):
        return self.hatch is not None and self.player.pos.distance_to(self.hatch) <= 88

    def visit_secret(self):
        if self.enemies or not self.near_hatch():
            return None
        if self.secret is None:
            self.secret = Secret(self.player, self.secret_rooms[self.room])
        self.secret.pos.update(400, 523)
        return self.secret

    def resolve_shots(self):
        for shot in self.shots[:]:
            for enemy in self.enemies:
                if enemy in shot.hits or not shot.rect.colliderect(enemy.rect):
                    continue
                piercing = "integral" in self.player.items
                if not piercing:
                    self.shots.remove(shot)
                shot.hits.add(enemy)
                self.count("hits")
                enemy.hp -= shot.damage
                self.effects.append(("hit", enemy.rect.center, 24, shot.damage))
                self.sounds.append("hit")
                if enemy.hp <= 0:
                    self.enemies.remove(enemy)
                    self.count("kills")
                    if isinstance(enemy, Chicken):
                        self.count("hens")
                    if isinstance(enemy, (Boss, RouteBoss)):
                        self.count("bosses")
                        self.count(enemy.name)
                    if self.room != FINAL_ROOM and not isinstance(enemy, Bee):
                        self.coins.append((enemy.pos.copy(), 5 + min(enemy.max_hp, 4) * 2))
                    if isinstance(enemy, (Boss, RouteBoss)):
                        self.hostile.clear()
                        self.enemies.clear()
                        self.drops.clear()
                        self.banner_ticks = 0
                    elif isinstance(enemy, Rabbit) and not isinstance(enemy, Kit):
                        self.split_rabbit(enemy)
                    elif random.random() < HEAL_CHANCE:
                        pickup = pygame.Rect(0, 0, 24, 24)
                        pickup.center = enemy.rect.center
                        self.pickups.append(pickup)
                    self.effects.append(("burst", enemy.rect.center, 18, 0))
                elif isinstance(enemy, (Boss, RouteBoss)) and enemy.change_phase():
                    self.banner = ("В сарай, живо!" if enemy.phase == 2
                                   else "Всё, завожу трактор!")
                    if isinstance(enemy, RouteBoss):
                        self.banner = f"Фаза {enemy.phase}  ·  {CHAPTERS[self.chapter].boss}"
                    self.banner_ticks = 100
                    self.sounds.append("phase")
                    self.drops.clear()
                    self.hostile.clear()
                if not piercing:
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
        if self.hidden is not None:
            self.banner = "Разбей мерцающее укрытие" if self.hatch is None else "Открыт тайник"
            self.banner_ticks = 3 * HZ

    def step(self, movement, aim):
        self.ticks += 1
        self.count('ticks')
        self.banner_ticks = max(0, self.banner_ticks - 1)
        for actor in self.enemies:
            actor.cover = () if isinstance(actor, Bee) else self.cover
        player = self.player
        self.effects = [(kind, pos, age - 1, n) for kind, pos, age, n in self.effects if age > 1]
        previous = player.lives, player.revived, player.armor
        count = len(self.shots)
        player.update(movement, aim, self.bounds, self.shots, self.dash)
        if len(self.shots) > count:
            self.count("shots", len(self.shots) - count)
            self.sounds.append("shoot")
        if player.dash_ticks:
            self.effects.append(("dust", player.rect.center, 10, 0))
            if player.dash_ticks == 8:
                self.count("dashes")
                self.sounds.append("dash")
        if self.pulse and not player.pulse_wait:
            player.pulse_wait = (4 if "battery" in player.items else 8) * HZ
            self.hostile.clear()
            self.effects.append(("pulse", player.rect.center, 24, 0))
            self.count("pulses")
            self.sounds.append("pulse")
            for enemy in self.enemies:
                if not isinstance(enemy, (Boss, RouteBoss, Hive)):
                    enemy.move((enemy.pos - player.pos).normalize() * 110
                               if enemy.pos != player.pos else Vector2(110, 0), self.bounds)
        self.dash = self.pulse = False
        if "laptop" in player.items:
            for shot in self.shots:
                targets = [e for e in self.enemies if e not in shot.hits]
                if targets:
                    target = min(targets, key=lambda e: e.pos.distance_squared_to(shot.pos))
                    angle = (shot.velocity.angle_to(target.pos - shot.pos) + 180) % 360 - 180
                    shot.velocity = shot.velocity.rotate(max(-6, min(6, angle)))
        self.shots = self.advance_shots(self.shots)
        self.hostile = self.advance_shots(self.hostile)
        self.update_enemies()
        self.resolve_shots()
        self.update_drops()
        for block in self.cover[:]:
            if block.hp <= 0:
                self.effects.append(("burst", block.rect.center, 18, 0))
                self.cover.remove(block)
                if block is self.hidden:
                    self.hatch = block.rect.center
                    self.sounds.append("reward")
                    self.banner = "Под ящиком люк!"
                    self.banner_ticks = 100
        self.update_coins()

        if any(e.rect.colliderect(player.rect) for e in self.enemies):
            player.hit()
        for bullet in self.hostile[:]:
            if bullet.rect.colliderect(player.rect):
                self.hostile.remove(bullet)
                player.hit()
        if previous != (player.lives, player.revived, player.armor):
            if previous[2] == player.armor:
                self.count("damage")
            self.sounds.append("hurt")
            self.effects.append(("hurt", player.rect.center, 12, 0))
        if player.lives <= 0:
            return "dead"
        for pickup in self.pickups[:]:
            if player.lives < player.max_lives and pickup.colliderect(player.rect):
                player.lives += 1
                self.pickups.remove(pickup)
                self.sounds.append("heal")
        player.protection = max(0, player.protection - 1)

        if self.enemies:
            player.power = max(0, player.power - 1)
            player.guard = max(0, player.guard - 1)
        if not self.enemies and self.door is None:
            self.count("rooms")
            self.open_exit()
        if self.door is not None and player.rect.colliderect(self.door):
            if self.room == FINAL_ROOM:
                if self.campaign and self.chapter + 1 < len(CHAPTERS):
                    self.begin_chapter(self.chapter + 1)
                    return "chapter"
                return "win"
            self.enter(self.room + 1, OPPOSITE[self.exit_side])
            return "transition"
        return None


def controls(keys):
    movement = Vector2(keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
    aim = Vector2(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT], keys[pygame.K_DOWN] - keys[pygame.K_UP])
    return movement, aim
