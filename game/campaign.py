"""Маршрут до ДВФУ. Номер главы в коде начинается с нуля."""

from dataclasses import dataclass
from math import sin

from pygame import Vector2

from .actors import Bullet, Charger, Enemy, direction


@dataclass(frozen=True)
class Chapter:
    name: str
    boss: str
    sprite: str
    rooms: tuple
    quote: str
    color: str


CHAPTERS = (
    Chapter("Ферма", "Батя", "father",
            ("Двор", "Сарай", "Загон", "Амбар", "Подвал"),
            "Картошка сама себя не выкопает!", "#f6c55c"),
    Chapter("Деревня", "Председатель", "chief",
            ("Пасека", "Огород", "Сельпо", "Базар", "Сельсовет"),
            "Без справки с огорода не выпущу!", "#ffd579"),
    Chapter("Владивосток", "Водитель автобуса", "bus",
            ("Вокзал", "Светланская", "Порт", "Фуникулёр", "Конечная"),
            "За проезд передаём без сдачи!", "#ff9464"),
    Chapter("Русский мост", "Гигантская чайка", "gull",
            ("На подъезде", "Западный пилон", "Над проливом", "Восточный пилон", "Остров Русский"),
            "Отдай пирожок и проходи!", "#83eaff"),
    Chapter("Общежитие", "Комендант", "warden",
            ("Вахта", "Прачечная", "Кухня", "Коридор", "Проверка комнат"),
            "А кто будет мыть полы?", "#ffaccc"),
    Chapter("Кампус ДВФУ", "Профессор", "prof",
            ("Набережная", "Парк", "Библиотека", "Корпус А", "Кафедра"),
            "Докажите, что вы здесь существуете.", "#92f2bb"),
    Chapter("Сессия", "Сама сессия", "exam",
            ("Консультация", "Контрольная", "Зачёт", "Пересдача", "Последний билет"),
            "Время пошло. Телефоны на стол!", "#f0a2ff"),
)


class Scout(Enemy):
    """Мобильный противник. В разных главах меняет облик и скорость."""

    size = (48, 44)

    def __init__(self, center, chapter, ranged):
        self.name = ("", "crow", "wheel", "bird", "clock", "book", "paper")[chapter]
        self.max_hp = 2 + chapter + int(not ranged)
        self.speed = (0.8 if ranged else 1.65) + chapter * 0.1
        self.shot_delay = 155 - chapter * 9 if ranged else 0
        super().__init__(center)
        self.ranged = ranged
        self.shot_timer += center[0] % 80
        self.ticks = center[1]

    def update(self, player, bounds, shots):
        self.ticks += 1
        delta = player.pos - self.pos
        aim = direction(delta)
        if self.ranged:
            drift = max(-1, min(1, (delta.length() - 230) / 80))
            self.move((aim * drift + aim.rotate(90) * sin(self.ticks / 46)) * self.speed, bounds)
            self.shot_timer -= 1
            if self.shot_timer <= 0 and aim:
                shots.append(Bullet(self.rect.center, aim * 5, True))
                self.shot_timer = self.shot_delay
        else:
            self.move(aim.rotate(28 * sin(self.ticks / 16)) * self.speed, bounds)


class RouteBoss(Charger):
    size = (100, 92)
    dash_duration = 30
    dash_speed = 15
    dash_delay = 170
    windup = 48
    crush = True
    speed = 1.45

    def __init__(self, chapter, center):
        self.chapter = chapter
        self.name = CHAPTERS[chapter].sprite
        self.max_hp = (0, 76, 110, 140, 165, 190, 245)[chapter]
        super().__init__(center)
        self.phase = 1
        self.ticks = 0
        self.volley = 0
        self.next_attack = 65
        self.zones = []
        self.flies = chapter in (3, 6)

    def change_phase(self):
        phase = 3 if self.hp * 3 <= self.max_hp else 2 if self.hp * 3 <= self.max_hp * 2 else 1
        if phase == self.phase:
            return False
        self.phase = phase
        self.next_attack = 36
        self.dash_delay = 170 - 22 * (phase - 1)
        self.dash_timer = self.dash_delay
        self.locked = None
        self.dash_left = 0
        self.zones.clear()
        return True

    def volley_at(self, shots, aim, angles, speed):
        for angle in angles:
            shot = Bullet(self.rect.center, aim.rotate(angle) * speed, True)
            shot.kind = self.name
            shots.append(shot)

    def update(self, player, bounds, shots):
        self.ticks += 1
        self.crushing = self.flies
        aim = direction(player.pos - self.pos) or Vector2(0, 1)
        if self.chapter in (2, 3):
            self.charge(player, bounds)
        else:
            side = 1 if self.chapter in (1, 4) else -1
            self.move(aim.rotate(side * 64 * sin(self.ticks / 55)) * (0.65 + self.phase * 0.3), bounds)
        self.next_attack -= 1
        if self.next_attack > 0 or self.locked is not None or self.dash_left:
            return
        phase = self.phase
        self.volley += 1
        self.next_attack = (0, 110, 94, 90, 92, 48, 78)[self.chapter] - 8 * phase
        if self.chapter == 1:
            # Председатель разбрасывает зерно и метит места падения мешков.
            self.volley_at(shots, aim, range(-18*phase, 18*phase+1, 18), 5)
            self.zones.append((player.rect.center, 60))
        elif self.chapter == 2:
            self.volley_at(shots, aim, range(-30 * phase, 30 * phase + 1, 30), 5 + phase)
        elif self.chapter == 3:
            self.volley_at(shots, aim, range(-60, 61, 30), 4 + phase)
            if phase > 1:
                self.zones.append((player.rect.center, 48))
        elif self.chapter == 4:
            # Ключи расходятся по кругу, оставляя поворачивающийся проход.
            self.volley_at(shots, Vector2(1, 0).rotate(self.volley * 19),
                           range(0, 315, 36 - 4*phase), 4 + phase * 0.5)
        elif self.chapter == 5:
            self.volley_at(shots, Vector2(1, 0).rotate(self.volley * 23), (0, 90, 180, 270), 5)
            if self.volley % 3 == 0:
                self.volley_at(shots, aim, (-12, 12), 6)
        else:
            if self.volley % 2:
                self.volley_at(shots, aim, range(-45, 46, 15), 6)
            else:
                self.volley_at(shots, aim, range(0, 360, 30), 4)
                for i in range(phase):
                    side = 1 if player.pos.y < bounds.centery else -1
                    point = player.pos + Vector2(0, side * 100 * i)
                    self.zones.append((tuple(point), 54 + 10 * i))
