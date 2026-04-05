import pygame
import random
import time

pygame.init()

# ========================================================= #
# SCREEN + FONT
# ========================================================= #
WIDTH, HEIGHT = 1000, 1000
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("MegaSudoku 18x18 - Challenge Edition")

clock = pygame.time.Clock()

font = pygame.font.SysFont(None, 26)
big_font = pygame.font.SysFont(None, 42)
title_font = pygame.font.SysFont(None, 60)


# ========================================================= #
# SOUND + IMG
# ========================================================= #
def load_safe(path, color=(30, 30, 30)):
    try:
        return pygame.image.load(path)
    except:
        surf = pygame.Surface((WIDTH, HEIGHT))
        surf.fill(color)
        return surf


backgrounds = [load_safe("assets/bg1.jpg", (30, 30, 30)),
               load_safe("assets/bg2.jpg", (40, 40, 40)),
               load_safe("assets/bg3.jpg", (50, 50, 50)), ]


def load_sound(path):
    try:
        return pygame.mixer.Sound(path)
    except:
        class Dummy:
            def play(self):
                pass

        return Dummy()


snd_correct = load_sound("assets/correct.wav")
snd_wrong = load_sound("assets/wrong.wav")
snd_fast = load_sound("assets/challenge_fast.wav")
snd_memory = load_sound("assets/challenge_memory.wav")
snd_freeze = load_sound("assets/challenge_freeze.wav")
snd_chaos = load_sound("assets/challenge_chaos.wav")
snd_fail = load_sound("assets/challenge_fail.wav")

# ========================================================= #
# CONSTANTS
# ========================================================= #
GRID, CELL, OFFSET = 18, 40, 140
SYMBOLS = "123456789ABCDEFGHI"

SUB_R, SUB_C = 6, 3

TOOLBAR_Y = HEIGHT - 80
BUTTON_WIDTH, BUTTON_HEIGHT = 200, 45
DIFFICULTIES = {"Easy": 80, "Medium": 100, "Hard": 120, }
QUICK_REFLEX_TIME = {"Easy": 2.0, "Medium": 1.5, "Hard": 1.0, }
BACKGROUND_UNLOCKS = {0: 0, 1: 150, 2: 300, }
HINT_COST = 50


