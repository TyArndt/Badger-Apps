"""
The dogs: three breeds, their poses, and the tricks they do once they're
loved enough.

Every pose is a 24 x 16 grid of letters, facing right, drawn at a whole-number
scale (bigger dogs, bigger scale). The letters are looked up in a palette made
for each breed and mood, so one set of drawings covers every dog:

  b t  fur (t is the tail)      w  pale patches: chest, muzzle, paws
  k    nose                     c  collar
  o    open eye                 h  closed, happy eye (a little ^)
  E    pointy ear               F  floppy ear (each breed shows one or other)
  g    tongue                   x  an eye that is playing dead
"""

import math
import random

COLS, ROWS = 24, 16

INK = color.rgb(24, 20, 20)
TONGUE = color.rgb(240, 110, 130)

# moods pick the eyes and tongue
CALM, HAPPY, PANTING = range(3)


class Breed:
    def __init__(self, size, name, scale, fur, patch, ear, collar, pointy):
        self.size = size            # "small", "medium" or "big"
        self.name = name
        self.scale = scale          # screen pixels per sprite pixel
        self.fur = fur
        self.patch = patch
        self.ear = ear
        self.collar = collar
        self.pointy = pointy        # pointy ears up, or floppy ones down


BREEDS = (
    Breed("small", "Peanut", 3,
          color.rgb(214, 158, 96), color.rgb(246, 228, 200),
          color.rgb(176, 116, 64), color.rgb(60, 140, 230), True),
    Breed("medium", "Biscuit", 4,
          color.rgb(156, 96, 52), color.rgb(240, 236, 228),
          color.rgb(92, 56, 30), color.rgb(220, 50, 60), False),
    Breed("big", "Bear", 6,
          color.rgb(232, 186, 104), color.rgb(250, 236, 200),
          color.rgb(200, 146, 72), color.rgb(40, 170, 90), False),
)


# --- the drawings --------------------------------------------------------

HEAD = (
    ".................E......",
    ".................EE.....",
    "................bbbbb...",
    "...............FFbbhbb..",
    "...............FFbhohbbb",
    "...............FFbbbbwwk",
    "...............FFbbbwwww",
)

BODY = (
    "...bbbbbbbbbbbbcbbbb.g..",
    "..bbbbbbbbbbbbbcwww.....",
    "..bbbbbbbbbbbbbbwww.....",
    "..bbbbbbbbbbbbbbbww.....",
    "...bbbbbbbbbbbbbbb......",
)

STANDING_LEGS = (
    "...bb.bb......bb.bb.....",
    "...bb.bb......bb.bb.....",
    "...bb.bb......bb.bb.....",
    "...ww.ww......ww.ww.....",
)

RUNNING_LEGS = (
    (   # stretched out
        "..bb...........bbbb.....",
        ".bb..............bbb....",
        "bb................bbb...",
        "ww..................ww..",
    ),
    (   # gathered underneath
        "....bbb.....bbb.........",
        ".....bbb...bbb..........",
        "......bbb.bbb...........",
        "......ww...ww...........",
    ),
)

SITTING = (
    "............bbbcbbbb.g..",
    "..........bbbbbcwww.....",
    ".........bbbbbbbwww.....",
    "........bbbbbbbbbww.....",
    ".......bbbbbbbbbbb......",
    "......bbbbbbbbb.bb......",
    "......bbbbbbbbb.bb......",
)
SITTING_TAIL = (
    (   # tail swept one way along the floor...
        "......bbbbbbbb..bb......",
        "ttttwwwwbbbbb...ww......",
    ),
    (   # ...and the other
        "..ttttbbbbbbbb..bb......",
        "....wwwwbbbbb...ww......",
    ),
)

LYING = (
    "...bbbbbbbbbbbbFFbbbbwwk",
    "..bbbbbbbbbbbbbFFbbbwwww",
    "..bbbbbbbbbbbbbbcbbbb.g.",
    "..bbbbbbbbbbbbbbbbbbbbb.",
    "...wwbbbbbbbbbbbbbbwwww.",
)

PLAYING_DEAD = (
    "....w..w.....w..w.......",
    "....b..b.....b..b.......",
    "....b..b.....b..b.......",
    "....b..b.....b..b.......",
    "...bwwwwwwwwwwwwwb......",
    "..bbbbbbbbbbbbbbbbc.....",
    "..bbbbbbbbbbbbbbbbcbbbb.",
    "...bbbbbbbbbbbbbbbFbxbbw",
    "...................bbwwk",
    "....................g...",
)

