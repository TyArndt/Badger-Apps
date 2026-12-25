"""
Dad doing yard work along the bottom of the screen, while the jokes load.

Each scene walks dad across, clearing the ground behind his tool. Once he is
off the edge the ground fills back in (grass grows, leaves fall, a blizzard
blows through) and he comes back the other way.

  RainScene    spring: walking in a slicker through rain and lightning
  MowScene     summer: mowing the lawn
  BlowerScene  fall: a leaf blower whooshing the leaves on ahead of him
  ShovelScene  winter: pushing snow, in a snowsuit, into a growing mound

SEASONS lists them in order; make(index, ...) builds one.
"""

import math
import random

PIXEL = 2                   # screen pixels per sprite pixel
SPRITE_COLS = 22
SPRITE_ROWS = 16


def runs(rows, flip, palette):
    """Turn rows of letters into (x, y, width, colour) rectangles."""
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
            if ch != ".":
                out.append((x * PIXEL, y * PIXEL, (end - x) * PIXEL, palette[ch]))
            x = end
    return out


def shaggy(count, low, high, seed):
    """Repeatable random heights, so the ground looks the same every pass."""
    out = []
    for _ in range(count):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        out.append(low + (seed >> 16) % (high - low + 1))
    return out


class Scene:
    """Walks dad back and forth; subclasses draw the ground and weather.

    TOP and LEGS are the sprite (facing right), PALETTE maps its letters to
    colours, TOOL_X is where his tool meets the ground, in screen pixels from
    the sprite's left edge when facing right.
    """
    TOP = ()
    LEGS = ((), ())
    PALETTE = {}
    TOOL_X = 34
    SPEED = 36              # pixels a second
    STEP_TIME = 0.18        # seconds per leg frame

    def __init__(self, width, height):
        self.width = width
        self.ground = height - 8
        self.bottom = height
        self.w = SPRITE_COLS * PIXEL
        self.h = SPRITE_ROWS * PIXEL
        self.frames = [
            [runs(self.TOP + legs, flip, self.PALETTE) for legs in self.LEGS]
            for flip in (False, True)
        ]
        self.dir = 1                # 1 = heading right, -1 = heading left
        self.x = -self.w            # left edge of the sprite
        self.start_x = self.x
        self.refill = None          # seconds into refilling, or None while working
        self.step = 0.0

    # --- where the work has got to --------------------------------------

    def tool_at(self):
        """Screen x where the tool meets the ground."""
        if self.dir > 0:
            return self.x + self.TOOL_X
        return self.x + self.w - self.TOOL_X

    def cleared(self, x):
        """Has the tool already passed x on this pass?"""
        if self.dir > 0:
            return x < self.tool_at()
        return x > self.tool_at()

    def travelled(self):
        return abs(self.x - self.start_x)

    # --- the walk -------------------------------------------------------

    def update(self, dt):
        self.always(dt)
        if self.refill is not None:
            self.refill += dt
            self.refilling(dt)
            if self.refilled():
                self.refill = None
                self.dir = -self.dir
                self.x = self.width if self.dir < 0 else -self.w
                self.start_x = self.x
                self.restart()
            return
        self.x += self.SPEED * self.dir * dt
        self.step += dt
        self.working(dt)
        if self.x > self.width or self.x < -self.w:
            self.refill = 0.0
            self.start_refill()

    def draw(self):
        self.draw_ground()
        if self.refill is None:
            self.draw_back()
            frame = self.frames[self.dir < 0][int(self.step / self.STEP_TIME) % 2]
            ox = int(self.x)
            oy = self.ground + 2 - self.h
            for x, y, w, pen in frame:
                screen.pen = pen
                screen.rectangle(ox + x, oy + y, w, PIXEL)
            self.draw_front()
        self.draw_air()

    # --- hooks ----------------------------------------------------------

    def always(self, dt):
        """Every frame, working or refilling, e.g. weather that never stops."""

    def working(self, dt):
        pass

    def start_refill(self):
        pass

    def refilling(self, dt):
        pass

    def refilled(self):
        return True

    def restart(self):
        pass

    def draw_ground(self):
        pass

    def draw_back(self):
        """Drawn behind dad, e.g. the leaves gathered at his feet."""

    def draw_front(self):
        """Drawn over dad, e.g. the pile in front of his tool."""

    def draw_air(self):
        """Drawn last, e.g. things falling from the sky."""


