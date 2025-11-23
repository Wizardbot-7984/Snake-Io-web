import pygame
import random
import math
import sys

pygame.init()

# ------------------------------------------------------
# WORLD & CAMERA SETTINGS
# ------------------------------------------------------
WORLD_W, WORLD_H = 4000, 4000
SCREEN_W, SCREEN_H = 1000, 700
BACKGROUND_COLOR = (20, 20, 20)

BOT_COUNT = 6
INITIAL_LENGTH = 200
BOOST_COST = 0.6
BOOST_SPEED = 2.0

MINIMAP_SIZE = 200
MINIMAP_SCALE = MINIMAP_SIZE / WORLD_W

SKINS = [
    (0, 255, 0),     # Neon Green
    (0, 200, 255),   # Cyan
    (255, 0, 180),   # Magenta
    (255, 220, 0),   # Yellow
    (180, 0, 255),   # Purple
    (255, 120, 0),   # Orange
]

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Snake.io Ultra (Leaderboard + Skins + Glow Trails)")

clock = pygame.time.Clock()
font = pygame.font.SysFont("Arial", 25)
smallfont = pygame.font.SysFont("Arial", 18)

# ------------------------------------------------------
# HELPERS
# ------------------------------------------------------

def draw_text(text, x, y, color=(255,255,255)):
    screen.blit(font.render(text, True, color), (x, y))

def draw_small(text, x, y, color=(255,255,255)):
    screen.blit(smallfont.render(text, True, color), (x, y))

def distance(a, b):
    return math.hypot(a[0]-b[0], a[1]-b[1])

def world_to_screen(pos, cam_x, cam_y):
    return (pos[0] - cam_x, pos[1] - cam_y)

def wrap_world(x, y):
    return x % WORLD_W, y % WORLD_H

# ------------------------------------------------------
# SNAKE CLASS
# ------------------------------------------------------

class Snake:
    id_counter = 1

    def __init__(self, x, y, color, is_bot=False):
        self.body = [(x, y)]
        self.length = INITIAL_LENGTH
        self.speed = 4
        self.angle = random.randint(0, 360)
        self.color = color
        self.is_bot = is_bot
        self.alive = True
        self.target = None

        # Unique name for leaderboard
        if is_bot:
            self.name = f"Bot {Snake.id_counter}"
        else:
            self.name = "You"

        Snake.id_counter += 1

    def update(self, foods):
        if not self.alive:
            return

        # BOT AI ---------------------------------------------------
        if self.is_bot:
            if foods:
                self.target = min(foods, key=lambda f: distance(self.body[0], f))
                tx, ty = self.target
                hx, hy = self.body[0]
                desired = math.degrees(math.atan2(ty - hy, tx - hx))
                diff = (desired - self.angle + 360) % 360
                if diff > 180:
                    self.angle -= 2
                else:
                    self.angle += 2

        # MOVEMENT -------------------------------------------------
        dx = math.cos(math.radians(self.angle)) * self.speed
        dy = math.sin(math.radians(self.angle)) * self.speed
        new_head = wrap_world(self.body[0][0] + dx, self.body[0][1] + dy)
        self.body.insert(0, new_head)

        while len(self.body) > self.length:
            self.body.pop()

    def draw(self, cam_x, cam_y):
        if not self.alive:
            return

        for i, (x, y) in enumerate(self.body):
            sx, sy = world_to_screen((x, y), cam_x, cam_y)
            if 0 <= sx <= SCREEN_W and 0 <= sy <= SCREEN_H:

                # FADE effect for glow trail
                fade = max(50, 255 - i * 2)
                color = (self.color[0], self.color[1], self.color[2], fade)

                s = max(3, int(12 - i / 60))

                surf = pygame.Surface((s*2, s*2), pygame.SRCALPHA)
                pygame.draw.circle(surf, color, (s, s), s)
                screen.blit(surf, (sx - s, sy - s))

    def eat_food(self, foods):
        if not self.alive:
            return
        head = self.body[0]
        for f in foods[:]:
            if distance(head, f) < 20:
                foods.remove(f)
                self.length += 25
                foods.append([random.randint(0, WORLD_W), random.randint(0, WORLD_H)])

    def boost(self):
        if self.length > 60:
            self.speed = 7
            self.length -= BOOST_COST
        else:
            self.speed = 4

    def normal(self):
        if not self.is_bot:
            self.speed = 4

# ------------------------------------------------------
# COLLISIONS
# ------------------------------------------------------

