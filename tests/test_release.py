import os
import random
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.app import App, window_size
from game.config import HZ
from game.profile import Run
from game.rewards import room_offer
from game.story import ENDING, STORY, lines, page
from game.world import World


class ReleaseTests(unittest.TestCase):
    def test_first_offer_always_has_firepower(self):
        for seed in range(100):
            random.seed(seed)
            w = World()
            w.enter(2, "left")
            choices = room_offer(w)
            self.assertEqual(len(set(choices)), 3)
            self.assertTrue(set(choices) & {"notes", "crit", "calculator", "phone"})

    def test_dash_only_boosts_half_the_interval(self):
        w = World()
        for key in ("infinity", "shoes", "calculator"):
            w.player.equip(key)
        w.dash = True
        for _ in range(HZ // 2 + 1):
            w.step(Vector2(), Vector2(1, 0))
        self.assertEqual(w.player.burst, 0)
        self.assertGreater(w.player.dash_wait, 0)
        self.assertEqual(w.player.volleys, 4)

    def test_window_fits(self):
        self.assertEqual(window_size((1920, 1080)), (800, 800))
        self.assertEqual(window_size((1366, 768)), (672, 672))
        self.assertEqual(window_size((720, 1280)), (688, 688))


class ReleaseScreens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.app = App()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_all_story_pages_fit(self):
        w = World()
        self.app.active = Run(w, 0)
        for i, (_, title, body, _) in enumerate((*STORY, ENDING)):
            w.begin_chapter(min(6, i))
            self.assertLessEqual(self.app.view.large.size(title)[0], 660)
            self.assertLessEqual(len(lines(self.app.view.prose, body, 602)), 5)
            self.assertEqual(page(self.app, w, ending=i == 7).get_size(), (800, 800))
        self.app.active = None

    def test_keyboard_menu(self):
        events = [pygame.event.Event(pygame.KEYDOWN, key=k) for k in (pygame.K_DOWN, pygame.K_RETURN)]
        with patch("pygame.event.get", return_value=events):
            self.assertEqual(self.app.choose_chapter(), 1)

    def test_focus_loss_pauses(self):
        events = [pygame.event.Event(pygame.WINDOWFOCUSLOST)]
        with patch("pygame.event.get", return_value=events), \
             patch.object(self.app, "menu", return_value="menu") as menu:
            self.assertEqual(self.app.play(), "menu")
            self.assertEqual(menu.call_args.args[2], "Пауза")
