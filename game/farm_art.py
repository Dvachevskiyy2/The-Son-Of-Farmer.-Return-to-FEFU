"""Пиксельные спрайты фермы. Масштабируем один раз при загрузке."""

import pygame

PALETTE = {
    "#": "231820", "k": "42303a", "s": "745052", "b": "a26237",
    "o": "ec8836", "y": "ffc951", "l": "ffed9a", "w": "fff8e9",
    "c": "cad5db", "g": "8a909c", "p": "fa9993", "r": "e63d32",
    "d": "942237", "t": "247076", "a": "54bbb4", "v": "92dae9",
    "h": "c18146", "u": "e2a35a", "m": "663922",
}

ART = {
    "rooster": """
.........#.#.#..
........#rrdr#..
........#drdr#..
..###...#lyyy#..
.#ata#..#oyw#y#.
#tttta#.#oyyyyyo
#k##tt##rooy#oo.
.#at#tk#droy#...
#ttttkbooorr#...
##kkkbboood#....
..#ttkbbob#.....
...#kkbbb#......
....#####.......
.....o..o.......
....#yy.#yy.....
""",
    "rabbit": """
....##....##....
...#wp#..#wp#...
...#wp#..#wp#...
....#wp##wp#....
.....#cwwwc##...
....##wwwwww#...
..##wwwcww#ww#..
.#wwwwwwwwwwpp#.
#cwccwwwwcwww#..
#cwcwwwcww###...
.#ccwwccwc#.....
..#ccwc##cc#....
..#wwww##ww#....
...####..##.....
""",
    "ram": """
..............#####....
....###..###.#uyyuh#...
..##wwc##ww##ylhooyh#..
.#wcwwwwwwww#yh##byh##.
#wccwwwcwwww#hb#hyh#ww#
#cwwwwwwwcwwc#hhuh#kkk#
.#wwcwwwwwwcwc####kw#k#
.#ccwwcwwccwwc#kkkkskk#
..#gccccccccc#.#kksksk#
...##ggggggg#...#kkss#.
...#s#######s#...####..
...#k#k#..#kk#.........
...###.#..####.........
""",
    "hive": """
.......##.......
.....##uh##.....
....#ylllyu#....
...#hhhhhhhh#...
...#lyyyyyyu#...
..#bbhhhhhhbb#..
..#lyyyyyyyyu#..
.#mhhhhhhhhhhm#.
.#lyyu####uyyu#.
.#uuh#kkkk#huu#.
.#huh#kkkk#huh#.
#bbbb######bbbb#
#uhhhhhhhhhhhhu#
.##############.
""",
    "bee": """
..##.##....
.#wv#vw#...
.#vv#vv#...
..######...
.#y#yy#y##.
##y#yy#yw##
.#o#oo#yy#.
..#######..
""",
    "tractor": """
.......#########............
......#rrrrrrrrr#.....##....
......#d#######d#....#gg#...
......#kvvwwvv#k#....#kk#...
......#kavvvav#k#....#kk#...
......#kavvvat#k#....#kk#...
..#####ktttttt#k######kk##..
.#rrrrrrrrrrrrrrrrrrrrrrrr#.
#rdd######dddddroooooooorl#.
#d##kkkkkk##dddrrrrrrrrrdy#.
##kk######kk#ddrrdddddkkdk#.
.#k##gggg##k#dddddd#######..
#kk#gwcccg#kk#######kkkkkk#.
#k#gcc##ccg#k#...#kk#ggg#kk#
#k#gcc##ccg#k#...#k#gccc#gk#
#kk#gccccg#kk#...#k#gc#cg#k#
.#k##gggg##k#....#kk#ggg#kk#
..#k######k#......#kkkkkkk#.
...#kkkkkk#........#######..
....######..................
""",
}


def sprite(name, size, step=0):
    rows = ART[name].strip().splitlines()
    canvas = pygame.Surface((max(map(len, rows)), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, code in enumerate(row):
            if code != ".":
                canvas.set_at((x, y), pygame.Color("#" + PALETTE[code]))
    if step and name == "bee":
        canvas.fill((0, 0, 0, 0), (0, 0, 11, 2))
    if step and name in ("ram", "rooster", "rabbit"):
        feet = canvas.subsurface((0, len(rows) - 2, canvas.get_width(), 2))
        feet.scroll(dx=1)
    return pygame.transform.scale(canvas, size)


def cover_image(hay):
    tile = pygame.Surface((19, 16))
    tile.fill("#40202a")
    rect = pygame.draw.rect
    line = pygame.draw.line
    if hay:
        rect(tile, "#ae5925", (1, 1, 17, 14))
        rect(tile, "#e29c38", (1, 2, 17, 11))
        rect(tile, "#ffda68", (1, 1, 17, 4))
        for i in range(24):
            x, y = 1 + i * 7 % 15, 2 + i * 5 % 12
            line(tile, "#ffc44a" if i % 2 else "#bf7022", (x, y), (x + 2, y))
        for x in (4, 13):
            rect(tile, "#603528", (x, 1, 2, 14))
            rect(tile, "#946244", (x, 1, 1, 12))
    else:
        rect(tile, "#79402a", (1, 1, 17, 14))
        for y in range(2, 14, 3):
            rect(tile, "#ae6435", (2, y, 15, 2))
        for x in (1, 16):
            rect(tile, "#d9954e", (x, 1, 2, 13))
        for y in (1, 13):
            rect(tile, "#e8a85f", (1, y, 17, 2))
            for x in (2, 16):
                tile.set_at((x, y), "#492632")
        for a, b in ((3, 15), (15, 3)):
            line(tile, "#673021", (a, 4), (b, 13), 2)
            line(tile, "#d78845", (a, 3), (b, 12), 2)
    return pygame.transform.scale(tile, (76, 64))


def add_sprites(assets):
    for name, size in (("ram", (92, 68)), ("rabbit", (58, 52)), ("kit", (34, 30)),
                       ("rooster", (58, 58)), ("hive", (66, 64)), ("bee", (32, 24)),
                       ("tractor", (124, 92))):
        frames = [sprite("rabbit" if name == "kit" else name, size, step) for step in (0, 1)]
        assets.enemies[name] = frames
        assets.mirrored[name] = [pygame.transform.flip(img, True, False) for img in frames]
    assets.cover = [cover_image(False), cover_image(True)]
