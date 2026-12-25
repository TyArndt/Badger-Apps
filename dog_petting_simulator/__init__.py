"""
Pick a dog, small, medium or big, and pet it. Fill its love meter and it
shows off: the zoomies, sit, lie down, play dead, or a spin.

Controls, choosing a dog:
* Left / Right = Look along the dogs
* Select = Pet this one

Controls, petting:
* Left / Right (hold) = Stroke its back
* Select = Pat it on the head
* Up = Throw the ball (the button greys out until the dog brings it back)
* Back = Choose another dog
"""

import math
import random
import sys

APP_DIR = "/system/apps/dog_petting_simulator"
sys.path.insert(0, APP_DIR)

import dogs

badge.mode(HIRES)
screen.antialias = image.X2

WIDTH, HEIGHT = 320, 240
FLOOR = 206                 # where paws meet the floor
PAD = 12

WALL = color.rgb(64, 84, 118)
WALL_STRIPE = color.rgb(70, 91, 126)
SKIRTING = color.rgb(236, 230, 214)
BOARDS = color.rgb(150, 104, 64)
BOARD_LINE = color.rgb(124, 84, 50)
WINDOW = color.rgb(150, 206, 240)
FRAME = color.rgb(236, 230, 214)
TEXT = color.rgb(246, 242, 232)
MUTED = color.rgb(196, 206, 222)
METER_BACK = color.rgb(40, 52, 76)
LOVE = color.rgb(240, 84, 120)
LOVE_BRIGHT = color.rgb(255, 150, 176)
SKIN = color.rgb(240, 196, 160)
SKIN_SHADE = color.rgb(204, 150, 116)
SLEEVE = color.rgb(90, 180, 150)
GREYED = color.rgb(118, 130, 152)

hint_font = font.nope
try:
    text_font = font.load("/system/assets/fonts/MonaSans-Medium.af")
    BIG, SMALL = 20, 15
except OSError:
    text_font = font.nope
    BIG, SMALL = 2, 1       # a pixel font's size is a whole-number scale

# petting
HAND_SPEED = 1.3            # back-lengths a second while left / right is held
STROKE_LOVE = 0.11          # love for each back-length stroked
PAT_LOVE = 0.06
PAT_TIME = 0.35
DECAY = 0.03                # love lost a second when nobody is petting
HAPPY_FOR = 0.6             # seconds the dog stays blissful after a pet
FETCH_LOVE = 0.2            # love for bringing the ball back

# sizes on the choosing screen, so they still fit side by side
PICK_SCALES = (2, 3, 4)


# --- little sprites --------------------------------------------------------

HAND = (
    "......ss.uuu",
    "..sssssssuuu",
    "ssssssssuuuu",
    "sSsSsSssuuuu",
    "ssssssssuuuu",
    ".sssssss.uu.",
)
HAND_SCALE = 3
HAND_W, HAND_H = len(HAND[0]) * HAND_SCALE, len(HAND) * HAND_SCALE
HAND_RUNS = dogs.runs(HAND, False, {"s": SKIN, "S": SKIN_SHADE, "u": SLEEVE})

HEART = (
    ".r.r.",
    "rrrrr",
    "rrrrr",
    ".rrr.",
    "..r..",
)
HEART_RUNS = dogs.runs(HEART, False, {"r": LOVE})


def draw_runs(runs, x, y, scale):
    x, y = int(x), int(y)
    for rx, ry, w, pen in runs:
        screen.pen = pen
        screen.rectangle(x + rx * scale, y + ry * scale, w * scale, scale)


# --- the room ---------------------------------------------------------------

def draw_room():
    screen.pen = WALL
    screen.rectangle(0, 0, WIDTH, FLOOR)
    screen.pen = WALL_STRIPE
    for x in range(8, WIDTH, 32):
        screen.rectangle(x, 0, 12, FLOOR)
    # a window, so the dog has something to look out of
    screen.pen = FRAME
    screen.rectangle(222, 74, 72, 58)
    screen.pen = WINDOW
    screen.rectangle(226, 78, 31, 24)
    screen.rectangle(259, 78, 31, 24)
    screen.rectangle(226, 104, 31, 24)
    screen.rectangle(259, 104, 31, 24)
    screen.pen = BOARDS
    screen.rectangle(0, FLOOR, WIDTH, HEIGHT - FLOOR)
    screen.pen = BOARD_LINE
    screen.rectangle(0, FLOOR + 12, WIDTH, 1)
    screen.rectangle(0, FLOOR + 24, WIDTH, 1)
    for i, x in enumerate(range(20, WIDTH, 70)):
        screen.rectangle(x, FLOOR + 1 + (i % 2) * 12, 1, 11)
    screen.pen = SKIRTING
    screen.rectangle(0, FLOOR - 6, WIDTH, 6)


