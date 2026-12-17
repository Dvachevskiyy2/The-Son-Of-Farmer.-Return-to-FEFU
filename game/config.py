"""Скорости заданы в пикселях за шаг, длительности — в шагах симуляции."""

SIZE = 800
HZ = 60
ROOM_MARGINS = (50, 88, 75, 88, 78)
FINAL_ROOM = len(ROOM_MARGINS)

PLAYER_SIZE = 72
PLAYER_SPEED = 5
LIVES = 3
PROTECTION = 3 * HZ // 2
SHOT_DELAY = HZ // 2
SHOT_SPEED = 10
ENEMY_SHOT_SPEED = 6
HEAL_CHANCE = 0.10
DOOR_WIDTH = 100
DOOR_DEPTH = 36