EMPTY = "." * COLS

# tails, laid over the first few columns: {row: letters}, "." keeps what's there
WAG = (
    {3: "t...", 4: ".t..", 5: ".tt.", 6: "..tt"},
    {1: "..t.", 2: "..t.", 3: "..t.", 4: "..t.", 5: "..tt", 6: "...t"},
)
STREAMING = {5: "tt..", 6: ".ttt"}
LYING_WAG = ({12: "tt.."}, {11: "t...", 12: ".t.."})
TWITCH = ({12: "tt.."}, {11: "tt.."})


def with_tail(rows, tail):
    rows = list(rows)
    for y, over in tail.items():
        row = rows[y]
        rows[y] = "".join(o if o != "." else r for o, r in zip(over, row)) + row[len(over):]
    return tuple(rows)


STAND = tuple(with_tail(HEAD + BODY + STANDING_LEGS, t) for t in WAG)
RUN = tuple(with_tail(HEAD + BODY + legs, STREAMING) for legs in RUNNING_LEGS)
SIT = tuple(HEAD + SITTING + tail for tail in SITTING_TAIL)
LIE = tuple(with_tail((EMPTY,) * 6 + HEAD[:5] + LYING, t) for t in LYING_WAG)
DEAD = tuple(with_tail((EMPTY,) * 6 + PLAYING_DEAD, t) for t in TWITCH)

POSES = {"stand": STAND, "run": RUN, "sit": SIT, "lie": LIE, "dead": DEAD}

# where the back and head are, in sprite pixels, for the petting hand
BACK_FROM, BACK_TO, BACK_TOP = 3, 14, 7
HEAD_X, HEAD_TOP = 18.5, 2


def runs(rows, flip, palette):
    """Turn rows of letters into (x, y, width, colour) runs, in sprite pixels."""
    out = []
    for y, row in enumerate(rows):
        if flip:
            # MicroPython strings can't be sliced with a step, so no [::-1]
            row = "".join(reversed(list(row)))
        x = 0
        while x < len(row):
            ch = row[x]
            end = x + 1
            while end < len(row) and row[end] == ch:
                end += 1
            pen = palette.get(ch)
            if pen is not None:
                out.append((x, y, end - x, pen))
            x = end
    return out


def palette(breed, mood):
    fur = breed.fur
    return {
        "b": fur, "t": fur, "w": breed.patch, "k": INK, "c": breed.collar, "x": INK,
        "E": breed.ear if breed.pointy else None,
        "F": None if breed.pointy else breed.ear,
        "o": fur if mood == HAPPY else INK,
        "h": INK if mood == HAPPY else fur,
        "g": None if mood == CALM else TONGUE,
    }


# --- a dog on the floor ---------------------------------------------------

class Dog:
    def __init__(self, breed, scale, floor, centre):
        self.breed = breed
        self.s = scale
        self.w = COLS * scale
        self.h = ROWS * scale
        self.floor = floor
        self.home = centre - self.w / 2     # left edge when standing in the middle
        self.x = self.home
        self.hop = 0.0                      # how far off the floor, for bounces
        self.dir = 1
        self.pose = "stand"
        self.frame = 0
        self.mood = CALM
        self.palettes = [palette(breed, m) for m in (CALM, HAPPY, PANTING)]
        self.cache = {}

    def top(self):
        return self.floor - self.h - int(self.hop)

    def back(self, u):
        """Screen x, y on the dog's back, u from tail (0) to neck (1)."""
        col = BACK_FROM + u * (BACK_TO - BACK_FROM)
        return self.screen_x(col), self.top() + BACK_TOP * self.s

    def head(self):
        return self.screen_x(HEAD_X), self.top() + HEAD_TOP * self.s

    def screen_x(self, col):
        if self.dir < 0:
            col = COLS - col
        return self.x + col * self.s

    def draw(self):
        key = (self.pose, self.frame % 2, self.dir < 0, self.mood)
        frame = self.cache.get(key)
        if frame is None:
            frame = runs(POSES[self.pose][self.frame % 2], self.dir < 0, self.palettes[self.mood])
            self.cache[key] = frame
        s = self.s
        ox, oy = int(self.x), self.top()
        for x, y, w, pen in frame:
            screen.pen = pen
            screen.rectangle(ox + x * s, oy + y * s, w * s, s)


