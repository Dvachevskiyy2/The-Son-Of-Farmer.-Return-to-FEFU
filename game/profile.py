"""Локальный профиль, статистика и контрольные точки забегов."""

from copy import deepcopy
import json
import os
from pathlib import Path
import tempfile
from zlib import crc32

import pygame

from .actors import (
    Bee, Boss, Bullet, Chicken, Cow, Goat, Hive, Kit, Pig, Player, Rabbit, Ram, Rooster,
)
from .campaign import RouteBoss, Scout
from .config import HZ
from .market import Market, Secret
from .world import Block, World


# Идентификатор, название, условие, счётчик и цель.
BADGES = (
    ("first", "Первый зачёт", "Зачистить комнату", "rooms", 1),
    ("farm", "Пап, я поступил!", "Победить батю", "father", 1),
    ("bridge", "На остров!", "Одолеть гигантскую чайку", "gull", 1),
    ("exam", "Хвостов нет", "Закрыть сессию", "exam", 1),
    ("graduate", "Выпускник", "Пройти кампанию с первой главы", "full", 1),
    ("gold", "Красный диплом", "Пройти всю кампанию без урона", "perfect", 1),
    ("fast", "Дедлайн", "Пройти главу за 3 минуты или быстрее", "speed", 1),
    ("budget", "Бюджетник", "Завершить забег без расходов в лавке", "budget", 1),
    ("hens", "Птицефабрика", "Победить 100 куриц", "hens", 100),
    ("money", "Вот это стипендия", "Заработать 10 000 рублей", "earned", 10000),
    ("shop", "Любимый внук", "Купить 10 товаров у бабушки", "bought", 10),
    ("loot", "Ключ от погреба", "Открыть сундук в тайнике", "chests", 1),
    ("dash", "Бегом на пару", "Выполнить 50 рывков", "dashes", 50),
    ("pulse", "Антистресс", "Использовать импульс 20 раз", "pulses", 20),
    ("early", "Отчислен", "Погибнуть в первой комнате фермы", "early", 1),
    ("break", "Академический отпуск", "Погибнуть 10 раз", "deaths", 10),
)


