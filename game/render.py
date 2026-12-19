"""Отрисовка игрового поля и интерфейса."""

import pygame

from .actors import Boss
from .rewards import ITEMS, TIERS
from math import cos, sin
from .config import FINAL_ROOM, HZ, SIZE

WHITE = (255, 255, 255)
RED = (220, 40, 40)
BLACK = (0, 0, 0)
GOLD = (255, 230, 120)


def draw_door(screen, world):
    center = pygame.Vector2(world.door.center)
    angle = {"top": 0, "right": 90, "bottom": 180, "left": 270}[world.exit_side]
    arrow = [(0, -18), (-14, 8), (-6, 8), (-6, 18), (6, 18), (6, 8), (14, 8)]
    points = [center + pygame.Vector2(p).rotate(angle) for p in arrow]
    pygame.draw.polygon(screen, (80, 220, 80), points)
    pygame.draw.polygon(screen, (20, 80, 20), points, 2)


class Renderer:
    def __init__(self, screen, assets):
        self.screen = screen
        self.assets = assets
        fonts = "arial,dejavusans,liberationsans,notosans"
        self.font = pygame.font.SysFont(fonts, 25, bold=True)
        self.small = pygame.font.SysFont(fonts, 17, bold=True)
        self.large = pygame.font.SysFont(fonts, 40, bold=True)
        self.shield = pygame.Surface((84, 84), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shield, (100, 200, 255, 110), self.shield.get_rect())
        pygame.draw.ellipse(self.shield, (60, 160, 255, 200), self.shield.get_rect(), 2)

    def label(self, text, center, color=WHITE, large=False):
        image = (self.large if large else self.font).render(text, True, color)
        self.screen.blit(image, image.get_rect(center=center))

    def enemy(self, enemy, ticks):
        name = enemy.name
        flip = enemy.left != (name in ("goat", "father"))
        frames = (self.assets.mirrored if flip else self.assets.enemies)[name]
        delay = 100 if name == "chicken" else 120
        frame = ticks * 1000 // (HZ * delay)
        image = frames[frame % len(frames)]
        rect = image.get_rect(midbottom=enemy.rect.midbottom)
        self.screen.blit(image, rect)
        if enemy.hp < enemy.max_hp and not isinstance(enemy, Boss):
            bar = pygame.Rect(rect.centerx - 22, rect.top - 9, 44, 5)
            pygame.draw.rect(self.screen, BLACK, bar)
            bar.width = bar.width * enemy.hp // enemy.max_hp
            pygame.draw.rect(self.screen, RED, bar)

    def hud(self, world):
        pygame.draw.rect(self.screen, (44, 30, 21), (5, 5, 222, 39), border_radius=6)
        self.label(f"Комната {world.room}/{FINAL_ROOM}", (84, 24))
        for i in range(world.player.lives):
            rect = pygame.Rect(158 + i * 17, 17, 15, 15)
            pygame.draw.rect(self.screen, RED, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 1)
        if world.enemies and isinstance(world.enemies[0], Boss):
            boss = world.enemies[0]
            bar = pygame.Rect(245, 8, SIZE - 265, 34)
            pygame.draw.rect(self.screen, (94, 20, 20), bar)
            fill = bar.copy()
            fill.width = bar.width * boss.hp // boss.max_hp
            pygame.draw.rect(self.screen, RED, fill)
            pygame.draw.rect(self.screen, BLACK, bar, 2)
            self.label(f"БОСС {boss.hp}/{boss.max_hp}", bar.center)

    def draw(self, world):
        screen = self.screen
        screen.blit(self.assets.rooms[world.room], (0, 0))
        for rect in world.pickups:
            pygame.draw.rect(screen, WHITE, rect)
            pygame.draw.rect(screen, BLACK, rect, 1)
            pygame.draw.rect(screen, RED, rect.inflate(-8, -18))
            pygame.draw.rect(screen, RED, rect.inflate(-18, -8))
        if world.door is not None:
            draw_door(screen, world)
        for enemy in world.enemies:
            self.enemy(enemy, world.ticks)
        for shot in world.shots:
            screen.blit(self.assets.formulas[shot.formula], shot.rect)
        for shot in world.hostile:
            pygame.draw.circle(screen, (60, 120, 230), shot.rect.center, 6)
            pygame.draw.circle(screen, BLACK, shot.rect.center, 6, 1)
        player = world.player
        image = self.assets.player[int(player.left)]
        screen.blit(image, image.get_rect(midbottom=player.rect.midbottom))
        if player.protection and (player.protection // 10) % 2:
            screen.blit(self.shield, self.shield.get_rect(center=player.rect.center))
        self.effects(world)
        self.hud(world)
        self.status(world.player)

    def text(self, value, center, color=WHITE):
        label = self.small.render(value, True, color)
        self.screen.blit(label, label.get_rect(center=center))

    def status(self, player):
        for x, name, timer in [(12, "Shift   Рывок", player.dash_wait),
                               (208, "Пробел   Импульс", player.pulse_wait)]:
            pygame.draw.rect(self.screen, (30, 21, 21), (x, 761, 192, 32), border_radius=6)
            value = f"{name}   {timer/HZ:.1f}" if timer else name
            self.text(value, (x + 96, 777), (211, 186, 152) if timer else GOLD)
        for i, key in enumerate(player.items):
            item = ITEMS[key]
            color = TIERS[item.tier][1]
            if key == "id" and player.revived:
                color = (140, 140, 140)
            x = 430 + i * 42
            pygame.draw.rect(self.screen, (32, 21, 20), (x-18, 761, 36, 32), border_radius=6)
            self.text(item.symbol, (x, 777), color)
        pygame.draw.rect(self.screen, (32, 21, 20), (659, 761, 129, 32), border_radius=6)
        self.text("Esc   Пауза", (723, 777))

    def effects(self, world):
        for kind, pos, age, n in world.effects:
            x, y = pos
            if kind == "hit":
                center = (x, y - 64 + age)
                self.text(f"−{n}", (x + 1, center[1] + 2), BLACK)
                self.text(f"−{n}", center, GOLD)
            elif kind == "hurt":
                pygame.draw.rect(self.screen, RED, self.screen.get_rect(), age)
            elif kind == "pulse":
                pygame.draw.circle(self.screen, (123, 236, 255), pos, (25-age)*42, age // 3 + 1)
            else:
                radius = (18-age)*3 if kind == "burst" else 10 + age
                for i in range(8):
                    point = (x + cos(i*0.785)*radius, y + sin(i*0.785)*radius)
                    pygame.draw.circle(self.screen, GOLD if kind == "burst" else WHITE, point, 1+age // 5)

    def reward_panel(self, background, choices, pointer):
        screen = self.screen
        screen.blit(background, (0, 0))
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((12, 8, 22, 185))
        screen.blit(shade, (0, 0))
        self.label("Выбери улучшение", (400, 122), GOLD, large=True)
        self.text("Один предмет до конца забега", (400, 167))
        buttons = []
        for i, key in enumerate(choices):
            item = ITEMS[key]
            rarity, color, _ = TIERS[item.tier]
            rect = pygame.Rect(83, 211 + i*136, 634, 119)
            buttons.append(rect)
            active = rect.collidepoint(pointer)
            pygame.draw.rect(screen, (80, 52, 33) if active else (38, 29, 33), rect, border_radius=12)
            pygame.draw.rect(screen, color, rect, 4 if active else 2, border_radius=12)
            y = rect.centery
            pygame.draw.circle(screen, (20, 15, 23), (150, y), 40)
            self.label(item.symbol, (150, y), color)
            self.text(rarity.upper(), (422, y-35), color)
            self.label(item.name, (422, y))
            self.text(item.description, (422, y+33))
            self.label(str(i+1), (669, y), color)
        self.text("Левая кнопка мыши   /   1   2   3", (400, 654), GOLD)
        return buttons
