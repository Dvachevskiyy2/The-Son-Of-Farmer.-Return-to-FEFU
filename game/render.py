"""Отрисовка игрового поля и интерфейса."""

import pygame

from .actors import Boss, Charger
from .campaign import CHAPTERS, RouteBoss, Scout
from .route_art import character, location, obstacle
from .farm_art import add_sprites
from .market_view import coin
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
        add_sprites(assets)
        fonts = "arial,dejavusans,liberationsans,notosans"
        self.font = pygame.font.SysFont(fonts, 25, bold=True)
        self.small = pygame.font.SysFont(fonts, 17, bold=True)
        self.large = pygame.font.SysFont(fonts, 40, bold=True)
        self.prose = pygame.font.SysFont(fonts, 21)
        self.shield = pygame.Surface((84, 84), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shield, (100, 200, 255, 110), self.shield.get_rect())
        pygame.draw.ellipse(self.shield, (60, 160, 255, 200), self.shield.get_rect(), 2)

    def label(self, text, center, color=WHITE, large=False):
        image = (self.large if large else self.font).render(text, True, color)
        self.screen.blit(image, image.get_rect(center=center))

    def enemy(self, enemy, ticks):
        if isinstance(enemy, (RouteBoss, Scout)):
            image = character(enemy.name, enemy.left)
            rect = image.get_rect(midbottom=enemy.rect.midbottom)
            rect.y -= int(3 * sin(ticks / 8))
            self.screen.blit(image, rect)
            if isinstance(enemy, Scout):
                if enemy.ranged:
                    pygame.draw.circle(self.screen, "#fc7647", rect.midtop, 5)
                if enemy.hp < enemy.max_hp:
                    pygame.draw.rect(self.screen, BLACK, (rect.x, rect.y-11, rect.w, 5))
                    pygame.draw.rect(self.screen, RED, (rect.x, rect.y-11, rect.w*enemy.hp//enemy.max_hp, 5))
            return
        tractor = isinstance(enemy, Boss) and enemy.phase == 3
        name = "tractor" if tractor else enemy.name
        flip = enemy.left != (name in ("goat", "father"))
        frames = (self.assets.mirrored if flip else self.assets.enemies)[name]
        delay = 100 if name == "chicken" else 120
        frame = ticks * 1000 // (HZ * delay)
        image = frames[frame % len(frames)]
        rect = image.get_rect(midbottom=enemy.rect.midbottom)
        if tractor:
            driver = (self.assets.enemies if enemy.left else self.assets.mirrored)["father"][0]
            face = pygame.transform.scale(driver.subsurface((12, 0, 62, 54)), (34, 30))
            self.screen.blit(face, face.get_rect(midbottom=(rect.centerx, rect.top + 6)))
        self.screen.blit(image, rect)
        if enemy.hp < enemy.max_hp and not isinstance(enemy, Boss):
            bar = pygame.Rect(rect.centerx - 22, rect.top - 9, 44, 5)
            pygame.draw.rect(self.screen, BLACK, bar)
            bar.width = bar.width * enemy.hp // enemy.max_hp
            pygame.draw.rect(self.screen, RED, bar)

    def hud(self, world):
        pygame.draw.rect(self.screen, (44, 30, 21), (5, 5, 222, 39), border_radius=6)
        self.label(f"Комната {world.room}/{FINAL_ROOM}", (80, 24))
        for i in range(world.player.max_lives):
            rect = pygame.Rect(160 + i * 16, 17, 15, 15)
            color = RED if i < world.player.lives else "#643d3d"
            for dy, left, width in ((0,2,4), (0,9,4), (2,0,15), (5,0,15),
                                    (8,2,11), (10,4,7), (12,6,3)):
                pygame.draw.rect(self.screen, color, (rect.x+left, rect.y+dy, width, 3))
            if i < world.player.lives:
                pygame.draw.rect(self.screen, "#ffb8a8", (rect.x+3, rect.y+2, 3, 2))
        if world.campaign and world.room != FINAL_ROOM:
            pygame.draw.rect(self.screen, (44, 30, 21), (251, 5, 297, 39), border_radius=6)
            chapter = CHAPTERS[world.chapter]
            self.label(f"{world.chapter+1}/7   ·   {chapter.name}", (400, 24), chapter.color)
        if world.enemies and isinstance(world.enemies[0], (Boss, RouteBoss)):
            boss = world.enemies[0]
            bar = pygame.Rect(245, 8, SIZE - 265, 34)
            pygame.draw.rect(self.screen, (94, 20, 20), bar)
            fill = bar.copy()
            fill.width = bar.width * boss.hp // boss.max_hp
            phase_color = ("#a24326", "#bf3729", "#a61e42")[boss.phase-1]
            pygame.draw.rect(self.screen, phase_color, fill)
            thresholds = (13, 31) if isinstance(boss, Boss) else (boss.max_hp//3, 2*boss.max_hp//3)
            for hp in thresholds:
                x = bar.x + bar.w * hp // boss.max_hp
                for y in (bar.y+2, bar.bottom-8):
                    pygame.draw.rect(self.screen, GOLD, (x, y, 3, 6))
            pygame.draw.rect(self.screen, BLACK, bar, 2)
            if isinstance(boss, RouteBoss):
                name = CHAPTERS[world.chapter].boss
                self.label(f"{name}   ·   {boss.phase}/3     {boss.hp}/{boss.max_hp}", bar.center)
                return
            stage = ("Картошка", "Подмога", "Трактор")[boss.phase - 1]
            self.label(f"БАТЯ   {boss.phase}/3   ·   {stage}     {boss.hp}/{boss.max_hp}", bar.center)

    def arena(self, world):
        screen = self.screen
        if world.hatch:
            hatch = pygame.Rect(0, 0, 74, 62)
            hatch.center = world.hatch
            pygame.draw.rect(screen, "#281923", hatch)
            pygame.draw.rect(screen, GOLD, hatch, 4)
            for y in range(hatch.top + 10, hatch.bottom - 5, 14):
                pygame.draw.rect(screen, "#bb8153", (hatch.x+10, y, 54, 6))
        for block in world.cover:
            image = obstacle(world.chapter, block.hay) if world.chapter else self.assets.cover[block.hay]
            screen.blit(image, block.rect)
            if block is world.hidden:
                x, y = block.rect.midtop
                for i in range(3):
                    t = (world.ticks + i*19) % 60
                    px, py = x + (i-1)*21, y + 9 - t//2
                    size = 2 + min(t, 60-t)//5
                    pygame.draw.line(screen, GOLD, (px-size, py), (px+size, py), 3)
                    pygame.draw.line(screen, WHITE, (px, py-size), (px, py+size), 3)
            if block.hp == 1:
                x, y = block.rect.midtop
                pygame.draw.lines(screen, (73, 34, 19), False,
                                  [(x, y), (x-8, y+25), (x+5, y+35), (x-4, y+61)], 4)
        for enemy in world.enemies:
            if isinstance(enemy, Charger) and enemy.locked is not None:
                distance = enemy.dash_speed * enemy.dash_duration
                for d in range(0, distance, 24):
                    p = enemy.pos + enemy.locked * d
                    if world.bounds.collidepoint(p):
                        pygame.draw.circle(screen, (90, 14, 14), p, 6)
                        pygame.draw.circle(screen, (255, 122, 59), p, 4)
        for pos, delay in world.drops:
            pygame.draw.circle(screen, (255, 69, 40), pos, 68, 4)
            pygame.draw.circle(screen, GOLD, pos, int(68 * delay / HZ), 2)
            self.label("!", pos, GOLD, True)
            if delay < 20:
                hay = obstacle(world.chapter, True) if world.chapter else self.assets.cover[1]
                screen.blit(hay, hay.get_rect(center=(pos[0], pos[1] - delay * 12)))

    def projectile(self, shot):
        pos = pygame.Vector2(shot.rect.center)
        if shot.kind not in ("normal", "potato", "fork"):
            pygame.draw.circle(self.screen, BLACK, pos, 9)
            pygame.draw.circle(self.screen, "#d94b3a", pos, 7)
            if shot.kind == "warden":
                pygame.draw.circle(self.screen, GOLD, pos, 5, 2)
                pygame.draw.line(self.screen, GOLD, pos + (0, 5), pos + (0, 14), 3)
                pygame.draw.line(self.screen, GOLD, pos + (0, 12), pos + (5, 12), 3)
            elif shot.kind in ("prof", "exam"):
                self.text("+" if shot.kind == "prof" else "!", pos, WHITE)
            else:
                pygame.draw.circle(self.screen, GOLD, pos, 4)
        elif shot.kind == "potato":
            pygame.draw.circle(self.screen, (50, 20, 12), pos, 10)
            pygame.draw.circle(self.screen, (225, 160, 76), pos, 8)
            pygame.draw.circle(self.screen, (127, 66, 31), pos + (3, -3), 2)
        elif shot.kind == "fork":
            aim = shot.velocity.normalize()
            cross = aim.rotate(90)
            pygame.draw.line(self.screen, (203, 119, 53), pos - 22*aim, pos, 5)
            pygame.draw.line(self.screen, WHITE, pos - 6*cross, pos + 6*cross, 3)
            for i in (-6, 0, 6):
                base = pos + i * cross
                pygame.draw.line(self.screen, WHITE, base, base + 10*aim, 3)
        else:
            pygame.draw.circle(self.screen, (60, 120, 230), pos, 6)
            pygame.draw.circle(self.screen, BLACK, pos, 6, 1)

    def draw(self, world):
        screen = self.screen
        bg = location(world.chapter, world.room) if world.chapter else self.assets.rooms[world.room]
        screen.blit(bg, (0, 0))
        self.arena(world)
        for rect in world.pickups:
            pygame.draw.rect(screen, WHITE, rect)
            pygame.draw.rect(screen, BLACK, rect, 1)
            pygame.draw.rect(screen, RED, rect.inflate(-8, -18))
            pygame.draw.rect(screen, RED, rect.inflate(-18, -8))
        for pos, _ in world.coins:
            coin(screen, pos)
        if world.door is not None:
            draw_door(screen, world)
        for enemy in world.enemies:
            self.enemy(enemy, world.ticks)
        for shot in world.shots:
            screen.blit(self.assets.formulas[shot.formula], shot.rect)
        for shot in world.hostile:
            self.projectile(shot)
        player = world.player
        image = self.assets.player[int(player.left)]
        screen.blit(image, image.get_rect(midbottom=player.rect.midbottom))
        if player.guard or (player.protection and (player.protection // 10) % 2):
            screen.blit(self.shield, self.shield.get_rect(center=player.rect.center))
        self.effects(world)
        self.hud(world)
        self.status(world.player)
        if world.room < FINAL_ROOM:
            pygame.draw.rect(screen, (44, 30, 21), (644, 5, 150, 39), border_radius=6)
            coin(screen, (666, 23))
            self.text(f"{player.money} руб.", (735, 24), GOLD)
        if world.near_hatch():
            prompt = "Сначала зачисти комнату" if world.enemies else "E   Спуститься в тайник"
            if world.secret and world.secret.claimed is not None:
                prompt = "Тайник уже обыскан"
            pygame.draw.rect(screen, (43, 26, 21), (240, 696, 320, 38), border_radius=6)
            self.text(prompt, (400, 715), GOLD)
        if world.banner_ticks:
            pygame.draw.rect(screen, (43, 26, 21), (210, 45, 380, 31), border_radius=6)
            self.text(world.banner, (400, 60), GOLD)

    def text(self, value, center, color=WHITE):
        label = self.small.render(value, True, color)
        self.screen.blit(label, label.get_rect(center=center))

    def status(self, player):
        for x, name, timer in [(12, "Shift   Рывок", player.dash_wait),
                               (208, "Пробел   Импульс", player.pulse_wait)]:
            pygame.draw.rect(self.screen, (30, 21, 21), (x, 761, 192, 32), border_radius=6)
            value = f"{name}   {timer/HZ:.1f}" if timer else name
            self.text(value, (x + 96, 775), (211, 186, 152) if timer else GOLD)
            if x == 12:
                duration = HZ if "shoes" in player.items else 2 * HZ
            else:
                duration = (4 if "battery" in player.items else 8) * HZ
            progress = max(0, 1 - timer / duration)
            pygame.draw.rect(self.screen, "#6a4930", (x+7, 787, 178, 3))
            pygame.draw.rect(self.screen, "#8edaca" if timer else GOLD,
                             (x+7, 787, round(178*progress), 3))
        if player.armor or player.power or player.guard or player.burst > HZ:
            parts = []
            if player.armor:
                parts.append(f"Щит ×{player.armor}")
            for label, ticks in (("Урон", player.power), ("Защита", player.guard), ("Темп", player.burst)):
                if ticks:
                    parts.append(f"{label} {(ticks+HZ-1)//HZ}с")
            self.text("   ".join(parts), (400, 739), GOLD)
        for i, key in enumerate(player.items):
            item = ITEMS[key]
            color = TIERS[item.tier][1]
            if key == "id" and player.revived:
                color = (140, 140, 140)
            width = min(40, 246 // len(player.items))
            x = 406 + width//2 + i * width
            pygame.draw.rect(self.screen, (32, 21, 20), (x-width//2, 761, width-1, 32), border_radius=6)
            self.text(item.symbol if width >= 25 else item.symbol[:1], (x, 777), color)
        pygame.draw.rect(self.screen, (32, 21, 20), (659, 761, 129, 32), border_radius=6)
        self.text("Esc   Пауза", (723, 777))

    def effects(self, world):
        for kind, pos, age, n in world.effects:
            x, y = pos
            if kind == "coin":
                center = (max(54, min(746, x)), max(65, y - 93 + age))
                self.text(f"+{n} руб.", center, GOLD)
            elif kind == "hit":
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
        self.text("Выбери один бонус", (400, 167))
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