def duration(ticks):
    hours, seconds = divmod(ticks // HZ, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def save_folder():
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        root = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return root / "SonOfFarmer"


class Run:
    def __init__(self, world, start):
        self.world = world
        self.start = start
        self.stage = "combat"
        self.checkpoint = deepcopy(world) if world.campaign else None
        self.choices = None
        self.shop = None
        self.ticks = self.chapter_ticks = self.damage = self.spent = 0

    @property
    def slot(self):
        return "campaign" if self.world.campaign else "farm"

    def retry(self):
        self.world = deepcopy(self.checkpoint)
        self.stage = "combat"
        self.chapter_ticks = 0
        self.shop = self.choices = None


# В JSON разрешены только известные игровые типы. Ссылки нужны, например,
# чтобы магазин и тайник работали с тем же экземпляром игрока после загрузки.
TYPES = {cls.__name__: cls for cls in (
    Run, World, Block, Player, Bullet, Chicken, Cow, Goat, Hive, Kit, Pig, Rabbit,
    Ram, Rooster, Bee, Boss, Scout, RouteBoss, Market, Secret,
)}


def pack(root):
    objects = []
    indexes = {}

    def encode(v):
        if isinstance(v, pygame.Vector2):
            return {"xy": list(v)}
        if isinstance(v, pygame.Rect):
            return {"rect": list(v)}
        if isinstance(v, (tuple, set)):
            return {type(v).__name__: [encode(x) for x in v]}
        if isinstance(v, dict):
            return {"pairs": [[key, encode(item)] for key, item in v.items()]}
        if isinstance(v, list) or type(v) in TYPES.values():
            if id(v) not in indexes:
                indexes[id(v)] = len(objects)
                fields = {}
                objects.append([type(v).__name__, fields])
                if isinstance(v, list):
                    fields["values"] = [encode(item) for item in v]
                else:
                    fields.update({key: encode(value) for key, value in vars(v).items()})
            return {"ref": indexes[id(v)]}
        return v

    return {"root": encode(root), "objects": objects}


def unpack(data):
    entries = data["objects"]
    objects = [[] if name == "list" else object.__new__(TYPES[name]) for name, _ in entries]

    def decode(v):
        if not isinstance(v, dict):
            return v
        if "ref" in v:
            return objects[v["ref"]]
        if "pairs" in v:
            return {k: decode(x) for k, x in v["pairs"]}
        if "rect" in v:
            return pygame.Rect(v["rect"])
        if "xy" in v:
            return pygame.Vector2(v["xy"])
        if "tuple" in v:
            return tuple(map(decode, v["tuple"]))
        return set(map(decode, v["set"]))

    for obj, (name, fields) in zip(objects, entries):
        if name == "list":
            obj.extend(map(decode, fields["values"]))
        else:
            vars(obj).update({key: decode(v) for key, v in fields.items()})
    return decode(data["root"])


def atomic_write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        except OSError:
            handle.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


class Profile:
    def __init__(self, folder=None):
        self.path = Path(folder) / "profile.json" if folder else None
        self.slots = {}
        self.stats = {}
        self.records = {}
        self.settings = {}
        self.unlocked = set()
        self.notices = []
        self.warning = ""
        self.good = None
        if self.path:
            self.load()

    def load(self):
        for path in (self.path, self.path.with_suffix(".bak")):
            try:
                raw = path.read_bytes()
                envelope = json.loads(raw)
                payload = envelope["payload"]
                if envelope["version"] != 1 or crc32(payload.encode()) != envelope["check"]:
                    raise ValueError("Повреждён профиль")
                data = json.loads(payload)
                slots = unpack(data["slots"])
                for key, run in slots.items():
                    if run.slot != key or not 1 <= run.world.room <= 5:
                        raise ValueError("Некорректный слот")
                stats, records, settings = data["stats"], data["records"], data["settings"]
                self.unlocked = set(data["unlocked"])
                self.stats, self.records, self.settings, self.slots = stats, records, settings, slots
                self.good = raw
                if path != self.path:
                    self.warning = "Загружена резервная копия"
                return
            except FileNotFoundError:
                continue
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError,
                    RecursionError, OverflowError, pygame.error):
                self.warning = "Не удалось прочитать профиль"

    def save(self):
        if not self.path:
            return True
        payload = json.dumps({
            "stats": self.stats, "records": self.records, "settings": self.settings,
            "slots": pack(self.slots), "unlocked": sorted(self.unlocked),
        }, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        raw = json.dumps({"version": 1, "check": crc32(payload.encode()), "payload": payload},
                         ensure_ascii=False).encode()
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.good and self.good != raw:
                atomic_write(self.path.with_suffix(".bak"), self.good)
            if raw != self.good or self.warning:
                atomic_write(self.path, raw)
            self.good = raw
            self.warning = ""
            return True
        except OSError:
            self.warning = "Ошибка записи прогресса"
            return False

    def add(self, key, amount=1):
        self.stats[key] = self.stats.get(key, 0) + amount

    def unlock(self):
        for key, name, _, field, target in BADGES:
            if key not in self.unlocked and self.stats.get(field, 0) >= target:
                self.unlocked.add(key)
                self.notices.append(name)

    def best(self, key, ticks):
        if ticks > 0:
            self.records[key] = min(ticks, self.records.get(key, ticks))

    def account(self, run, result):
        w = run.world
        events = w.events
        if not events and not result:
            return
        check = result or any(key != "ticks" for key in events)
        ticks = events.get("ticks", 0)
        run.ticks += ticks
        run.chapter_ticks += ticks
        run.damage += events.get("damage", 0)
        for key, value in events.items():
            self.add(key, value)
        events.clear()
        if result == "dead":
            self.add("deaths")
            if w.chapter == 0 and w.room == 1:
                self.add("early")
            if w.campaign:
                run.retry()
            else:
                self.slots.pop(run.slot, None)
        if result in ("chapter", "win"):
            completed = w.chapter - int(result == "chapter")
            self.best(str(completed), run.chapter_ticks)
            if 0 < run.chapter_ticks <= 180 * HZ:
                self.add("speed")
            self.add("chapters")
            run.chapter_ticks = 0
            if result == "chapter":
                run.checkpoint = deepcopy(w)
            else:
                self.slots.pop(run.slot, None)
                self.add("wins")
                if not run.spent:
                    self.add("budget")
                if not w.campaign:
                    self.best("farm", run.ticks)
                elif run.start == 0:
                    self.add("full")
                    self.best("campaign", run.ticks)
                    if not run.damage and run.world.player.lives > 0:
                        self.add("perfect")
        if check:
            self.unlock()
