import pygame
import random
import math

# -------------------- KONSTANTER --------------------
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
ORANGE = (255, 165, 0)
YELLOW = (255, 255, 0)

WIDTH, HEIGHT = 800, 600

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Bouncing Asteroids")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 30)
large_font = pygame.font.SysFont(None, 50)

# -------------------- INDLÆS BILLEDER --------------------
asteroid_image = pygame.image.load("asteroid.png").convert_alpha()
asteroid_big  = pygame.transform.scale(asteroid_image, (100, 100))
asteroid_small = pygame.transform.scale(asteroid_image, (60, 60))
big_radius = asteroid_big.get_width() // 2
small_radius = asteroid_small.get_width() // 2

spaceship_image = pygame.image.load("spaceship.png").convert_alpha()
spaceship_image = pygame.transform.scale(spaceship_image, (40, 40))

evil_image = pygame.image.load("evil_spaceship.png").convert_alpha()
evil_image = pygame.transform.scale(evil_image, (30, 30))  # mindre størrelse

# -------------------- KLASSEDEFINITIONER --------------------
class Circle:
    def __init__(self, x, y, radius, image=None):
        self.x = x
        self.y = y
        self.radius = radius
        self.original_image = image
        self.image = image
        self.angle = 0
        self.rot_speed = random.uniform(-1, 1)
        self.dx = random.choice([-2, -1, 1, 2])
        self.dy = random.choice([-2, -1, 1, 2])
        if image:
            self.mask = pygame.mask.from_surface(self.image)
        else:
            self.mask = None

    def move(self):
        self.x += self.dx
        self.y += self.dy
        if self.x - self.radius < 0:
            self.x = self.radius
            self.dx *= -1
        if self.x + self.radius > WIDTH:
            self.x = WIDTH - self.radius
            self.dx *= -1
        if self.y - self.radius < 0:
            self.y = self.radius
            self.dy *= -1
        if self.y + self.radius > HEIGHT:
            self.y = HEIGHT - self.radius
            self.dy *= -1

    def rotate(self):
        if self.original_image:
            self.angle = (self.angle + self.rot_speed) % 360
            self.image = pygame.transform.rotate(self.original_image, self.angle)
            self.mask = pygame.mask.from_surface(self.image)
            self.radius = self.image.get_width() // 2

    def draw(self, screen):
        if self.image:
            top_left = (int(self.x - self.radius), int(self.y - self.radius))
            screen.blit(self.image, top_left)
        else:
            pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius)

def check_collision(c1, c2):
    offset = (int(c2.x - c2.radius - (c1.x - c1.radius)),
              int(c2.y - c2.radius - (c1.y - c1.radius)))
    if c1.mask and c2.mask and c1.mask.overlap(c2.mask, offset):
        c1.dx, c2.dx = -c1.dx, -c2.dx
        c1.dy, c2.dy = -c1.dy, -c2.dy
        overlap_vector = (c2.x - c1.x, c2.y - c1.y)
        distance = math.hypot(*overlap_vector) or 1
        push_distance = (c1.radius + c2.radius - distance) / 2
        c1.x -= overlap_vector[0] / distance * push_distance
        c1.y -= overlap_vector[1] / distance * push_distance
        c2.x += overlap_vector[0] / distance * push_distance
        c2.y += overlap_vector[1] / distance * push_distance

