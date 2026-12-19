import os
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.actors import Bullet, Pig
from game.app import App, Simulation
from game.config import HZ
from game.rewards import ITEMS, offer
from game.world import World

IDLE = (Vector2(), Vector2())


class AbilityTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.enemies.clear()
        self.player = self.world.player

    def test_dash_is_buffered_between_frames(self):
        game = Simulation()
        game.world.dash = True
        game.world.player.protection = 0
        game.advance(8, *IDLE)
        self.assertTrue(game.world.dash)
        game.advance(142, *IDLE)
        self.assertEqual(game.world.player.rect.centerx, 544)
        self.assertTrue(game.world.player.protection)
        game.world.dash = True
        game.advance(17, *IDLE)
        self.assertEqual(game.world.player.rect.centerx, 544)

    def test_pulse_and_battery(self):
        pig = Pig((500, 400))
        self.world.enemies.append(pig)
        self.world.hostile.append(Bullet((400, 400), Vector2(), True))
        self.player.equip("battery")
        self.world.pulse = True
        self.world.step(*IDLE)
        self.assertFalse(self.world.hostile)
        self.assertGreater(pig.pos.x, 600)
        self.assertEqual(self.player.pulse_wait, 4 * HZ)
        self.world.pulse = True
        self.world.step(*IDLE)
        self.assertEqual(self.player.pulse_wait, 4 * HZ - 1)

    def test_four_rewards_are_unique_and_reset(self):
        for room in range(2, 6):
            choices = offer(self.player.items)
            self.assertEqual(len(set(choices)), 3)
            self.assertFalse(set(self.player.items).intersection(choices))
            self.player.equip(choices[0])
            self.world.enter(room, "bottom")
        self.assertEqual(len(self.player.items), 4)
        self.assertFalse(World().player.items)

    def test_double_piercing_critical(self):
        for item in ("integral", "phone", "notes", "crit"):
            self.player.equip(item)
        self.player.volleys = 2
        self.world.step(Vector2(), Vector2(1, 0))
        self.assertEqual([b.damage for b in self.world.shots], [4, 4])
        self.world.enemies = [Pig((410, 400)), Pig((420, 400))]
        self.world.resolve_shots()
        self.assertFalse(self.world.enemies)
        self.assertEqual(len(self.world.shots), 2)

    def test_piercing_hits_once(self):
        self.player.equip("integral")
        pig = Pig((410, 400))
        self.world.enemies.append(pig)
        self.world.step(Vector2(), Vector2(1, 0))
        self.world.step(*IDLE)
        self.assertEqual(pig.hp, 2)

    def test_extra_life_only_once(self):
        self.player.equip("bag")
        self.assertEqual(self.player.max_lives, 4)
        self.player.equip("id")
        self.player.lives = 1
        for expected in [1, 0]:
            self.player.protection = 0
            self.player.hit()
            self.assertEqual(self.player.lives, expected)

    def test_every_item_with_active_controls(self):
        for key in ITEMS:
            self.player.equip(key)
        self.world.enemies.append(Pig((550, 470)))
        self.world.dash = True
        for _ in range(10):
            self.world.step(Vector2(0, -1), Vector2(1, 0))
        self.assertGreater(self.player.volleys, 1)
        self.assertLess(self.player.dash_wait, HZ)
        self.assertTrue(any(shot.velocity.y for shot in self.world.shots))


class MenuTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.app = App()

    def test_choose_by_number(self):
        player = World().player
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2))
        with patch("game.app.offer", return_value=["crit", "bag", "id"]):
            self.assertTrue(self.app.reward(player))
        self.assertEqual(player.items, ["bag"])

    def test_pause_resume_then_exit(self):
        esc = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        with patch("pygame.event.get", side_effect=[[esc], [esc], [pygame.event.Event(pygame.QUIT)]]):
            self.assertEqual(self.app.play(), "quit")

    def test_screen_toggle_and_pointer(self):
        for enabled in (True, False):
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11))
            list(self.app.events())
            self.assertEqual(self.app.fullscreen, enabled)
            self.assertEqual(self.app.pointer(self.app.viewport.center), (400, 400))
            self.app.present()