# --- tricks ---------------------------------------------------------------

class Trick:
    """Something the dog does on its own once the love meter fills."""
    TIME = 3.0
    POSE = "stand"
    FRAME_TIME = 0.15

    def __init__(self, dog, width):
        self.dog = dog
        self.width = width
        self.t = 0.0

    def caption(self):
        return ""

    def update(self, dt):
        self.t += dt
        dog = self.dog
        dog.pose = self.POSE
        dog.mood = PANTING
        dog.frame = int(self.t / self.FRAME_TIME)
        self.move(dt)

    def move(self, dt):
        """Tricks that travel or bounce override this; the rest stay put."""

    def done(self):
        return self.t >= self.TIME

    def finish(self):
        dog = self.dog
        dog.pose = "stand"
        dog.hop = 0.0
        dog.dir = 1
        dog.x = dog.home


class Sit(Trick):
    POSE = "sit"
    TIME = 3.0
    FRAME_TIME = 0.12

    def caption(self):
        return "%s sits like a good dog" % self.dog.breed.name


class LieDown(Trick):
    POSE = "lie"
    TIME = 3.5
    FRAME_TIME = 0.3

    def caption(self):
        return "%s lies down" % self.dog.breed.name


class PlayDead(Trick):
    POSE = "dead"
    TIME = 4.0
    FRAME_TIME = 0.5            # a slow twitch of the tail gives the game away

    def caption(self):
        return "bang! %s plays dead" % self.dog.breed.name

    def update(self, dt):
        super().update(dt)
        self.dog.mood = CALM


class Spin(Trick):
    TIME = 2.4
    FRAME_TIME = 0.08

    def caption(self):
        return "%s spins in circles!" % self.dog.breed.name

    def move(self, dt):
        self.dog.dir = 1 if int(self.t / 0.16) % 2 == 0 else -1
        self.dog.hop = abs(math.sin(self.t * 10)) * self.dog.s


class Zoomies(Trick):
    POSE = "run"
    FRAME_TIME = 0.07
    SPEED = 300                 # screen pixels a second
    LAPS = 4

    def __init__(self, dog, width):
        super().__init__(dog, width)
        self.laps = 0
        self.dog.dir = random.choice((1, -1))

    def caption(self):
        return "%s has the ZOOMIES!" % self.dog.breed.name

    def target(self):
        dog = self.dog
        if self.laps >= self.LAPS:
            return dog.home
        # run right off the screen before turning
        return self.width + dog.w * 0.2 if dog.dir > 0 else -dog.w * 1.2

    def move(self, dt):
        dog = self.dog
        goal = self.target()
        dog.x += dog.dir * self.SPEED * dt
        dog.hop = abs(math.sin(self.t * 16)) * dog.s * 2
        if (dog.x - goal) * dog.dir >= 0:
            if self.laps >= self.LAPS:
                dog.x = goal
                self.laps += 1
            else:
                self.laps += 1
                dog.dir = -dog.dir
                if self.laps >= self.LAPS and (dog.home - dog.x) * dog.dir < 0:
                    dog.dir = -dog.dir

    def done(self):
        return self.laps > self.LAPS


TRICKS = (Zoomies, Sit, LieDown, PlayDead, Spin)


# --- fetch ------------------------------------------------------------------

BALL = (
    ".gggg.",
    "ggggWg",
    "gggWgg",
    "ggWggg",
    "gWgggg",
    ".gggg.",
)
BALL_PALETTE = {"g": color.rgb(206, 232, 60), "W": color.rgb(250, 250, 240)}
MOUTH_X, MOUTH_Y = 23.5, 6.5    # where the dog carries the ball, in sprite pixels


