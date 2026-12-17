import os
import random
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.actors import Boss, Bullet, Cow
from game.app import App, Simulation
from game.config import FINAL_ROOM, HZ, LIVES, PROTECTION
from game.world import World

IDLE = (Vector2(), Vector2())


def teleport(actor, center):
    actor.rect.center = center
    actor.pos.update(center)


class GameplayTests(unittest.TestCase):
    def setUp(self):
        random.seed(42)
        self.world = World()

    def test_complete_run(self):
        world = self.world
        for room, count in enumerate([5, 6, 7, 8], start=1):
            self.assertEqual(world.room, room)
            self.assertEqual(len(world.enemies), count)
            self.assertIsNone(world.door)
            world.enemies.clear()
            world.step(*IDLE)
            teleport(world.player, world.door.center)
            self.assertEqual(world.step(*IDLE), "transition")
            self.assertEqual(world.player.protection, PROTECTION)
            self.assertFalse(world.shots or world.hostile or world.pickups)
        boss, = world.enemies
        self.assertIsInstance(boss, Boss)
        self.assertFalse(boss.rect.colliderect(world.player.rect))
        self.assertEqual(boss.hp, 45)
        for _ in range(boss.hp):
            world.shots.append(Bullet(boss.rect.center, Vector2()))
            world.step(*IDLE)
        self.assertEqual(world.enemies, [])
        self.assertEqual(world.exit_side, "top")
        for _ in range(10 * HZ):
            self.assertIsNone(world.step(*IDLE))
        self.assertFalse(world.hostile)
        self.assertEqual(world.player.lives, LIVES)
        teleport(world.player, world.door.center)
        self.assertEqual(world.step(*IDLE), "win")
        self.assertEqual(world.room, FINAL_ROOM)

    def test_killing_blow_clears_danger_before_contact(self):
        world = self.world
        world.enter(FINAL_ROOM)
        boss, = world.enemies
        world.player.protection = 0
        world.player.lives = 1
        teleport(boss, world.bounds.center)
        teleport(world.player, boss.rect.center)
        boss.hp = 1
        world.hostile.append(Bullet(boss.rect.center, Vector2(), True))
        world.shots.append(Bullet(boss.rect.center, Vector2()))
        self.assertIsNone(world.step(*IDLE))
        self.assertFalse(world.hostile or world.enemies)
        self.assertEqual(world.player.lives, 1)

    def test_equal_distance_across_render_rates(self):
        for fps in (30, 60, 120):
            with self.subTest(fps=fps):
                game = Simulation()
                for frame in range(fps):
                    ms = (frame + 1) * 1000 // fps - frame * 1000 // fps
                    game.advance(ms, Vector2(1, 0), Vector2())
                self.assertEqual(game.world.ticks, HZ)
                self.assertEqual(game.world.player.rect.center, (700, 400))

    def test_diagonal_and_cooldown(self):
        world = self.world
        world.enemies.clear()
        start = world.player.pos.copy()
        for _ in range(30):
            world.step(Vector2(1, 1), Vector2(-1, -1))
        self.assertAlmostEqual(start.distance_to(world.player.pos), 150)
        self.assertEqual(len(world.shots), 1)
        self.assertAlmostEqual(world.shots[0].velocity.length(), 10)
        world.step(Vector2(), Vector2(-1, -1))
        self.assertEqual(len(world.shots), 2)

    def test_damage_healing_and_death(self):
        world = self.world
        player = world.player
        player.protection = 0
        for _ in range(2):
            world.hostile.append(Bullet(player.rect.center, Vector2(), True))
        world.step(*IDLE)
        self.assertEqual(player.lives, LIVES - 1)
        world.pickups.append(player.rect.copy())
        world.step(*IDLE)
        self.assertEqual(player.lives, LIVES)
        self.assertFalse(world.pickups)
        player.lives = 1
        player.protection = 0
        world.hostile.append(Bullet(player.rect.center, Vector2(), True))
        self.assertEqual(world.step(*IDLE), "dead")

    def test_dashes_stay_inside_walls(self):
        for kind in (Cow, Boss):
            enemy = kind((540, 400))
            enemy.dash_timer = 1
            teleport(self.world.player, (700, 400))
            for _ in range(1 + enemy.dash_duration):
                enemy.update(self.world.player, self.world.bounds, [])
                self.assertTrue(self.world.bounds.contains(enemy.rect))
            self.assertEqual(enemy.rect.right, self.world.bounds.right)


class InterfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.app = App()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_render_every_room_and_exit(self):
        world = World()
        for room in range(1, FINAL_ROOM + 1):
            world.enter(room)
            world.step(Vector2(), Vector2(1, 0))
            self.app.view.draw(world)
            world.enemies.clear()
            world.step(*IDLE)
            self.app.view.draw(world)

    def test_settings_clicks(self):
        def click(y):
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(400, y), button=1)]

        with patch("pygame.event.get", side_effect=[click(340), click(420), click(520)]):
            self.assertEqual(self.app.settings(), "menu")
        self.assertEqual(self.app.fps, 120)
        self.assertFalse(self.app.transitions)

    def test_ending_screen_after_final_door(self):
        game = Simulation()
        game.world.enter(FINAL_ROOM)
        game.world.enemies.clear()
        game.world.open_exit()
        teleport(game.world.player, game.world.door.center)
        with patch("game.app.Simulation", return_value=game), \
             patch.object(self.app, "dissolve"), \
             patch.object(self.app, "menu", return_value="quit") as menu:
            self.assertEqual(self.app.play(), "quit")
            self.assertIs(menu.call_args.args[0], self.app.assets.ending)


if __name__ == "__main__":
    unittest.main()
