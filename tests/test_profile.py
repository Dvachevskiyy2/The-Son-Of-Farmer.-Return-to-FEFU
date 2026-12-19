import os
import random
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame
from pygame import Vector2

from game.actors import Bullet
from game.app import App
from game.market import Market, Secret
from game.profile import BADGES, Profile, Run, duration
from game.records import achievements, chapter_records, statistics
from game.world import World


class ProfileTests(unittest.TestCase):
    def setUp(self):
        random.seed(9)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.p = Profile(self.folder)
        w = World()
        w.begin_chapter(0)
        self.run = Run(w, 0)
        self.p.slots["campaign"] = self.run

    def test_round_trip_all_arenas(self):
        self.p.slots["farm"] = Run(World(), None)
        for chapter in range(7):
            w = self.run.world
            w.begin_chapter(chapter)
            for room in range(1, 6):
                w.enter(room, "bottom")
                for _ in range(80):
                    self.p.account(self.run, w.step(Vector2(), Vector2(0, -1)))
                self.assertTrue(self.p.save())
                loaded = Profile(self.folder)
                self.assertFalse(loaded.warning)
                self.assertIn("farm", loaded.slots)
                restored = loaded.slots["campaign"].world
                self.assertIs(restored.player.cover, restored.cover)
                self.assertEqual(restored.player.rect, w.player.rect)
                self.assertEqual(restored.room, room)
                self.assertEqual(restored.chapter, chapter)
                self.assertEqual(restored.ticks, w.ticks)
                self.assertEqual(len(restored.hostile), len(w.hostile))
                restored.step(Vector2(), Vector2())

    def test_graph_identity_and_retry(self):
        w = self.run.world
        w.enter(min(w.secret_rooms))
        shot = Bullet((400, 400), Vector2(1, 0))
        shot.hits.add(w.enemies[0])
        w.shots.append(shot)
        w.player.money = 77
        self.p.save()
        p = Profile(self.folder)
        run = p.slots["campaign"]
        self.assertIn(run.world.hidden, run.world.cover)
        self.assertIn(run.world.enemies[0], run.world.shots[0].hits)
        p.account(run, "dead")
        self.assertEqual(p.stats["deaths"], 1)
        self.assertEqual(run.world.player.money, 0)
        self.assertEqual(run.world.room, 1)
        self.assertIsNot(run.checkpoint.player, run.world.player)

    def test_backup_recovers_invalid_json_and_checksum(self):
        self.p.add("runs")
        self.p.save()
        self.p.add("runs")
        self.p.save()
        original = self.p.path.read_bytes()
        for content in [b"broken", original.replace(b"campaign", b"campaiGn")]:
            self.p.path.write_bytes(content)
            recovered = Profile(self.folder)
            self.assertTrue(recovered.warning)
            self.assertEqual(recovered.stats["runs"], 1)
            self.assertTrue(recovered.save())
            self.assertFalse(Profile(self.folder).warning)

    def test_failed_write_preserves_previous_save(self):
        self.p.save()
        old = self.p.path.read_bytes()
        self.p.add("kills")
        with patch("game.profile.os.replace", side_effect=PermissionError()):
            self.assertFalse(self.p.save())
        self.assertTrue(self.p.warning)
        self.assertEqual(self.p.path.read_bytes(), old)

    def test_kills_and_rewards_counted_once(self):
        w = self.run.world
        w.enemies = w.enemies[:1]
        w.shots.append(Bullet(w.enemies[0].rect.center, Vector2()))
        w.resolve_shots()
        w.step(Vector2(), Vector2())
        self.p.account(self.run, None)
        self.p.account(self.run, None)
        for key in ("kills", "hens", "hits", "rooms", "ticks"):
            self.assertEqual(self.p.stats[key], 1)
        self.assertEqual(self.p.stats["earned"], 7)
        self.assertIn("first", self.p.unlocked)
        self.p.save()
        loaded = Profile(self.folder)
        loaded.unlock()
        self.assertFalse(loaded.notices)
        self.assertEqual(loaded.unlocked, self.p.unlocked)

    def test_fast_start_not_full_campaign(self):
        self.run.start = 6
        self.run.world.begin_chapter(6)
        self.run.world.events["ticks"] = 120
        self.p.account(self.run, "win")
        self.assertEqual(self.p.records["6"], 120)
        self.assertNotIn("campaign", self.p.records)
        self.assertNotIn("campaign", self.p.slots)
        self.assertNotIn("graduate", self.p.unlocked)

    def test_full_campaign_and_best_times(self):
        self.run.world.begin_chapter(6)
        self.run.world.events["ticks"] = 180 * 60
        self.p.account(self.run, "win")
        self.assertTrue({"graduate", "gold", "budget", "fast"} <= self.p.unlocked)
        self.p.best("campaign", 20000)
        self.assertEqual(duration(self.p.records["campaign"]), "00:03:00")
        self.assertNotIn("campaign", self.p.slots)

    def test_no_gold_after_damage_and_no_budget_after_purchase(self):
        self.run.world.begin_chapter(6)
        self.run.world.events.update(damage=1, ticks=181*60)
        self.run.spent = 10
        self.p.account(self.run, "win")
        self.assertIn("graduate", self.p.unlocked)
        self.assertFalse({"gold", "budget", "fast"} & self.p.unlocked)

    def test_farm_death_keeps_campaign(self):
        farm = Run(World(), None)
        self.p.slots["farm"] = farm
        self.p.account(farm, "dead")
        self.assertIn("campaign", self.p.slots)
        self.assertNotIn("farm", self.p.slots)
        self.assertIn("early", self.p.unlocked)


class ResumeTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.app = App(self.folder)
        self.app.transitions = False
        self.run = Run(World(), None)
        self.run.world.player.money = 200
        self.app.profile.slots["farm"] = self.run

    def replay(self, app, events):
        app.resume_run = app.profile.slots["farm"]
        keys = [[pygame.event.Event(pygame.KEYDOWN, key=k)] for k in events]
        keys.append([pygame.event.Event(pygame.QUIT)])
        with patch("pygame.event.get", side_effect=keys):
            self.assertEqual(app.play(), "quit")
        return App(self.folder)

    def test_exit_in_shop_and_resume(self):
        self.run.stage = "shop"
        self.run.shop = Market(self.run.world.player)
        cost = self.run.shop.price(1)
        after = self.replay(self.app, [pygame.K_2])
        run = after.profile.slots["farm"]
        self.assertIs(run.shop.player, run.world.player)
        self.assertEqual(run.shop.sold, {1})
        self.assertFalse(after.transitions)
        again = self.replay(after, [pygame.K_2])
        self.assertEqual(again.profile.slots["farm"].world.player.money, 200-cost)
        self.assertEqual(again.profile.stats["bought"], 1)
        self.assertEqual(again.profile.stats["spent"], cost)

    def test_exit_on_reward_and_resume(self):
        self.run.world.enter(2, "left")
        self.run.stage = "reward"
        self.run.choices = ["notes", "phone", "coffee"]
        after = self.replay(self.app, [])
        self.assertEqual(after.profile.slots["farm"].choices, self.run.choices)
        again = self.replay(after, [pygame.K_2])
        run = again.profile.slots["farm"]
        self.assertEqual(run.world.player.items, ["phone"])
        self.assertEqual(run.stage, "combat")
        self.assertIsNone(run.choices)

    def test_secret_does_not_pay_twice(self):
        self.run.stage = "secret"
        secret = self.run.world.secret = Secret(self.run.world.player, "cellar")
        secret.pos.update(secret.chests[0])
        after = self.replay(self.app, [pygame.K_e])
        again = self.replay(after, [pygame.K_e])
        self.assertEqual(again.profile.stats["chests"], 1)
        self.assertEqual(again.profile.slots["farm"].world.player.money, 240)

    def test_manual_save_and_pause(self):
        self.app.profile.slots.clear()
        events = [[pygame.event.Event(pygame.KEYDOWN, key=k)] for k in
                  (pygame.K_F5, pygame.K_ESCAPE)]
        with patch("pygame.event.get", side_effect=events), patch.object(self.app, "menu", return_value="menu"):
            self.assertEqual(self.app.play(), "menu")
        loaded = Profile(self.folder)
        self.assertIn("farm", loaded.slots)
        self.assertEqual(loaded.stats["runs"], 1)

    def test_book(self):
        for _, _, _, key, goal in BADGES:
            self.app.profile.add(key, goal)
        self.app.profile.unlock()
        self.assertEqual(len(self.app.profile.unlocked), 16)
        statistics(self.app)
        chapter_records(self.app)
        for page in range(1, 5):
            achievements(self.app, page)
