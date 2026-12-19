"""Лавка, тайники и монеты."""

import math
import random

import pygame

from .market import REROLL
from .rewards import ITEMS, TIERS

GOLD = "#ffcf63"
CREAM = "#fff1ce"
DARK = "#281923"
MINT = "#9ce3b0"
WOOD = "#5f3428"

GRANNY = """
...........######...........
.........##rrrrrr##.........
........#rrrprrrprr#........
.......#rrprrrrrrrrr#.......
......#rrr#######rrpr#......
.....#rr##wwwccww##rrr#.....
.....#r#wwwccwwwwcw#rr#.....
....#rr#ccwuuuuuwcc#rrr#....
....#pr#wuuuuuuuuuw#rpr#....
....#rr#uubbuuuubbuu#rr#....
....#rru####uuuu####urr#....
....#rr#vwwv####vwwv#rr#....
....#rr#vu#v#uu#v#uv#pr#....
....#pru####uppu####urr#....
....#rruppuuuooouuuppur#....
....#rrhuuuuuuuuuuuuuhrr#...
...#rrr#huuu#uu#uuuuh#rr#...
...#rprr#huuu##uuuuh#rpr#...
...#rrrrr##hhuuhhh##rrrr#...
....###rrrd#######drr###....
.....#t##rrrddrrdrr##tt#....
....#tttw##rr##rr##wtttt#...
...#ttatww#rrddrr#wwtattt#..
...#ttatwww##rr##wwwtattt#..
..#ttttcwwww#rr#wwwwctttt#..
..#atttcwwwww##wwwwwcttta#..
..#ttttcwwwwwwwwwwwwctttt#..
...#uuu#wwwwwwwwwwww#uuu#...
...#huuu#cccccccccc#uuuh#...
....####............####....
"""
COLORS = dict(zip("#rpwcuohbvtad", (
    "#301b27", "#ca3944", "#fc8577", "#fff4d8", "#c5b7ad", "#ffcb91",
    "#d68152", "#d59566", "#82432f", "#9cdde1", "#246369", "#478981", "#932637",
)))


