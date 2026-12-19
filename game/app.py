"""Окно, меню, переходы и основной цикл."""

import random

import pygame

from .assets import Assets
from .campaign import CHAPTERS
from .story import page
from .audio import Audio
from .market import Market, SHOP_ROOMS
from .market_view import MarketView
from .rewards import offer, room_offer
from .config import HZ, SIZE
from .render import GOLD, WHITE, Renderer
from .world import World, controls
from .profile import Profile, Run, save_folder
from .records import choose_slot, records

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


def window_size(desktop):
    # Оставляем место под заголовок окна и панель задач.
    width, height = desktop
    side = max(1, min(SIZE, width - 32, height - 96))
    return side, side


class App:
    def __init__(self, folder=None):
        self.windowed = (SIZE, SIZE)
        if pygame.display.get_driver() != "dummy":
            self.windowed = window_size(pygame.display.get_desktop_sizes()[0])
        self.window = pygame.display.set_mode(self.windowed)
        self.screen = pygame.Surface((SIZE, SIZE)).convert()
        self.viewport = self.window.get_rect()
        self.fullscreen = False
        self.audio = Audio()
        pygame.display.set_caption("The Son of Farmer. Return to FEFU  •  1.0")
        self.assets = Assets()
        pygame.display.set_icon(self.assets.player[0])
        self.view = Renderer(self.screen, self.assets)
        self.market_view = MarketView(self.view)
        self.clock = pygame.time.Clock()
        self.campaign_start = None
        self.profile = Profile(folder)
        self.active = None
        self.resume_run = None
        self.last_save = 0
        self.notice_until = 0
        self.notice = ""
        prefs = self.profile.settings
        self.fps = prefs.get("fps", 60)
        self.transitions = prefs.get("effects", True)
        if self.audio.clips:
            self.audio.enabled = prefs.get("sound", True)

    def save(self):
        self.last_save = pygame.time.get_ticks()
        prefs = self.profile.settings
        prefs.update(fps=self.fps, effects=self.transitions)
        if self.audio.clips:
            prefs["sound"] = self.audio.enabled
        return self.profile.save()

    def notify(self, y=97):
        now = pygame.time.get_ticks()
        if now >= self.notice_until and self.profile.notices:
            self.notice = "Достижение   ·   " + self.profile.notices.pop(0)
            self.notice_until = now + 2400
            self.audio.play("reward")
        if self.profile.warning or now < self.notice_until:
            value = self.profile.warning or self.notice
            pygame.draw.rect(self.screen, "#232032", (188, y-18, 424, 36), border_radius=8)
            self.view.text(value, (400, y), GOLD)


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
                    self.window = pygame.display.set_mode(self.windowed)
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
        cursor = 0
        keyboard = False
        while True:
            self.screen.blit(background, (0, 0))
            if title == "Пауза":
                self.view.text("Shift   Рывок    /    Пробел   Импульс    /    F5   Сохранить    /    F11   Экран", (400, 165), GOLD)
            if title:
                panel = pygame.Rect(160, 200, 480, 400)
                pygame.draw.rect(self.screen, (36, 25, 18), panel, border_radius=14)
                pygame.draw.rect(self.screen, (175, 130, 75), panel, 3, border_radius=14)
                self.view.label(title, (400, 262), GOLD, large=True)
            for i, (_, label, rect) in enumerate(buttons):
                hover = (i == cursor if keyboard
                         else rect.collidepoint(self.pointer(pygame.mouse.get_pos())))
                pygame.draw.rect(self.screen, (91, 56, 23) if hover else (32, 21, 14), rect, border_radius=6)
                pygame.draw.rect(self.screen, GOLD if hover else (156, 122, 76), rect, 2, border_radius=6)
                self.view.label(label, rect.center, GOLD if hover else WHITE)
            if self.profile.warning or self.profile.notices or pygame.time.get_ticks() < self.notice_until:
                self.notify(97 if self.active is None else 24)
            self.present()
            for event in self.events():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.MOUSEMOTION:
                    keyboard = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return escape
                    if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                        sign = -1 if event.key in (pygame.K_UP, pygame.K_LEFT) else 1
                        cursor = (cursor + sign) % len(buttons)
                        keyboard = True
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        return buttons[cursor][0]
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
            self.save()

    def reward(self, player):
        choices = self.active.choices if self.active else offer(player.items)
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
        market = self.active.shop if self.active else Market(player)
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
                    before = player.money
                    success = market.refresh() if action == 3 else market.buy(action)
                    if success and self.active:
                        spent = before - player.money
                        self.active.spent += spent
                        self.profile.add("spent", spent)
                        self.profile.add("refreshes" if action == 3 else "bought")
                        self.profile.unlock()
                        self.save()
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
                        before = room.player.money
                        result = room.interact()
                        if result == "exit":
                            return True
                        if result:
                            if self.active:
                                self.profile.add("chests")
                                self.profile.add("earned", room.player.money - before)
                                self.profile.unlock()
                                self.save()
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
        self.audio.cue()
        return self.menu(page(self, world), [
            ("continue", "В путь    ·    Enter", pygame.Rect(228, 648, 344, 67)),
        ], escape="menu")

    def intermission(self, run):
        player = run.world.player
        if run.stage == "reward":
            if not self.reward(player):
                return False
            run.choices = None
            if run.world.room - 1 in SHOP_ROOMS:
                run.shop = Market(player)
                run.stage = "shop"
            else:
                run.stage = "combat"
            self.save()
        if run.stage == "shop":
            if not self.shop(player):
                return False
            run.shop = None
        if run.stage == "secret" and not self.visit(run.world.secret):
            return False
        run.stage = "combat"
        self.save()
        return True

    def play(self):
        try:
            return self.play_session()
        finally:
            self.save()
            self.active = None

    def play_session(self):
        game = Simulation()
        if self.resume_run is not None:
            run = self.resume_run
            self.resume_run = None
            self.campaign_start = run.start
            game.world = run.world
        else:
            world = game.world
            if self.campaign_start is not None:
                kit = ("notes", "calculator", "phone", "bag", "crit", "integral", "shoes", "laptop")
                if self.campaign_start:
                    for key in kit[:self.campaign_start + 2]:
                        world.player.equip(key)
                world.begin_chapter(self.campaign_start)
                action = self.introduction(world)
                if action != "continue":
                    return action
            run = Run(world, self.campaign_start)
            self.profile.slots[run.slot] = run
            self.profile.add("runs")
        self.active = run
        self.view.draw(game.world)
        if not self.intermission(run):
            return "quit"
        self.view.draw(game.world)
        self.present()
        self.clock.tick()
        while True:
            elapsed = self.clock.tick(self.fps)
            for event in self.events():
                if event.type == pygame.QUIT:
                    return "quit"
                if event.type == pygame.WINDOWFOCUSLOST:
                    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F5:
                        if self.save():
                            self.notice = "Забег сохранён"
                            self.notice_until = pygame.time.get_ticks() + 1500
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        game.world.dash = True
                    elif event.key == pygame.K_e:
                        room = game.world.visit_secret()
                        if room:
                            run.stage = "secret"
                            self.save()
                            if not self.intermission(run):
                                return "quit"
                            self.clock.tick()
                            elapsed = 0
                            break
                    elif event.key == pygame.K_SPACE:
                        game.world.pulse = True
                    elif event.key == pygame.K_ESCAPE:
                        self.save()
                        action = self.menu(self.screen.copy(), [
                            ("resume", "Продолжить", pygame.Rect(245, 318, 310, 62)),
                            ("play", "Начать заново", pygame.Rect(245, 400, 310, 62)),
                            ("menu", "Сохранить и выйти", pygame.Rect(245, 482, 310, 62)),
                        ], "Пауза", escape="resume")
                        if action == "play":
                            return self.confirm_start()
                        if action != "resume":
                            return action
                        self.clock.tick()
                        elapsed = 0
                        break
            result = game.advance(elapsed, *controls(pygame.key.get_pressed()))
            for sound in set(game.world.sounds):
                self.audio.play(sound)
            game.world.sounds.clear()
            notices_before = len(self.profile.notices)
            cleared = "rooms" in game.world.events
            self.profile.account(run, result)
            if result == "transition":
                run.choices = room_offer(game.world)
                run.stage = "reward"
            if (result or cleared or len(self.profile.notices) != notices_before
                    or pygame.time.get_ticks() - self.last_save >= 15000):
                self.save()
            if result == "chapter":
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
                game.world = run.world
                self.clock.tick()
            elif result == "dead":
                return self.menu(self.screen.copy(), [
                    ("play", "Начать заново", pygame.Rect(245, 330, 310, 64)),
                    ("quit", "Выйти", pygame.Rect(245, 420, 310, 64)),
                ], "Вы проиграли")
            if result in ("transition", "win"):
                if result == "transition":
                    if not self.intermission(run):
                        return "quit"
                self.dissolve(self.screen.copy(), 500, opening=False)
                if result == "win" and game.world.campaign:
                    self.audio.cue(final=True)
                    return self.menu(page(self, game.world, ending=True), [
                        ("menu", "В главное меню", pygame.Rect(228, 648, 344, 67)),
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
            self.notify()
            self.present()

    def confirm_start(self):
        slot = "farm" if self.campaign_start is None else "campaign"
        if slot not in self.profile.slots:
            return "play"
        return self.menu(self.assets.title, [
            ("menu", "Отмена", pygame.Rect(199, 329, 402, 65)),
            ("play", "Заменить сохранение", pygame.Rect(199, 422, 402, 65)),
        ], "Новый забег?", escape="menu")

    def run(self):
        self.dissolve(self.assets.title, 4000)
        state = "menu"
        while state != "quit":
            if state == "menu":
                actions = [("campaign", "КАМПАНИЯ"), ("farm", "ФЕРМА"),
                           ("records", "ЗАЧЁТКА"), ("settings", "НАСТРОЙКИ"), ("quit", "ВЫХОД")]
                if self.profile.slots:
                    actions.insert(0, ("continue", "ПРОДОЛЖИТЬ"))
                buttons = [(key, title, pygame.Rect(520, 787-(len(actions)-i)*63, 254, 53))
                           for i, (key, title) in enumerate(actions)]
                title = self.assets.title.copy()
                pygame.draw.rect(title, "#21192a", (14, 709, 419, 76), border_radius=9)
                self.screen.blit(title, (0, 0))
                self.view.text("WASD   Ходьба     /     Стрелки   Огонь", (223, 731), GOLD)
                self.view.text("Shift   Рывок     /     Пробел   Импульс     /     v1.0", (223, 761))
                state = self.menu(self.screen.copy(), buttons)
            elif state == "records":
                state = records(self)
            elif state == "continue":
                slot = choose_slot(self)
                if slot in self.profile.slots:
                    self.resume_run = self.profile.slots[slot]
                    state = "play"
                else:
                    state = slot
            elif state == "campaign":
                choice = self.choose_chapter()
                if isinstance(choice, int):
                    self.campaign_start = choice
                    state = self.confirm_start()
                else:
                    state = choice
            elif state == "farm":
                self.campaign_start = None
                state = self.confirm_start()
            elif state == "settings":
                state = self.settings()
            elif state == "play":
                state = self.play()


def main():
    pygame.init()
    try:
        App(save_folder()).run()
    finally:
        pygame.quit()
