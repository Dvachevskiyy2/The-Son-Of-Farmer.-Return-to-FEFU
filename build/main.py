import pygame
import random
import math
import os
import sys

# === Настройки ===
WIDTH, HEIGHT = 800, 800
FPS = 60

WHITE      = (255, 255, 255)
RED        = (220, 40, 40)
DARK_RED   = (140, 20, 20)
BLACK      = (0, 0, 0)
GRAY       = (60, 60, 60)
LIGHT_GRAY = (120, 120, 120)

PLAYER_SIZE   = 72
ROOM_GRACE    = 1500   # мс неуязвимости при входе в комнату
PLAYER_SPEED  = 5
PLAYER_LIVES  = 3
INVULNERABILITY_TIME = 1500
SHOOT_COOLDOWN       = 500

BULLET_SPEED        = 10
ENEMY_BULLET_SPEED  = 6
ENEMY_BULLET_SIZE   = 12

TOTAL_ROOMS       = 5
PICKUP_DROP_CHANCE = 0.10
PICKUP_SIZE        = 24

DOOR_THICKNESS = 36
DOOR_LENGTH    = 100

TRANSITION_BLOCK = 16   # размер пиксельного блока для растворений

# Граница игрового поля — своя для каждой локации (измерена по спрайту)
ROOM_MARGINS = {
    1: 50,   # тонкий деревянный забор с сеткой
    2: 88,   # толстые деревянные стены сарая
    3: 75,   # каменные стены
    4: 88,   # деревянные стены с сеном (как локация 2)
    5: 78,   # тёмные каменные стены
}
PLAY_MARGIN = ROOM_MARGINS[1]   # текущее значение; обновляется при смене комнаты

# === Инициализация ===
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Путь фермера")
clock = pygame.time.Clock()
font       = pygame.font.SysFont(None, 56)
small_font = pygame.font.SysFont(None, 38)


# ==================================================
# ЗАГРУЗКА СПРАЙТОВ
# ==================================================

SPRITES_DIR = os.path.join(os.path.dirname(__file__), "sprites")


def load_sprite(filename, scale=None):
    """Загружает PNG из папки sprites. scale=(w,h) — опциональное масштабирование."""
    path = os.path.join(SPRITES_DIR, filename)
    img = pygame.image.load(path).convert_alpha()
    if scale is not None:
        img = pygame.transform.scale(img, scale)
    return img


# Спрайты врагов (уменьшены в 1.5x)
CHICKEN_FRAMES = [load_sprite(f"Курица_ход_{i}.png", scale=(48, 48)) for i in range(1, 5)]
PIG_FRAMES     = [load_sprite(f"Свинья_ход_{i}.png", scale=(80, 59)) for i in range(1, 6)]
GOAT_IMG    = load_sprite("Коза.png",    scale=(120, 78))
COW_IMG     = load_sprite("Корова.png",  scale=(120, 88))

# Спрайты игрока (два направления, ×1.5: 60x70 → 62x72)
PLAYER_IMG_R = load_sprite("Сын_фермера_1.png", scale=(62, 72))  # лопата вправо
PLAYER_IMG_L = load_sprite("Сын_фермера_2.png", scale=(62, 72))  # лопата влево

# Спрайт босса (500x765 → 90x138, соотношение сохранено)
# Анимация отца-фермера (boss): 4 кадра ходьбы влево, вправо = зеркало
BOSS_FRAMES_L = [load_sprite(f"Отец_ход_л_{i}.png") for i in range(1, 5)]
BOSS_FRAMES_R = [pygame.transform.flip(f, True, False) for f in BOSS_FRAMES_L]


# Формулы-снаряды
FORMULA_IMAGES = [
    load_sprite("Формула_1.png"),
    load_sprite("Формула_2.png"),
    load_sprite("Формула_3.png"),
    load_sprite("Формула_4.png"),
]


# Заставка и концовка (в корневой папке проекта)
_ROOT = os.path.dirname(__file__)
SPLASH_IMG = pygame.transform.scale(
    pygame.image.load(os.path.join(_ROOT, "Заставка.png")).convert(),
    (WIDTH, HEIGHT))
ENDING_IMG = pygame.transform.scale(
    pygame.image.load(os.path.join(_ROOT, "Конец.png")).convert(),
    (WIDTH, HEIGHT))


# ==================================================
# ФОНЫ ЛОКАЦИЙ
# ==================================================

LOCATION_BACKGROUNDS = {
    i: load_sprite(f"Локация_{i}.png", scale=(WIDTH, HEIGHT))
    for i in range(1, 6)
}


# ==================================================
# КНОПКА
# ==================================================

