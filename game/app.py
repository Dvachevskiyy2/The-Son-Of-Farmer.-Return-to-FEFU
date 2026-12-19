"""Окно, меню, переходы и основной цикл."""

import random
from copy import deepcopy

import pygame

from .assets import Assets
from .campaign import CHAPTERS
from .route_art import character, location
from .audio import Audio
from .market import Market, SHOP_ROOMS
from .market_view import MarketView
from .rewards import offer
from .config import HZ, SIZE
from .render import GOLD, WHITE, Renderer
from .world import World, controls

FPS_OPTIONS = (30, 60, 120)


class Simulation:
    """Накапливаем время в тысячных долях шага без округления 1000 / 60."""

    def __init__(self):
        self.world = World()
        self.pending = 0

    def advance(self, elapsed_ms, movement, aim):
        # После долгой приостановки не проигрываем целиком пропущенный бой.
        self.pending += min(elapsed_ms, 250) * HZ
        while self.pending >= 1000:
            self.pending -= 1000
            result = self.world.step(movement, aim)
            if result:
                self.pending = 0
                return result
        return None


class App:
    def __init__(self):
        self.window = pygame.display.set_mode((SIZE, SIZE))
        self.screen = pygame.Surface((SIZE, SIZE)).convert()
        self.viewport = self.window.get_rect()
        self.fullscreen = False
        self.audio = Audio()
        pygame.display.set_caption("The Son of Farmer. Return to FEFU")
        self.assets = Assets()
        self.view = Renderer(self.screen, self.assets)
        self.market_view = MarketView(self.view)
        self.clock = pygame.time.Clock()
        self.campaign_start = None
        self.fps = 60
        self.transitions = True

    def present(self):
        if self.window.get_size() != self.screen.get_size():
            self.window.fill((0, 0, 0))
            self.window.blit(pygame.transform.scale(self.screen, self.viewport.size), self.viewport)
        else:
            self.window.blit(self.screen, (0, 0))
        pygame.display.flip()

    def pointer(self, pos):
        return tuple((v - origin) * SIZE // self.viewport.width
                     for v, origin in zip(pos, self.viewport.topleft))

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.fullscreen = not self.fullscreen
                if self.fullscreen:
                    self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                else:
                    self.window = pygame.display.set_mode((SIZE, SIZE))
                side = min(self.window.get_size())
                self.viewport = pygame.Rect(0, 0, side, side)
                self.viewport.center = self.window.get_rect().center
                self.present()
                continue
            if event.type == pygame.MOUSEBUTTONDOWN:
                event.pos = self.pointer(event.pos)
            yield event

    def dissolve(self, image, duration, opening=True):
        if not self.transitions:
            return
        grid = 50
        mask = pygame.Surface((grid, grid), pygame.SRCALPHA)
        stagger = [random.random() * 0.75 for _ in range(grid * grid)]
        start = pygame.time.get_ticks()
        while True:
            for event in self.events():
                if event.type == pygame.QUIT:
                    raise SystemExit
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    return
            progress = (pygame.time.get_ticks() - start) / duration
            if progress >= 1:
                return
            for i, delay in enumerate(stagger):
                opacity = min(255, max(0, int((progress - delay) * 1020)))
                mask.set_at((i % grid, i // grid), (0, 0, 0, 255 - opacity if opening else opacity))
            self.screen.blit(image, (0, 0))
            self.screen.blit(pygame.transform.scale(mask, self.screen.get_size()), (0, 0))
            self.present()
            self.clock.tick(self.fps)

    def menu(self, background, buttons, title=None, escape="quit"):
        while True:
            self.screen.blit(background, (0, 0))
            if title == "Пауза":
                self.view.text("Shift   Рывок     /     Пробел   Импульс     /     F11   Полный экран", (400, 165), GOLD)
            if title:
                panel = pygame.Rect(160, 200, 480, 400)
                pygame.draw.rect(self.screen, (36, 25, 18), panel, border_radius=14)
                pygame.draw.rect(self.screen, (175, 130, 75), panel, 3, border_radius=14)
                self.view.label(title, (400, 262), GOLD, large=True)
            for _, label, rect in buttons:
                hover = rect.collidepoint(self.pointer(pygame.mouse.get_pos()))
                pygame.draw.rect(self.screen, (91, 56, 23) if hover else (32, 21, 14), rect, border_radius=6)
                pygame.draw.rect(self.screen, GOLD if hover else (156, 122, 76), rect, 2, border_radius=6)
                self.view.label(label, rect.center, GOLD if hover else WHITE)
            self.present()
            for event in self.events():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return escape
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for action, _, rect in buttons:
                        if rect.collidepoint(event.pos):
                            return action
            self.clock.tick(self.fps)

    def settings(self):
        while True:
            value = "вкл" if self.transitions else "выкл"
            action = self.menu(self.assets.title, [
                ("fps", f"Лимит FPS  ·  {self.fps}", pygame.Rect(220, 320, 360, 58)),
                ("effects", f"Переходы  ·  {value}", pygame.Rect(220, 395, 360, 58)),
                ("audio", "Звук  ·  " + ("вкл" if self.audio.enabled else "выкл"),
                 pygame.Rect(220, 462, 360, 46)),
                ("menu", "Назад", pygame.Rect(220, 516, 360, 51)),
            ], "Настройки", escape="menu")
            if action == "fps":
                self.fps = FPS_OPTIONS[(FPS_OPTIONS.index(self.fps) + 1) % len(FPS_OPTIONS)]
            elif action == "audio":
                self.audio.enabled = bool(self.audio.clips) and not self.audio.enabled
                self.audio.play("heal")
            elif action == "effects":
                self.transitions = not self.transitions
            else:
                return action

    def reward(self, player):
        choices = offer(player.items)
        background = self.screen.copy()
        self.audio.play("reward")
        while True:
            buttons = self.view.reward_panel(background, choices, self.pointer(pygame.mouse.get_pos()))
            self.present()
            for event in self.events():
                if event.type == pygame.QUIT:
                    return False
                for index, rect in enumerate(buttons):
                    key = event.type == pygame.KEYDOWN and event.key == pygame.K_1 + index
                    click = (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                             and rect.collidepoint(event.pos))
                    if key or click:
                        player.equip(choices[index])
                        self.audio.play("heal")
                        return True
            self.clock.tick(self.fps)

    def shop(self, player):
        market = Market(player)
        while True:
            buttons = self.market_view.shop(market, self.pointer(pygame.mouse.get_pos()))
            self.present()
            for event in self.events():
                if event.type == pygame.QUIT:
                    return False
                action = None
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                        return True
                    action = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
                              pygame.K_r: 3}.get(event.key)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    action = next((i for i, b in enumerate(buttons) if b.collidepoint(event.pos)), None)
                if action == 4:
                    return True
                if action is not None:
                    success = market.refresh() if action == 3 else market.buy(action)
                    self.audio.play("buy" if success else "hit")
                    break
            self.clock.tick(self.fps)

    def visit(self, room):
        self.audio.play("reward")
        self.clock.tick()
        while True:
            elapsed = self.clock.tick(self.fps)
            for event in self.events():
                if event.type == pygame.QUIT:
                    return False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return True
                    if event.key == pygame.K_e:
                        result = room.interact()
                        if result == "exit":
                            return True
                        if result:
                            self.audio.play("buy")
            room.move(controls(pygame.key.get_pressed())[0], elapsed)
            self.market_view.secret(room)
            self.present()

    def choose_chapter(self):
        background = self.assets.title.copy()
        background.fill((45, 37, 46), special_flags=pygame.BLEND_RGB_MULT)
        self.screen.blit(background, (0, 0))
        self.view.label("Дорога в ДВФУ", (400, 57), GOLD, True)
        self.view.text("Начни с фермы или выбери главу для быстрого старта", (400, 100))
        buttons = []
        for i, chapter in enumerate(CHAPTERS):
            y = 131 + 78*i
            self.view.text(chapter.boss, (561, y + 31), chapter.color)
            buttons.append((i, f"{i+1}   {chapter.name}", pygame.Rect(88, y, 315, 61)))
        buttons.append(("menu", "Назад", pygame.Rect(256, 704, 288, 57)))
        return self.menu(self.screen.copy(), buttons, escape="menu")

    def introduction(self, world):
        index = world.chapter
        chapter = CHAPTERS[index]
        back = location(index, 5) if index else self.assets.rooms[5]
        self.screen.blit(back, (0, 0))
        panel = pygame.Rect(65, 122, 670, 556)
        pygame.draw.rect(self.screen, "#211c29", panel, border_radius=16)
        pygame.draw.rect(self.screen, chapter.color, panel, 3, border_radius=16)
        self.view.text(f"ГЛАВА {index + 1} ИЗ {len(CHAPTERS)}", (400, 174), GOLD)
        self.view.label(chapter.name, (400, 224), chapter.color, True)
        avatar = character(chapter.sprite, False) if index else self.assets.enemies["father"][0]
        self.screen.blit(avatar, avatar.get_rect(center=(400, 346)))
        self.view.label(chapter.boss, (400, 446))
        self.view.text(chapter.quote, (400, 488), GOLD)
        self.view.text("Здоровье восстановлено   ·   " + str(world.player.money) + " руб.", (400, 536))
        return self.menu(self.screen.copy(), [
            ("continue", "В путь", pygame.Rect(265, 576, 270, 62)),
        ], escape="menu")

    def play(self):
        game = Simulation()
        if self.campaign_start is not None:
            world = game.world
            # При старте с середины выдаём базовый набор для более крепких противников.
            kit = ("notes", "calculator", "phone", "bag", "crit", "integral", "shoes", "laptop")
            if self.campaign_start:
                for key in kit[:self.campaign_start + 2]:
                    world.player.equip(key)
            world.begin_chapter(self.campaign_start)
            checkpoint = deepcopy(world)
            action = self.introduction(world)
            if action != "continue":
                return action
        self.view.draw(game.world)
        self.present()
        self.clock.tick()
        while True:
            elapsed = self.clock.tick(self.fps)
            for event in self.events():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        game.world.dash = True
                    elif event.key == pygame.K_e:
                        room = game.world.visit_secret()
                        if room:
                            if not self.visit(room):
                                return "quit"
                            self.clock.tick()
                            elapsed = 0
                            break
                    elif event.key == pygame.K_SPACE:
                        game.world.pulse = True
                    elif event.key == pygame.K_ESCAPE:
                        action = self.menu(self.screen.copy(), [
                            ("resume", "Продолжить", pygame.Rect(245, 318, 310, 62)),
                            ("play", "Начать заново", pygame.Rect(245, 400, 310, 62)),
                            ("menu", "В главное меню", pygame.Rect(245, 482, 310, 62)),
                        ], "Пауза", escape="resume")
                        if action != "resume":
                            return action
                        self.clock.tick()
                        elapsed = 0
                        break
            result = game.advance(elapsed, *controls(pygame.key.get_pressed()))
            for sound in set(game.world.sounds):
                self.audio.play(sound)
            game.world.sounds.clear()
            if result == "chapter":
                checkpoint = deepcopy(game.world)
                action = self.introduction(game.world)
                if action != "continue":
                    return action
                self.clock.tick()
            if result == "dead" and game.world.campaign:
                action = self.menu(self.screen.copy(), [
                    ("retry", "Повторить главу", pygame.Rect(245, 330, 310, 64)),
                    ("menu", "В главное меню", pygame.Rect(245, 420, 310, 64)),
                ], "Вы проиграли")
                if action != "retry":
                    return action
                game.world = deepcopy(checkpoint)
                self.clock.tick()
            elif result == "dead":
                return self.menu(self.screen.copy(), [
                    ("play", "Начать заново", pygame.Rect(245, 330, 310, 64)),
                    ("quit", "Выйти", pygame.Rect(245, 420, 310, 64)),
                ], "Вы проиграли")
            if result in ("transition", "win"):
                if result == "transition":
                    if not self.reward(game.world.player):
                        return "quit"
                    if game.world.room - 1 in SHOP_ROOMS and not self.shop(game.world.player):
                        return "quit"
                self.dissolve(self.screen.copy(), 500, opening=False)
                if result == "win" and game.world.campaign:
                    self.screen.blit(location(len(CHAPTERS)-1, 5), (0, 0))
                    pygame.draw.rect(self.screen, "#241b2f", (55, 202, 690, 395), border_radius=16)
                    self.view.label("Сессия закрыта!", (400, 280), GOLD, True)
                    self.view.label("Добро пожаловать обратно в ДВФУ", (400, 346))
                    self.view.text("7 глав пройдено" if not self.campaign_start else "Последний билет сдан",
                                   (400, 404), GOLD)
                    return self.menu(self.screen.copy(), [
                        ("menu", "В главное меню", pygame.Rect(225, 470, 350, 60)),
                    ], escape="menu")
                if result == "win":
                    self.dissolve(self.assets.ending, 3000)
                    return self.menu(self.assets.ending, [
                        ("quit", "ВЫЙТИ", pygame.Rect(285, 720, 230, 55)),
                    ])
                self.view.draw(game.world)
                self.dissolve(self.screen.copy(), 500)
                self.clock.tick()
            self.view.draw(game.world)
            self.present()

    def run(self):
        self.dissolve(self.assets.title, 4000)
        state = "menu"
        while state != "quit":
            if state == "menu":
                state = self.menu(self.assets.title, [
                    ("campaign", "КАМПАНИЯ", pygame.Rect(542, 508, 230, 55)),
                    ("farm", "ФЕРМА", pygame.Rect(542, 580, 230, 55)),
                    ("settings", "НАСТРОЙКИ", pygame.Rect(542, 652, 230, 55)),
                    ("quit", "ВЫХОД", pygame.Rect(542, 724, 230, 55)),
                ])
            elif state == "campaign":
                choice = self.choose_chapter()
                if isinstance(choice, int):
                    self.campaign_start = choice
                    state = "play"
                else:
                    state = choice
            elif state == "farm":
                self.campaign_start = None
                state = "play"
            elif state == "settings":
                state = self.settings()
            elif state == "play":
                state = self.play()


def main():
    pygame.init()
    try:
        App().run()
    finally:
        pygame.quit()
