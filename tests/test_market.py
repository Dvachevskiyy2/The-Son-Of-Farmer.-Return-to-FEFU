import os
import random
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.actors import Bee, Bullet, Chicken, Player
from game.app import App, Simulation
from game.market import Market, PIE, REROLL, SHOP_ROOMS, Secret
from game.rewards import offer
from game.world import World


class MoneyTests(unittest.TestCase):
    def setUp(self):
        random.seed(95)
        self.w = World()

    def test_collection_and_exit_on_last_kill(self):
        w = self.w
        w.enemies = [Chicken((200, 400)), Chicken((600, 400))]
        for enemy in w.enemies[:]:
            w.shots.append(Bullet(enemy.rect.center, Vector2()))
            w.resolve_shots()
            w.update_coins()
            if w.enemies:
                self.assertEqual(len(w.coins), 1)
                self.assertEqual(w.player.money, 0)
        self.assertEqual(w.player.money, 14)
        self.assertFalse(w.coins)
        w.enter(2, "left")
        self.assertEqual(w.player.money, 14)
        self.assertEqual(World().player.money, 0)

    def test_magnet_only_pays_once(self):
        w = self.w
        w.coins.append((w.player.pos + (105, 0), 11))
        for _ in range(20):
            w.update_coins()
        self.assertEqual(w.player.money, 11)
        self.assertFalse(w.coins)

    def test_no_infinite_bee_income(self):
        w = self.w
        w.enemies = [Bee((300, 400))]
        w.shots.append(Bullet((300, 400), Vector2()))
        w.resolve_shots()
        w.update_coins()
        self.assertFalse(w.coins)
        self.assertEqual(w.player.money, 0)

    def test_shop_limits(self):
        p = self.w.player
        m = Market(p)
        self.assertFalse(m.refresh())
        self.assertFalse(m.buy(1))
        p.money = 200
        self.assertFalse(m.buy(0))
        self.assertEqual(p.money, 200)
        p.lives -= 1
        self.assertTrue(m.buy(0))
        self.assertEqual(p.lives, p.max_lives)
        price = m.price(m.sale)
        self.assertTrue(m.buy(m.sale))
        self.assertFalse(m.buy(m.sale))
        old = m.goods[:]
        self.assertTrue(m.refresh())
        self.assertFalse(m.refresh())
        self.assertEqual(p.money, 200 - PIE - price - REROLL)
        self.assertEqual(m.goods[m.sale], old[m.sale])
        self.assertNotIn(m.goods[3 - m.sale], old)

    def test_maximum_inventory_across_run(self):
        for seed in range(50):
            random.seed(seed)
            player = Player()
            player.money = 999
            for room in range(1, 5):
                if room == 3:
                    secret = Secret(player, "study")
                    secret.pos.update(secret.chests[1])
                    secret.interact()
                player.equip(offer(player.items)[0])
                if room in SHOP_ROOMS:
                    shop = Market(player)
                    self.assertTrue(shop.refresh())
                    self.assertTrue(shop.buy(1))
                    self.assertTrue(shop.buy(2))
            self.assertEqual(len(set(player.items)), 9)

    def test_secret_does_not_reset_room_or_reward(self):
        w = self.w
        self.assertEqual(set(w.secret_rooms.values()), {"cellar", "study"})
        for number in w.secret_rooms:
            w.enter(number, "bottom")
            block = w.hidden
            self.assertIsNone(w.visit_secret())
            block.hp = 0
            w.step(Vector2(), Vector2())
            self.assertIsNone(w.visit_secret())
            w.player.pos.update(w.hatch)
            w.player.rect.center = w.hatch
            self.assertIsNone(w.visit_secret())
            w.enemies.clear()
            w.step(Vector2(), Vector2())
            door = w.door
            amount = w.player.money
            room = w.visit_secret()
            room.pos.update(room.chests[0])
            self.assertEqual(room.interact(), "reward")
            room = w.visit_secret()
            room.pos.update(room.chests[0])
            self.assertIsNone(room.interact())
            self.assertEqual(w.player.money, amount + 40)
            self.assertEqual(w.player.rect.center, w.hatch)
            self.assertIs(w.door, door)
            self.assertEqual(w.room, number)

    def test_healing_chest_and_ladder(self):
        p = self.w.player
        room = Secret(p, "cellar")
        room.pos.update(room.chests[1])
        self.assertIsNone(room.interact())
        self.assertIsNone(room.claimed)
        p.lives = 1
        self.assertEqual(room.interact(), "reward")
        self.assertEqual(p.lives, p.max_lives)
        room.pos.update(room.exit)
        self.assertEqual(room.interact(), "exit")


class MarketScreenTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        self.app = App()
        self.app.transitions = False

    def test_keyboard_purchase_and_return(self):
        p = Player()
        p.money = 100
        events = [[pygame.event.Event(pygame.KEYDOWN, key=k)] for k in (pygame.K_2, pygame.K_RETURN)]
        with patch("pygame.event.get", side_effect=events):
            self.assertTrue(self.app.shop(p))
        self.assertEqual(len(p.items), 1)
        self.assertLess(p.money, 100)

    def test_enter_and_leave_secret(self):
        for kind in ("cellar", "study"):
            room = Secret(Player(), kind)
            room.pos.update(room.chests[0])
            events = [[pygame.event.Event(pygame.KEYDOWN, key=k)] for k in (pygame.K_e, pygame.K_ESCAPE)]
            with patch("pygame.event.get", side_effect=events):
                self.assertTrue(self.app.visit(room))
            self.assertEqual(room.player.money, 40)

    def test_shops_only_after_second_and_fourth_room(self):
        for room in range(1, 5):
            sim = Simulation()
            sim.world.enter(room)
            sim.world.enemies.clear()
            sim.world.open_exit()
            sim.world.player.pos.update(sim.world.door.center)
            sim.world.player.rect.center = sim.world.door.center
            with patch.object(self.app, "clock") as clock, \
                 patch("game.app.Simulation", return_value=sim), \
                 patch.object(self.app, "reward", return_value=True), \
                 patch.object(self.app, "shop", return_value=True) as shop, \
                 patch("pygame.event.get", side_effect=[[], [], [pygame.event.Event(pygame.QUIT)]]):
                clock.tick.return_value = 17
                self.assertEqual(self.app.play(), "quit")
                self.assertEqual(shop.call_count, int(room in (2, 4)))
