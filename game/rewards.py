"""Предметы одного забега. Вес задаётся для каждого предмета отдельно."""

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Item:
    name: str
    description: str
    tier: int
    symbol: str


TIERS = (
    ("Обычный", (169, 209, 166), 6),
    ("Редкий", (97, 199, 255), 4),
    ("Эпический", (216, 152, 255), 2),
    ("Легендарный", (255, 195, 79), 1),
)

ITEMS = {
    "coffee": Item("Энергетик", "Скорость бега +30%", 0, "»"),
    "calculator": Item("Калькулятор", "Стрельба в 1,5 раза чаще", 0, "÷"),
    "shoes": Item("Кеды", "Рывок каждую секунду", 0, ">>"),
    "bag": Item("Рюкзак", "+1 к запасу жизней и лечение на 1", 0, "+"),
    "notes": Item("Конспект отличника", "+1 к урону каждой формулы", 1, "A+"),
    "integral": Item("Интеграл", "Формулы пробивают врагов", 1, "∫"),
    "battery": Item("Пауэрбанк", "Перезарядка импульса вдвое быстрее", 1, "±"),
    "crit": Item("Дискриминант", "Каждый третий залп бьёт вдвое сильнее", 1, "D"),
    "phone": Item("Шпаргалка", "Две формулы за выстрел", 2, "×2"),
    "laptop": Item("Ноутбук", "Формулы наводятся на ближайшую цель", 2, "@"),
    "id": Item("Студенческий", "Один раз спасает от смерти", 3, "♥"),
    "infinity": Item("Бесконечность", "После рывка 0,5 с быстрой стрельбы", 3, "∞"),
}


SUPPLIES = {
    "armor": Item("Каска", "Поглотит один удар", 1, "Щ"),
    "power": Item("Шоколадка", "+1 к урону на 20 секунд боя", 1, "+"),
    "rush": Item("Крепкий чай", "Быстрая стрельба на 10 секунд", 2, "»"),
    "guard": Item("Талисман", "+8 секунд защиты", 1, "З"),
}
ITEMS.update(SUPPLIES)


def available(owned):
    pool = [key for key in ITEMS if key not in owned and key not in SUPPLIES]
    return pool if len(pool) >= 3 else pool + list(SUPPLIES)


def offer(owned):
    pool = available(owned)
    result = []
    for _ in range(3):
        weights = [TIERS[ITEMS[key].tier][2] for key in pool]
        key = random.choices(pool, weights)[0]
        pool.remove(key)
        result.append(key)
    return result

def room_offer(world):
    choices = offer(world.player.items)
    # Выбор происходит уже после загрузки следующей комнаты.
    if world.chapter == 0 and world.room == 2:
        offensive = ("notes", "calculator", "phone", "crit")
        if not any(key in choices or key in world.player.items for key in offensive):
            choices[-1] = random.choice(("notes", "calculator"))
    return choices
