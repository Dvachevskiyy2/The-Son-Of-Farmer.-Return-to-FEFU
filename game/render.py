"""Отрисовка игрового поля и интерфейса."""

import pygame

from .actors import Boss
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
        self.screen.blit(image, image.get_rect(midbottom=enemy.rect.midbottom))

    def hud(self, world):
        pygame.draw.rect(self.screen, (44, 30, 21), (5, 5, 222, 39), border_radius=6)
        self.label(f"Комната {world.room}/{FINAL_ROOM}", (84, 24))
        for i in range(world.player.lives):
            rect = pygame.Rect(165 + i * 20, 17, 15, 15)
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
        self.hud(world)