class Button:
    def __init__(self, text, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text

    def draw(self, surface):
        mouse = pygame.mouse.get_pos()
        hover = self.rect.collidepoint(mouse)

        # Полупрозрачный фон (тёмный, теплее при наведении)
        bg = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        bg.fill((60, 35, 12, 210) if hover else (20, 12, 6, 185))
        surface.blit(bg, self.rect.topleft)

        # Пиксельная рамка: 2px золотистая при наведении, серая без
        border_col = (220, 175, 50) if hover else (130, 110, 70)
        pygame.draw.rect(surface, border_col, self.rect, 2)

        # Текст
        text_col = (255, 230, 60) if hover else (210, 195, 155)
        label = small_font.render(self.text, True, text_col)
        surface.blit(label, label.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and self.rect.collidepoint(event.pos))


# ==================================================
# ИГРОК
# ==================================================

class Player:
    def __init__(self):
        self.rect = pygame.Rect(WIDTH // 2, HEIGHT // 2, PLAYER_SIZE, PLAYER_SIZE)
        self.max_lives = PLAYER_LIVES
        self.lives = PLAYER_LIVES
        self.invulnerable_until = 0
        self.last_shot = 0
        self.facing = 1  # 1 = вправо, -1 = влево

    def update(self, keys):
        if keys[pygame.K_a]: self.rect.x -= PLAYER_SPEED; self.facing = -1
        if keys[pygame.K_d]: self.rect.x += PLAYER_SPEED; self.facing =  1
        if keys[pygame.K_w]: self.rect.y -= PLAYER_SPEED
        if keys[pygame.K_s]: self.rect.y += PLAYER_SPEED
        play_area = pygame.Rect(PLAY_MARGIN, PLAY_MARGIN,
                                WIDTH  - 2 * PLAY_MARGIN,
                                HEIGHT - 2 * PLAY_MARGIN)
        self.rect.clamp_ip(play_area)

    def can_shoot(self):
        return pygame.time.get_ticks() - self.last_shot >= SHOOT_COOLDOWN

    def is_invulnerable(self):
        return pygame.time.get_ticks() < self.invulnerable_until

    def hit(self):
        if self.is_invulnerable():
            return False
        self.lives -= 1
        self.invulnerable_until = pygame.time.get_ticks() + INVULNERABILITY_TIME
        return self.lives <= 0

    def heal(self):
        if self.lives < self.max_lives:
            self.lives += 1
            return True
        return False

    def draw(self, surface):
        if self.is_invulnerable() and (pygame.time.get_ticks() // 100) % 2 == 0:
            return
        img = PLAYER_IMG_R if self.facing >= 0 else PLAYER_IMG_L
        # Центрируем спрайт по хитбоксу, прижимаем снизу
        draw_x = self.rect.centerx - img.get_width() // 2
        draw_y = self.rect.bottom   - img.get_height()
        surface.blit(img, (draw_x, draw_y))


# ==================================================
# ПУЛИ
# ==================================================

class Bullet:
    """Снаряд-формула игрока."""
    def __init__(self, cx, cy, dx, dy):
        self.image = random.choice(FORMULA_IMAGES)
        self.rect  = self.image.get_rect(center=(cx, cy))
        self.dx = dx
        self.dy = dy

    def update(self):
        self.rect.x += self.dx
        self.rect.y += self.dy

    def draw(self, surface):
        surface.blit(self.image, self.rect)

    def off_screen(self):
        return not screen.get_rect().colliderect(self.rect)


class EnemyBullet:
    """Пуля врага — синий кружок."""
    def __init__(self, cx, cy, dx, dy):
        self.x  = float(cx) - ENEMY_BULLET_SIZE / 2
        self.y  = float(cy) - ENEMY_BULLET_SIZE / 2
        self.dx = dx
        self.dy = dy
        self.rect = pygame.Rect(int(self.x), int(self.y),
                                ENEMY_BULLET_SIZE, ENEMY_BULLET_SIZE)

    def update(self):
        self.x += self.dx
        self.y += self.dy
        self.rect.x = int(self.x)
        self.rect.y = int(self.y)

    def draw(self, surface):
        r = ENEMY_BULLET_SIZE // 2
        pygame.draw.circle(surface, (60, 120, 230), self.rect.center, r)
        pygame.draw.circle(surface, BLACK,          self.rect.center, r, 1)

    def off_screen(self):
        return not screen.get_rect().colliderect(self.rect)


# ==================================================
# ВРАГИ
# ==================================================

class Enemy:
    def __init__(self, x, y, w, h, hp):
        self.rect   = pygame.Rect(x, y, w, h)
        self.x      = float(x)
        self.y      = float(y)
        self.hp     = hp
        self.facing = 1   # 1=вправо, -1=влево

    def update(self, player, enemy_bullets):
        pass

    def take_damage(self, dmg=1):
        self.hp -= dmg
        return self.hp <= 0

    def draw(self, surface):
        pygame.draw.rect(surface, RED, self.rect)

    def _set_pos(self, prev_x=None):
        if prev_x is not None and int(self.x) != prev_x:
            self.facing = 1 if self.x > prev_x else -1
        self.rect.x = int(self.x)
        self.rect.y = int(self.y)


class Chicken(Enemy):
    """Курица — прыгает хаотично, 1 HP."""
    FRAME_DELAY = 100  # мс между кадрами анимации

    def __init__(self, x, y):
        super().__init__(x, y, 48, 48, 1)
        self.next_jump = pygame.time.get_ticks() + random.randint(0, 300)
        self.frame = 0
        self.last_frame_time = pygame.time.get_ticks()

    def update(self, player, enemy_bullets):
        now = pygame.time.get_ticks()
        # переключение кадра
        if now - self.last_frame_time >= self.FRAME_DELAY:
            self.frame = (self.frame + 1) % len(CHICKEN_FRAMES)
            self.last_frame_time = now
        if now >= self.next_jump:
            prev_x = self.rect.x
            angle    = random.uniform(0, 2 * math.pi)
            distance = random.randint(30, 80)
            self.x = max(PLAY_MARGIN, min(WIDTH  - PLAY_MARGIN - self.rect.width,  self.x + math.cos(angle) * distance))
            self.y = max(PLAY_MARGIN, min(HEIGHT - PLAY_MARGIN - self.rect.height, self.y + math.sin(angle) * distance))
            self._set_pos(prev_x)
            self.next_jump = now + random.randint(250, 500)

    def draw(self, surface):
        img = CHICKEN_FRAMES[self.frame]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        surface.blit(img, self.rect)


class Pig(Enemy):
    """Свинья — танк, 3 HP, медленно идёт к игроку."""
    FRAME_DELAY = 120  # мс между кадрами

    def __init__(self, x, y):
        super().__init__(x, y, 80, 59, 3)
        self.speed = 1.2
        self.frame = 0
        self.last_frame_time = pygame.time.get_ticks()

    def update(self, player, enemy_bullets):
        now = pygame.time.get_ticks()
        # переключение кадра
        if now - self.last_frame_time >= self.FRAME_DELAY:
            self.frame = (self.frame + 1) % len(PIG_FRAMES)
            self.last_frame_time = now
        prev_x = self.rect.x
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
            self.x = max(PLAY_MARGIN, min(WIDTH  - PLAY_MARGIN - self.rect.width,  self.x))
            self.y = max(PLAY_MARGIN, min(HEIGHT - PLAY_MARGIN - self.rect.height, self.y))
            self._set_pos(prev_x)

    def draw(self, surface):
        img = PIG_FRAMES[self.frame]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        surface.blit(img, self.rect)


class Goat(Enemy):
    """Коза — стрелок, 1 HP, стреляет каждые 2 сек."""
    def __init__(self, x, y):
        super().__init__(x, y, 120, 78, 1)
        self.speed         = 1.0
        self.last_shot     = pygame.time.get_ticks() + random.randint(0, 1000)
        self.shoot_cooldown = 2000

    def update(self, player, enemy_bullets):
        prev_x = self.rect.x
        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
            self.x = max(PLAY_MARGIN, min(WIDTH  - PLAY_MARGIN - self.rect.width,  self.x))
            self.y = max(PLAY_MARGIN, min(HEIGHT - PLAY_MARGIN - self.rect.height, self.y))
            self._set_pos(prev_x)

        now = pygame.time.get_ticks()
        if now - self.last_shot >= self.shoot_cooldown and dist > 0:
            self.last_shot = now
            enemy_bullets.append(EnemyBullet(
                self.rect.centerx, self.rect.centery,
                (dx / dist) * ENEMY_BULLET_SPEED,
                (dy / dist) * ENEMY_BULLET_SPEED,
            ))

    def draw(self, surface):
        # Спрайт козы смотрит влево — флипаем для facing=1
        img = pygame.transform.flip(GOAT_IMG, True, False) if self.facing >= 0 else GOAT_IMG
        surface.blit(img, self.rect)


class Cow(Enemy):
    """Корова — 2 HP, рывок раз в 3 сек."""
    def __init__(self, x, y):
        super().__init__(x, y, 120, 88, 2)
        self.speed         = 0.8
        self.dash_cooldown = 3000
        self.dash_duration = 400
        self.last_dash     = pygame.time.get_ticks()
        self.dash_started  = 0
        self.dash_dx       = 0
        self.dash_dy       = 0
        self.dashing       = False

    def update(self, player, enemy_bullets):
        now = pygame.time.get_ticks()
        if self.dashing:
            self.x += self.dash_dx
            self.y += self.dash_dy
            self.x = max(0, min(WIDTH  - self.rect.width,  self.x))
            self.y = max(0, min(HEIGHT - self.rect.height, self.y))
            self._set_pos()
            if now - self.dash_started >= self.dash_duration:
                self.dashing   = False
                self.last_dash = now
        else:
            dx = player.rect.centerx - self.rect.centerx
            dy = player.rect.centery - self.rect.centery
            dist = math.hypot(dx, dy)
            if dist > 0:
                self.x += (dx / dist) * self.speed
                self.y += (dy / dist) * self.speed
                self.x = max(PLAY_MARGIN, min(WIDTH  - PLAY_MARGIN - self.rect.width,  self.x))
                self.y = max(PLAY_MARGIN, min(HEIGHT - PLAY_MARGIN - self.rect.height, self.y))
                self._set_pos()
            if now - self.last_dash >= self.dash_cooldown and dist > 0:
                self.dashing      = True
                self.dash_started = now
                self.dash_dx      = (dx / dist) * 12
                self.dash_dy      = (dy / dist) * 12

    def draw(self, surface):
        img = COW_IMG if self.facing >= 0 else pygame.transform.flip(COW_IMG, True, False)
        surface.blit(img, self.rect)


# ==================================================
# БОСС
# ==================================================

class Boss(Enemy):
    FRAME_DELAY = 120  # мс между кадрами ходьбы

    def __init__(self):
        super().__init__(WIDTH // 2 - 43, PLAY_MARGIN + 20, 86, 86, 45)
        self.max_hp        = 45
        self.speed         = 1.5
        now = pygame.time.get_ticks()
        self.last_shot     = now
        self.shoot_cooldown = 1200
        self.last_dash     = now
        self.frame          = 0
        self.last_frame_time = now
        self.dash_cooldown = 5000
        self.dash_duration = 500
        self.dash_started  = 0
        self.dash_dx       = 0
        self.dash_dy       = 0
        self.dashing       = False
        self.last_wave     = now + 2000
        self.wave_cooldown = 6000

    def update(self, player, enemy_bullets):
        now = pygame.time.get_ticks()
        # анимация ходьбы
        if now - self.last_frame_time >= self.FRAME_DELAY:
            self.frame = (self.frame + 1) % len(BOSS_FRAMES_L)
            self.last_frame_time = now
        if self.dashing:
            self.x += self.dash_dx
            self.y += self.dash_dy
            self.x = max(0, min(WIDTH  - self.rect.width,  self.x))
            self.y = max(0, min(HEIGHT - self.rect.height, self.y))
            self._set_pos()
            if now - self.dash_started >= self.dash_duration:
                self.dashing   = False
                self.last_dash = now
            return

        dx = player.rect.centerx - self.rect.centerx
        dy = player.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)
        if dist > 0:
            self.x += (dx / dist) * self.speed
            self.y += (dy / dist) * self.speed
            self._set_pos()

        if now - self.last_shot >= self.shoot_cooldown and dist > 0:
            self.last_shot = now
            enemy_bullets.append(EnemyBullet(
                self.rect.centerx, self.rect.centery,
                (dx / dist) * ENEMY_BULLET_SPEED,
                (dy / dist) * ENEMY_BULLET_SPEED,
            ))
        if now - self.last_dash >= self.dash_cooldown and dist > 0:
            self.dashing      = True
            self.dash_started = now
            self.dash_dx      = (dx / dist) * 11
            self.dash_dy      = (dy / dist) * 11
        if now - self.last_wave >= self.wave_cooldown:
            self.last_wave = now
            for i in range(12):
                angle = (2 * math.pi * i) / 12
                enemy_bullets.append(EnemyBullet(
                    self.rect.centerx, self.rect.centery,
                    math.cos(angle) * ENEMY_BULLET_SPEED,
                    math.sin(angle) * ENEMY_BULLET_SPEED,
                ))

    def draw(self, surface):
        frames = BOSS_FRAMES_R if self.facing >= 0 else BOSS_FRAMES_L
        img = frames[self.frame]
        draw_x = self.rect.centerx - img.get_width() // 2
        draw_y = self.rect.bottom - img.get_height()
        surface.blit(img, (draw_x, draw_y))

    def draw_hp_bar(self, surface):
        bar_w  = 700
        bar_h  = 28
        x      = (WIDTH - bar_w) // 2
        y      = 20
        pygame.draw.rect(surface, DARK_RED, (x, y, bar_w, bar_h))
        ratio  = max(0, self.hp / self.max_hp)
        pygame.draw.rect(surface, RED,      (x, y, int(bar_w * ratio), bar_h))
        pygame.draw.rect(surface, BLACK,    (x, y, bar_w, bar_h), 2)
        label  = small_font.render(f"БОСС: {self.hp}/{self.max_hp}", True, WHITE)
        surface.blit(label, label.get_rect(center=(WIDTH // 2, y + bar_h // 2)))


# ==================================================
# ДВЕРЬ
# ==================================================

class Door:
    def __init__(self, side):
        self.side = side
        # Дверь прижата к внутреннему краю поля — игрок подходит к забору и проходит
        if side == 'top':
            self.rect = pygame.Rect(WIDTH // 2 - DOOR_LENGTH // 2,
                                    PLAY_MARGIN,
                                    DOOR_LENGTH, DOOR_THICKNESS)
        elif side == 'bottom':
            self.rect = pygame.Rect(WIDTH // 2 - DOOR_LENGTH // 2,
                                    HEIGHT - PLAY_MARGIN - DOOR_THICKNESS,
                                    DOOR_LENGTH, DOOR_THICKNESS)
        elif side == 'left':
            self.rect = pygame.Rect(PLAY_MARGIN,
                                    HEIGHT // 2 - DOOR_LENGTH // 2,
                                    DOOR_THICKNESS, DOOR_LENGTH)
        elif side == 'right':
            self.rect = pygame.Rect(WIDTH - PLAY_MARGIN - DOOR_THICKNESS,
                                    HEIGHT // 2 - DOOR_LENGTH // 2,
                                    DOOR_THICKNESS, DOOR_LENGTH)

    def draw(self, surface):
        cx, cy = self.rect.centerx, self.rect.centery
        s = self.side
        # Стрелка: тело + наконечник, цвет — жёлто-зелёный с обводкой
        COLOR  = (80, 220, 80)
        BORDER = (20, 80, 20)
        if s == 'top':
            pts_fill   = [(cx, cy - 18), (cx - 14, cy + 8), (cx - 6, cy + 8),
                          (cx - 6, cy + 18), (cx + 6, cy + 18), (cx + 6, cy + 8), (cx + 14, cy + 8)]
            pts_border = pts_fill
        elif s == 'bottom':
            pts_fill   = [(cx, cy + 18), (cx - 14, cy - 8), (cx - 6, cy - 8),
                          (cx - 6, cy - 18), (cx + 6, cy - 18), (cx + 6, cy - 8), (cx + 14, cy - 8)]
            pts_border = pts_fill
        elif s == 'left':
            pts_fill   = [(cx - 18, cy), (cx + 8, cy - 14), (cx + 8, cy - 6),
                          (cx + 18, cy - 6), (cx + 18, cy + 6), (cx + 8, cy + 6), (cx + 8, cy + 14)]
            pts_border = pts_fill
        else:  # right
            pts_fill   = [(cx + 18, cy), (cx - 8, cy - 14), (cx - 8, cy - 6),
                          (cx - 18, cy - 6), (cx - 18, cy + 6), (cx - 8, cy + 6), (cx - 8, cy + 14)]
            pts_border = pts_fill
        pygame.draw.polygon(surface, BORDER, pts_border)
        inner = [(x - (1 if cx > x else -1 if cx < x else 0),
                  y - (1 if cy > y else -1 if cy < y else 0))
                 for x, y in pts_fill]
        pygame.draw.polygon(surface, COLOR, pts_fill)
        pygame.draw.polygon(surface, BORDER, pts_fill, 2)


# ==================================================
# ЛЕЧИЛКА
# ==================================================

class Pickup:
    def __init__(self, x, y):
        self.rect = pygame.Rect(x, y, PICKUP_SIZE, PICKUP_SIZE)

    def draw(self, surface):
        pygame.draw.rect(surface, WHITE, self.rect)
        pygame.draw.rect(surface, BLACK, self.rect, 1)
        cx, cy = self.rect.center
        pygame.draw.rect(surface, RED, (cx - 8, cy - 3, 16, 6))
        pygame.draw.rect(surface, RED, (cx - 3, cy - 8, 6, 16))


# ==================================================
# УТИЛИТЫ СПАВНА
# ==================================================

def random_pos(w, h):
    """Спавн внутри игрового поля, подальше от центра."""
    for _ in range(50):
        x  = random.randint(PLAY_MARGIN, WIDTH  - PLAY_MARGIN - w)
        y  = random.randint(PLAY_MARGIN, HEIGHT - PLAY_MARGIN - h)
        cx = x + w // 2
        cy = y + h // 2
        if math.hypot(cx - WIDTH // 2, cy - HEIGHT // 2) > 200:
            return x, y
    return x, y


def spawn_enemies(room_number):
    enemies = []
    if room_number == 1:
        for _ in range(5):
            x, y = random_pos(48, 48);   enemies.append(Chicken(x, y))
    elif room_number == 2:
        for _ in range(4):
            x, y = random_pos(48, 48);   enemies.append(Chicken(x, y))
        for _ in range(2):
            x, y = random_pos(80, 62);   enemies.append(Pig(x, y))
    elif room_number == 3:
        for _ in range(3):
            x, y = random_pos(48, 48);   enemies.append(Chicken(x, y))
        for _ in range(2):
            x, y = random_pos(80, 62);   enemies.append(Pig(x, y))
        for _ in range(2):
            x, y = random_pos(120, 78);  enemies.append(Goat(x, y))
    elif room_number == 4:
        for _ in range(2):
            x, y = random_pos(48, 48);   enemies.append(Chicken(x, y))
        for _ in range(2):
            x, y = random_pos(80, 62);   enemies.append(Pig(x, y))
        for _ in range(2):
            x, y = random_pos(120, 78);  enemies.append(Goat(x, y))
        for _ in range(2):
            x, y = random_pos(120, 88);  enemies.append(Cow(x, y))
    return enemies


def place_player(player, side):
    offset = PLAY_MARGIN + DOOR_THICKNESS + 10
    if   side == 'top':    player.rect.centerx = WIDTH  // 2; player.rect.top    = offset
    elif side == 'bottom': player.rect.centerx = WIDTH  // 2; player.rect.bottom = HEIGHT - offset
    elif side == 'left':   player.rect.centery = HEIGHT // 2; player.rect.left   = offset
    elif side == 'right':  player.rect.centery = HEIGHT // 2; player.rect.right  = WIDTH  - offset


def draw_lives(surface, player):
    for i in range(player.lives):
        x = 10 + i * 40
        pygame.draw.rect(surface, RED,   (x, 55, 30, 30))
        pygame.draw.rect(surface, BLACK, (x, 55, 30, 30), 1)


# ==================================================
# ПИКСЕЛЬНЫЕ ПЕРЕХОДЫ
# ==================================================

def pixel_dissolve_in(bg, duration=1000, block=TRANSITION_BLOCK):
    """Проявление из чёрного: каждый блок плавно выцветает в случайный момент."""
    cols  = (WIDTH  + block - 1) // block
    rows  = (HEIGHT + block - 1) // block
    total = cols * rows
    FADE  = max(200, duration // 5)   # длительность fade одного блока, мс

    # Случайное время начала fade для каждого блока
    starts = [random.uniform(0, duration - FADE) for _ in range(total)]

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    t0 = pygame.time.get_ticks()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()

        elapsed = pygame.time.get_ticks() - t0

        # Сброс оверлея в полный чёрный (дефолт), затем рисуем блоки с alpha < 255
        overlay.fill((0, 0, 0, 255))
        for bi in range(total):
            dt = elapsed - starts[bi]
            if dt <= 0:
                a = 255                            # ещё чёрный
            elif dt >= FADE:
                a = 0                              # полностью прозрачный
            else:
                a = int(255 * (1.0 - dt / FADE))  # плавное выцветание
            if a < 255:
                c, r = bi % cols, bi // cols
                overlay.fill((0, 0, 0, a),
                             (c * block, r * block,
                              min(block, WIDTH  - c * block),
                              min(block, HEIGHT - r * block)))

        screen.blit(bg, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)

        if elapsed >= duration + FADE:
            break


def pixel_dissolve_out(bg, duration=500, block=TRANSITION_BLOCK):
    """Затухание в чёрный: каждый блок плавно темнеет в случайный момент."""
    cols  = (WIDTH  + block - 1) // block
    rows  = (HEIGHT + block - 1) // block
    total = cols * rows
    FADE  = max(150, duration // 4)

    starts = [random.uniform(0, duration - FADE) for _ in range(total)]

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

    t0 = pygame.time.get_ticks()
    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit(); sys.exit()

        elapsed = pygame.time.get_ticks() - t0

        # Сброс в прозрачный (дефолт), рисуем только потемневшие блоки
        overlay.fill((0, 0, 0, 0))
        for bi in range(total):
            dt = elapsed - starts[bi]
            if dt <= 0:
                a = 0                          # ещё прозрачный
            elif dt >= FADE:
                a = 255                        # полностью чёрный
            else:
                a = int(255 * dt / FADE)       # плавное затемнение
            if a > 0:
                c, r = bi % cols, bi // cols
                overlay.fill((0, 0, 0, a),
                             (c * block, r * block,
                              min(block, WIDTH  - c * block),
                              min(block, HEIGHT - r * block)))

        screen.blit(bg, (0, 0))
        screen.blit(overlay, (0, 0))
        pygame.display.flip()
        clock.tick(FPS)

        if elapsed >= duration + FADE:
            break


# ==================================================
# ЭКРАНЫ
# ==================================================

def splash_screen():
    # Пиксельное проявление заставки за 4 секунды
    pixel_dissolve_in(SPLASH_IMG, duration=4000)

    # Кнопки в правом нижнем углу
    btn_w, btn_h = 230, 55
    btn_x = WIDTH - btn_w - 28
    btn_play     = Button("ИГРАТЬ",    btn_x, HEIGHT - 220, btn_w, btn_h)
    btn_settings = Button("НАСТРОЙКИ", btn_x, HEIGHT - 148, btn_w, btn_h)
    btn_quit     = Button("ВЫХОД",     btn_x, HEIGHT - 76,  btn_w, btn_h)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:   return 'quit'
            if btn_play.clicked(event):     return 'play'
            if btn_quit.clicked(event):     return 'quit'
            # btn_settings — пока без действия

        screen.blit(SPLASH_IMG, (0, 0))
        btn_play.draw(screen)
        btn_settings.draw(screen)
        btn_quit.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


def game_over_screen():
    restart_btn = Button("Начать заново", WIDTH // 2 - 130, HEIGHT // 2 - 40, 260, 65)
    quit_btn    = Button("Выйти",         WIDTH // 2 - 130, HEIGHT // 2 + 40, 260, 65)
    while True:
        overlay = pygame.Surface((WIDTH, HEIGHT)); overlay.set_alpha(180); overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        msg = font.render("Вы проиграли", True, WHITE)
        screen.blit(msg, msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 120)))
        restart_btn.draw(screen)
        quit_btn.draw(screen)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:        return 'quit'
            if restart_btn.clicked(event):       return 'restart'
            if quit_btn.clicked(event):          return 'quit'
        pygame.display.flip()
        clock.tick(FPS)


def ending_screen():
    # Пиксельное проявление концовки за 3 секунды
    pixel_dissolve_in(ENDING_IMG, duration=3000)

    btn_quit = Button("ВЫЙТИ", WIDTH // 2 - 115, HEIGHT - 80, 230, 55)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:   return 'quit'
            if btn_quit.clicked(event):     return 'quit'

        screen.blit(ENDING_IMG, (0, 0))
        btn_quit.draw(screen)
        pygame.display.flip()
        clock.tick(FPS)


# ==================================================
# ИГРОВОЙ ЦИКЛ
# ==================================================

def play_game():
    global PLAY_MARGIN
    PLAY_MARGIN = ROOM_MARGINS[1]
    player        = Player()
    room          = 1
    enemies       = spawn_enemies(room)
    boss          = None
    door          = None
    bullets       = []
    enemy_bullets = []
    pickups       = []
    opposite_side  = {'top': 'bottom', 'bottom': 'top', 'left': 'right', 'right': 'left'}
    room_enter_time = pygame.time.get_ticks()  # грейс при входе в комнату

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 'quit'

        keys = pygame.key.get_pressed()
        player.update(keys)

        # Стрельба формулами (стрелки клавиатуры)
        if player.can_shoot():
            dx, dy = 0, 0
            if keys[pygame.K_LEFT]:  dx = -BULLET_SPEED
            if keys[pygame.K_RIGHT]: dx =  BULLET_SPEED
            if keys[pygame.K_UP]:    dy = -BULLET_SPEED
            if keys[pygame.K_DOWN]:  dy =  BULLET_SPEED
            if dx != 0 or dy != 0:
                bullets.append(Bullet(player.rect.centerx, player.rect.centery, dx, dy))
                player.last_shot = pygame.time.get_ticks()

        # Обновление снарядов
        for b  in bullets:       b.update()
        for eb in enemy_bullets: eb.update()
        bullets       = [b  for b  in bullets       if not b.off_screen()]
        enemy_bullets = [eb for eb in enemy_bullets if not eb.off_screen()]

        # Обновление врагов
        for e in enemies:
            e.update(player, enemy_bullets)
        if boss is not None:
            boss.update(player, enemy_bullets)

        # Урон врагам от пуль игрока
        for b in bullets[:]:
            hit = False
            for e in enemies[:]:
                if e.rect.colliderect(b.rect):
                    if e.take_damage():
                        if random.random() < PICKUP_DROP_CHANCE:
                            pickups.append(Pickup(
                                e.rect.centerx - PICKUP_SIZE // 2,
                                e.rect.centery - PICKUP_SIZE // 2,
                            ))
                        enemies.remove(e)
                    if b in bullets:
                        bullets.remove(b)
                    hit = True
                    break
            if hit:
                continue
            if boss is not None and boss.rect.colliderect(b.rect):
                boss.hp -= 1
                if b in bullets:
                    bullets.remove(b)

        # Урон игроку (заблокирован первые ROOM_GRACE мс после входа в комнату)
        grace = pygame.time.get_ticks() - room_enter_time < ROOM_GRACE
        if not grace:
            for e in enemies:
                if e.rect.colliderect(player.rect):
                    if player.hit(): return 'dead'
                    break
            if boss is not None and boss.rect.colliderect(player.rect):
                if player.hit(): return 'dead'
            for eb in enemy_bullets[:]:
                if eb.rect.colliderect(player.rect):
                    enemy_bullets.remove(eb)
                    if player.hit(): return 'dead'

        # Лечилки
        for p in pickups[:]:
            if p.rect.colliderect(player.rect):
                if player.heal():
                    pickups.remove(p)

        # Появление двери после зачистки
        if not enemies and boss is None and door is None and room < TOTAL_ROOMS:
            # Дверь в финальную комнату — не через верх (верх зарезервирован для выхода после босса)
            sides = ['bottom', 'left', 'right'] if room == TOTAL_ROOMS - 1 else ['top', 'bottom', 'left', 'right']
            door = Door(random.choice(sides))

        # Выход после победы над боссом — верхняя дверь
        if boss is not None and boss.hp <= 0 and door is None:
            door = Door('top')

        # Переход в следующую комнату
        if door is not None and door.rect.colliderect(player.rect):
            next_side = opposite_side[door.side]

            # Захватываем текущий кадр → гасим экран
            cur_frame = pygame.Surface((WIDTH, HEIGHT))
            cur_frame.blit(screen, (0, 0))
            pixel_dissolve_out(cur_frame, duration=500)

            # Обновляем состояние игры
            room += 1
            PLAY_MARGIN = ROOM_MARGINS[room]
            place_player(player, next_side)
            bullets.clear(); enemy_bullets.clear(); pickups.clear()
            door = None
            room_enter_time = pygame.time.get_ticks()
            if room == TOTAL_ROOMS:
                boss = Boss()
            else:
                enemies = spawn_enemies(room)

            # Проявляем новый фон
            pixel_dissolve_in(LOCATION_BACKGROUNDS[room], duration=500)

        # Игрок вышел через верхнюю дверь после победы над боссом
        if boss is not None and boss.hp <= 0 and door is not None \
                and door.rect.colliderect(player.rect):
            cur_frame = pygame.Surface((WIDTH, HEIGHT))
            cur_frame.blit(screen, (0, 0))
            pixel_dissolve_out(cur_frame, duration=700)
            return 'win'

        # ---- Отрисовка ----
        screen.blit(LOCATION_BACKGROUNDS[room], (0, 0))
        for p  in pickups:       p.draw(screen)
        if door is not None:     door.draw(screen)
        for e  in enemies:       e.draw(screen)
        if boss is not None:     boss.draw(screen)
        for b  in bullets:       b.draw(screen)
        for eb in enemy_bullets: eb.draw(screen)
        player.draw(screen)

        room_text = small_font.render(f"Комната {room}/{TOTAL_ROOMS}", True, WHITE)
        screen.blit(room_text, (10, 10))
        draw_lives(screen, player)
        if boss is not None:
            boss.draw_hp_bar(screen)
        # Индикатор грейс-периода — мигающий щит
        if pygame.time.get_ticks() - room_enter_time < ROOM_GRACE:
            if (pygame.time.get_ticks() // 150) % 2 == 0:
                shield_surf = pygame.Surface((player.rect.width + 12, player.rect.height + 12), pygame.SRCALPHA)
                pygame.draw.ellipse(shield_surf, (100, 200, 255, 110), shield_surf.get_rect())
                pygame.draw.ellipse(shield_surf, (60, 160, 255, 200), shield_surf.get_rect(), 2)
                screen.blit(shield_surf, (player.rect.x - 6, player.rect.y - 6))

        pygame.display.flip()
        clock.tick(FPS)


# ==================================================
# ГЛАВНОЕ МЕНЮ
# ==================================================

def main():
    state = 'menu'
    while state != 'quit':
        if state == 'menu':
            state = splash_screen()
        elif state == 'play':
            result = play_game()
            if result == 'dead':
                state = game_over_screen()
                if state == 'restart':
                    state = 'play'
            elif result == 'win':
                state = ending_screen()
            else:
                state = result
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
    state = 'play'
elif result == 'win':
    state = win_screen()
else:
    state = result
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