def granny():
    rows = GRANNY.strip().splitlines()
    art = pygame.Surface((max(map(len, rows)), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, code in enumerate(row):
            if code != ".":
                art.set_at((x, y), COLORS[code])
    return pygame.transform.scale(art, (196, 210))


def coin(screen, pos, radius=12):
    x, y = map(int, pos)
    for offset, size, color in [(2, radius+1, DARK), (1, radius, "#b2611e"),
                                (-1, radius-1, GOLD), (-1, radius-4, "#e69021")]:
        pygame.draw.circle(screen, color, (x, y + offset), size)
    pygame.draw.line(screen, CREAM, (x, y-5), (x, y+3), 3)


def panel(screen, box, fill, edge, width=3):
    pygame.draw.rect(screen, fill, box, border_radius=8)
    pygame.draw.rect(screen, edge, box, width, border_radius=8)


def background(kind):
    screen = pygame.Surface((800, 800))
    rng = random.Random(12)
    study = kind == "study"
    for y in range(0, 800, 32):
        for x in range(-96 if y % 64 else 0, 800, 192):
            shade = rng.choice(("#344052", "#303949", "#393f50") if study else
                               ("#663925", "#613223", "#713f2c"))
            pygame.draw.rect(screen, shade, (x, y, 192, 32))
            pygame.draw.rect(screen, DARK, (x, y, 192, 32), 2)
            for _ in range(4):
                a, b = x + rng.randrange(120), y + rng.randrange(4, 27)
                pygame.draw.line(screen, "#4e5360" if study else "#834e32", (a, b), (a+44, b), 2)
    if kind == "shop":
        for x in range(0, 800, 50):
            color = "#c74339" if x % 100 == 0 else "#ffe1a0"
            pygame.draw.rect(screen, color, (x, 0, 50, 42))
            pygame.draw.circle(screen, color, (x + 25, 42), 25)
        for x in (24, 736):
            for y in (112, 208):
                panel(screen, (x, y, 40, 54), "#a64329", "#391f1a")
                pygame.draw.rect(screen, "#ffc773", (x+2, y-4, 36, 10))
                pygame.draw.rect(screen, CREAM, (x+5, y+18, 30, 14))
        pygame.draw.rect(screen, "#d39450", (0, 281, 800, 16))
        pygame.draw.rect(screen, "#36202a", (0, 297, 800, 6))
    else:
        color = "#545074" if study else "#aa4a38"
        panel(screen, (84, 166, 632, 540), "#28333d" if study else "#582b26", GOLD)
        panel(screen, (126, 212, 548, 408), color, "#e9ab60", 5)
        for x in range(146, 660, 22):
            for y in (226, 603):
                pygame.draw.polygon(screen, GOLD, [(x-6,y), (x,y-6), (x+6,y), (x,y+6)])
        for x in (12, 724):
            for y in range(186, 680, 82):
                panel(screen, (x, y, 64, 74), "#49282a", "#b57849")
                if study:
                    for n in range(5):
                        height = rng.randrange(30, 55)
                        shade = rng.choice(("#42798e", "#c05343", GOLD, "#799c73"))
                        pygame.draw.rect(screen, shade, (x+7+n*10, y+66-height, 8, height))
                else:
                    for n in range(6):
                        pygame.draw.circle(screen, rng.choice(("#d98a30", "#9eb64a", "#e0553d")),
                                           (x+17+n%3*15, y+25+n//3*18), 10)
        panel(screen, (347, 616, 106, 84), DARK, "#bb8153")
        for i in range(4):
            pygame.draw.rect(screen, "#bf8247", (362, 627 + i*18, 76, 8))
    return screen


class MarketView:
    def __init__(self, view):
        self.view = view
        self.screen = view.screen
        self.granny = granny()
        self.backdrops = {}

    def backdrop(self, kind):
        if kind not in self.backdrops:
            self.backdrops[kind] = background(kind)
        self.screen.blit(self.backdrops[kind], (0, 0))

    def shop(self, market, pointer):
        self.backdrop("shop")
        s, v = self.screen, self.view
        bob = int(3 * math.sin(pygame.time.get_ticks() / 360))
        s.blit(self.granny, (76, 82 + bob))
        panel(s, (274, 89, 447, 176), DARK, "#ca8950")
        v.label("Лавка бабушки", (498, 130), GOLD, True)
        v.text(market.message, (498, 180), CREAM)
        coin(s, (356, 227))
        v.label(f"{market.player.money} руб.", (426, 227), GOLD)
        v.text(f"Жизни   {market.player.lives} / {market.player.max_lives}", (609, 227), MINT)
        buttons = []
        for i, key in enumerate(market.goods):
            box = pygame.Rect(38, 319 + 104*i, 724, 94)
            buttons.append(box)
            if i:
                item = ITEMS[key]
                name, detail = item.name, item.description
                color = TIERS[item.tier][1]
            else:
                name, detail, color = "Пирожок", "Восстанавливает одну жизнь", MINT
            sold = i in market.sold
            price = market.price(i)
            if sold:
                color = "#99867b"
            panel(s, box, "#553231" if box.collidepoint(pointer) and not sold else DARK, color)
            v.label(str(i+1), (76, box.centery), color)
            v.label(name, (335, box.y + 30), color)
            v.text(detail, (335, box.y + 65), CREAM)
            if sold:
                v.label("Продано", (651, box.centery), color)
            else:
                sale = market.sale == i
                if sale:
                    v.text("Скидка 12 руб.", (651, box.y+23), MINT)
                v.label(f"{price} руб.", (651, box.centery + 10*sale),
                        GOLD if market.player.money >= price else "#ff9780")
        refresh = ("Завоз окончен" if market.refreshed or {1, 2} <= market.sold
                   else f"R   Завоз за {REROLL} руб.")
        for x, name in [(38, refresh), (414, "Enter   Дальше")]:
            box = pygame.Rect(x, 661, 348, 71)
            buttons.append(box)
            panel(s, box, "#35645a" if box.collidepoint(pointer) else "#1c423e", GOLD)
            v.label(name, box.center, CREAM)
        v.text("Покупка   1 / 2 / 3   или щелчок мыши", (400, 766), CREAM)
        return buttons

    def secret(self, room):
        self.backdrop(room.kind)
        s, v = self.screen, self.view
        panel(s, (83, 24, 634, 119), DARK, "#c98f56")
        v.label("Погреб бабушки" if room.kind == "cellar" else "Тайный кабинет",
                (400, 62), GOLD, True)
        v.text(room.message, (400, 112), CREAM)
        for i, chest in enumerate(room.chests):
            x, y = int(chest.x), int(chest.y)
            color = GOLD if room.claimed in (None, i) else "#796666"
            opened = room.claimed == i
            panel(s, (x-52, y-24, 104, 60), "#884727", color, 5)
            panel(s, (x-52, y-64 if opened else y-39, 104, 30), "#ab6435", color, 5)
            if not opened:
                pygame.draw.rect(s, color, (x-9, y-12, 18, 19))
                pygame.draw.circle(s, DARK, (x, y-4), 4)
            label = pygame.Rect(x-113, y+48, 226, 40)
            if label.inflate(64, 74).collidepoint(room.pos):
                label.centery = y - 100
            panel(s, label, DARK, color, 2)
            v.text(room.labels[i], label.center, color)
        if room.claimed is None and room.nearby() in (0, 1):
            x, y = room.chests[room.nearby()]
            pygame.draw.polygon(s, GOLD, [(x-12, y-66), (x+12, y-66), (x, y-53)])
        image = v.assets.player[int(room.left)]
        s.blit(image, image.get_rect(center=room.pos))
        target = room.nearby()
        prompt = "WASD   Подойди к сундуку"
        if target == "exit":
            prompt = "E   Вернуться"
        elif target is not None and room.claimed is None:
            prompt = "E   Взять · " + room.labels[target]
        elif room.claimed is not None:
            prompt = "Спустись к лестнице"
        panel(s, (55, 721, 690, 58), DARK, GOLD)
        v.text(prompt, (254, 750), CREAM)
        v.text("Esc   Вернуться на ферму", (583, 750), MINT)
