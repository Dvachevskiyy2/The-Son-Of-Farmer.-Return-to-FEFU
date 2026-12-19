"""Проверка содержимого сборки без доступа к профилю игрока."""

import os
from tempfile import TemporaryDirectory

import pygame

from .app import App
from .campaign import CHAPTERS
from .market import Market, Secret
from .profile import Profile, Run
from .records import achievements, statistics
from .story import page
from .world import World


def check_release():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    try:
        with TemporaryDirectory() as folder:
            app = App(folder)
            app.transitions = False
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            app.run()
            w = World()
            app.active = Run(w, 0)
            for chapter in range(len(CHAPTERS)):
                w.begin_chapter(chapter)
                page(app, w)
                for room in range(1, 6):
                    w.enter(room, "bottom")
                    w.step(pygame.Vector2(), pygame.Vector2(0, -1))
                    app.view.draw(w)
                    app.present()
            page(app, w, ending=True)
            app.audio.cue()
            app.audio.cue(final=True)
            app.market_view.shop(Market(w.player), (0, 0))
            app.market_view.secret(Secret(w.player, "study"))
            statistics(app)
            achievements(app, 1)
            app.profile.slots["campaign"] = Run(w, 6)
            if not app.save():
                raise RuntimeError("Не удалось записать тестовый профиль")
            restored = Profile(folder).slots["campaign"].world
            if (restored.chapter, restored.room) != (6, 5):
                raise RuntimeError("Не удалось загрузить тестовый бой")
            restored.step(pygame.Vector2(), pygame.Vector2())
            app.view.draw(restored)
    finally:
        pygame.quit()
