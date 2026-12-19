"""Экономика забега и необязательные комнаты с наградами."""

import random

import pygame
from pygame import Vector2

from .actors import direction
from .rewards import ITEMS, SUPPLIES, available, offer

SHOP_ROOMS = (2, 4)
PRICES = (42, 56, 70, 90)
REROLL = 10
PIE = 20


class Market:
    def __init__(self, player):
        self.player = player
        self.goods = ["pie", *offer(player.items)[:2]]
        self.sale = random.choice((1, 2))
        self.sold = set()
        self.refreshed = False
        self.message = "Заходи, внучок! Одну вещицу отдам со скидкой."

    def price(self, slot):
        if slot == 0:
            return PIE
        price = PRICES[ITEMS[self.goods[slot]].tier]
        return price - 12 if slot == self.sale else price

    def buy(self, slot):
        price = self.price(slot)
        key = self.goods[slot]
        if slot in self.sold or key in self.player.items:
            self.message = "Уже забрал, внучок!"
        elif slot == 0 and self.player.lives == self.player.max_lives:
            self.message = "Ты и так здоров! Побереги денежки."
        elif self.player.money < price:
            self.message = f"Не хватает {price - self.player.money} руб."
        else:
            if slot == 0:
                self.player.lives += 1
                self.message = "Кушай, пока горячий!"
            else:
                self.player.equip(key)
                self.message = f"Теперь у тебя есть «{ITEMS[key].name}»."
            self.player.money -= price
            self.sold.add(slot)
            return True
        return False

    def refresh(self):
        slots = [i for i in (1, 2) if i not in self.sold]
        if self.refreshed or not slots:
            self.message = "На сегодня это всё."
        elif self.player.money < REROLL:
            self.message = "Не хватает на доставку."
        else:
            pool = [k for k in ITEMS if k not in self.player.items and k not in self.goods]
            regular = [key for key in pool if key not in SUPPLIES]
            if len(regular) >= len(slots):
                pool = regular
            for i, key in zip(slots, random.sample(pool, len(slots))):
                self.goods[i] = key
            self.player.money -= REROLL
            self.refreshed = True
            self.message = "Вот, ещё кое-что нашлось!"
            return True
        return False


class Secret:
    """Отдельная позиция в тайнике сохраняет расстановку на основном поле."""

    chests = (Vector2(244, 330), Vector2(556, 330))
    exit = Vector2(400, 628)
    bounds = pygame.Rect(118, 206, 564, 468)

    def __init__(self, player, kind):
        self.player = player
        self.kind = kind
        self.item = random.choice(available(player.items))
        self.pos = Vector2(400, 523)
        self.left = False
        self.claimed = None
        self.message = "Выбери один из двух сундуков"
        self.labels = ("40 руб.", "Полное лечение" if kind == "cellar" else ITEMS[self.item].name)

    def move(self, movement, ms):
        if movement.x:
            self.left = movement.x < 0
        self.pos += direction(movement) * min(ms, 100) * 0.32
        self.pos.x = max(self.bounds.left, min(self.pos.x, self.bounds.right))
        self.pos.y = max(self.bounds.top, min(self.pos.y, self.bounds.bottom))

    def nearby(self):
        if self.pos.distance_to(self.exit) <= 68:
            return "exit"
        for index, chest in enumerate(self.chests):
            if self.pos.distance_to(chest) <= 93:
                return index
        return None

    def interact(self):
        choice = self.nearby()
        if choice == "exit":
            return "exit"
        if choice is None or self.claimed is not None:
            return None
        if choice == 0:
            self.player.money += 40
        elif self.kind == "cellar":
            if self.player.lives == self.player.max_lives:
                self.message = "Здоровье полное. Загляни в другой сундук!"
                return None
            self.player.lives = self.player.max_lives
        else:
            self.player.equip(self.item)
        self.claimed = choice
        self.message = "Получено · " + self.labels[choice]
        return "reward"