def check_collisions(snakes):
    for s1 in snakes:
        if not s1.alive:
            continue
        head = s1.body[0]

        for s2 in snakes:
            if not s2.alive:
                continue

            if s1 is s2:
                segs = s2.body[10:]
            else:
                segs = s2.body

            for x, y in segs:
                if distance(head, (x, y)) < 10:
                    s1.alive = False
                    break

# ------------------------------------------------------
# LEADERBOARD
# ------------------------------------------------------

def draw_leaderboard(snakes):
    alive_snakes = [s for s in snakes if s.alive]
    alive_snakes.sort(key=lambda s: s.length, reverse=True)
    top = alive_snakes[:5]

    bx = SCREEN_W - 200
    by = 250
    pygame.draw.rect(screen, (30, 30, 30), (bx, by, 190, 150))
    pygame.draw.rect(screen, (255,255,255), (bx, by, 190, 150), 2)

    draw_small("Leaderboard", bx + 40, by + 5, (255,255,0))

    y = by + 35
    for rank, s in enumerate(top, 1):
        color = s.color if s.name == "You" else (255,255,255)
        draw_small(f"{rank}. {s.name}: {int(s.length)}", bx + 10, y, color)
        y += 25

# ------------------------------------------------------
# MINIMAP
# ------------------------------------------------------

def draw_minimap(snakes, foods, cam_x, cam_y):
    x0 = SCREEN_W - MINIMAP_SIZE - 10
    y0 = 10

    pygame.draw.rect(screen, (50,50,50), (x0, y0, MINIMAP_SIZE, MINIMAP_SIZE))

    for fx, fy in foods:
        mx = x0 + int(fx * MINIMAP_SCALE)
        my = y0 + int(fy * MINIMAP_SCALE)
        pygame.draw.circle(screen, (255,150,0), (mx, my), 1)

    for s in snakes:
        if s.alive:
            hx, hy = s.body[0]
            mx = x0 + int(hx * MINIMAP_SCALE)
            my = y0 + int(hy * MINIMAP_SCALE)
            pygame.draw.circle(screen, s.color, (mx, my), 3)

    # Camera box
    cam_mx = x0 + int(cam_x * MINIMAP_SCALE)
    cam_my = y0 + int(cam_y * MINIMAP_SCALE)
    pygame.draw.rect(screen, (255,255,255), (cam_mx, cam_my,
                        int(SCREEN_W * MINIMAP_SCALE),
                        int(SCREEN_H * MINIMAP_SCALE)), 1)

# ------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------

def main():
    player = Snake(WORLD_W//2, WORLD_H//2, random.choice(SKINS), is_bot=False)

    bots = [
        Snake(random.randint(0, WORLD_W),
              random.randint(0, WORLD_H),
              random.choice(SKINS),
              True)
        for _ in range(BOT_COUNT)
    ]

    snakes = [player] + bots

    foods = [[random.randint(0, WORLD_W), random.randint(0, WORLD_H)] for _ in range(60)]

    running = True
    while running:
        screen.fill(BACKGROUND_COLOR)

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        keys = pygame.key.get_pressed()

        # PLAYER INPUT
        if player.alive:
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                player.angle -= 4
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                player.angle += 4
            if keys[pygame.K_SPACE]:
                player.boost()
            else:
                player.normal()

        # UPDATE
        for s in snakes:
            s.update(foods)
            s.eat_food(foods)

        check_collisions(snakes)

        # CAMERA follows player
        cam_x = player.body[0][0] - SCREEN_W//2
        cam_y = player.body[0][1] - SCREEN_H//2
        cam_x = max(0, min(cam_x, WORLD_W - SCREEN_W))
        cam_y = max(0, min(cam_y, WORLD_H - SCREEN_H))

        # DRAW WORLD
        for fx, fy in foods:
            sx, sy = world_to_screen((fx, fy), cam_x, cam_y)
            if 0 <= sx <= SCREEN_W and 0 <= sy <= SCREEN_H:
                pygame.draw.circle(screen, (255,150,0), (int(sx), int(sy)), 5)

        for s in snakes:
            s.draw(cam_x, cam_y)

        # UI
        draw_text(f"Length: {int(player.length)}", 10, 10)
        draw_text("SPACE = Boost", 10, 40)

        draw_leaderboard(snakes)
        draw_minimap(snakes, foods, cam_x, cam_y)

        if not player.alive:
            draw_text("YOU DIED — press R to restart", SCREEN_W//2 - 180, SCREEN_H//2, (255, 0, 0))
            if keys[pygame.K_r]:
                return main()

        pygame.display.update()
        clock.tick(60)

# ------------------------------------------------------
if __name__ == "__main__":
    main()