# --- mowing --------------------------------------------------------------

class MowScene(Scene):
    TOP = (
        "...cccc...............",
        "..cccccccc............",
        "..hssssss.............",
        "..hsssess.............",
        "..hsssmmm.............",
        "...ssss...............",
        "...pppppp.............",
        "..pppppppss...........",
        "..pppppp..ssk.........",
        "..pppppp.....k........",
        "...bbbbb......k.......",
        "...bbbbb.......k......",
    )
    LEGS = (
        (   # mid stride
            "...s..s........rrrrr..",
            "..s....s.....rrrrrrrr.",
            "..w....w.....RRRRRRRR.",
            ".dd....dd....oo....oo.",
        ),
        (   # feet together
            "....ss.........rrrrr..",
            "....ss.......rrrrrrrr.",
            "....ww.......RRRRRRRR.",
            "...dddd......oo....oo.",
        ),
    )
    PALETTE = {
        "c": color.rgb(52, 92, 168),    # cap
        "h": color.rgb(96, 64, 40),     # hair
        "s": color.rgb(236, 188, 150),  # skin
        "e": color.rgb(30, 30, 30),     # eye
        "m": color.rgb(96, 64, 40),     # moustache
        "p": color.rgb(214, 70, 70),    # polo shirt
        "b": color.rgb(196, 170, 120),  # khaki shorts
        "w": color.rgb(245, 245, 245),  # socks pulled up high
        "d": color.rgb(60, 50, 45),     # shoes
        "k": color.rgb(150, 150, 150),  # mower handle
        "r": color.rgb(230, 60, 40),    # mower
        "R": color.rgb(160, 36, 26),    # mower deck
        "o": color.rgb(20, 20, 20),     # wheels
    }
    TOOL_X = 17 * PIXEL                 # the blade, under the middle of the deck

    GROW_TIME = 2.0
    GAP = 3
    SHORT = 2
    TALL = color.rgb(46, 150, 66)
    TIP = color.rgb(80, 190, 90)
    CUT = color.rgb(110, 205, 110)
    SOIL = color.rgb(34, 96, 44)

    def __init__(self, width, height):
        super().__init__(width, height)
        self.blades = shaggy(width // self.GAP + 1, 6, 10, 7)

    def refilled(self):
        return self.refill >= self.GROW_TIME

    def draw_ground(self):
        screen.pen = self.SOIL
        screen.rectangle(0, self.ground, self.width, self.bottom - self.ground)
        growth = None if self.refill is None else self.refill / self.GROW_TIME
        for i, tall in enumerate(self.blades):
            x = i * self.GAP
            if growth is not None:
                h = self.SHORT + (tall - self.SHORT) * growth
                cut = growth < 0.6
            elif self.cleared(x):
                h, cut = self.SHORT, True
            else:
                h, cut = tall, False
            h = int(h)
            if cut:
                screen.pen = self.CUT
                screen.rectangle(x, self.ground - h, 2, h)
            else:
                screen.pen = self.TALL
                screen.rectangle(x, self.ground - h, 2, h)
                screen.pen = self.TIP
                screen.rectangle(x, self.ground - h, 2, 2)


# --- leaf blowing --------------------------------------------------------

LEAF_COLOURS = (
    color.rgb(235, 130, 40),
    color.rgb(205, 64, 40),
    color.rgb(240, 190, 60),
    color.rgb(160, 96, 44),
)

# a leaf is [x, y, vx, vy, colour, flutter phase]; one with vx and vy both 0
# is lying on the ground
X, Y, VX, VY, COLOUR, PHASE = range(6)


class BlowerScene(Scene):
    # dad walks along with a leaf blower, its nozzle aimed at the ground ahead
    TOP = (
        "...cccc...............",
        "..cccccccc............",
        "..hssssss.............",
        "..hsssess.............",
        "..hsssmmm.............",
        "...ssss...............",
        "...pPpPpP.............",
        "..pPpPpPpss...........",
        "..PpPpPp..sBBB........",
        "..pPpPpP..BBBBTT......",
        "...jjjjj..BB....TT....",
        "...jjjjj..........TT..",
    )
    LEGS = (
        (   # mid stride
            "...j..j.............TT",
            "..j....j..............",
            "..j....j..............",
            ".dd....dd.............",
        ),
        (   # feet together
            "....jj..............TT",
            "....jj................",
            "....jj................",
            "...dddd...............",
        ),
    )
    PALETTE = {
        "c": color.rgb(232, 120, 30),   # orange beanie
        "h": color.rgb(96, 64, 40),     # hair
        "s": color.rgb(236, 188, 150),  # skin
        "e": color.rgb(30, 30, 30),     # eye
        "m": color.rgb(96, 64, 40),     # moustache
        "p": color.rgb(190, 40, 40),    # flannel shirt
        "P": color.rgb(60, 24, 24),     # its check
        "j": color.rgb(60, 90, 150),    # jeans
        "d": color.rgb(110, 70, 40),    # work boots
        "B": color.rgb(240, 150, 30),   # blower
        "T": color.rgb(120, 120, 120),  # its tube
    }
    TOOL_X = SPRITE_COLS * PIXEL    # the nozzle, at the sprite's front edge
    SPEED = 28

    LEAVES = 60                     # how many fall each time
    FALL_TIME = 2.5                 # seconds over which they start falling
    BLAST = 60                      # how far ahead the air reaches, in pixels
    PUSH = 1100                     # forward push at the nozzle, pixels/s^2
    LIFT = 1150                     # upward push at the nozzle, pixels/s^2
    GRAVITY = 320
    DRAG = 2.5                      # how fast flying leaves lose speed
    CEILING = 70                    # highest a leaf flies above the ground
    GRASS = color.rgb(92, 120, 56)
    SOIL = color.rgb(70, 56, 36)
    AIR = color.rgb(150, 170, 190)

    def __init__(self, width, height):
        super().__init__(width, height)
        self.rest = self.ground - 2     # y of a leaf lying on the ground
        self.leaves = [self.new_leaf(random.uniform(0, width), self.rest)
                       for _ in range(self.LEAVES)]
        self.falling = []           # leaves still drifting down from the sky
        self.dropped = 0

    def new_leaf(self, x, y):
        return [x, y, 0.0, 0.0, random.choice(LEAF_COLOURS), random.uniform(0, 6.3)]

    def nozzle(self):
        return self.tool_at()

    def always(self, dt):
        # leaves keep flying after dad has gone off the edge
        blowing = self.refill is None
        nozzle = self.nozzle()
        kept = []
        for leaf in self.leaves:
            ahead = (leaf[X] - nozzle) * self.dir
            if blowing and 0 <= ahead < self.BLAST:
                strength = 1 - ahead / self.BLAST
                leaf[VX] += self.dir * self.PUSH * strength * dt
                leaf[VY] -= self.LIFT * strength * random.uniform(0.3, 1.5) * dt
            if leaf[VX] or leaf[VY]:
                leaf[VY] += self.GRAVITY * dt
                slow = max(0.0, 1 - self.DRAG * dt)
                leaf[VX] *= slow
                leaf[X] += leaf[VX] * dt
                leaf[Y] = max(self.rest - self.CEILING, leaf[Y] + leaf[VY] * dt)
                if leaf[Y] >= self.rest:
                    # landed: it lies there until the air reaches it again
                    leaf[Y] = self.rest
                    leaf[VX] = leaf[VY] = 0.0
            if -8 < leaf[X] < self.width + 8:
                kept.append(leaf)
        self.leaves = kept

    def start_refill(self):
        self.dropped = 0

    def refilling(self, dt):
        due = min(self.LEAVES, int(self.LEAVES * self.refill / self.FALL_TIME))
        while self.dropped < due:
            self.dropped += 1
            leaf = self.new_leaf(random.uniform(-10, self.width + 10), random.uniform(-30, -4))
            leaf[VY] = random.uniform(55, 85)       # its steady falling speed
            self.falling.append(leaf)
        still = []
        for leaf in self.falling:
            leaf[Y] += leaf[VY] * dt
            if leaf[Y] >= self.rest:
                x = leaf[X] + self.sway(leaf)
                if 0 <= x < self.width:
                    self.leaves.append(self.new_leaf(x, self.rest))
            else:
                still.append(leaf)
        self.falling = still

    def refilled(self):
        return self.dropped >= self.LEAVES and not self.falling

    def sway(self, leaf):
        return math.sin(leaf[Y] / 14 + leaf[PHASE]) * 7

    def draw_leaf(self, leaf, x):
        screen.pen = leaf[COLOUR]
        if leaf[Y] >= self.rest:
            screen.rectangle(int(x), int(leaf[Y]), 3, 2)
        elif math.sin(leaf[Y] / 7 + leaf[X] / 9 + leaf[PHASE]) > 0:
            # it flips as it tumbles
            screen.rectangle(int(x), int(leaf[Y]), 3, 2)
        else:
            screen.rectangle(int(x), int(leaf[Y]), 2, 3)

    def draw_ground(self):
        screen.pen = self.SOIL
        screen.rectangle(0, self.ground, self.width, self.bottom - self.ground)
        screen.pen = self.GRASS
        screen.rectangle(0, self.ground - 2, self.width, 3)

    def draw_front(self):
        # gusts of air streaming out of the nozzle
        nozzle = self.nozzle()
        top = self.ground - 6
        screen.pen = self.AIR
        for i in range(5):
            run = (self.step * 140 + i * 13) % self.BLAST
            length = int(10 * (1 - run / self.BLAST)) + 2
            x = nozzle + self.dir * run
            if self.dir < 0:
                x -= length
            screen.rectangle(int(x), top + (i % 3) * 2 + int(run / 12), length, 1)

    def draw_air(self):
        for leaf in self.leaves:
            self.draw_leaf(leaf, leaf[X])
        for leaf in self.falling:
            self.draw_leaf(leaf, leaf[X] + self.sway(leaf))


# --- shovelling snow -----------------------------------------------------

class ShovelScene(Scene):
    TOP = (
        "....o.................",
        "...cccc...............",
        "..cccccc..............",
        "..hssess..............",
        "..hsssmm..............",
        "..fffffff.............",
        "..ppppppf.............",
        ".pppppppgg............",
        ".ppppppp..ggW.........",
        ".ppppppp.....W........",
        "..pppppp......W.......",
        "..pppppp.......W......",
    )
    LEGS = (
        (   # mid stride
            "..pp..pp........WB....",
            "..pp...pp........B....",
            "..pp...pp........BBBB.",
            ".ddd...ddd.......BBBB.",
        ),
        (   # feet together
            "...pppp.........WB....",
            "...pppp..........B....",
            "...pppp..........BBBB.",
            "..dddddd.........BBBB.",
        ),
    )
    PALETTE = {
        "o": color.rgb(245, 245, 245),  # pompom
        "c": color.rgb(200, 40, 50),    # knitted hat
        "h": color.rgb(96, 64, 40),     # hair
        "s": color.rgb(240, 196, 170),  # cold pink face
        "e": color.rgb(30, 30, 30),     # eye
        "m": color.rgb(96, 64, 40),     # moustache
        "f": color.rgb(240, 200, 40),   # scarf
        "p": color.rgb(40, 110, 200),   # puffy snowsuit
        "g": color.rgb(30, 30, 30),     # mittens
        "d": color.rgb(40, 34, 30),     # snow boots
        "W": color.rgb(170, 120, 70),   # wooden handle
        "B": color.rgb(150, 160, 175),  # shovel blade
    }
    TOOL_X = 20 * PIXEL
    SPEED = 26

    STORM_TIME = 3.2                # seconds of heavy snow
    FLAKES_PER_SECOND = 110
    WIND = 40                       # pixels a second, sideways
    GAP = 3
    SNOW = color.rgb(236, 242, 250)
    SHADE = color.rgb(184, 198, 222)
    PAVEMENT = color.rgb(70, 72, 80)
    MOUND_MAX = 24

    def __init__(self, width, height):
        super().__init__(width, height)
        self.depths = shaggy(width // self.GAP + 1, 9, 12, 11)
        self.flakes = []            # [x, y, speed]
        self.spawn_debt = 0.0

    def refilling(self, dt):
        if self.refill < self.STORM_TIME:
            self.spawn_debt += self.FLAKES_PER_SECOND * dt
            while self.spawn_debt >= 1:
                self.spawn_debt -= 1
                self.flakes.append([
                    random.uniform(-self.WIND * 3, self.width),
                    random.uniform(-20, -2),
                    random.uniform(90, 150),
                ])
        drift = self.WIND * dt
        still = []
        for flake in self.flakes:
            flake[0] += drift
            flake[1] += flake[2] * dt
            if flake[1] < self.ground - 6:
                still.append(flake)
        self.flakes = still

    def refilled(self):
        return self.refill >= self.STORM_TIME and not self.flakes

    def draw_ground(self):
        screen.pen = self.PAVEMENT
        screen.rectangle(0, self.ground, self.width, self.bottom - self.ground)
        depth_now = None if self.refill is None else min(1.0, self.refill / self.STORM_TIME)
        for i, full in enumerate(self.depths):
            x = i * self.GAP
            if depth_now is not None:
                h = int(full * depth_now)
            elif self.cleared(x):
                h = 1
            else:
                h = full
            if h <= 0:
                continue
            screen.pen = self.SHADE
            screen.rectangle(x, self.ground + 2 - h, self.GAP, h)
            screen.pen = self.SNOW
            screen.rectangle(x, self.ground + 2 - h, self.GAP, max(1, h - 2))

    def draw_front(self):
        # the snow piles up against the blade as he pushes
        h = min(self.MOUND_MAX, 6 + int(self.travelled() / 10))
        if h < 2:
            return
        front = self.tool_at() + self.dir * 4
        for k in range(0, h, 2):
            half = int(math.sqrt(h * h - k * k) * 0.8)
            screen.pen = self.SHADE if k == 0 else self.SNOW
            screen.rectangle(front - half + self.dir * half // 2, self.ground + 2 - k - 2, half * 2, 2)

    def draw_air(self):
        screen.pen = self.SNOW
        for x, y, speed in self.flakes:
            size = 3 if speed > 130 else 2
            screen.rectangle(int(x), int(y), size, size)


# --- walking in the rain -------------------------------------------------

class RainScene(Scene):
    TOP = (
        ".....yyyy.............",
        "...yyyyyyyy...........",
        "....hssss.............",
        "....hsses.............",
        "....hssmm.............",
        ".....ss...............",
        "....yyyyyy............",
        "...yyyyyyyy...........",
        "...yyYyyyyy...........",
        "...yyyyyyyys..........",
        "...yyYyyyyy...........",
        "...yyyyyyyy...........",
    )
    LEGS = (
        (   # mid stride
            "....j..j..............",
            "...j....j.............",
            "...g....g.............",
            "..gg....gg............",
        ),
        (   # feet together
            ".....jj...............",
            ".....jj...............",
            ".....gg...............",
            "....ggg...............",
        ),
    )
    PALETTE = {
        "y": color.rgb(245, 200, 40),   # slicker and rain hat
        "Y": color.rgb(170, 130, 20),   # toggles
        "h": color.rgb(96, 64, 40),     # hair
        "s": color.rgb(236, 188, 150),  # skin
        "e": color.rgb(30, 30, 30),     # eye
        "m": color.rgb(96, 64, 40),     # moustache
        "j": color.rgb(60, 90, 150),    # jeans
        "g": color.rgb(40, 120, 60),    # wellies
    }
    SPEED = 30
    TURN_TIME = 0.8                 # seconds off screen before he walks back

    DROP_COUNT = 90
    WIND = 25                       # pixels a second, sideways
    FLASH_EVERY = (3.0, 7.0)        # seconds between lightning, at random
    FLASH_TIME = 0.3
    SKY_TOP = 40                    # below the app's heading
    MUD = color.rgb(52, 60, 44)
    PUDDLE = color.rgb(70, 92, 120)
    RAIN = color.rgb(130, 160, 210)
    SPLASH = color.rgb(170, 195, 235)
    SKY_LIT = color.rgb(60, 66, 84)
    BOLT_COLOUR = color.rgb(250, 250, 210)

    def __init__(self, width, height):
        super().__init__(width, height)
        self.drops = [self.new_drop(random.uniform(-height, height)) for _ in range(self.DROP_COUNT)]
        self.splashes = []          # [x, seconds left]
        self.puddles = [(x, w) for x, w in ((30, 22), (120, 30), (230, 18), (290, 24))]
        self.until_flash = random.uniform(1.0, 3.0)
        self.flash = None           # seconds into a flash, or None
        self.bolt = []

    def new_drop(self, y):
        return [random.uniform(-self.WIND, self.width), y, random.uniform(220, 300)]

    def always(self, dt):
        landed = self.ground - 3
        for drop in self.drops:
            drop[0] += self.WIND * dt
            drop[1] += drop[2] * dt
            if drop[1] >= landed:
                if len(self.splashes) < 30:
                    self.splashes.append([drop[0], 0.12])
                drop[0], drop[1], drop[2] = self.new_drop(random.uniform(-20, 0))
        for splash in self.splashes:
            splash[1] -= dt
        self.splashes = [s for s in self.splashes if s[1] > 0]

        if self.flash is not None:
            self.flash += dt
            if self.flash >= self.FLASH_TIME:
                self.flash = None
                self.until_flash = random.uniform(*self.FLASH_EVERY)
        else:
            self.until_flash -= dt
            if self.until_flash <= 0:
                self.flash = 0.0
                self.bolt = self.new_bolt()

    def new_bolt(self):
        """A jagged path from the top of the screen down towards the ground."""
        x = random.uniform(40, self.width - 40)
        y = float(self.SKY_TOP)
        bottom = random.uniform(self.ground * 0.6, self.ground - 10)
        points = [(x, y)]
        while y < bottom:
            y += random.uniform(10, 22)
            x += random.uniform(-14, 14)
            points.append((x, min(y, bottom)))
        return points

    def refilled(self):
        return self.refill >= self.TURN_TIME

    def lit(self):
        # two quick flickers in each flash
        return self.flash is not None and (self.flash < 0.07 or 0.13 < self.flash < 0.24)

    def draw_ground(self):
        if self.lit():
            # light up the sky behind everything else
            screen.pen = self.SKY_LIT
            screen.rectangle(0, self.SKY_TOP, self.width, self.ground - self.SKY_TOP)
            screen.pen = self.BOLT_COLOUR
            for (x0, y0), (x1, y1) in zip(self.bolt, self.bolt[1:]):
                steps = int(max(abs(x1 - x0), abs(y1 - y0)) / 2) + 1
                for k in range(steps):
                    t = k / steps
                    screen.rectangle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), 2, 2)
        screen.pen = self.MUD
        screen.rectangle(0, self.ground - 1, self.width, self.bottom - self.ground + 1)
        screen.pen = self.PUDDLE
        for x, w in self.puddles:
            screen.rectangle(x, self.ground, w, 3)

    def draw_air(self):
        screen.pen = self.RAIN
        for x, y, _ in self.drops:
            # a slanted streak, leaning with the wind
            screen.rectangle(int(x), int(y), 1, 3)
            screen.rectangle(int(x) - 1, int(y) + 3, 1, 3)
        screen.pen = self.SPLASH
        for x, _ in self.splashes:
            screen.rectangle(int(x) - 2, self.ground - 2, 1, 1)
            screen.rectangle(int(x) + 2, self.ground - 2, 1, 1)
            screen.rectangle(int(x) - 1, self.ground - 1, 3, 1)


# the seasons in the order LEFT / RIGHT step through them
SEASONS = (
    ("spring", RainScene),
    ("summer", MowScene),
    ("fall", BlowerScene),
    ("winter", ShovelScene),
)


def make(index, width, height):
    """The scene for SEASONS[index], with its season's name."""
    name, kind = SEASONS[index % len(SEASONS)]
    return name, kind(width, height)


def random_index():
    return random.randrange(len(SEASONS))
