"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

A small pixel art world, seen from the side: an angular little electric car on a road, in every season and at any time of
day. It is made for the comma 3X's big screen. The boot scene, the home screen and the recap are all this one place.

The picture is worked out in cells of 8 pixels, as a small array of colors, and then shown enlarged with hard edges. That
keeps the cost low on a device that draws everything on its processor, and there are no picture files to load.
"""
import calendar
import datetime
import math
from dataclasses import dataclass

import numpy as np
import raylib_nb as rl

from openpilot.common.time_helpers import system_time_valid
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.sunnypilot.widgets.pixels import RGB, mix, smooth

CELL = 8  # pixels of the screen for one of the scene, each way
CAR_LENGTH = 76
WHEELS = (13, 62)  # the middle of each, from the back of the car

# hour: sky at the top, sky at the horizon, sun, far ridge, near ridge, ground, how much the stars show
SKIES = (
  (4.5, (6, 8, 26), (22, 26, 62), (255, 150, 110), (18, 20, 48), (12, 14, 34), (14, 18, 30), 1.0),
  (6.0, (36, 34, 92), (236, 118, 120), (255, 176, 128), (74, 52, 104), (42, 34, 74), (38, 40, 56), 0.35),
  (7.5, (72, 126, 196), (255, 206, 150), (255, 236, 176), (126, 122, 168), (74, 92, 118), (70, 104, 84), 0.0),
  (12.0, (54, 132, 214), (172, 220, 240), (255, 246, 206), (122, 156, 188), (76, 122, 118), (86, 136, 88), 0.0),
  (16.5, (64, 128, 204), (240, 214, 176), (255, 236, 176), (130, 140, 172), (84, 108, 110), (92, 126, 78), 0.0),
  (18.7, (58, 44, 116), (255, 136, 88), (255, 208, 120), (112, 62, 108), (62, 40, 82), (54, 44, 60), 0.1),
  (20.0, (18, 18, 56), (122, 62, 118), (255, 140, 100), (42, 32, 78), (26, 22, 54), (26, 28, 46), 0.7),
  (21.5, (6, 8, 26), (22, 26, 62), (255, 150, 110), (18, 20, 48), (12, 14, 34), (14, 18, 30), 1.0),
)
NIGHT_HOUR, SUNRISE_HOUR, SUNSET_HOUR = 22.0, 6.4, 18.7

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16  # for steps in the sky without hard lines


@dataclass(frozen=True)
class Paint:
  """The color of the car: as it is, in the light, in the shade and in the deepest folds."""
  body: RGB
  bright: RGB
  shade: RGB
  deep: RGB


def paint_of(body: RGB, shine: float = 0.45) -> Paint:
  return Paint(body, mix(body, (255, 255, 255), shine), mix(body, (22, 26, 48), 0.27), mix(body, (22, 26, 48), 0.50))


SILVER = Paint((198, 206, 216), (232, 238, 244), (150, 160, 176), (112, 121, 140))
CAR_COLORS = {
  "silver": SILVER,
  "white": paint_of((240, 242, 244), 0.8),
  "gray": paint_of((122, 130, 142), 0.32),
  "black": paint_of((56, 60, 72), 0.26),
  "blue": paint_of((44, 82, 150), 0.32),
  "teal": paint_of((54, 118, 122), 0.32),
  "green": paint_of((92, 116, 92), 0.32),
  "red": paint_of((190, 44, 52), 0.34),
}


def paint_named(name: str) -> Paint:
  return CAR_COLORS.get(name, SILVER)


@dataclass(frozen=True)
class Season:
  name: str
  tree: str
  leaves: tuple[RGB, RGB]  # in the light and in the shade
  ground: RGB | None = None
  falling: tuple[RGB, ...] = ()  # what comes down, if anything
  hours: tuple[float, float] = (5.0, 7.0)  # the time of day the boot scene goes from and to
  extra: str = ""
  words: str = ""


GREEN = ((104, 178, 96), (54, 122, 82))
WINTER = Season("winter", "pine", ((236, 244, 255), (52, 100, 96)), (226, 236, 248), ((255, 255, 255),), extra="lights")
PLAIN_WINTER = Season("plain winter", "pine", ((92, 146, 122), (44, 92, 86)))
SPRING = Season("spring", "round", ((255, 190, 214), (232, 132, 176)), (112, 172, 98), ((255, 206, 224), (255, 170, 200)))
SUMMER = Season("summer", "palm", GREEN, (232, 200, 140), hours=(17.6, 19.3), extra="sea")
FALL = Season("fall", "round", ((250, 164, 62), (204, 84, 46)), (150, 112, 62), ((250, 164, 62), (214, 84, 46), (240, 204, 90)))
HALLOWEEN = Season("halloween", "bare", ((60, 44, 70), (40, 30, 52)), (40, 34, 46), hours=(20.6, 20.6), extra="spooky")
NEW_YEAR = Season("new year", "city", ((255, 214, 120), (30, 34, 70)), (34, 38, 62), hours=(22, 22), extra="fireworks", words="Happy New Year")
FOURTH = Season("fourth of july", "round", GREEN, (40, 62, 52), hours=(22, 22), extra="liberty", words="Happy 4th of July")
VALENTINE = Season("valentines day", "heart", ((255, 132, 160), (214, 62, 100)), (126, 140, 112), hours=(17.4, 18.9), extra="hearts",
                   words="Happy Valentine's Day")
ST_PATRICK = Season("st patricks day", "round", ((112, 206, 104), (46, 140, 78)), (74, 170, 86), ((96, 200, 104), (52, 160, 84), (240, 204, 90)),
                    hours=(6.7, 7.7), extra="rainbow", words="Happy St. Patrick's Day")
THANKSGIVING = Season("thanksgiving", "round", FALL.leaves, FALL.ground, FALL.falling, hours=(16.2, 18.2), extra="turkeys", words="Happy Thanksgiving")
BIRTHDAY = Season("birthday", "round", GREEN, (104, 168, 98), ((255, 104, 84), (255, 206, 110), (92, 224, 176), (120, 170, 255)), hours=(8.6, 10.2),
                  extra="balloons", words="Happy Birthday")
ALL = (WINTER, PLAIN_WINTER, SPRING, SUMMER, FALL, HALLOWEEN, NEW_YEAR, FOURTH, VALENTINE, ST_PATRICK, THANKSGIVING, BIRTHDAY)

# from this day on, until the next one
CALENDAR = (((1, 1), NEW_YEAR), ((1, 3), PLAIN_WINTER), ((2, 14), VALENTINE), ((2, 15), PLAIN_WINTER), ((3, 17), ST_PATRICK),
            ((3, 18), PLAIN_WINTER), ((3, 20), SPRING), ((6, 1), SUMMER), ((7, 4), FOURTH), ((7, 5), SUMMER), ((9, 22), FALL),
            ((10, 25), HALLOWEEN), ((11, 2), FALL), ((12, 1), WINTER), ((12, 31), NEW_YEAR))


def is_birthday(day: datetime.date, birthday: tuple[int, int] | None) -> bool:
  if birthday == (2, 29) and not calendar.isleap(day.year):
    birthday = (2, 28)
  return (day.month, day.day) == birthday


def season_on(day: datetime.date, birthday: tuple[int, int] | None = None) -> Season:
  if is_birthday(day, birthday):
    return BIRTHDAY
  if day.month == 11 and day.weekday() == 3 and 22 <= day.day <= 28:  # the fourth Thursday
    return THANKSGIVING
  return [season for since, season in CALENDAR if since <= (day.month, day.day)][-1]


def season_now(birthday: tuple[int, int] | None = None, last_day: datetime.date | None = None) -> Season:
  """The clock can still be unset shortly after a boot. Then it is the season of last_day, but never a holiday on a guess."""
  if system_time_valid():
    return season_on(datetime.date.today(), birthday)
  if last_day is None:
    return PLAIN_WINTER
  while season_on(last_day).words:
    last_day -= datetime.timedelta(days=1)
  return season_on(last_day)


HEART = (".oo.##.", "ooo####", "oo#####", ".#####.", "..###..", "...#...")
SMALL_HEART = (".#.#.", "#####", "#####", ".###.", "..#..")
BALLOON = ("..###..", ".#oo##.", "#oo####", "#o#####", "#######", ".#####.", "..###..", "...#...")
TURKEY = ("...r.o.r......", ".r.oro.or.....", ".orrorrro..hh.", "rorbbbbro..hey", ".rbbbbbbb..hw.", ".obbbbbbbbbh..", "..bbbbbbbbb...", "...bbbbbb.....",
          "....y..y......", "....yy.yy.....")

LADY = ("..y............", ".yoy...........", "..y..g..g..g...", ".sss..g.g.g....", "..g...ggggg....", "..gs...gsg.....",
        "..ggs..ggg.....", "...gs..sgs.....", "...ggsggggg....", "....ggggsggg...", ".....gggsgggs..", ".....ggsggggtt.",
        ".....gsgggsttt.", ".....gsggsgttt.", ".....gsggsgtts.", ".....gsgsggts..", "....ggsgsggs...", "....gsggsggs...",
        "....gsgsggsg...", "....gsgsggsg...", "...ggsgsgggsg..", "...gsggsggsgg..", "...gsggsggsgg..", "...gsgsgggsgg..",
        "..sssssssssssss")
PLUG = (92, 224, 150)  # what is lit when it charges
FLAG_RED, FLAG_WHITE, FLAG_BLUE = (206, 44, 58), (244, 244, 250), (42, 60, 138)


@dataclass(frozen=True)
class Sky:
  top: RGB
  low: RGB
  sun: RGB
  far: RGB
  near: RGB
  ground: RGB
  stars: float
  hour: float

  @property
  def dark(self) -> float:
    return self.stars


def sky_at(hour: float) -> Sky:
  hour %= 24
  if hour <= SKIES[0][0] or hour >= SKIES[-1][0]:
    return Sky(*SKIES[0][1:], hour)
  i = next(i for i in range(len(SKIES) - 1) if hour <= SKIES[i + 1][0])
  a, b = SKIES[i], SKIES[i + 1]
  t = smooth((hour - a[0]) / (b[0] - a[0]))
  return Sky(*(mix(x, y, t) for x, y in zip(a[1:7], b[1:7], strict=True)), a[7] + (b[7] - a[7]) * t, hour)


def sun_share(hour: float) -> float:
  """How far up the sun is, 0 at the horizon and 1 at noon. Below 0 it is down."""
  return math.sin(math.pi * (hour - 6) / 13) if 4 < hour < 21 else -1.0


class PixelScene:
  def __init__(self, width: float, height: float, season: Season, horizon: float = 0.72, car_at: float = 0.5,
               color: Paint = SILVER):
    """In pixels of the screen. horizon is where the road begins and car_at where the middle of the car is, both as a share."""
    self.w, self.h = math.ceil(width / CELL), math.ceil(height / CELL)
    self.season = season
    self.color = color
    self.road = round(self.h * horizon)
    self.car_x = round(self.w * car_at - CAR_LENGTH / 2)
    self._y, self._x = np.mgrid[0:self.h, 0:self.w]
    self._bayer = np.tile(BAYER, (self.h // 4 + 1, self.w // 4 + 1))[:self.h, :self.w]
    rng = np.random.default_rng(5)
    count = self.w * self.road // 190
    self._stars = rng.integers(0, self.w, count), (rng.random(count) ** 1.4 * self.road * 0.8).astype(int), rng.random(count)
    self._falling = rng.random(110) * self.w, rng.random(110) * self.h, rng.random(110)
    self._texture: rl.Texture | None = None
    self.image = np.zeros((self.h, self.w, 3), np.float32)

  # shapes, all in cells

  def _box(self, x: float, y: float, w: float, h: float, tint: RGB, alpha: float = 1.0) -> None:
    x0, y0 = round(x), round(y)
    part = self.image[max(y0, 0):max(y0 + round(h), 0), max(x0, 0):max(x0 + round(w), 0)]
    part += (np.asarray(tint, np.float32) - part) * alpha

  @staticmethod
  def _around(x: int, y: int, w: int, h: int) -> tuple[slice, slice]:
    """The part of the picture to work on, so not all of it is searched."""
    return slice(max(y, 0), max(y + h, 0)), slice(max(x, 0), max(x + w, 0))

  def _dots(self, x: np.ndarray, y: np.ndarray, tint, alpha=1.0) -> None:
    x, y = np.asarray(x).astype(int), np.asarray(y).astype(int)
    on = (x >= 0) & (x < self.w) & (y >= 0) & (y < self.h)
    share = np.broadcast_to(np.asarray(alpha, np.float32), x.shape)[on][:, None]
    tints = np.broadcast_to(np.asarray(tint, np.float32), (*x.shape, 3))[on]
    self.image[y[on], x[on]] = self.image[y[on], x[on]] * (1 - share) + tints * share

  def _light(self, x: float, y: float, radius: float, tint: RGB, strength: float) -> None:
    """A glow, in steps."""
    r = math.ceil(radius)
    y0, y1, x0, x1 = max(round(y) - r, 0), max(round(y) + r + 1, 0), max(round(x) - r, 0), max(round(x) + r + 1, 0)
    near = 1 - np.hypot(self._x[y0:y1, x0:x1] - x, self._y[y0:y1, x0:x1] - y) / radius
    share = np.floor(np.clip(near, 0, 1) * 4 + self._bayer[y0:y1, x0:x1] * 0.8) / 4 * strength
    part = self.image[y0:y1, x0:x1]
    part += (np.asarray(tint, np.float32) - part) * np.clip(share, 0, 1)[..., None]

  # the world

  def _draw_sky(self, sky: Sky, t: float) -> None:
    down = np.clip(self._y / max(self.road, 1), 0, 1) ** 1.25 * 11
    step = np.floor(down + self._bayer)[..., None] / 11
    # blue to orange goes through grey, so a low sun gets some pink in between
    warm = min(max((sky.low[0] - sky.low[2]) / 110, 0.0), 1.0)
    middle = mix(mix(sky.top, sky.low, 0.5), (226, 124, 158), 0.62 * warm)
    stops = np.asarray([sky.top, middle, sky.low], np.float32)
    self.image[:] = np.stack([np.interp(np.clip(step[..., 0], 0, 1), (0, 0.62, 1), stops[:, i]) for i in range(3)], axis=-1)
    if sky.stars > 0.05:
      x, y, phase = self._stars
      self._dots(x, y, (226, 232, 255), sky.stars * (0.35 + 0.55 * (np.sin(t * 1.3 + phase * 40) > -0.6)) * (0.4 + 0.6 * phase))

  def _draw_sun(self, sky: Sky, sun_x: float) -> None:
    """Made of large square pixels, like the lamps of the car."""
    spooky = self.season.extra == "spooky"
    up = 0.62 if spooky else sun_share(sky.hour)
    if up < -0.25:
      return
    size, gap = 6, 1
    n = 7
    span = n * (size + gap)
    x0, y0 = round(self.w * sun_x - span / 2), max(14, round(self.road - self.h * 0.10 - up * self.road * 0.62 - span / 2))
    tint = (255, 186, 92) if spooky else sky.sun
    self._light(x0 + span / 2, y0 + span / 2, span * 1.15, tint, 0.34)
    for row in range(n):
      for col in range(n):
        if (row - 3) ** 2 + (col - 3) ** 2 > 11.5:
          continue
        shade = 0.16 if spooky and (row * 3 + col * 5) % 7 == 0 else 0.0
        self._box(x0 + col * (size + gap), y0 + row * (size + gap), size, size, mix(tint, (120, 60, 40), shade))

  def _draw_moon(self, sky: Sky, phase: float) -> None:
    if sky.stars < 0.5 or self.season.extra == "spooky":  # Halloween has a moon of its own
      return
    x, y, r = self.w * 0.76, self.h * 0.21, 7
    across, down = (self._x - x) / r, (self._y - y) / r
    disc = across ** 2 + down ** 2 < 1
    edge = np.sqrt(np.clip(1 - down ** 2, 0, 1)) * math.cos(2 * math.pi * phase)
    lit = disc & (across > edge if phase < 0.5 else across < -edge)
    self.image[disc] = mix(sky.top, (120, 130, 180), 0.22)
    self.image[lit] = (236, 238, 248)

  def _ridge(self, travel: float, seed: float, low: float, high: float, step: int) -> np.ndarray:
    """The height of a row of table mountains at every column. They have flat tops and steps, like stairs."""
    at = np.floor((np.arange(self.w) + travel) / step) * step
    wave = 0.5 + 0.28 * np.sin(at * 0.031 + seed) + 0.17 * np.sin(at * 0.083 + seed * 2.3) + 0.10 * np.sin(at * 0.21 + seed * 5.1)
    return np.floor((low + (high - low) * np.clip(wave, 0, 1)) * self.h / 3) * 3

  def _draw_ridges(self, sky: Sky, travel: float) -> None:
    for seed, low, high, step, speed, tint in ((0.7, 0.10, 0.34, 7, 0.06, sky.far), (3.1, 0.03, 0.18, 5, 0.18, sky.near)):
      top = self.road - self._ridge(travel * speed, seed, low, high, step)
      inside = self._y >= top
      self.image[inside] = tint
      snow = self.season is WINTER and seed < 1
      edge = inside & (self._y < top + (4 if snow else 1))
      self.image[edge] = mix(tint, (240, 246, 255) if snow else sky.low, 0.6 if snow else 0.3)

  def _draw_sea(self, sky: Sky, t: float, sun_x: float) -> None:
    top = self.road - round(self.h * 0.13)
    sea = mix(sky.low, (28, 96, 140), 0.62)
    self._box(0, top, self.w, self.road - top, sea)
    rows = np.arange(top, self.road)
    for i, y in enumerate(rows):
      for k in range(5):  # the sun on the water, and a few waves
        width = 3 + i * 0.9
        x = self.w * sun_x + (k - 2) * width + 2.4 * math.sin(t * 1.1 + i * 1.7 + k)
        if (i + k) % 2 == 0:
          self._box(x, y, width * 0.8, 1, sky.sun, 0.6 * (1 - sky.dark))
      self._box((i * 47 + t * 3) % self.w, y, 7, 1, mix(sea, (255, 255, 255), 0.3))

  def _tree(self, x: int, sky: Sky, size: float, number: int, t: float) -> None:
    kind, ground = self.season.tree, self.road
    night = 0.62 * sky.dark
    light, shade = (mix(tint, sky.near, night) for tint in self.season.leaves)
    trunk = mix((92, 66, 58), sky.near, night)
    tall = round(size * 30)
    if kind == "round":
      self._box(x - 1, ground - tall * 0.45, 3, tall * 0.45, trunk)
      for dx, dy, w, h in ((-9, 0.86, 18, 0.46), (-6, 1.0, 12, 0.66), (-11, 0.72, 22, 0.24)):
        self._box(x + dx * size, ground - tall * dy, w * size, tall * h, shade)
      for dx, dy, w, h in ((-7, 0.90, 8, 0.16), (-9, 0.70, 7, 0.10), (1, 0.80, 7, 0.14), (-1, 0.62, 6, 0.10)):
        self._box(x + dx * size, ground - tall * dy, w * size, tall * h, light)
    elif kind == "heart":
      self._box(x - 1, ground - tall * 0.45, 3, tall * 0.45, trunk)
      cell = 3 if size > 0.95 else 2
      for row, line in enumerate(HEART):
        for column, spot in enumerate(line):
          if spot != ".":
            self._box(x - 3 * cell - 1 + column * cell, ground - round(tall * 0.4) - (len(HEART) - row) * cell, cell, cell, light if spot == "o" else shade)
    elif kind == "pine":
      self._box(x - 1, ground - 4, 3, 4, trunk)
      for i in range(4):
        w, y = (18 - i * 4) * size, ground - 4 - (i + 1) * tall * 0.24
        self._box(x - w / 2, y + tall * 0.10, w, tall * 0.16, shade)
        self._box(x - w * 0.36, y, w * 0.72, tall * 0.11, light)
        if self.season.extra == "lights":
          for k in range(3):
            tint = ((255, 92, 84), (255, 206, 90), (96, 196, 255))[(i + k + number) % 3]
            on = math.sin(t * 2.4 + i * 2 + k * 1.7 + number) > -0.3
            self._box(x - w * 0.36 + k * w * 0.32, y + tall * 0.14, 1, 1, tint, 1.0 if on else 0.35)
    elif kind == "palm":
      for i in range(tall):
        self._box(x + round(3 * math.sin(i / tall * 1.6)), ground - i, 2, 1, mix(trunk, (190, 146, 100), 0.35 + 0.15 * (i % 4 == 0)))
      top_x, top_y = x + 3, ground - tall
      for side in (-1, 1):
        for reach, rise in ((13, -3), (12, 2), (8, 7)):
          for i in range(reach):
            self._box(top_x + side * i, top_y + rise * (i / reach) ** 1.6 - 2 * math.sin(math.pi * i / reach), 2, 2, light if rise < 0 else shade)
    elif kind == "bare":
      self._box(x - 1, ground - tall * 0.6, 3, tall * 0.6, shade)
      for side, at, reach in ((-1, 0.42, 7), (1, 0.50, 9), (-1, 0.58, 10), (1, 0.6, 5)):
        for i in range(reach):
          self._box(x + side * i, ground - tall * at - i * 0.9, 2, 2 if i < 4 else 1, shade)
    elif kind == "city":
      wide, high = 12 + number * 7 % 9, 20 + number * 11 % 26
      wall = mix((40, 46, 92), sky.low, 0.25 * (number % 3))
      self._box(x - wide / 2, ground - high, wide, high, wall)
      for wy in range(3, high - 2, 4):
        for wx in range(2, wide - 2, 3):
          if (wx * 7 + wy * 13 + number * 5) % 5 < 2:
            self._box(x - wide / 2 + wx, ground - high + wy, 1, 2, self.season.leaves[0], 0.95)

  def _draw_trees(self, sky: Sky, travel: float, t: float) -> None:
    space = 17 if self.season.tree == "city" else 46
    speed = 0.35 if self.season.tree == "city" else 0.7
    first = math.floor(travel * speed / space) - 1
    for number in range(first, first + self.w // space + 4):
      jitter = 0 if space == 17 else (number * 37) % 19
      size = (0.8 + 0.12 * (number * 5 % 4)) * (0.55 if self.season.extra == "liberty" else 1)  # low, so they do not hide what is behind them
      self._tree(round(number * space + jitter - travel * speed), sky, size, number % 97, t)

  def _draw_road(self, sky: Sky, travel: float) -> None:
    ground = mix(self.season.ground or sky.ground, sky.ground, 0.25 + 0.6 * sky.dark)
    self._box(0, self.road, self.w, self.h, ground)
    self._box(0, self.road, self.w, 1, mix(ground, (255, 255, 255), 0.18))
    asphalt = mix((62, 66, 82), (22, 24, 40), 0.75 * sky.dark)
    self._box(0, self.road + 4, self.w, 15, asphalt)
    self._box(0, self.road + 4, self.w, 1, mix(asphalt, (255, 255, 255), 0.35))
    for x in range(-round(travel) % 18 - 18, self.w, 18):
      self._box(x, self.road + 13, 9, 1, mix((255, 236, 180), asphalt, 0.15))
    below = self.h - self.road - 19
    if below > 0:
      x = (self._x[-below:] + round(travel * 1.3)) // 2
      grain = (x * 73 + self._y[-below:] * 151) % 23 == 0
      self.image[-below:][grain] = mix(ground, (0, 0, 0), 0.16)

  def _draw_pumpkins(self, travel: float, t: float) -> None:
    count = self.w // 38 + 2
    for number in range(count):
      x = round((number * 38 - travel * 0.7) % (count * 38)) - 19
      glow = 0.75 + 0.25 * math.sin(t * 5 + number * 2)
      self._light(x + 4, self.road - 3, 11, (255, 150, 40), 0.5 * glow)
      self._box(x, self.road - 6, 9, 6, (226, 112, 34))
      self._box(x + 4, self.road - 7, 1, 1, (96, 130, 60))
      for dx, dy, w in ((2, 5, 1), (6, 5, 1), (2, 3, 5), (3, 2, 1), (5, 2, 1)):
        self._box(x + dx, self.road - dy, w, 1, mix((226, 112, 34), (255, 236, 130), glow))

  def _sprite(self, cells: tuple[str, ...], tints: dict[str, RGB], x: float, y: float) -> None:
    """x and y are its top left corner."""
    for row, line in enumerate(cells):
      for column, spot in enumerate(line):
        if spot in tints:
          self._box(round(x) + column, round(y) + row, 1, 1, tints[spot])

  def _draw_hearts(self, t: float) -> None:
    for number in range(22):
      x = (number * 61 + 5 * math.sin(t * 0.9 + number)) % self.w
      y = self.h - (number * 47 + t * (7 + number % 4)) % (self.h + 12)
      tint = ((255, 96, 130), (255, 168, 190), (232, 60, 96))[number % 3]
      self._sprite(SMALL_HEART, {"#": tint}, x, y)

  def _draw_rainbow(self) -> None:
    far = np.hypot(self._x - self.w * 0.30, self._y - self.road)
    for i, tint in enumerate(((236, 82, 82), (250, 156, 70), (250, 216, 96), (104, 200, 112), (86, 150, 236), (150, 104, 214))):
      band = self.road * 0.86 - i * 4
      on = (far <= band) & (far > band - 4)
      self.image[on] += (np.asarray(tint, np.float32) - self.image[on]) * 0.55

  def _draw_turkeys(self, sky: Sky, travel: float, t: float) -> None:
    night = 0.5 * sky.dark
    tints = {k: mix(v, sky.near, night) for k, v in {"r": (206, 74, 48), "o": (240, 150, 60), "b": (122, 76, 52), "h": (150, 98, 70), "y": (250, 206, 96),
                                                      "e": (20, 16, 20), "w": (222, 48, 48)}.items()}
    count = self.w // 64 + 2
    for number in range(count):
      x = round((number * 64 - travel * 0.7) % (count * 64)) - 32
      self._sprite(TURKEY, tints, x, self.road + 2 - len(TURKEY) - (math.sin(t * 6 + number * 2) > 0.7))

  def _draw_balloons(self, t: float) -> None:
    for number in range(11):
      tint = self.season.falling[number % len(self.season.falling)]
      x = (number * 53 + 12 + 3 * math.sin(t * 0.8 + number)) % self.w
      y = self.road - (number * 41 + t * (4 + number % 3)) % (self.road + 30)
      for i in range(9):
        self._box(x + 3 + (i // 3) % 2, y + 9 + i, 1, 1, (240, 240, 250), 0.6)
      self._sprite(BALLOON, {"#": tint, "o": mix(tint, (255, 255, 255), 0.6)}, x, y)

  def _draw_bats(self, t: float) -> None:
    for number in range(6):
      x = (number * 53 + t * (5 + number % 3)) % (self.w + 20) - 10
      y = self.road * (0.12 + 0.09 * (number * 3 % 5)) + 2 * math.sin(t * 1.7 + number)
      flap = 1 if math.sin(t * 9 + number * 2) > 0 else -1
      self._box(x, y, 2, 2, (16, 10, 24))
      for side in (-1, 1):
        self._box(x + (2 if side > 0 else -3), y - (flap > 0), 3, 1, (16, 10, 24))
        self._box(x + (5 if side > 0 else -5), y - flap, 2, 1, (16, 10, 24))

  def _draw_fireworks(self, t: float) -> None:
    red_white_blue = self.season is FOURTH
    tints = ((255, 84, 84), (244, 244, 255), (92, 140, 255)) if red_white_blue else ((255, 206, 90), (255, 110, 150), (110, 220, 255), (170, 255, 170))
    for number in range(5):
      life = (t / 2.4 + number * 0.37) % 1.0
      burst = math.floor(t / 2.4 + number * 0.37)
      x = self.w * (0.1 + 0.8 * ((burst * 0.381 + number * 0.23) % 1.0))
      y = self.road * (0.16 + 0.30 * ((burst * 0.618 + number * 0.41) % 1.0))
      tint = tints[(burst + number) % len(tints)]
      if life < 0.25:
        self._box(x, self.road - (self.road - y) * life / 0.25, 1, 3, tint, 0.8)
        continue
      age = (life - 0.25) / 0.75
      reach = 25 * (1 - (1 - age) ** 3)
      angle = np.arange(20) * 2 * math.pi / 20 - math.pi / 2
      if red_white_blue and (burst + number) % 2 == 0:  # a star with five points
        reach = reach * 1.25 * np.tile((1.0, 0.62, 0.42, 0.62), 5)
      for ring, share in ((1.0, 1.0), (0.92, 0.8), (0.84, 0.6), (0.76, 0.4), (0.5, 0.9), (0.43, 0.5)):  # each spark pulls a tail
        self._dots(x + np.cos(angle) * reach * ring, y + np.sin(angle) * reach * ring + 7 * age ** 2, mix(tint, (255, 255, 255), 0.5 * (1 - age)),
                   share * min(1.0, 1.7 * (1 - age)))
      if age < 0.25:
        self._light(x, y, 22, tint, 0.35 * (1 - age / 0.25))

  def _draw_lady(self, sky: Sky) -> None:
    """The Statue of Liberty, far away, with a light in her torch."""
    x, ground, night = round(self.w * 0.93) - 9, self.road, 0.18 * sky.dark
    stone, light = mix((168, 152, 136), sky.near, 0.3 + night), mix((206, 190, 168), sky.near, 0.2 + night)
    for dx, up, w, h, tint in ((-2, 4, 19, 4, stone), (1, 13, 13, 9, stone), (1, 13, 3, 9, light), (0, 15, 15, 2, light)):
      self._box(x + dx, ground - up, w, h, tint)
    tints = {k: mix(v, sky.near, night) for k, v in {"g": (134, 206, 180), "s": (80, 146, 136), "t": (176, 226, 204)}.items()}
    top = ground - 15 - len(LADY)
    self._light(x + 2, top + 1, 13, (255, 206, 110), 0.55)
    self._sprite(LADY, tints | {"y": (255, 206, 96), "o": (255, 250, 220)}, x, top)

  def _draw_flags(self, sky: Sky, travel: float, t: float) -> None:
    count, y = self.w // 23 + 2, self.road - 12
    number = np.arange(count)[:, None, None]
    x = np.round((number * 23 - travel * 0.7) % (count * 23)) - 12
    pole, stripe, along = mix((214, 196, 160), sky.near, 0.3 * sky.dark), np.arange(6)[None, :, None], np.arange(9)[None, None, :]
    for left in x.ravel():
      self._box(left, y, 1, 14, pole)
    tint = np.where((stripe % 2 == 0)[..., None], FLAG_RED, FLAG_WHITE) + np.zeros((1, 6, 9, 3))
    tint[:, :3, :4] = FLAG_BLUE
    tint[:, 1, (1, 3)] = FLAG_WHITE
    tint = np.broadcast_to(tint + (np.asarray((16, 20, 48)) - tint) * 0.14 * sky.dark, (count, 6, 9, 3))
    down = y + stripe + np.round(0.8 * np.sin(along * 0.7 - t * 4 + number * 2) * along / 9)
    self._dots(np.broadcast_to(x + 1 + along, (count, 6, 9)).ravel(), down.ravel(), tint.reshape(-1, 3))

  def _draw_charger(self, sky: Sky) -> None:
    """Behind the car: a charging post with a lit screen."""
    x, ground, dark = self.car_x - 9, self.road + 1, 0.45 * sky.dark
    self._light(x + 3, ground - 21, 12, PLUG, 0.30 + 0.25 * sky.dark)
    self._box(x - 1, ground - 2, 9, 2, mix((96, 102, 116), sky.near, dark))
    self._box(x, ground - 26, 7, 24, mix((226, 230, 236), sky.near, dark))
    self._box(x + 5, ground - 26, 2, 24, mix((168, 174, 186), sky.near, dark))
    self._box(x + 1, ground - 24, 4, 5, (24, 30, 40))
    for i in range(3):
      self._box(x + 1 + i, ground - 20 - i, 1, 1 + i, PLUG)

  def _draw_cable(self, sky: Sky) -> None:
    """In front of the car: from the post to the port above its rear wheel."""
    x0, y0, x1, y1 = self.car_x - 3, self.road - 12, self.car_x + 8, self.road - 4
    tint = mix(PLUG, sky.near, 0.25)
    for i in range(31):
      u = i / 30
      self._box(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 9 * 4 * u * (1 - u) / 2 + 2 * u * (1 - u), 1, 2, tint)
    self._light(x1 + 1, y1, 5, PLUG, 0.45)
    self._box(x1, y1 - 1, 3, 3, PLUG)
    self._box(x1 + 1, y1, 1, 1, (255, 255, 255))

  def _draw_falling(self, t: float) -> None:
    x, y, phase = self._falling
    leaves = self.season is not WINTER
    fall = (9 if leaves else 12) * (0.6 + 0.8 * phase)
    at_x = (x + (2.5 * np.sin(t * 1.2 + phase * 30)) - t * 6) % self.w
    at_y = (y + t * fall) % self.h
    tints = np.asarray(self.season.falling)[(phase * 97).astype(int) % len(self.season.falling)]
    self._dots(at_x, at_y, tints, 0.95)
    if leaves:
      wide = np.sin(t * 4 + phase * 50) > 0
      self._dots(at_x + wide, at_y + ~wide, tints, 0.95)

  def _shape(self, x0: float, ground: float, points: tuple[tuple[float, float], ...], tint: RGB) -> None:
    """A filled shape with straight edges. Its points are cells from the back of the car and up from the road."""
    xs, ys = [x0 + x for x, _ in points], [ground - y for _, y in points]
    left, top = max(math.floor(min(xs)), 0), max(math.floor(min(ys)), 0)
    part = slice(top, math.ceil(max(ys)) + 1), slice(left, math.ceil(max(xs)) + 1)
    across, down = self._x[part] + 0.5, self._y[part] + 0.5
    inside = np.zeros(across.shape, bool)
    for k in range(len(points)):
      ax, ay, bx, by = xs[k - 1], ys[k - 1], xs[k], ys[k]
      if ay != by:
        inside ^= ((ay > down) != (by > down)) & (across < (bx - ax) * (down - ay) / (by - ay) + ax)
    self.image[part][inside] = tint

  def _draw_car(self, sky: Sky, travel: float, t: float, lamps: float) -> None:
    """The car, facing right, in the proportions of an Ioniq 5: long between large wheels, short beyond them, all straight lines."""
    x0, ground = self.car_x, self.road + 11
    dark = 0.55 * sky.dark

    def lit(tint: RGB) -> RGB:
      return mix(tint, sky.near, dark)

    body, bright, shade, deep = lit(self.color.body), lit(self.color.bright), lit(self.color.shade), lit(self.color.deep)
    trim, black = lit((52, 57, 70)), lit((24, 27, 36))
    glass, shine = mix(lit((34, 43, 60)), sky.low, 0.10), mix(lit((78, 98, 124)), sky.low, 0.22)
    if lamps > 0.02:
      part = self._around(x0 + CAR_LENGTH - 1, ground - 26, 46, 40)
      ahead, beam = self._x[part] - (x0 + CAR_LENGTH - 1), self.image[part]
      inside = np.abs(self._y[part] - (ground - 12) - ahead * 0.13) < 2 + ahead * 0.17
      share = np.floor((1 - ahead / 46) * 5 + self._bayer[part]) / 5 * 0.36 * lamps * max(sky.dark, 0.25)
      beam[inside] += (np.asarray((255, 242, 206), np.float32) - beam[inside]) * np.clip(share[inside], 0, 1)[:, None]
      self._light(x0 - 1, ground - 14, 11, (255, 40, 50), 0.5 * lamps * max(sky.dark, 0.3))
    self._box(x0 + 2, ground - 1, CAR_LENGTH - 4, 2, (12, 14, 24), 0.7)  # its shadow

    # the body: tail, roof, windshield, hood and nose
    self._shape(x0, ground, ((1, 4), (0, 9), (0, 17), (3, 18), (10, 26), (42, 26), (57, 18), (72, 15), (75, 12), (75, 6), (73, 4)), body)
    self._shape(x0, ground, ((57, 18), (72, 15), (74, 13), (56, 16)), bright)  # the light on the hood
    self._shape(x0, ground, ((10, 27), (10, 25), (42, 25), (42, 27)), body)  # the roof, in the color of the body
    self._shape(x0, ground, ((4, 25), (4, 24), (13, 24), (13, 26), (8, 26)), body)  # and its spoiler
    self._box(x0 + 10, ground - 27, 32, 1, bright)  # the light along it
    self._box(x0 + 4, ground - 24, 6, 1, shade)  # and the shadow under it
    # below the shoulder the doors fold along one diagonal, light above it and dark below
    self._shape(x0, ground, ((19, 14), (54, 5), (19, 5)), shade)
    self._shape(x0, ground, ((19, 9), (43, 5), (19, 5)), deep)
    self._shape(x0, ground, ((2, 17), (56, 17), (56, 16), (2, 16)), bright)  # the shoulder
    # glass, with a thick pillar leaning forward behind it
    self._shape(x0, ground, ((4, 18), (7, 18), (12, 24), (9, 24)), glass)
    self._shape(x0, ground, ((16, 18), (21, 25), (42, 25), (55, 18)), glass)
    self._shape(x0, ground, ((37, 18), (43, 24), (46, 23), (41, 18)), shine)
    self._shape(x0, ground, ((23, 18), (28, 24), (30, 24), (25, 18)), shine)
    self._box(x0 + 33, ground - 25, 2, 7, black)
    self._box(x0 + 34, ground - 16, 1, 11, shade)  # between the doors
    self._box(x0 + 52, ground - 15, 1, 9, shade)
    self._box(x0 + 28, ground - 15, 4, 1, deep)  # handles
    self._box(x0 + 46, ground - 15, 4, 1, deep)
    self._box(x0 + 51, ground - 20, 4, 2, black)  # mirror
    # sills, bumpers and the corners cut around the wheels
    self._shape(x0, ground, ((1, 6), (1, 3), (74, 3), (75, 6)), trim)
    for wheel in WHEELS:
      self._shape(x0, ground, ((wheel - 9, 3), (wheel - 8, 9), (wheel - 4, 14), (wheel + 4, 14), (wheel + 8, 9), (wheel + 9, 3)), trim)
      cx, cy = x0 + wheel, ground - 6
      part = self._around(cx - 7, cy - 7, 15, 15)
      across, down, tire = self._x[part] - cx, self._y[part] - cy, self.image[part]
      far = np.hypot(across, down)
      tire[far < 6.5] = (15, 17, 24)
      rim = far < 4.6
      tire[rim] = lit((176, 184, 198))
      # Holes which turn with it. Five, never four: in cells this large, four turn into a hooked cross. Parked, they stand upright
      slots = np.cos(5 * (np.arctan2(down, across) - travel / 6.5 - math.pi / 10))
      tire[rim & (far > 1.5) & (far < 3.7) & (slots < 0.1)] = lit((40, 45, 58))
    # square lamps
    red, white = mix((120, 24, 34), (255, 56, 60), lamps), mix((186, 194, 206), (255, 252, 236), lamps)
    self._box(x0, ground - 16, 5, 4, black)
    self._box(x0 + 68, ground - 14, 7, 4, black)
    for i in range(2):
      for k in range(2):
        self._box(x0 + i * 2, ground - 16 + k * 2, 1, 1, red)
        self._box(x0 + 71 + i * 2, ground - 14 + k * 2, 1, 1, white)

  def paint(self, hour: float, t: float, travel: float, car: bool = True, lamps: float = 1.0, sun_x: float = 0.72,
            phase: float | None = None, charging: bool = False) -> np.ndarray:
    """t runs what moves by itself, travel is how far the car has come, in cells. lamps goes from off to on.
    phase is the one of tonight's moon, 0 to 1 from new to new. Without it there is no moon."""
    sky = sky_at(hour)
    self._draw_sky(sky, t)
    self._draw_sun(sky, sun_x)
    if phase is not None:
      self._draw_moon(sky, phase)
    if self.season.extra == "rainbow":
      self._draw_rainbow()
    if self.season.extra in ("fireworks", "liberty"):
      self._draw_fireworks(t)
    if self.season.extra == "sea":
      self._draw_sea(sky, t, sun_x)
    else:
      self._draw_ridges(sky, travel)
    if self.season.extra == "balloons":
      self._draw_balloons(t)
    if self.season.extra == "spooky":
      self._draw_bats(t)
    if self.season.extra == "liberty":
      self._draw_lady(sky)
    self._draw_trees(sky, travel, t)
    self._draw_road(sky, travel)
    if self.season.extra == "liberty":
      self._draw_flags(sky, travel, t)
    if self.season.extra == "spooky":
      self._draw_pumpkins(travel, t)
    if self.season.extra == "turkeys":
      self._draw_turkeys(sky, travel, t)
    if charging:
      self._draw_charger(sky)
    if car:
      self._draw_car(sky, travel, t, lamps)
    if charging:
      self._draw_cable(sky)
    if self.season.falling:
      self._draw_falling(t)
    if self.season.extra == "hearts":
      self._draw_hearts(t)
    return self.image

  def paint_car_only(self, t: float, travel: float, left: bool = False) -> np.ndarray:
    """The car by day with its lamps on, and black around it. left is the way it faces."""
    self.image[:] = 0
    self._draw_car(sky_at(12), travel, t, 1.0)
    if left:
      self.image = self.image[:, ::-1].copy()
    return self.image

  def show(self, rect: rl.Rectangle, veil: RGB = (0, 0, 0), hidden: float = 0.0) -> None:
    """Puts what was painted last on the screen. hidden is how much of it is under a veil of that color, which costs almost nothing here."""
    image = self.image + (np.asarray(veil, np.float32) - self.image) * hidden if hidden > 0 else self.image
    pixels = np.full((self.h, self.w, 4), 255, np.uint8)
    pixels[..., :3] = np.clip(image, 0, 255)
    if self._copy_to_screen(pixels, rect):
      return
    if self._texture is None:
      image = rl.Image(None, self.w, self.h, 1, rl.PixelFormat.PIXELFORMAT_UNCOMPRESSED_R8G8B8A8)
      self._texture = rl.load_texture_from_image(image)
      rl.set_texture_filter(self._texture, rl.TextureFilter.TEXTURE_FILTER_POINT)
    rl.update_texture(self._texture, pixels)
    source = rl.Rectangle(0, 0, rect.width / CELL, rect.height / CELL)
    rl.draw_texture_pro(self._texture, source, rect, rl.Vector2(0, 0), 0, rl.WHITE)

  @staticmethod
  def _copy_to_screen(pixels: np.ndarray, rect: rl.Rectangle) -> bool:
    """Enlarges straight into the memory of the screen, about ten times as fast as a texture on the 3X. False when rect is not all on
    the screen, or the screen has another scale."""
    x, y, w, h = round(rect.x), round(rect.y), round(rect.width), round(rect.height)
    rl.cpu.target_raylib()
    screen = rl.cpu.screen()
    if screen.shape != (gui_app.height, gui_app.width, 4) or x < 0 or y < 0 or x + w > gui_app.width or y + h > gui_app.height or \
       w > pixels.shape[1] * CELL or h > pixels.shape[0] * CELL:
      return False
    place = screen[screen.shape[0] - y - h:screen.shape[0] - y, x:x + w][::-1]  # its first row is the lowest one
    wide = np.repeat(pixels.view(np.uint32)[..., 0], CELL, axis=1)[:, :w]
    np.copyto(place.view(np.uint32)[..., 0], np.repeat(wide, CELL, axis=0)[:h])
    return True

  def close(self) -> None:
    if self._texture is not None:
      rl.unload_texture(self._texture)
      self._texture = None
