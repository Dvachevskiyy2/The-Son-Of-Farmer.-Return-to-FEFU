import os
import random
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.actors import Boss, Bullet
from game.app import App, Simulation
from game.campaign import CHAPTERS, RouteBoss
from game.market import Market, Secret
from game.rewards import ITEMS, SUPPLIES, offer
from game.world import World

IDLE = (Vector2(), Vector2())


def finish_room(world):
    # Пропускаем время боя, но проводим попадания и выход через игровую логику.
    for _ in range(4):
        for enemy in world.enemies[:]:
            shot = Bullet(enemy.rect.center, Vector2())
            shot.damage = 999
            world.shots.append(shot)
        world.resolve_shots()
        if not world.enemies:
            break
    world.step(*IDLE)
    world.player.pos.update(world.door.center)
    world.player.rect.center = world.door.center
    return world.step(*IDLE)


class CampaignTests(unittest.TestCase):
    def setUp(self):
        random.seed(16)
        self.w = World()

    def test_complete_route(self):
        w = self.w
        w.begin_chapter(0)
        player = w.player
        player.equip("bag")
        for index in range(len(CHAPTERS)):
            self.assertEqual(w.chapter, index)
            self.assertIs(w.player, player)
            self.assertIn("bag", player.items)
            self.assertEqual(player.lives, player.max_lives)
            self.assertEqual(len(w.secret_rooms), 2)
            for room in range(1, 6):
                self.assertEqual(w.room, room)
                self.assertTrue(w.enemies)
                if room == 5:
                    self.assertIsInstance(w.enemies[0], RouteBoss if index else Boss)
                before = player.money
                result = finish_room(w)
                self.assertGreaterEqual(player.money, before)
                if room != 5:
                    self.assertEqual(result, "transition")
                    player.equip(offer(player.items)[0])
                else:
                    self.assertEqual(result, "chapter" if index < 6 else "win")

    def test_attack_patterns_and_cleanup(self):
        for index in range(1, 7):
            w = self.w
            w.begin_chapter(index)
            w.enter(5, "bottom")
            boss = w.enemies[0]
            for phase in (1, 2, 3):
                if phase > 1:
                    shot = Bullet(boss.rect.center, Vector2())
                    shot.damage = boss.hp - boss.max_hp * (4 - phase) // 3
                    w.shots.append(shot)
                    w.resolve_shots()
                self.assertEqual(boss.phase, phase)
                w.player.guard = 1000
                fired = False
                for _ in range(150):
                    w.step(*IDLE)
                    fired |= bool(w.hostile)
                    self.assertTrue(w.bounds.contains(boss.rect))
                    self.assertFalse(any(boss.rect.colliderect(b.rect) for b in w.cover))
                self.assertTrue(fired, CHAPTERS[index].boss)
            w.drops.append((w.player.rect.center, 1))
            self.assertIn(finish_room(w), ("chapter", "win"))
            self.assertFalse(w.drops or w.hostile)

    def test_full_inventory(self):
        p = self.w.player
        for key in ITEMS:
            if key not in SUPPLIES:
                p.equip(key)
        p.money = 5000
        for _ in range(12):
            choices = offer(p.items)
            self.assertEqual(len(set(choices)), 3)
            shop = Market(p)
            self.assertTrue(shop.refresh())
            self.assertTrue(shop.buy(1))
            self.assertTrue(shop.buy(2))
            secret = Secret(p, "study")
            self.assertIn(secret.item, SUPPLIES)
        self.assertEqual(len(p.items), 12)

    def test_armor_and_guard(self):
        p = self.w.player
        p.protection = 0
        p.equip("armor")
        p.equip("guard")
        p.hit()
        self.assertEqual(p.armor, 1)
        p.guard = 0
        p.hit()
        self.assertEqual(p.armor, 0)
        self.assertEqual(p.lives, p.max_lives)


class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.app = App()
        cls.app.transitions = False

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def test_all_chapters(self):
        w = World()
        with patch.object(self.app, "menu", return_value="continue"):
            for chapter in range(7):
                w.begin_chapter(chapter)
                self.app.introduction(w)
                for room in range(1, 6):
                    w.enter(room, "bottom")
                    self.app.view.draw(w)
                    self.app.present()

    def test_select_chapter(self):
        for i in range(7):
            click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(160, 150 + 78*i))
            with patch("pygame.event.get", return_value=[click]):
                self.assertEqual(self.app.choose_chapter(), i)

    def test_retry_restores_chapter_snapshot(self):
        self.app.campaign_start = 3
        sim = Simulation()

        def run(*args):
            if sim.world.player.money == 0:
                sim.world.player.money = 300
                sim.world.enter(4)
                return "dead"
            self.fail("Деньги не восстановлены")

        with patch("game.app.Simulation", return_value=sim), \
             patch.object(self.app, "introduction", return_value="continue"), \
             patch.object(self.app, "menu", return_value="retry"), \
             patch("pygame.event.get", side_effect=[[], [pygame.event.Event(pygame.QUIT)]]), \
             patch.object(sim, "advance", side_effect=run):
            self.assertEqual(self.app.play(), "quit")
        self.assertEqual((sim.world.chapter, sim.world.room), (3, 1))
        self.assertEqual(sim.world.player.money, 0)
        self.assertIn("notes", sim.world.player.items)