class Spaceship:
    def __init__(self, x, y, image):
        self.x = x
        self.y = y
        self.speed = 4
        self.angle = 0
        self.original_image = image
        self.image = image
        self.trail = []
        self.mask = pygame.mask.from_surface(self.image)
        self.radius = max(self.image.get_width(), self.image.get_height()) // 2

    def move(self, keys):
        dx, dy = 0, 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += self.speed
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            dy -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            dy += self.speed

        self.x += dx
        self.y += dy

        if dx != 0 or dy != 0:
            self.angle = math.degrees(math.atan2(-dy, dx)) - 90

        self.x = max(self.radius, min(WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(HEIGHT - self.radius, self.y))

        self.trail.append([self.x, self.y, random.randint(4,8), random.choice([ORANGE, RED])])
        if len(self.trail) > 50:
            self.trail.pop(0)

    def draw(self, screen):
        for particle in self.trail:
            particle[2] -= 0.2
            if particle[2] > 0:
                pygame.draw.rect(screen, particle[3], (particle[0], particle[1], particle[2], particle[2]))
        rotated_image = pygame.transform.rotate(self.original_image, self.angle)
        top_left = (int(self.x - rotated_image.get_width()/2), int(self.y - rotated_image.get_height()/2))
        screen.blit(rotated_image, top_left)
        self.mask = pygame.mask.from_surface(rotated_image)

class EvilShip:
    def __init__(self, x, y, image):
        self.x = x
        self.y = y
        self.image = image
        self.original_image = image
        self.radius = max(image.get_width(), image.get_height()) // 2
        self.mask = pygame.mask.from_surface(image)
        self.speed = 2.5
        self.alive = True
        self.trail = []
        self.angle = 0
        self.dead_score = 0  # gemmer score ved død

    def move_towards(self, target, asteroids, current_score):
        if not self.alive:
            if current_score >= self.dead_score + 3:
                self.respawn()
            else:
                return

        # Retning direkte mod spilleren
        dx = target.x - self.x
        dy = target.y - self.y
        dist_to_player = math.hypot(dx, dy)
        if dist_to_player == 0:
            return

        dx /= dist_to_player
        dy /= dist_to_player

        # Definer hvor "langt væk" er (2/3 af skærmen)
        far_limit = (2/3) * WIDTH

        # Minimal undvigelse – kun hvis ekstremt tæt på asteroid OG langt væk fra spilleren
        for asteroid in asteroids:
            adx = asteroid.x - self.x
            ady = asteroid.y - self.y
            distance = math.hypot(adx, ady)

            very_close = distance < asteroid.radius + self.radius + 5   # MEGET tæt
            far_away = dist_to_player > far_limit

            if very_close and far_away:
                # Kun en lille push væk
                dx -= adx / distance * 0.4
                dy -= ady / distance * 0.4

        # Normaliser igen
        norm = math.hypot(dx, dy) or 1
        dx /= norm
        dy /= norm

        # Bevægelse
        self.x += dx * self.speed
        self.y += dy * self.speed

        self.x = max(self.radius, min(WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(HEIGHT - self.radius, self.y))

        # Rotation og trail
        self.angle = math.degrees(math.atan2(-dy, dx)) - 90
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.mask = pygame.mask.from_surface(self.image)

        self.trail.append([self.x, self.y, random.randint(4, 8), random.choice([ORANGE, RED])])
        if len(self.trail) > 50:
            self.trail.pop(0)

    def check_collision(self, asteroids, current_score):
        if not self.alive:
            return
        for asteroid in asteroids:
            offset = (int(asteroid.x - asteroid.radius - (self.x - self.radius)),
                      int(asteroid.y - asteroid.radius - (self.y - self.radius)))
            if self.mask.overlap(asteroid.mask, offset):
                self.alive = False
                self.dead_score = current_score
                break

    def draw(self, screen):
        if self.alive:
            # Draw trail
            for particle in self.trail:
                particle[2] -= 0.2
                if particle[2] > 0:
                    pygame.draw.rect(screen, particle[3], (particle[0], particle[1], particle[2], particle[2]))
            # Draw ship
            top_left = (int(self.x - self.image.get_width()/2), int(self.y - self.image.get_height()/2))
            screen.blit(self.image, top_left)

    def respawn(self):
        self.x = random.randint(50, WIDTH - 50)
        self.y = random.randint(50, HEIGHT - 50)
        self.alive = True
        self.trail.clear()
       
class Star:
    def __init__(self):
        self.radius = 5
        self.respawn()
    def respawn(self):
        self.x = random.randint(self.radius, WIDTH - self.radius)
        self.y = random.randint(self.radius, HEIGHT - self.radius)
    def draw(self, screen):
        pygame.draw.circle(screen, YELLOW, (self.x, self.y), self.radius)

# -------------------- MENU OG GAME OVER --------------------
highscore = 0

def show_menu():
    global highscore
    menu_running = True
    while menu_running:
        screen.fill(BLACK)
        title = large_font.render("Bouncing Asteroids", True, WHITE)
        highscore_text = font.render(f"Highscore: {highscore}", True, WHITE)
        play_text = font.render("PLAY", True, WHITE)
        exit_text = font.render("EXIT", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//5))
        screen.blit(highscore_text, (WIDTH//2 - highscore_text.get_width()//2, HEIGHT//5 + 60))

        mx, my = pygame.mouse.get_pos()
        play_rect = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 - 20, 100, 40)
        exit_rect = pygame.Rect(WIDTH//2 - 50, HEIGHT//2 + 40, 100, 40)
        pygame.draw.rect(screen, WHITE, play_rect, 2)
        pygame.draw.rect(screen, WHITE, exit_rect, 2)
        screen.blit(play_text, (WIDTH//2 - play_text.get_width()//2, HEIGHT//2 - 10))
        screen.blit(exit_text, (WIDTH//2 - exit_text.get_width()//2, HEIGHT//2 + 50))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if play_rect.collidepoint(mx, my):
                    menu_running = False
                if exit_rect.collidepoint(mx, my):
                    pygame.quit()
                    return False
    return True

def show_game_over(score):
    global highscore
    if score > highscore:
        highscore = score
    over_running = True
    while over_running:
        screen.fill(BLACK)
        title = large_font.render("GAME OVER", True, RED)
        score_text = font.render(f"Score: {score}", True, WHITE)
        highscore_text = font.render(f"Highscore: {highscore}", True, WHITE)
        play_text = font.render("PLAY AGAIN", True, WHITE)
        exit_text = font.render("EXIT", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, HEIGHT//5))
        screen.blit(score_text, (WIDTH//2 - score_text.get_width()//2, HEIGHT//5 + 60))
        screen.blit(highscore_text, (WIDTH//2 - highscore_text.get_width()//2, HEIGHT//5 + 90))

        mx, my = pygame.mouse.get_pos()
        play_rect = pygame.Rect(WIDTH//2 - 70, HEIGHT//2 - 20, 140, 40)
        exit_rect = pygame.Rect(WIDTH//2 - 70, HEIGHT//2 + 40, 140, 40)
        pygame.draw.rect(screen, WHITE, play_rect, 2)
        pygame.draw.rect(screen, WHITE, exit_rect, 2)
        screen.blit(play_text, (WIDTH//2 - play_text.get_width()//2, HEIGHT//2 - 10))
        screen.blit(exit_text, (WIDTH//2 - exit_text.get_width()//2, HEIGHT//2 + 50))

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if play_rect.collidepoint(mx, my):
                    over_running = False
                if exit_rect.collidepoint(mx, my):
                    pygame.quit()
                    return False
    return True

# -------------------- SPIL --------------------
def main_game():
    circles = [
        Circle(200, 150, big_radius, image=asteroid_big),
        Circle(100, 100, small_radius, image=asteroid_small)
    ]
    spaceship = Spaceship(WIDTH // 2, HEIGHT // 2, spaceship_image)
    star = Star()
    score = 0

    evil_ships = []
    spawn_points_evil = [20, 40, 50, 70, 80]  # score-tærskler for evil ships
    spawned_evil = 0

    spawn_points_asteroids = [10, 30, 40, 60, 70]  # score-tærskler for asteroider
    spawned_asteroids = 0

    running = True
    while running:
        keys = pygame.key.get_pressed()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return False

        screen.fill(BLACK)

        # Asteroider
        for i, circle in enumerate(circles):
            circle.move()
            circle.rotate()
            for other in circles[i+1:]:
                check_collision(circle, other)
            circle.draw(screen)

            # collision med spaceship
            offset = (int(circle.x - circle.radius - (spaceship.x - spaceship.radius)),
                      int(circle.y - circle.radius - (spaceship.y - spaceship.radius)))
            if spaceship.mask.overlap(circle.mask, offset):
                running = False

        # Spaceship
        spaceship.move(keys)
        spaceship.draw(screen)

        # Stjerne
        star.draw(screen)
        dist_star = math.hypot(star.x - spaceship.x, star.y - spaceship.y)
        if dist_star < star.radius + spaceship.radius:
            score += 1
            star.respawn()

            # Spawn asteroider på faste score-tærskler
            if spawned_asteroids < len(spawn_points_asteroids):
                if score >= spawn_points_asteroids[spawned_asteroids]:
                    if random.choice([True, False]):
                        new_circle = Circle(random.randint(50, WIDTH - 50),
                                            random.randint(50, HEIGHT - 50),
                                            big_radius, image=asteroid_big)
                    else:
                        new_circle = Circle(random.randint(50, WIDTH - 50),
                                            random.randint(50, HEIGHT - 50),
                                            small_radius, image=asteroid_small)
                    circles.append(new_circle)
                    spawned_asteroids += 1

        # Spawn evil ships på faste score-tærskler
        if spawned_evil < len(spawn_points_evil):
            if score >= spawn_points_evil[spawned_evil]:
                evil_ships.append(EvilShip(random.randint(50, WIDTH - 50),
                                            random.randint(50, HEIGHT - 50),
                                            evil_image))
                spawned_evil += 1

        # Evil ships
        for evil in evil_ships:
            evil.move_towards(spaceship, circles, score)
            evil.check_collision(circles, score)
            evil.draw(screen)

            # collision med player
            if evil.alive:
                offset = (int(evil.x - evil.radius - (spaceship.x - spaceship.radius)),
                          int(evil.y - evil.radius - (spaceship.y - spaceship.radius)))
                if spaceship.mask.overlap(evil.mask, offset):
                    running = False

        # Score
        score_text = font.render(f"Score: {score}", True, WHITE)
        screen.blit(score_text, (10, 10))

        pygame.display.flip()
        clock.tick(60)

    return score

# -------------------- HOVEDPROGRAM --------------------
while True:
    if not show_menu():
        break
    final_score = main_game()
    if final_score is not False:
        if not show_game_over(final_score):
            break

pygame.quit()