class Ball:
    GRAVITY = 520

    def __init__(self, dog, width):
        self.s = max(1, dog.s // 2)     # sized to suit the dog's mouth
        self.size = len(BALL) * self.s
        self.runs = runs(BALL, False, BALL_PALETTE)
        self.width = width
        self.floor = dog.floor - self.size / 2
        # its spot on the floor, just in front of the dog's front paws
        self.home = dog.home + dog.w + self.size / 2 + 2
        self.x, self.y = self.home, self.floor
        self.vx = self.vy = 0.0

    def fly(self, dt):
        self.vy += self.GRAVITY * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= self.floor:
            self.y = self.floor
            if self.vy > 60:
                self.vy = -self.vy * 0.45       # bounce
                self.vx *= 0.75
            else:
                self.vy = 0.0
                self.vx *= max(0.0, 1 - 2.5 * dt)  # rolling to a stop
        half = self.size / 2
        if self.x < half or self.x > self.width - half:
            self.x = min(self.width - half, max(half, self.x))
            self.vx = -self.vx * 0.6            # off the skirting board

    def low(self):
        return self.y > self.floor - self.size * 2

    def draw(self):
        s = self.s
        ox, oy = int(self.x - self.size / 2), int(self.y - self.size / 2)
        for x, y, w, pen in self.runs:
            screen.pen = pen
            screen.rectangle(ox + x * s, oy + y * s, w * s, s)


class Fetch:
    """Throw the ball; the dog chases it down and brings it back."""
    SPEED = 230                 # how fast the dog runs, screen pixels a second
    WATCH = 0.35                # seconds the dog watches it go before running
    PRAISE = 1.6                # seconds of tail wagging once it's dropped

    def __init__(self, dog, ball, x, y):
        self.dog = dog
        self.ball = ball
        ball.x, ball.y = x, y
        # a lob to one side or the other
        ball.vx = random.uniform(170, 250) * random.choice((1, -1))
        ball.vy = -random.uniform(200, 260)
        self.stage = "chase"
        self.t = 0.0            # seconds into this stage
        self.run = 0.0

    def caption(self):
        name = self.dog.breed.name
        if self.stage == "chase":
            return "go get it, %s!" % name
        if self.stage == "return":
            return "%s brings it back" % name
        return "good dog, %s!" % name

    def mouth(self):
        dog = self.dog
        return dog.screen_x(MOUTH_X), dog.top() + MOUTH_Y * dog.s

    def centre(self):
        return self.dog.x + self.dog.w / 2

    def step(self, dt, goal):
        """Run toward goal (the dog's left edge); True once there."""
        dog = self.dog
        gap = goal - dog.x
        if abs(gap) <= self.SPEED * dt:
            dog.x = goal
            return True
        dog.dir = 1 if gap > 0 else -1
        dog.x += dog.dir * self.SPEED * dt
        self.running(dt)
        return False

    def running(self, dt):
        dog = self.dog
        self.run += dt
        dog.pose = "run"
        dog.frame = int(self.run / 0.08)
        dog.hop = abs(math.sin(self.run * 14)) * dog.s

    def standing(self, wag):
        dog = self.dog
        dog.pose = "stand"
        dog.hop = 0.0
        dog.frame = int(self.t / wag)

    def update(self, dt):
        self.t += dt
        dog, ball = self.dog, self.ball
        dog.mood = PANTING

        if self.stage == "chase":
            ball.fly(dt)
            if self.t < self.WATCH:
                dog.dir = 1 if ball.x > self.centre() else -1
                self.standing(0.1)
                return
            dog.dir = 1 if ball.x > self.centre() else -1
            mouth, _ = self.mouth()
            if (ball.x - mouth) * dog.dir > 0:
                # still ahead of its nose: run for it
                dog.x += dog.dir * self.SPEED * dt
                self.running(dt)
            elif ball.low():
                # between its chest and its nose, and near the floor: got it
                self.stage, self.t = "return", 0.0
            else:
                self.standing(0.1)      # waiting under it for it to come down
        elif self.stage == "return":
            if self.step(dt, dog.home):
                dog.dir = 1
                self.standing(0.08)
                self.stage, self.t = "drop", 0.0
                ball.vx, ball.vy = 25.0, 0.0
            ball.x, ball.y = self.mouth()
        else:
            # drops it at its feet and waits, wagging, for the next throw
            dog.mood = HAPPY
            self.standing(0.08)
            ball.fly(dt)

    def done(self):
        return self.stage == "drop" and self.t >= self.PRAISE

    def finish(self):
        dog = self.dog
        dog.dir = 1
        dog.x = dog.home
        dog.hop = 0.0
        dog.pose = "stand"


def random_trick(dog, width, last=None):
    choices = [t for t in TRICKS if t is not last]
    return random.choice(choices)(dog, width)
