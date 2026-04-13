import pygame, random, time, heapq, os

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 700, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("AI Maze Escape")

font = pygame.font.SysFont("Arial", 28)
big_font = pygame.font.SysFont("Arial", 60)

WHITE = (240,240,240)
DARK = (25,25,35)

clock = pygame.time.Clock()

# -------------------------
# LOAD ASSETS
# -------------------------
def load_img(name, size):
    return pygame.transform.scale(
        pygame.image.load(os.path.join("assets", name)), size)

move_sound = pygame.mixer.Sound("assets/move.wav")
win_sound = pygame.mixer.Sound("assets/win.wav")
lose_sound = pygame.mixer.Sound("assets/lose.wav")

# -------------------------
# MAZE WITH LOOPS
# -------------------------
def generate_maze(rows, cols):
    maze = [["#" for _ in range(cols)] for _ in range(rows)]

    def carve(r, c):
        dirs = [(0,2),(2,0),(0,-2),(-2,0)]
        random.shuffle(dirs)
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            if 0 < nr < rows-1 and 0 < nc < cols-1 and maze[nr][nc] == "#":
                maze[nr][nc] = "."
                maze[r + dr//2][c + dc//2] = "."
                carve(nr, nc)

    maze[1][1] = "."
    carve(1,1)

    # add loops (escape routes)
    for _ in range(int(rows * cols * 0.08)):
        r = random.randint(1, rows-2)
        c = random.randint(1, cols-2)
        if maze[r][c] == "#":
            neighbors = sum(
                1 for dr,dc in [(0,1),(1,0),(0,-1),(-1,0)]
                if maze[r+dr][c+dc] == "."
            )
            if neighbors >= 2:
                maze[r][c] = "."

    maze[1][1] = "S"
    maze[rows-2][cols-2] = "G"

    return maze

# -------------------------
# A* PATHFINDING
# -------------------------
def heuristic(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])

def astar(start, goal, maze):
    rows, cols = len(maze), len(maze[0])
    pq=[(0,start)]
    came={}
    cost={start:0}

    while pq:
        _,cur=heapq.heappop(pq)
        if cur==goal: break

        for dr,dc in [(0,1),(1,0),(0,-1),(-1,0)]:
            nr,nc=cur[0]+dr,cur[1]+dc
            if 0<=nr<rows and 0<=nc<cols and maze[nr][nc]!="#":
                new=cost[cur]+1
                if (nr,nc) not in cost or new<cost[(nr,nc)]:
                    cost[(nr,nc)]=new
                    heapq.heappush(pq,(new+heuristic((nr,nc),goal),(nr,nc)))
                    came[(nr,nc)]=cur

    cur=goal
    path=[]
    while cur in came:
        path.append(cur)
        cur=came[cur]
    path.reverse()
    return path

# -------------------------
# DIFFICULTY
# -------------------------
def set_difficulty(level):
    if level=="easy":
        return 15,15,700
    elif level=="medium":
        return 21,21,500
    elif level=="hard":
        return 31,31,300
    else:
        return 41,41,200

# -------------------------
# MENU
# -------------------------
def menu():
    options=["easy","medium","hard","extreme"]
    selected=0

    while True:
        screen.fill(DARK)

        title=big_font.render("AI MAZE ESCAPE",True,(100,200,255))
        screen.blit(title,(80,120))

        for i,opt in enumerate(options):
            color=(100,200,255) if i==selected else WHITE
            text=font.render(opt.upper(),True,color)
            screen.blit(text,(300,300+i*60))

        hint=font.render("Use ↑ ↓ ENTER",True,(180,180,180))
        screen.blit(hint,(240,650))

        pygame.display.update()

        for e in pygame.event.get():
            if e.type==pygame.QUIT: return None
            if e.type==pygame.KEYDOWN:
                if e.key==pygame.K_UP: selected=(selected-1)%4
                if e.key==pygame.K_DOWN: selected=(selected+1)%4
                if e.key==pygame.K_RETURN:
                    return options[selected]

# -------------------------
# LERP (SMOOTH)
# -------------------------
def lerp(a,b,t):
    return a+(b-a)*t

# -------------------------
# RESULT SCREEN
# -------------------------
def show_result(text):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0,0,0,180))
    screen.blit(overlay,(0,0))

    msg = big_font.render(text, True, (255,255,255))
    screen.blit(msg, (WIDTH//2 - 150, HEIGHT//2 - 50))

    pygame.display.update()
    pygame.time.delay(2000)

# -------------------------
# GAME LOOP
# -------------------------
def run_game():
    diff = menu()
    if diff is None:
        return False

    rows, cols, enemy_delay = set_difficulty(diff)
    cell = WIDTH // cols

    # load scaled assets
    player_img = load_img("player.png",(cell,cell))
    enemy_img = load_img("enemy.jpeg",(cell,cell))
    goal_img = load_img("goal.png",(cell,cell))
    wall_img = load_img("wall.png",(cell,cell))

    maze = generate_maze(rows, cols)

    player = (1,1)
    enemy = (rows-2,1)
    goal = (rows-2,cols-2)

    player_pos = list(player)
    enemy_pos = list(enemy)

    last_enemy = pygame.time.get_ticks()
    start_time = time.time()

    while True:

        time_elapsed = time.time() - start_time

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False

            if e.type == pygame.KEYDOWN:

                if e.key == pygame.K_ESCAPE:
                    return True

                moves = {
                    pygame.K_UP:(-1,0),
                    pygame.K_DOWN:(1,0),
                    pygame.K_LEFT:(0,-1),
                    pygame.K_RIGHT:(0,1)
                }

                if e.key in moves:
                    dr,dc = moves[e.key]
                    nr,nc = player[0]+dr, player[1]+dc
                    if maze[nr][nc] != "#":
                        player = (nr,nc)
                        move_sound.play()

        # enemy movement (balanced AI)
        now = pygame.time.get_ticks()
        if now - last_enemy > enemy_delay:
            if random.random() < 0.85:
                path = astar(enemy, player, maze)
                if path:
                    enemy = path[0]
            last_enemy = now

        # smooth animation
        player_pos[0] = lerp(player_pos[0], player[0], 0.2)
        player_pos[1] = lerp(player_pos[1], player[1], 0.2)

        enemy_pos[0] = lerp(enemy_pos[0], enemy[0], 0.2)
        enemy_pos[1] = lerp(enemy_pos[1], enemy[1], 0.2)

        # draw
        screen.fill((230,235,245))

        for r in range(rows):
            for c in range(cols):
                if maze[r][c] == "#":
                    screen.blit(wall_img,(c*cell,r*cell))

        screen.blit(goal_img,(goal[1]*cell,goal[0]*cell))
        screen.blit(player_img,(player_pos[1]*cell,player_pos[0]*cell))
        screen.blit(enemy_img,(enemy_pos[1]*cell,enemy_pos[0]*cell))

        pygame.draw.rect(screen,DARK,(0,700,700,100))
        t = font.render(f"Time: {int(time_elapsed)}s",True,WHITE)
        screen.blit(t,(20,730))

        # 🔥 WIN / LOSE FIXED
        if player == enemy:
            lose_sound.play()
            show_result("GAME OVER")
            return True

        if player == goal:
            win_sound.play()
            show_result("YOU WIN!")
            return True

        pygame.display.update()
        clock.tick(60)

# -------------------------
# MAIN
# -------------------------
running = True
while running:
    running = run_game()

pygame.quit()