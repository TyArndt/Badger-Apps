"""
A dad joke on demand, fresh from icanhazdadjoke.com, which needs no key or
account. The network details come from secrets.py.

Controls:
* Select = Fetch another joke
* Up / Down = Scroll a long joke
* Left / Right = Change the season dad is out in (see scenes.py)
"""

import sys

import requests

import missing_details

APP_DIR = "/system/apps/dad_jokes"
sys.path.insert(0, APP_DIR)

import scenes

MISSING = missing_details.missing("WIFI_SSID")
if not MISSING:
    import wifi

badge.mode(HIRES)
screen.antialias = image.X2

WIDTH, HEIGHT = 320, 240

URL = "https://icanhazdadjoke.com/"
# the site asks every client to say who it is; Accept asks for JSON, not HTML
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "badgeware-dad-jokes (MicroPython badge app)",
}
REQUEST_TIMEOUT = 10
WIFI_TIMEOUT = 10
WIFI_RETRIES = 100000
WIFI_STALL_MS = 20000       # no address after this long: restart the radio
JOINED_NO_ADDRESS = 2       # wifi.status() code: on the network, no IP yet

BACKGROUND = color.rgb(16, 20, 17)
TEXT = color.rgb(228, 235, 230)
MUTED = color.rgb(144, 150, 146)
GREEN = color.rgb(95, 237, 131)
WARNING = color.rgb(255, 125, 120)

heading_font = font.futile
hint_font = font.nope

# the joke in a smooth, scalable sans-serif, which reads far more easily than
# the pixel fonts; if it can't be loaded, fall back to a clear pixel font
try:
    body_font = font.load("/system/assets/fonts/MonaSans-Medium.af")
    BODY_SIZE = 18
except OSError:
    body_font = font.nope
    BODY_SIZE = 2           # a pixel font's size is a whole-number scale

PAD = 14
BODY_TOP = 44
LAWN_TOP = HEIGHT - 40      # the strip at the bottom where dad works
BODY_BOTTOM = LAWN_TOP - 6
SCROLL_STEP = 120           # pixels a second while up or down is held

# --- dad doing yard work along the bottom (see scenes.py) ----------------

# a random season each time the app opens; left / right step through them
season = scenes.random_index()
_, scene = scenes.make(season, WIDTH, HEIGHT)


def change_season(step):
    global season, scene
    season = (season + step) % len(scenes.SEASONS)
    _, scene = scenes.make(season, WIDTH, HEIGHT)


def draw_scene():
    # handled here so the seasons change on every screen, even while connecting
    if badge.pressed(BUTTON_RIGHT):
        change_season(1)
    if badge.pressed(BUTTON_LEFT):
        change_season(-1)
    # a joke fetch can hold a frame for a second; don't let dad teleport
    scene.update(min(badge.ticks_delta / 1000, 0.1))
    scene.draw()


# characters the bitmap fonts may not carry, swapped for plain ones
PLAIN = {
    "‘": "'", "’": "'", "“": '"', "”": '"',
    "–": "-", "—": "-", "…": "...", " ": " ",
}

joke = None
fault = None
want_joke = True
scroll = 0.0


def tidy(text):
    for fancy, plain in PLAIN.items():
        text = text.replace(fancy, plain)
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def fetch_joke():
    """Ask for a random joke. Blocks for about a second."""
    global joke, fault, scroll
    try:
        response = requests.get(URL, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        try:
            if response.status_code != 200:
                raise OSError("HTTP %d" % response.status_code)
            joke = tidy(response.json()["joke"])
        finally:
            response.close()
        fault = None
        scroll = 0.0
    except (OSError, ValueError, KeyError, TypeError) as reason:
        fault = "%s: %s" % (type(reason).__name__, reason)


def draw_heading():
    screen.pen = BACKGROUND
    screen.rectangle(0, 0, WIDTH, HEIGHT)
    screen.font = heading_font
    screen.pen = GREEN
    screen.text("dad jokes", PAD, 10)


def draw_hint(label):
    """Top right, level with the heading."""
    screen.font = hint_font
    screen.pen = MUTED
    width, _ = screen.measure_text(label)
    screen.text(label, WIDTH - PAD - width, 16)


def body_text(saying, pen, area, align=None):
    screen.font = body_font
    screen.pen = pen
    if align is None:
        screen.text(saying, area, BODY_SIZE)
    else:
        screen.text(saying, area, BODY_SIZE, align=align)


def draw_message(saying, tone=MUTED):
    draw_heading()
    draw_scene()
    body_text(saying, tone, rect(PAD, BODY_TOP, WIDTH - PAD * 2, BODY_BOTTOM - BODY_TOP), image.CENTER)


def draw_joke():
    draw_heading()
    draw_scene()
    if fault:
        body_text(fault, WARNING, rect(PAD, BODY_TOP, WIDTH - PAD * 2, BODY_BOTTOM - BODY_TOP), image.CENTER)
        draw_hint("select: try again")
        return

    # the joke is laid out in a tall box that slides up under a clip, so a
    # long one can be scrolled into view
    screen.clip = rect(0, BODY_TOP, WIDTH, BODY_BOTTOM - BODY_TOP)
    body_text(joke or "", TEXT, rect(PAD, BODY_TOP - scroll, WIDTH - PAD * 2, 1000))
    screen.clip = rect(0, 0, WIDTH, HEIGHT)
    draw_hint("select: another one")


def connecting():
    """Hold until the network is up, saying how that is going."""
    while MISSING:
        missing_details.show(MISSING, draw_heading)
        badge.update()

    wifi.connect(timeout=WIFI_TIMEOUT, retries=WIFI_RETRIES)
    started = badge.ticks
    reason = None
    while True:
        code, saying = wifi.status()
        if code < 0:
            reason = saying
        if wifi.connect():
            return

        # The radio can join the network (status 2, which reads "Connected")
        # and then never get an address, and retrying on top of that doesn't
        # shake it loose. After a while, switch it off and start from scratch.
        if badge.ticks - started > WIFI_STALL_MS:
            wifi.disconnect()
            wifi.connect(timeout=WIFI_TIMEOUT, retries=WIFI_RETRIES)
            started = badge.ticks
            reason = None
            continue

        if code == JOINED_NO_ADDRESS:
            saying = "joined, waiting for an address..."
        if reason:
            draw_message("cannot connect\n\n" + reason + "\n\nStill trying...", WARNING)
        else:
            draw_message("connecting to wifi...\n\n" + saying)
        badge.update()


connecting()

while True:
    if badge.pressed(BUTTON_SELECT):
        want_joke = True

    step = SCROLL_STEP * badge.ticks_delta / 1000
    if badge.held(BUTTON_DOWN):
        scroll += step
    if badge.held(BUTTON_UP):
        scroll = max(0.0, scroll - step)

    if want_joke:
        want_joke = False
        # put the waiting message up before the request holds the frame
        draw_message("fetching a joke...")
        badge.update()
        if not wifi.is_connected():
            connecting()
        fetch_joke()

    draw_joke()
    badge.update()
