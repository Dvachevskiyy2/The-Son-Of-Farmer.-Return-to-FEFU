"""Сюжетные страницы кампании и подсказки для первого боя."""

import pygame

from .campaign import CHAPTERS
from .profile import duration
from .route_art import character, location

# У каждой главы есть время, завязка и реплика перед боем.
STORY = (
    ("05:40", "Последний автобус",
     "Вечером у меня последняя пересдача в ДВФУ. А на ферме опять встал полив. "
     "Батя загородил ворота трактором. Я обещал придумать, как довести воду до дальних грядок. "
     "До автобуса сорок минут.",
     "Сначала картошка, сынок. Потом интегралы!"),
    ("06:15", "Тетрадь в клетку",
     "У ворот батя сунул мне в рюкзак тетрадь. В ней — уровень воды в баке за каждый день лета. "
     "На последней странице вырван уголок. Бабушка говорит, что схему труб забрал председатель.",
     "Чертёж отдам. Только найди на нём нашу улицу!"),
    ("08:30", "Билет до острова",
     "Схема оказалась на обороте автобусного билета. Доехал до Владивостока, "
     "смотрю — на остановке мой автобус. Водитель уже закрыл двери, а я зажал билет в руке.",
     "Эй, студент! За проезд чертежами не берём!"),
    ("10:05", "Встречный ветер",
     "На Русском мосту водитель открыл форточку. Билет улетел прямо в клюв чайке. "
     "В рюкзаке остался бабушкин пирожок. Попробуем договориться.",
     "Кар-р! Ладно, это я ворону передразниваю. Давай пирожок!"),
    ("12:10", "Ключ от двести третьей",
     "Билет спасён, но цифры размыло. В комнате общежития лежит мой старый конспект "
     "с замерами. Комендант выложила на стол целую связку ключей. Мой — с брелоком в виде картошки.",
     "Двести третья? А кто у вас там рассаду в чайнике растит?"),
    ("15:45", "Один пропущенный метр",
     "Сверил конспект с батиной тетрадью. В конце участка земля поднимается на метр! "
     "Вода туда просто не доходит. Осталось проверить расчёт у профессора, пока он не ушёл на пересдачу.",
     "А если бак поднять? К доске, коллега."),
    ("17:55", "Последний билет",
     "Профессор кладёт передо мной билет. «Рассчитайте подачу воды на участок с уклоном». "
     "Достаю тетрадь в клетку. Кажется, к этому экзамену мы с батей готовились всё лето.",
     "Пять минут до звонка. Покажите решение!"),
)

ENDING = (
    "19:20", "Зачтено",
    "Отправляю бате чертёж с отметкой, куда поднять бак. Через час он присылает видео. "
    "По дальним грядкам бежит вода. На заднем плане бабушка поливает из шланга председателя.",
    "Сынок, а на следующий семестр у вас теплицы есть?",
)

TIPS = (
    "Сойди с пунктира, когда батя наметит рывок.",
    "Покинь круг до падения мешка.",
    "Уходи поперёк пути автобуса. Он сносит укрытия.",
    "После пикирования следи за красными кругами.",
    "Ищи разрыв в кольце ключей.",
    "Двигайся по краю и следи за прицельным залпом.",
    "Прибереги импульс для кольца снарядов.",
)


def lines(font, text, width):
    result = []
    line = ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] > width:
            result.append(line)
            line = word
        else:
            line = trial
    return result + [line]


def page(app, world, ending=False):
    screen, view = app.screen, app.view
    index = world.chapter
    chapter = CHAPTERS[index]
    when, title, body, quote = ENDING if ending else STORY[index]
    tint = "#ffd077" if ending else chapter.color
    ink = "#2c2130"
    if ending:
        scene = app.assets.title
    else:
        scene = location(index, 5) if index else app.assets.rooms[1]
    screen.blit(scene, (0, 0))
    dim = pygame.Surface((800, 800), pygame.SRCALPHA)
    dim.fill((17, 12, 24, 162))
    screen.blit(dim, (0, 0))
    pygame.draw.rect(screen, ink, (40, 45, 720, 709), border_radius=18)
    pygame.draw.rect(screen, tint, (40, 45, 720, 709), 3, border_radius=18)
    heading = "ЭПИЛОГ   /   ДВФУ" if ending else f"ГЛАВА {index+1}   /   {chapter.name.upper()}"
    view.text(f"{heading}      ·      {when}", (400, 82), tint)
    view.label(title, (400, 131), "#fff5db", True)

    # Полоса с маршрутом и персонажами.
    frame = pygame.Rect(66, 171, 668, 169)
    screen.blit(scene, frame, (66, 323, 668, 169))
    hero = pygame.transform.scale(app.assets.player[0], (106, 123))
    rival = (app.assets.enemies["father"][0] if not index or ending
             else character(chapter.sprite, True))
    for image, x in ((hero, 175), (rival, 625)):
        pygame.draw.ellipse(screen, ink, (x-57, 300, 114, 18))
        screen.blit(image, image.get_rect(midbottom=(x, 310)))
    pygame.draw.rect(screen, ink, (270, 232, 260, 46), border_radius=18)
    for i in range(len(CHAPTERS)):
        x = 298 + i * 34
        color = tint if ending or i <= index else "#716679"
        if i:
            pygame.draw.line(screen, color, (x-34, 255), (x, 255), 3)
        pygame.draw.circle(screen, color, (x, 255), 9 if i == index else 5)
    pygame.draw.rect(screen, tint, frame, 2)
    speaker = "Батя" if ending else chapter.boss
    view.text(f"{speaker}   /   «{quote}»", (400, 369), tint)

    pygame.draw.rect(screen, "#f5e4bd", (66, 398, 668, 181), border_radius=6)
    for y in range(433, 575, 29):
        pygame.draw.line(screen, "#dbcdaa", (67, y), (732, y))
    pygame.draw.line(screen, "#c7765c", (96, 398), (96, 578), 2)
    for i, line in enumerate(lines(view.prose, body, 602)):
        screen.blit(view.prose.render(line, True, ink), (111, 409+i*29))
    if ending:
        run = app.active
        info = "Весь маршрут" if run.start == 0 else f"Старт с главы {run.start+1}"
        footer = f"{info}   ·   {duration(run.ticks)}   ·   Осталось {world.player.money} руб."
    else:
        footer = TIPS[index]
    stamp = "Сессия закрыта" if ending else f"Запись {index + 1} из 7"
    view.text(stamp, (600, 553), "#89563b")
    view.text(footer, (400, 611), "#f6dda6")
    return screen.copy()
