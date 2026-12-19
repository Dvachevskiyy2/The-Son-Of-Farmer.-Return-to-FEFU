import random
import unittest

from pygame import Vector2

from game.actors import Bee, Bullet, Hive, Kit, Rabbit, Ram, Rooster
from game.config import HZ
from game.world import World, doorway

IDLE = (Vector2(), Vector2())


def place(actor, center):
    actor.rect.center = center
    actor.pos.update(center)


def shoot(world, target, damage):
    bullet = Bullet(target.rect.center, Vector2())
    bullet.damage = damage
    world.shots.append(bullet)
    world.resolve_shots()


class FarmTests(unittest.TestCase):
    def setUp(self):
        random.seed(75)
        self.world = World()
        self.world.enemies.clear()

    def test_spawn_and_routes(self):
        w = self.world
        for room in range(1, 6):
            for side in ("left", "right", "top", "bottom"):
                for _ in range(20):
                    w.enter(room, side)
                    for block in w.cover:
                        self.assertFalse(block.rect.colliderect(w.player.rect))
                        for actor in w.enemies:
                            self.assertFalse(block.rect.colliderect(actor.rect))
                w.player.cover = w.cover
                place(w.player, w.bounds.center)
                aim = Vector2(doorway(w.bounds, side).center) - w.player.pos
                for _ in range(80):
                    w.player.move(aim.normalize() * 5, w.bounds)
                self.assertTrue(w.player.rect.colliderect(doorway(w.bounds, side)))

    def test_dash_stops_and_both_sides_damage_cover(self):
        w = self.world
        block = w.cover[0]
        place(w.player, (block.rect.left - 37, block.rect.centery))
        w.dash = True
        for _ in range(12):
            w.step(Vector2(1, 0), Vector2())
        self.assertEqual(w.player.rect.right, block.rect.left)
        w.shots.append(Bullet(block.rect.center, Vector2()))
        w.hostile.append(Bullet(block.rect.center, Vector2(), True))
        w.step(*IDLE)
        self.assertEqual(block.hp, 1)
        self.assertFalse(w.shots or w.hostile)
        w.shots.append(Bullet(block.rect.center, Vector2()))
        w.step(*IDLE)
        self.assertNotIn(block, w.cover)

    def test_rabbit_only_splits_once(self):
        rabbit = Rabbit((300, 400))
        self.world.enemies.append(rabbit)
        shoot(self.world, rabbit, 2)
        kits = self.world.enemies[:]
        self.assertEqual(len(kits), 2)
        for kit in kits:
            self.assertIsInstance(kit, Kit)
            shoot(self.world, kit, 1)
        self.assertFalse(self.world.enemies)

    def test_hive_stops_at_three_bees(self):
        hive = Hive((300, 400))
        self.world.enemies.append(hive)
        for _ in range(15 * HZ):
            self.world.update_enemies()
        self.assertEqual(sum(isinstance(e, Bee) for e in self.world.enemies), 3)
        shoot(self.world, hive, 3)
        self.world.enemies.clear()
        for _ in range(4 * HZ):
            self.world.update_enemies()
        self.assertFalse(self.world.enemies)

    def test_rooster_locks_then_charges_twice(self):
        rooster = Rooster((200, 400))
        self.world.enemies = [rooster]
        rooster.dash_timer = rooster.windup
        self.world.step(*IDLE)
        self.assertEqual(rooster.locked, Vector2(1, 0))
        place(self.world.player, (400, 650))
        for _ in range(rooster.windup - 1 + rooster.dash_duration):
            self.world.step(*IDLE)
        self.assertEqual(rooster.rect.center, (368, 400))
        for _ in range(rooster.windup + 1):
            self.world.step(*IDLE)
        self.assertGreater(rooster.rect.centery, 400)

    def test_ram_breaks_crate(self):
        w = self.world
        block = w.cover[0]
        ram = Ram((130, block.rect.centery))
        place(w.player, (500, block.rect.centery))
        ram.dash_timer = 1
        w.enemies = [ram]
        for _ in range(8):
            w.step(*IDLE)
        self.assertNotIn(block, w.cover)


class FatherTests(unittest.TestCase):
    def setUp(self):
        self.world = World()
        self.world.enter(5, "bottom")
        self.boss = self.world.enemies[0]

    def test_phase_thresholds_and_attacks(self):
        w, boss = self.world, self.boss
        boss.shot_timer = 1
        w.step(*IDLE)
        self.assertEqual(w.hostile[0].kind, "potato")
        shoot(w, boss, 13)
        self.assertEqual(boss.phase, 1)
        shoot(w, boss, 1)
        self.assertEqual(boss.phase, 2)
        self.assertFalse(w.hostile)
        for _ in range(HZ):
            w.step(*IDLE)
        self.assertEqual(len(w.enemies), 2)
        self.assertEqual([s.kind for s in w.hostile], ["fork"] * 3)
        self.assertEqual(len(w.drops), 1)
        shoot(w, boss, 17)
        self.assertEqual(boss.phase, 2)
        shoot(w, boss, 1)
        self.assertEqual(boss.phase, 3)
        self.assertFalse(w.drops or w.hostile)
        boss.wave_timer = 1
        w.step(*IDLE)
        self.assertEqual(len(w.hostile), 12)
        shoot(w, boss, 13)
        w.step(*IDLE)
        self.assertFalse(w.hostile or w.enemies or w.drops)
        self.assertEqual(w.exit_side, "top")

    def test_hay_can_be_dodged(self):
        w = self.world
        w.player.protection = 0
        w.drops = [(w.player.rect.center, HZ)]
        for _ in range(HZ):
            w.step(Vector2(1, 0), Vector2())
        self.assertEqual(w.player.lives, 3)
        w.drops = [(w.player.rect.center, 1)]
        w.step(*IDLE)
        self.assertEqual(w.player.lives, 2)

    def test_tractor_crushes_cover(self):
        w, boss = self.world, self.boss
        shoot(w, boss, 32)
        block = w.cover[0]
        place(boss, (125, block.rect.centery))
        place(w.player, (600, block.rect.centery))
        boss.dash_timer = boss.windup
        for _ in range(boss.windup + 10):
            w.step(*IDLE)
        self.assertNotIn(block, w.cover)
        self.assertTrue(w.bounds.contains(boss.rect))