def write(saying, area, size, pen=TEXT, align=None):
    screen.font = text_font
    screen.pen = pen
    if align is None:
        screen.text(saying, area, size)
    else:
        screen.text(saying, area, size, align=align)


def hint(label):
    screen.font = hint_font
    screen.pen = TEXT
    width, _ = screen.measure_text(label)
    screen.text(label, (WIDTH - width) // 2, HEIGHT - 13)


# --- hearts floating up -----------------------------------------------------

hearts = []                 # [x, y, age, sway phase]
HEART_LIFE = 1.6


def add_heart(x, y):
    if len(hearts) < 24:
        hearts.append([x + random.uniform(-6, 6), y, 0.0, random.uniform(0, 6.3)])


def update_hearts(dt):
    for heart in hearts:
        heart[1] -= 34 * dt
        heart[2] += dt
    hearts[:] = [h for h in hearts if h[2] < HEART_LIFE]


def draw_hearts():
    for x, y, age, phase in hearts:
        draw_runs(HEART_RUNS, x + math.sin(age * 5 + phase) * 4, y, 2)


# --- choosing a dog --------------------------------------------------------

chosen = 1
pick_dogs = []
gap = (WIDTH - sum(dogs.COLS * s for s in PICK_SCALES)) / (len(PICK_SCALES) + 1)
left = gap
for breed, scale in zip(dogs.BREEDS, PICK_SCALES):
    pick_dogs.append(dogs.Dog(breed, scale, FLOOR, left + dogs.COLS * scale / 2))
    left += dogs.COLS * scale + gap

wag_clock = 0.0


def choosing(dt):
    global chosen, wag_clock
    if badge.pressed(BUTTON_LEFT):
        chosen = (chosen - 1) % len(pick_dogs)
    if badge.pressed(BUTTON_RIGHT):
        chosen = (chosen + 1) % len(pick_dogs)
    if badge.pressed(BUTTON_SELECT):
        start_petting(dogs.BREEDS[chosen])
        return

    wag_clock += dt
    draw_room()
    write("Dog Petting Simulator", rect(0, 10, WIDTH, 26), BIG, align=image.CENTER)
    write("who wants some love?", rect(0, 36, WIDTH, 20), SMALL, MUTED, image.CENTER)
    for i, dog in enumerate(pick_dogs):
        picked = i == chosen
        dog.mood = dogs.HAPPY if picked else dogs.CALM
        dog.frame = int(wag_clock / 0.1) if picked else 0
        dog.draw()
        middle = dog.x + dog.w / 2
        size = dog.breed.size
        pen = LOVE_BRIGHT if picked else MUTED
        screen.font = hint_font
        screen.pen = pen
        width, _ = screen.measure_text(size)
        screen.text(size, int(middle - width / 2), FLOOR + 5)
        if picked:
            bob = math.sin(wag_clock * 5) * 2
            draw_runs(HEART_RUNS, middle - 5, dog.top() - 16 + bob, 2)
            write(dog.breed.name, rect(0, 58, WIDTH, 24), BIG, LOVE_BRIGHT, image.CENTER)
    hint("left/right: choose   select: pet")


# --- petting -----------------------------------------------------------------

dog = None
love = 0.0
hand_u = 0.5                # where along the back the hand is
last_pet = -10.0            # clock time of the last stroke or pat
pat = None                  # seconds into a pat on the head, or None
trick = None
last_trick = None
ball = None
fetch = None                # a game of fetch under way, or None
clock = 0.0
heart_timer = 0.0


def start_petting(breed):
    global dog, love, hand_u, pat, trick, last_pet, ball, fetch
    dog = dogs.Dog(breed, breed.scale, FLOOR, WIDTH / 2 - 20)
    ball = dogs.Ball(dog, WIDTH)
    fetch = None
    love = 0.0
    hand_u = 0.5
    pat = None
    trick = None
    last_pet = -10.0
    hearts[:] = []


def petting_input(dt):
    """Strokes and pats; returns where the hand is."""
    global hand_u, love, last_pet, pat
    if pat is None:
        moved = 0.0
        if badge.held(BUTTON_LEFT):
            moved -= HAND_SPEED * dt
        if badge.held(BUTTON_RIGHT):
            moved += HAND_SPEED * dt
        before = hand_u
        hand_u = min(1.0, max(0.0, hand_u + moved))
        if moved:
            # holding against the end of the back still counts as a rub
            love += max(abs(hand_u - before), HAND_SPEED * dt * 0.5) * STROKE_LOVE
            last_pet = clock
        if badge.pressed(BUTTON_SELECT):
            pat = 0.0
            love += PAT_LOVE
            last_pet = clock

    if pat is not None:
        pat += dt
        x, y = dog.head()
        touch = abs(math.cos(math.pi * min(pat / PAT_TIME, 1)))
        hy = y - HAND_H + 3 - touch * 12
        if pat >= PAT_TIME:
            pat = None
        return x, hy, touch < 0.3

    x, y = dog.back(hand_u)
    stroking = clock - last_pet < 0.1
    hy = y - HAND_H + 3 - (0 if stroking else 8)
    return x, hy, stroking


def petting(dt):
    global dog, love, trick, last_trick, clock, heart_timer, hand_u, fetch, last_pet
    clock += dt
    if badge.pressed(BUTTON_BACK):
        dog = None
        hearts[:] = []
        return

    hand = None
    if fetch is not None:
        fetch.update(dt)
        heart_timer += dt
        if fetch.stage == "drop" and heart_timer > 0.25:
            heart_timer = 0.0
            hx, hy = dog.head()
            add_heart(hx - 5, hy - 10)
        if fetch.done():
            fetch.finish()
            fetch = None
            love = min(1.0, love + FETCH_LOVE)
            last_pet = clock
            hand_u = 0.5
    elif trick is None:
        hand = petting_input(dt)
        happy = clock - last_pet < HAPPY_FOR
        dog.pose = "stand"
        dog.mood = dogs.HAPPY if happy else dogs.CALM
        dog.frame = int(clock / (0.09 if happy else 0.4))
        if not happy:
            love = max(0.0, love - DECAY * dt)
        heart_timer += dt
        if happy and heart_timer > 0.18:
            heart_timer = 0.0
            add_heart(hand[0] - 5, hand[1] - 6)
        if love >= 1.0:
            love = 1.0
            trick = dogs.random_trick(dog, WIDTH, last_trick)
            last_trick = type(trick)
        elif badge.pressed(BUTTON_UP):
            # thrown from wherever the hand is
            fetch = dogs.Fetch(dog, ball, hand[0] - HAND_W / 2, hand[1])
            hand = None
    else:
        trick.update(dt)
        heart_timer += dt
        if heart_timer > 0.3 and -dog.w < dog.x < WIDTH:
            heart_timer = 0.0
            hx, hy = dog.head()
            add_heart(hx - 5, hy - 10)
        # the meter drains while the dog shows off
        love = max(0.0, 1.0 - trick.t / trick.TIME) if not isinstance(trick, dogs.Zoomies) \
            else max(0.0, 1.0 - trick.laps / (trick.LAPS + 1))
        if trick.done():
            trick.finish()
            trick = None
            love = 0.0
            hand_u = 0.5

    update_hearts(dt)

    draw_room()
    draw_meter()
    draw_throw_button(trick is None and fetch is None)
    busy = trick or fetch
    if busy:
        write(busy.caption(), rect(PAD, 58, WIDTH - PAD * 2, 44), BIG, TEXT, image.CENTER)
    dog.draw()
    ball.draw()
    if hand is not None:
        x, y, _ = hand
        draw_runs(HAND_RUNS, x - HAND_W / 2, y, HAND_SCALE)
    draw_hearts()
    if not busy:
        hint("left/right: stroke   select: pat   back: dogs")


BALL_ICON = dogs.runs(dogs.BALL, False, dogs.BALL_PALETTE)
BALL_ICON_GREY = dogs.runs(dogs.BALL, False, {"g": GREYED, "W": METER_BACK})


def draw_throw_button(ready):
    """Up throws the ball; greyed out while the ball is away."""
    left, top, width, height = PAD, 38, 112, 18
    screen.pen = LOVE if ready else METER_BACK
    screen.rectangle(left, top, width, height)
    draw_runs(BALL_ICON if ready else BALL_ICON_GREY, left + 4, top + 3, 2)
    screen.font = hint_font
    screen.pen = TEXT if ready else GREYED
    screen.text("up: throw ball", left + 20, top + 5)


def draw_meter():
    write(dog.breed.name, rect(PAD, 8, 110, 26), BIG)
    left, top, width, height = 128, 14, WIDTH - 128 - PAD, 14
    draw_runs(HEART_RUNS, left - 2, top + 2, 2)
    left += 14
    width -= 14
    screen.pen = METER_BACK
    screen.rectangle(left, top, width, height)
    full = trick is not None and int(clock * 8) % 2
    screen.pen = LOVE_BRIGHT if full else LOVE
    screen.rectangle(left + 2, top + 2, int((width - 4) * love), height - 4)


# --- the loop ------------------------------------------------------------------

while True:
    dt = min(badge.ticks_delta / 1000, 0.1)
    if dog is None:
        choosing(dt)
    else:
        petting(dt)
    badge.update()
