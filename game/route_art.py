"""Пиксельная графика маршрута. Одна клетка фона занимает четыре пикселя."""

from functools import lru_cache
import random

import pygame

from .campaign import CHAPTERS


def portrait(job):
    # Общий силуэт, отдельные головные уборы, одежда и предметы.
    rows = {
        "chief": [
            ".....kkkkkkkkkk.....", "....kggggyyggggk....", "....kggggyyggggk....",
            "....kkkkkkkkkkkk....", "....kbbhhhhhhbbk....", "....kbhkkhhkkhbk....",
            "....khhwkhhkwhhk....", "....khhhhpphhhhk....", "....khhbbbbbbhhk....",
            ".....khhkkkkhhk.....", "....kkkhhhhhhkkyy...", "...kgggkwwwwkggyyk..",
            "..kGggggkrrkggggggk.", "..kggkyygrrggyykggk.", "..kggkgggyyggggkggk.",
            "..khhkkkkyykkkkkhhk.", "..khhkgggggggggkhhk.", "...kkkgggggggggkkk..",
            ".....kGGGGkGGGGk....", ".....kGGGGkGGGGk....", ".....kbbbbkbbbbk....",
            "....kkkkkkkkkkkkk...",
        ],
        "warden": [
            "........kkkkk.......", ".......kccwcck......", ".....kkcccccckk.....",
            "....kwwwwwwwwcck....", "...kcwwcchhccwcck...", "...kcchhhhhhhhcck...",
            "...kchkkkkkkkkhck...", "...kchwvkhhkvwhck...", "...kchkkkhhkkkhck...",
            "....kpphhrrhhppk....", "..y..khhhrrhhhk..y..", ".ykykkkmmmmmmkkk.y..",
            "..ykmmwwmmmmwwmmkk..", "..ykmkmwwmmwwmkmmmk.", "..hkpkmmwwwwmmkmmmk.",
            ".khhkkmmmyymmmkkhhk.", "..kkkmmmmmmmmmkkhhk.", "....kmmmmmmmmmmkkk..",
            "...kMMMMMMMMMMMMk...", "...kMMMMMMMMMMMMk...", "...kkkkkkkkkkkkkk...",
            ".....kbbk..kbbk.....", "....kkkkk..kkkkk....",
        ],
        "prof": [
            "....w...wwww....w...", "...wcwwwccccw..cw...", "...wccchhhhhhcccw...",
            "....wchhhhhhhhcc....", "....kcbbbbbbbbck....", "...kwkwwwkkwwwkwk...",
            "...kwkwvkkkwkvkwk...", "....khkkkhhkkkhk....", "....khhwwwwwwhhk....",
            ".....kcwwkkwwck...b.", "......kcwwwwck....b.", "....kkkwccccwkk..b..",
            "...kwwwkwrrwkwwk.b..", "..kwwwcwkrrkwcwwbhk.", "..kwwkcwkrrkwckhhhk.",
            "..kcckcwkyykwckkkk..", "..khhkcwkkkkwck.....", "..khhkcwkkkkwck.....",
            "...kkkwwwkkwwwk.....", ".....kkkkkkkkkk.....", ".....kbbk..kbbk.....",
            "....kkkkk..kkkkk....",
        ],
        "bus": [
            "...kkkkkkkkkkkkkk...", "..kooooooooooooook..", "..krrkkyyyyyykkrrk..",
            "..kkkkkkkkkkkkkkkk..", "kkkvvvvavkkavvvaakkk", "kakavvavakkahhhavkak",
            "kakavavvakkakkkavkak", "kkkaavvaakkahhhavkkk", "..kaaaaaakkabbbavk..",
            "..kkkkkkkkkkkkkkkk..", "..krrrrrrrrrrrrrrk..", "..kyyykkkkkkkkyyyk..",
            "..kwwyccccccccywwk..", "..kkkkkkkkkkkkkkkk..", "...kkk..wwww..kkk...",
            "...kkk........kkk...",
        ],
        "gull": [
            "w......................w", "kw........wwww........wk",
            "kcww.....wwwwww.....wwck", ".kcwww..wwkwwkww..wwwck.",
            ".kkccwwwwyyyyyywwwwcckk.", "..kcccwwwwoooowwwwccck..",
            "...kkccwwwwwwwwwwcckk...", ".....kkcwwwwwwwwckk.....",
            ".......kcwwwwwwck.......", "........kcccccck........",
            ".........kykkyk.........", "........yyy..yyy........",
        ],
        "exam": [
            "y.................y.", "ky.kkkk......kkkk.yk", "kmywwwwkk..kkwwwwymk",
            ".kmwwwwwwkkwwwwwwmk.", ".kmyywwwwkkwwwwyymk.", "kMkkkrrwwkkwwrrkkkMk",
            "kMkwkkkrwkkwrkkkwkMk", "kMkwwyrwwkkwwrywwkMk", "kMkwwwwwwkkwwwwwwkMk",
            "kMkbbwwwwkkwwwwbbkMk", "kMkwwwwkkkkkkwwwwkMk", "kMkwwwwrwrwrwwwwwkMk",
            "kMkwwwwwwkkwwwwwwkMk", "kMyyyyyyykkyyyyyyyMk", "kkMMMMMMMyyMMMMMMMkk",
            "..kkkkkkkrrkkkkkkk..", ".........rr.........", ".........r..........",
        ],
        "crow": ["...kkk....", "kkkagkkyy.", ".kaakkk...", "..kkkk....", ".k.k.k...."],
        "wheel": ["..kkkk..", ".kcccck.", "kckkkkck", "kckyykck", "kckyykck", "kckkkkck", ".kcccck.", "..kkkk.."],
        "clock": [".rr..rr.", "..kkkk..", ".kwwwwk.", "kwwkwwwk", "kwwkkkwk", ".kwwwwk.", "..kkkk..", ".k....k."],
        "book": ["kkkkkkk.", "kgggggkk", "kgyyygkk", "kgggggkk", "kgyyygkk", "kgggggkk", "kwwwwwck", "kkkkkkkk"],
        "paper": ["wwwwkk.", "wwwwcwk", "wbbbbwk", "wwwwwwk", "wbbbbwk", "wwwwrrk", "wwwrrwk", "wwwwwwk"],
    }[job]
    palette = dict(zip("kghypbrwcoavGmM", (
        "#251929", "#558455", "#ffbf84", "#ffce46", "#ed7974", "#814332",
        "#cd383e", "#fff4d8", "#a9b5c7", "#ff8c35", "#366185", "#7ee3ec",
        "#2c4942", "#ac5696", "#623368",
    )))
    result = pygame.Surface((max(map(len, rows)), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, symbol in enumerate(row):
            if symbol != ".":
                result.set_at((x, y), palette[symbol])
    return result


@lru_cache(maxsize=32)
def character(name, left):
    source = portrait("gull" if name == "bird" else name)
    size = {"bus": (120, 98), "gull": (152, 86), "exam": (122, 112),
            "chief": (102, 122), "prof": (104, 120), "warden": (102, 118)}.get(name, (48, 44))
    return pygame.transform.flip(pygame.transform.scale(source, size), left, False)


def tile(surface, x, y, w, h, color):
    pygame.draw.rect(surface, color, (x, y, w, h))


def rim(surface, box, color, thickness=1):
    pygame.draw.rect(surface, color, box, thickness)


def tree(s, x, y, autumn):
    for dx, dy, radius, color in [(1, 3, 8, "#25382f"), (0, 0, 8, "#71422b" if autumn else "#264732"),
                                   (0, -2, 7, "#b05929" if autumn else "#45703a"),
                                   (-2, -4, 4, "#df9233" if autumn else "#7ea341")]:
        pygame.draw.circle(s, color, (x + dx, y + dy), radius)
    tile(s, x - 5, y - 6, 3, 2, "#f2bc50" if autumn else "#a5c657")


def planks(s, x, y, w, h, shade):
    tile(s, x, y, w, h, "#281c27")
    tile(s, x+1, y+1, w-2, h-2, shade)
    tile(s, x+1, y+1, w-2, 1, "#eeb976")


def road(s, chapter, room, rng):
    bridge = chapter == 3
    if bridge:
        s.fill("#205174")
        for _ in range(600):
            tile(s, rng.randrange(200), rng.randrange(200), rng.randrange(2, 12), 1,
                 rng.choice(("#277699", "#3492ab", "#468fab")))
    else:
        s.fill("#2b2638")
        for side in (0, 182):
            for y in range(0, 200, 21):
                tile(s, side, y, 18, 19, "#514353")
                for i in range(3):
                    for j in range(3):
                        tile(s, side+2+i*5, y+2+j*5, 3, 3, rng.choice(("#ffbd67", "#353044", "#98bdd7")))
    asphalt = ("#4d515b", "#595969", "#3a4855", "#4d5366", "#424357")[room-1]
    tile(s, 18, 0, 164, 200, asphalt)
    for _ in range(1650):
        tile(s, rng.randrange(19, 179), rng.randrange(200), 2, 1, rng.choice(("#505263", "#444652")))
    for x in (23, 175, 98, 101):
        tile(s, x, 0, 1, 200, "#bc985a" if x in (98, 101) else "#a7adb3")
    for x in (62, 136):
        for y in range(room, 200, 17):
            tile(s, x, y, 2, 9, "#a9acaf")
    if not bridge:
        for x in range(26, 174, 9):
            tile(s, x, 28 + room*7, 5, 10, "#9a9ba0")
    for x in (16, 179):
        tile(s, x, 0, 5, 200, "#262735")
        tile(s, x+1, 0, 2, 200, "#acb4b7")
        for y in range(2, 200, 16):
            tile(s, x, y, 4, 4, "#eab05e")
            if bridge:
                pygame.draw.line(s, "#b7cbd4", (x+2, y), (0 if x == 16 else 199, 100), 1)
    if bridge:
        for x in (4, 182):
            tile(s, x, 85, 14, 30, "#344157")
            tile(s, x+2, 87, 10, 26, "#dce1df")
            tile(s, x+4, 92, 6, 16, "#75869b")
    else:
        for y in (0, 182):
            for x in (26, 58, 130, 162):
                tile(s, x-2, y, 14, 18, "#262133")
                tile(s, x, y, 10, 18, rng.choice(("#de6745", "#4684ac", "#c89d50")))
                tile(s, x+1, y+4, 8, 5, "#294453")
                tile(s, x+1, y+14, 8, 3, "#294453")

def outdoors(s, chapter, room, rng):
    campus = chapter == 5
    s.fill("#315641" if campus else "#535734")
    tile(s, 20, 20, 160, 160, "#8b9994" if campus else "#9a7649")
    if campus:
        for i in range(20, 181, 10):
            tile(s, i, 20, 1, 160, "#738487")
            tile(s, 20, i, 160, 1, "#738487")
        pygame.draw.circle(s, "#71848a", (100, 100), 37)
        pygame.draw.circle(s, "#9dafa7", (100, 100), 34, 2)
        for i in range(4):
            tile(s, 85+i*8, 92-i*2, 5, 16+i*2, "#a9bbb6")
    else:
        for _ in range(1600):
            x, y = rng.randrange(20, 178), rng.randrange(20, 179)
            tile(s, x, y, 3, 1, rng.choice(("#af8750", "#85633f", "#906f45")))
        for x in (22, 126):
            for y in (22, 126):
                tile(s, x, y, 52, 52, "#65713b")
                for i in range(6):
                    for j in range(6):
                        tile(s, x+3+i*8, y+3+j*8, 4, 3, rng.choice(("#869446", "#55662e", "#6f7a30")))
    for i in range(9, 200, 19):
        for edge in (10, 190):
            if abs(i - 100) > 16:
                tree(s, i, edge, room in (2, 5))
                tree(s, edge, i, room in (2, 5))
    if campus:
        for i in range(24, 178, 11):
            tile(s, i, 0, 10, 18, "#315272")
            tile(s, i+1, 1, 8, 11, "#7caac3")
            tile(s, i+2, 2, 6, 3, "#bfe1e4")
    else:
        for x in (18, 178):
            for y in range(22, 180, 7):
                if abs(y-100) > 14:
                    planks(s, x, y, 5, 7, "#98542f")


def inside(s, chapter, room, rng):
    exam = chapter == 6
    s.fill("#302335")
    for y in range(20, 180, 6):
        for x in range(20, 180, 16):
            shade = rng.choice(("#583651", "#603852", "#54354f") if exam
                               else ("#935839", "#a26744", "#9d5c3c"))
            tile(s, x, y, 16, 5, shade)
    rug = ("#4e5867", "#774044", "#375951", "#683c56", "#40345a")[room-1]
    tile(s, 65, 20, 70, 160, rug)
    for x in (68, 131):
        tile(s, x, 20, 1, 160, "#ba9359")
        for y in range(23, 180, 10):
            pygame.draw.polygon(s, "#b27858", [(x-2,y), (x,y-2), (x+2,y), (x,y+2)])
    for x in (1, 181):
        for y in range(20, 180, 20):
            planks(s, x, y, 18, 19, "#753f37")
            if exam:
                for i in range(5):
                    h = rng.randrange(6, 14)
                    tile(s, x+2+i*3, y+16-h, 2, h, rng.choice(("#c25454", "#c79c52", "#498488")))
            else:
                tile(s, x+2, y+3, 14, 14, "#43607b")
                tile(s, x+2, y+3, 14, 5, "#e1c4a0")
                tile(s, x+9, y+9, 6, 7, "#548097")
    for x in range(20, 175, 20):
        planks(s, x, 181, 19, 18, "#8e5032")
        tile(s, x+4, 185, 7, 9, "#edd9a6")
        tile(s, x+6, 187, 4, 1, "#99765e")
    if exam:
        planks(s, 20, 1, 160, 18, "#2c554c")
        for _ in range(42):
            tile(s, rng.randrange(25, 167), rng.randrange(4, 15), rng.randrange(2, 9), 1, "#90a8a2")
        for radius in (21, 24):
            pygame.draw.circle(s, "#b47791", (100, 100), radius, 1)
    else:
        for x in range(14, 180, 25):
            tile(s, x, 1, 22, 16, "#4a7287")
            rim(s, (x, 1, 22, 16), "#d59860", 2)
            tile(s, x+10, 1, 2, 16, "#d59860")


@lru_cache(maxsize=3)
def location(chapter, room):
    surface = pygame.Surface((200, 200))
    rng = random.Random(chapter * 100 + room)
    painter = (None, outdoors, road, road, inside, outdoors, inside)[chapter]
    painter(surface, chapter, room, rng)
    for x, y, w, h in ((18, 18, 164, 3), (18, 179, 164, 3), (18, 18, 3, 164), (179, 18, 3, 164)):
        tile(surface, x, y, w, h, "#302637")
    for x, y, w, h in ((88, 18, 24, 3), (88, 179, 24, 3), (18, 88, 3, 24), (179, 88, 3, 24)):
        tile(surface, x, y, w, h, "#bb9663")
    result = pygame.transform.scale(surface, (800, 800))
    accent = CHAPTERS[chapter].color
    label = pygame.font.SysFont("arial,dejavusans,liberationsans", 18, bold=True)
    name = CHAPTERS[chapter].rooms[room - 1]
    title = label.render(name.upper(), True, accent, "#302637")
    result.blit(title, title.get_rect(center=(400, 59)))
    return result


@lru_cache(maxsize=12)
def obstacle(chapter, weak):
    s = pygame.Surface((19, 16))
    metal = chapter in (2, 3)
    if metal:
        s.fill("#262332")
        tile(s, 1, 1, 17, 14, "#925634" if weak else "#526779")
        for x in range(-4, 18, 6):
            pygame.draw.line(s, "#e8b148", (x, 11), (x+5, 4), 3)
        tile(s, 1, 1, 17, 2, "#bec6c4")
    else:
        planks(s, 0, 0, 19, 16, "#985237" if weak else "#623e34")
        if chapter in (4, 5, 6):
            tile(s, 3, 3, 8, 9, "#ead4ad")
            for y in (5, 7, 9):
                tile(s, 4, y, 5, 1, "#9c6a51")
            tile(s, 13, 4, 2, 8, "#85acb9" if weak else "#ce4f37")
        else:
            for i in range(6):
                pygame.draw.circle(s, "#e8872d" if weak else "#be3d3f", (4+5*(i%3), 5+i//3*5), 2)
    return pygame.transform.scale(s, (76, 64))