# ========================================================= #
# SUDOKU GENERATION
# ========================================================= #
def valid(grid, r, c, val):
    if val in grid[r]:
        return False
    for i in range(GRID):
        if grid[i][c] == val:
            return False
    sr = (r // SUB_R) * SUB_R
    sc = (c // SUB_C) * SUB_C
    for i in range(sr, sr + SUB_R):
        for j in range(sc, sc + SUB_C):
            if grid[i][j] == val:
                return False
    return True


def fill_grid(grid):
    pygame.event.pump()
    for r in range(GRID):
        for c in range(GRID):
            if grid[r][c] == "":
                vals = list(SYMBOLS)
                random.shuffle(vals)
                for v in vals:
                    if valid(grid, r, c, v):
                        grid[r][c] = v
                        if fill_grid(grid):
                            return True
                        grid[r][c] = ""
                return False
    return True


def draw_loading():
    screen.fill((20, 20, 20))
    txt = title_font.render("GENERATING 18x18 GRID...", True, (255, 255, 255))
    screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT // 2 - 20))
    pygame.display.flip()


def generate_sudoku(difficulty_name):
    draw_loading()
    solution = [["" for _ in range(GRID)] for _ in range(GRID)]
    for i in range(0, GRID, SUB_R):
        col = (i // SUB_R) * SUB_C
        nums = list(SYMBOLS)
        random.shuffle(nums)
        for r in range(SUB_R):
            for c in range(SUB_C):
                solution[i + r][col + c] = nums.pop()
    fill_grid(solution)
    puzzle = [row[:] for row in solution]
    removed = 0
    while removed < DIFFICULTIES[difficulty_name]:
        r = random.randint(0, 17)
        c = random.randint(0, 17)
        if puzzle[r][c] != "":
            puzzle[r][c] = ""
            removed += 1
    return puzzle, solution


# =========================================================
# GAME STATE
# =========================================================
game_state = "menu"
bg_state = "main"
game_menu_active = False

grid = None
solution = None
difficulty = None
original_grid = None

score = 0
best_time = None
start_ticks = 0

correct_streak = 0
protected_mistakes = 0

challenge_active = False
sequence_active = False
challenge_type = None
challenge_data = {}

highlight = {}

challenge_start_time = 0
sequence_index = 0

current_bg = 0
selected_symbol = None
unlocked_bgs = [0]


def format_time(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02}:{m:02}:{s:02}"


def can_unlock_bg(i):
    return score >= BACKGROUND_UNLOCKS[i]


def check_win():
    global game_state, best_time
    for r in range(GRID):
        for c in range(GRID):
            if grid[r][c] == "":
                return False

    elapsed = (pygame.time.get_ticks() - start_ticks) / 1000
    if best_time is None or elapsed < best_time:
        best_time = elapsed

    game_state = "won"
    return True


# =========================================================
# DRAW
# =========================================================
def draw_grid():
    for r in range(GRID):
        for c in range(GRID):
            x = OFFSET + c * CELL
            y = OFFSET + r * CELL

            pygame.draw.rect(screen, (0, 0, 0), (x, y, CELL, CELL), 1)

            if (r, c) in highlight and time.time() < highlight[(r, c)][1]:
                if "blink" in highlight[(r, c)] and int(time.time() * 5) % 2 == 0:
                    pass
                else:
                    pygame.draw.rect(screen, highlight[(r, c)][0], (x, y, CELL, CELL))

            if grid[r][c]:
                txt = font.render(grid[r][c], True, (0, 0, 0))
                screen.blit(txt, txt.get_rect(center=(x + CELL // 2, y + CELL // 2)))

    for i in range(GRID + 1):
        if i % SUB_C == 0:
            pygame.draw.line(screen, (0, 0, 0), (OFFSET + i * CELL, OFFSET), (OFFSET + i * CELL, OFFSET + GRID * CELL),4)
        if i % SUB_R == 0:
            pygame.draw.line(screen, (0, 0, 0), (OFFSET, OFFSET + i * CELL), (OFFSET + GRID * CELL, OFFSET + i * CELL),4)


def draw_ui():
    elapsed = (pygame.time.get_ticks() - start_ticks) / 1000
    time_str = f"Time: {format_time(elapsed)}"
    if best_time is not None:
        time_str += f" (best: {format_time(best_time)})"
    screen.blit(font.render(time_str, True, (0, 0, 0)), (40, 20))

    screen.blit(font.render(f"Score: {score}", True, (0, 0, 0)), (40, 50))

    if protected_mistakes > 0:
        freeze_txt = big_font.render(f"FREEZE ACTIVE: {protected_mistakes}", True, (0, 0, 255))
        text_x = OFFSET + (GRID * CELL) // 2 - freeze_txt.get_width() // 2
        screen.blit(freeze_txt, (text_x, OFFSET - 40))

    if sequence_active:
        seq = " -> ".join(challenge_data["sequence"][sequence_index:])
        screen.blit(font.render(f"SEQUENCE MODE: {seq}", True, (0, 0, 0)), (WIDTH - 400, 20))

    hint_btn = pygame.Rect(40, 75, 150, BUTTON_HEIGHT)
    pygame.draw.rect(screen, (180, 100, 40), hint_btn, border_radius=4)
    screen.blit(font.render(f"Hint ({HINT_COST})", True, (255, 255, 255)), (hint_btn.x + 20, hint_btn.y + 12))

    menu_btn = pygame.Rect(WIDTH - 150, 50, 110, BUTTON_HEIGHT)
    pygame.draw.rect(screen, (40, 40, 40), menu_btn, border_radius=4)
    screen.blit(font.render("MENU", True, (255, 255, 255)), (menu_btn.centerx - 25, menu_btn.y + 12))


def draw_toolbar():
    pygame.draw.rect(screen, (40, 40, 40), (0, TOOLBAR_Y, WIDTH, 80))
    start_x = (WIDTH - len(SYMBOLS) * 42) // 2
    for i, sym in enumerate(SYMBOLS):
        rect = pygame.Rect(start_x + i * 42, TOOLBAR_Y + 15, 38, 50)
        color = (100, 200, 255) if sym == selected_symbol else (200, 200, 200)
        pygame.draw.rect(screen, color, rect, border_radius=4)
        txt = font.render(sym, True, (0, 0, 0))
        screen.blit(txt, txt.get_rect(center=rect.center))


def draw_challenge_overlay():
    overlay = pygame.Surface((WIDTH, HEIGHT))
    overlay.set_alpha(220)
    overlay.fill((0, 0, 0))
    screen.blit(overlay, (0, 0))

    if challenge_type == 1:
        remaining = max(0, QUICK_REFLEX_TIME[difficulty] - (time.time() - challenge_start_time))
        title = f"QUICK REFLEX: PRESS '{challenge_data['key']}'"
        subtitle = f"Time: {remaining:.1f}s"
    elif challenge_type == 2:
        if time.time() < challenge_data["show"]:
            title = f"MEMORIZE: {challenge_data['symbol']}"
            subtitle = "Get ready..."
        else:
            title = "TYPE IT NOW!"
            subtitle = "(Keyboard Input)"
    elif challenge_type == 3:
        title = "FREEZE! PRESS SPACE!"
        subtitle = "Quickly!"
    elif challenge_type == 4:
        title = f"CHAOS SEQUENCE: {', '.join(challenge_data['sequence'])}"
        subtitle = "Click anywhere to begin sequence!"

    screen.blit(big_font.render(title, True, (255, 200, 50)),
                (WIDTH // 2 - big_font.size(title)[0] // 2, HEIGHT // 2 - 20))
    screen.blit(font.render(subtitle, True, (255, 255, 255)),
                (WIDTH // 2 - font.size(subtitle)[0] // 2, HEIGHT // 2 + 30))


# =========================================================
# LOGIC
# =========================================================
def give_hint():
    global score
    if score >= HINT_COST:
        blanks = [(r, c) for r in range(GRID) for c in range(GRID) if grid[r][c] == ""]
        if blanks:
            r, c = random.choice(blanks)
            grid[r][c] = solution[r][c]
            score -= HINT_COST
            highlight[(r, c)] = ((255, 255, 0), time.time() + 2.0, "blink")
            snd_correct.play()
            check_win()


def start_challenge():
    global challenge_active, challenge_type, challenge_data
    global challenge_start_time, sequence_index, sequence_active
    challenge_active = True
    challenge_type = random.choice([1, 2, 3, 4])
    challenge_start_time = time.time()
    sequence_index = 0
    sequence_active = False
    if challenge_type == 1:
        challenge_data = {"key": random.choice("QWEASD")}
    elif challenge_type == 2:
        challenge_data = {"symbol": random.choice(SYMBOLS), "show": time.time() + 1.2}
    elif challenge_type == 4:
        challenge_data = {"sequence": [random.choice(SYMBOLS) for _ in range(3)]}


def resolve_challenge(success):
    global challenge_active, sequence_active, score, protected_mistakes
    challenge_active = False
    sequence_active = False
    if success:
        score += 25
        if challenge_type == 3:
            protected_mistakes = 3
        [snd_fast, snd_memory, snd_freeze, snd_chaos][challenge_type - 1].play()
    else:
        score = max(0, score - 5)
        snd_fail.play()


def handle_input(pos, sym):
    global score, correct_streak, sequence_index, sequence_active, protected_mistakes, grid
    c = (pos[0] - OFFSET) // CELL
    r = (pos[1] - OFFSET) // CELL
    if not (0 <= r < GRID and 0 <= c < GRID):
        return
    if sequence_active:
        if sym == challenge_data["sequence"][sequence_index] and solution[r][c] == sym and grid[r][c] == "":
            grid[r][c] = sym
            sequence_index += 1
            snd_correct.play()
            highlight[(r, c)] = ((0, 255, 0), time.time() + 0.3)
            if sequence_index >= len(challenge_data["sequence"]):
                resolve_challenge(True)
                check_win()
        else:
            highlight[(r, c)] = ((255, 0, 0), time.time() + 0.3)
            resolve_challenge(False)
    else:
        if solution[r][c] == sym and grid[r][c] == "":
            grid[r][c] = sym
            snd_correct.play()
            score += 20
            correct_streak += 1
            highlight[(r, c)] = ((0, 255, 0), time.time() + 0.3)
            if not check_win() and correct_streak >= 3:
                correct_streak = 0
                start_challenge()
        elif solution[r][c] != sym:
            highlight[(r, c)] = ((255, 0, 0), time.time() + 0.3)
            if protected_mistakes > 0:
                protected_mistakes -= 1
            else:
                snd_wrong.play()


# =========================================================
# MAIN
# =========================================================
running = True
while running:
    screen.blit(backgrounds[current_bg], (0, 0))

    if (challenge_active and challenge_type == 1 and time.time() - challenge_start_time > QUICK_REFLEX_TIME[
        difficulty]):
        resolve_challenge(False)

    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            running = False

        if game_state == "menu" and e.type == pygame.MOUSEBUTTONDOWN:
            y_start = 350
            for i, d in enumerate(DIFFICULTIES):
                y = y_start + i * 70
                if pygame.Rect(WIDTH // 2 - 70, y, 140, 50).collidepoint(e.pos):
                    difficulty = d
                    game_state = "playing"
                    grid, solution = generate_sudoku(d)
                    original_grid = [row[:] for row in grid]
                    selected_symbol = SYMBOLS[0]
                    start_ticks = pygame.time.get_ticks()

        elif game_state == "won" and e.type == pygame.MOUSEBUTTONDOWN:
            if pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2, 200, 50).collidepoint(e.pos):
                grid = [row[:] for row in original_grid]
                score = 0
                start_ticks = pygame.time.get_ticks()
                game_state = "playing"
            if pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 70, 200, 50).collidepoint(e.pos):
                game_state = "menu"

        elif game_state == "playing":
            if bg_state == "backgrounds":
                if e.type == pygame.MOUSEBUTTONDOWN:
                    y_start = 320
                    for i in range(3):
                        shop_rect = pygame.Rect(WIDTH // 2 - 100, y_start + i * 60, 200, 45)
                        if shop_rect.collidepoint(e.pos):
                            if i in unlocked_bgs:
                                current_bg = i
                                bg_state = "main"
                            elif score >= BACKGROUND_UNLOCKS[i]:
                                score -= BACKGROUND_UNLOCKS[i]
                                unlocked_bgs.append(i)
                                current_bg = i
                                bg_state = "main"
                                snd_correct.play()
                            else:
                                snd_wrong.play()

                    # BACK
                    if pygame.Rect(WIDTH // 2 - 70, 320 + 3 * 60 + 20, 140, 45).collidepoint(e.pos):
                        bg_state = "main"

            elif game_menu_active:
                if e.type == pygame.MOUSEBUTTONDOWN:
                    if pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 - 80, 200, 45).collidepoint(e.pos):
                        grid = [row[:] for row in original_grid]
                        score = 0
                        start_ticks = pygame.time.get_ticks()
                        game_menu_active = False
                    elif pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 - 20, 200, 45).collidepoint(e.pos):
                        bg_state = "backgrounds"
                    elif pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 40, 200, 45).collidepoint(e.pos):
                        game_state = "menu"
                        game_menu_active = False
                    elif pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 100, 200, 45).collidepoint(e.pos):
                        game_menu_active = False

            elif challenge_active:
                if challenge_type == 4 and e.type == pygame.MOUSEBUTTONDOWN:
                    challenge_active = False
                    sequence_active = True
                elif e.type == pygame.KEYDOWN:
                    if challenge_type == 1 and e.unicode.upper() == challenge_data["key"]:
                        resolve_challenge(True)
                    elif challenge_type == 2 and time.time() > challenge_data["show"]:
                        resolve_challenge(e.unicode.upper() == challenge_data["symbol"])
                    elif challenge_type == 3 and e.key == pygame.K_SPACE:
                        resolve_challenge(True)
            else:
                if e.type == pygame.MOUSEBUTTONDOWN:
                    if pygame.Rect(40, 75, 150, BUTTON_HEIGHT).collidepoint(e.pos):
                        give_hint()
                    elif pygame.Rect(WIDTH - 150, 50, 110, BUTTON_HEIGHT).collidepoint(e.pos):
                        game_menu_active = True
                    elif e.pos[1] > TOOLBAR_Y:
                        sx = (WIDTH - len(SYMBOLS) * 42) // 2
                        for i, s in enumerate(SYMBOLS):
                            if pygame.Rect(sx + i * 42, TOOLBAR_Y + 15, 38, 50).collidepoint(e.pos):
                                selected_symbol = s
                    elif selected_symbol:
                        handle_input(e.pos, selected_symbol)

                if e.type == pygame.KEYDOWN and e.unicode.upper() in SYMBOLS:
                    selected_symbol = e.unicode.upper()

    if game_state == "menu":
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(230)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        screen.blit(title_font.render("MegaSudoku 18x18", True, (255, 255, 255)), (WIDTH // 2 - 180, 200))
        y = 350
        for d in DIFFICULTIES:
            r = pygame.Rect(WIDTH // 2 - 70, y, 140, 50)
            pygame.draw.rect(screen, (120, 255, 120), r, border_radius=5)
            txt_surf = big_font.render(d, True, (0, 0, 0))
            screen.blit(txt_surf, txt_surf.get_rect(center=r.center))
            y += 70

    elif game_state == "won":
        draw_grid()
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        txt = title_font.render("YOU WIN!", True, (255, 255, 0))
        screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, HEIGHT // 2 - 100))
        r_btn = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2, 200, 50)
        n_btn = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 70, 200, 50)
        pygame.draw.rect(screen, (50, 200, 50), r_btn, border_radius=5)
        pygame.draw.rect(screen, (50, 50, 200), n_btn, border_radius=5)
        screen.blit(font.render("RESTART BOARD", True, (255, 255, 255)),
                    font.render("RESTART BOARD", True, (255, 255, 255)).get_rect(center=r_btn.center))
        screen.blit(font.render("NEW GAME", True, (255, 255, 255)),
                    font.render("NEW GAME", True, (255, 255, 255)).get_rect(center=n_btn.center))

    elif bg_state == "backgrounds":
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        screen.blit(overlay, (0, 0))
        y = 320
        for i in range(3):
            r = pygame.Rect(WIDTH // 2 - 100, y, 200, 45)
            if i == current_bg:
                color = (100, 100, 255)
                label = "EQUIPPED"
            elif i in unlocked_bgs:
                color = (200, 200, 200)
                label = "OWNED"
            elif score >= BACKGROUND_UNLOCKS[i]:
                color = (120, 255, 120)
                label = f"BUY: {BACKGROUND_UNLOCKS[i]} pts"
            else:
                color = (255, 100, 100)
                label = f"{BACKGROUND_UNLOCKS[i]} pts"

            pygame.draw.rect(screen, color, r, border_radius=5)
            screen.blit(font.render(label, True, (0, 0, 0)),
                        font.render(label, True, (0, 0, 0)).get_rect(center=r.center))
            y += 60

        # Back in backgrounds
        back_btn = pygame.Rect(WIDTH // 2 - 70, y + 20, 140, 45)
        pygame.draw.rect(screen, (150, 150, 150), back_btn, border_radius=5)
        screen.blit(font.render("BACK", True, (0, 0, 0)),
                    font.render("BACK", True, (0, 0, 0)).get_rect(center=back_btn.center))

    else:
        draw_grid()
        draw_toolbar()
        draw_ui()
        if challenge_active:
            draw_challenge_overlay()
        if game_menu_active:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))
            options = [("Restart", (200, 50, 50)),
                       ("Backgrounds", (200, 150, 50)),
                       ("New Game", (50, 150, 50)),
                       ("Resume", (100, 100, 100)), ]
            for i, (label, color) in enumerate(options):
                btn = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 - 80 + i * 60, 200, 45)
                pygame.draw.rect(screen, color, btn, border_radius=5)
                screen.blit(font.render(label, True, (255, 255, 255)),
                            font.render(label, True, (255, 255, 255)).get_rect(center=btn.center))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()