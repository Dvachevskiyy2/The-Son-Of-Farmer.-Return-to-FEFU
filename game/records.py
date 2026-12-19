"""Экраны локальной зачётки и выбора сохранённого забега."""

import pygame

from .campaign import CHAPTERS
from .profile import BADGES, duration
from .render import GOLD, WHITE

INK = "#261d29"
MUTED = "#dac2a0"
MINT = "#9ce3b0"


def panel(screen, box, fill, border):
    pygame.draw.rect(screen, fill, box, border_radius=10)
    pygame.draw.rect(screen, border, box, 2, border_radius=10)


def background(app, title, caption):
    s = app.screen
    s.blit(app.assets.title, (0, 0))
    s.fill((49, 39, 57), special_flags=pygame.BLEND_RGB_MULT)
    app.view.label(title, (400, 55), GOLD, True)
    app.view.text(caption, (400, 103), MUTED)


def statistics(app):
    p = app.profile
    def get(key):
        return p.stats.get(key, 0)

    background(app, "Зачётка", "Статистика всех забегов   ·   В игре " + duration(get("ticks")))
    columns = [
        [("Забеги", get("runs")), ("Победы", get("wins")), ("Полные кампании", get("full")),
         ("Поражения", get("deaths")), ("Комнаты", get("rooms")), ("Главы", get("chapters")),
         ("Противники", get("kills")), ("Боссы", get("bosses"))],
        [("Выпущено формул", get("shots")), ("Попадания", get("hits")),
         ("Рывки", get("dashes")), ("Импульсы", get("pulses")), ("Сундуки", get("chests")),
         ("Покупки", get("bought")), ("Заработано", get("earned")), ("Потрачено", get("spent"))],
    ]
    for column, rows in enumerate(columns):
        x = 33 + column * 374
        panel(app.screen, (x, 137, 360, 390), INK, "#9a744b")
        for i, (name, value) in enumerate(rows):
            y = 168 + i * 47
            app.view.text(name, (x + 114, y), MUTED)
            app.view.label(str(value), (x + 282, y), WHITE)
    for i, (key, name) in enumerate((("farm", "Рекорд фермы"), ("campaign", "Вся кампания"))):
        x = 33 + i * 374
        panel(app.screen, (x, 543, 360, 99), "#203734", MINT)
        app.view.text(name, (x + 180, 567), MINT)
        app.view.label(duration(p.records[key]) if key in p.records else "—", (x + 180, 608))


def achievements(app, page):
    p = app.profile
    background(app, "Достижения", f"Получено {len(p.unlocked)} из {len(BADGES)}   ·   Страница {page}/4")
    for row, (key, name, description, field, goal) in enumerate(BADGES[(page-1)*4:page*4]):
        y = 144 + row * 127
        done = key in p.unlocked
        color = MINT if done else GOLD
        panel(app.screen, (49, y, 702, 111), "#1c3934" if done else INK, color if done else "#75563b")
        center = (108, y + 54)
        pygame.draw.circle(app.screen, "#372729", center, 32)
        pygame.draw.circle(app.screen, color, center, 32, 3)
        app.view.label("+" if done else str(row+1+(page-1)*4), center, color)
        app.view.label(name, (399, y+30), color)
        app.view.text(description, (399, y+65), WHITE)
        count = min(p.stats.get(field, 0), goal)
        app.view.text("Получено" if done else f"{count}/{goal}", (669, y+50), color)
        pygame.draw.rect(app.screen, "#563e39", (169, y+89, 460, 6))
        pygame.draw.rect(app.screen, color, (169, y+89, 460*count//goal, 6))


def chapter_records(app):
    background(app, "Лучшее время", "Учитывается только время игры в комнатах")
    for i, chapter in enumerate(CHAPTERS):
        y = 140 + i*74
        panel(app.screen, (68, y, 664, 61), INK, "#795f49")
        app.view.label(str(i+1), (107, y+30), chapter.color)
        app.view.label(chapter.name, (301, y+30), WHITE)
        best = app.profile.records.get(str(i))
        app.view.label(duration(best) if best else "—", (592, y+30), MINT if best else MUTED)


def records(app):
    page = 0
    while True:
        if page == 0:
            statistics(app)
        elif page == 5:
            chapter_records(app)
        else:
            achievements(app, page)
        buttons = [
            ("prev", "Рекорды" if page == 0 else "Назад", pygame.Rect(38, 689, 201, 60)),
            ("menu", "В меню", pygame.Rect(264, 689, 208, 60)),
            ("next", "Достижения" if not page else "Статистика" if page == 5 else "Далее",
             pygame.Rect(497, 689, 264, 60)),
        ]
        action = app.menu(app.screen.copy(), buttons, escape="menu")
        if action in ("quit", "menu"):
            return action
        page = (page + (1 if action == "next" else -1)) % 6


def choose_slot(app):
    background(app, "Продолжить", "Кампания и ферма сохраняются отдельно")
    buttons = []
    for i, (key, name) in enumerate((("campaign", "Кампания"), ("farm", "Ферма"))):
        y = 164 + i * 234
        panel(app.screen, (62, y, 676, 205), INK, "#be9155")
        app.view.label(name, (400, y+34), GOLD)
        run = app.profile.slots.get(key)
        if not run:
            app.view.text("Нет сохранения", (400, y+112), MUTED)
            continue
        w = run.world
        info = f"{CHAPTERS[w.chapter].name}  ·  Комната {w.room}/5  ·  {w.player.money} руб."
        app.view.text(info, (400, y+77), WHITE)
        stage = {"reward": "Награда", "secret": "Тайник", "shop": "Лавка", "combat": "Бой"}
        buttons.append((key, f"{stage[run.stage]}   ·   {duration(run.ticks)}", pygame.Rect(215, y+108, 370, 65)))
    buttons.append(("menu", "Назад", pygame.Rect(270, 660, 260, 62)))
    return app.menu(app.screen.copy(), buttons, escape="menu")
