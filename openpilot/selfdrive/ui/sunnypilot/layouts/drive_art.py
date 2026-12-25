"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The way you went, drawn like a route on a map: a road that lights up from a start dot to a pin at the end, over faint
squares with a scale. It stays for a moment, and then drifts off in blocks.

There is no real map under it and there are no street names. It is turned so that most streets run straight across or
straight up, because north is not always up. The places behind it are forgotten as soon as it is worked out (see
route_line.py).
"""
import cmath
import math
import random

import numpy as np

from openpilot.common.constants import CV
from openpilot.sunnypilot.selfdrive.ui.route_line import Place, flat_line
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, MINT, NIGHT, WHITE, RGB, block, clamp01, color, mix, smooth

COLORS = (MINT, (86, 190, 255), (150, 124, 255), CORAL)  # from the start of the drive to its end
ROAD = (58, 66, 98)
AREA = (36, 32, 468, 136)  # left, top, width and height, on the enlarged canvas
GRID = 4  # one block of the road
POINTS = 1600
SQUARE_LEAST = 44  # a square of the paper is at least this wide on the canvas
ROUND_NUMBERS = (0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500)
WORTH_TURNING = 0.6  # straight streets are nice, but not when the route gets smaller than this for it

PIN = (".#####.", "#######", "##...##", "##...##", "#######", ".#####.", "..###..", "...#...")
DOT = (".###.", "#...#", "#...#", "#...#", ".###.")

BEGIN, DRAW, HOLD, FADE = 0.3, 3.6, 7.0, 1.8  # seconds: it draws itself until about 4, and leaves from HOLD on
SECONDS = HOLD + FADE + 0.4


def color_at(share: float) -> RGB:
  at = clamp01(share) * (len(COLORS) - 1)
  i = min(int(at), len(COLORS) - 2)
  return mix(COLORS[i], COLORS[i + 1], at - i)


def fit(line: np.ndarray) -> float:
  """Canvas pixels for a meter, so that all of it is in the area."""
  size = np.maximum(np.ptp(line, axis=0), 1.0)
  return float(min(AREA[2] / size[0], AREA[3] / size[1]))


def along_the_streets(line: np.ndarray) -> np.ndarray:
  """Turned, never mirrored, so that most of the way runs along the edges of the screen. Corners are clear like that."""
  steps = np.diff(line, axis=0)
  lengths = np.hypot(*steps.T)
  directions = np.arctan2(steps[:, 1], steps[:, 0])
  main = cmath.phase(complex(np.sum(lengths * np.exp(4j * directions)))) / 4  # the same for all four ways along a grid
  best = line
  for quarter in (0, 1, 2, 3):
    c, s = math.cos(main + quarter * math.pi / 2), math.sin(main + quarter * math.pi / 2)
    turned = line @ np.array([[c, -s], [s, c]])
    if turned[-1][0] >= turned[0][0] and (best is line or fit(turned) > fit(best) * 1.01):
      best = turned
  return best if fit(best) >= WORTH_TURNING * fit(line) else line


def route_of(places: list[Place]) -> tuple[list[tuple[int, int]], float]:
  """The blocks the drive went through, in order and each only once, and how many canvas pixels a meter is."""
  line = flat_line(places, POINTS)
  if line is None:
    return [], 0.0
  line = along_the_streets(line)
  left, top, width, height = AREA
  scale = fit(line)
  line = (line - line.min(axis=0) - np.ptp(line, axis=0) / 2) * scale + (left + width / 2, top + height / 2)
  return list(dict.fromkeys((int(x // GRID), int(y // GRID)) for x, y in line)), scale


def square_of(scale: float, is_metric: bool) -> tuple[float, float]:
  """How wide a square of the paper is on the canvas, and what that is in km or miles."""
  unit = 1000 * scale * (1.0 if is_metric else CV.MPH_TO_KPH)
  number = next((n for n in ROUND_NUMBERS if n * unit >= SQUARE_LEAST), ROUND_NUMBERS[-1])
  return number * unit, number


def sprite(cells: tuple[str, ...], x: float, y: float, size: int, tint: RGB, alpha: float) -> None:
  for row, line in enumerate(cells):
    for column, cell in enumerate(line):
      if cell == "#":
        block(x + column * size, y + row * size, size, size, color(tint, alpha))


def start_mark(x: float, y: float, alpha: float) -> None:
  """x and y are its middle."""
  block(x - 5, y - 5, 10, 10, color(NIGHT, alpha))
  sprite(DOT, x - 5, y - 5, 2, WHITE, alpha)
  block(x - 3, y - 3, 6, 6, color(MINT, alpha))


def end_mark(x: float, y: float, alpha: float) -> None:
  """x and y are its tip."""
  block(x - 3, y - 12, 6, 4, color(WHITE, alpha))
  sprite(PIN, x - 7, y - 16, 2, CORAL, alpha)


class DriveArt:
  def __init__(self, places: list[Place], is_metric: bool = False):
    self.blocks, scale = route_of(places)
    self.square, self.square_number = square_of(scale, is_metric) if self.blocks else (0.0, 0.0)
    rng = random.Random(7)
    self._drift = [(rng.uniform(-26, 26), rng.uniform(20, 80), rng.uniform(0, 0.5)) for _ in self.blocks]
    road = {(x + dx, y + dy) for x, y in self.blocks for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    self._road = sorted(road.difference(self.blocks))

  @property
  def ready_to_show(self) -> bool:
    return len(self.blocks) > 8

  def draw(self, t: float, width: float, height: float) -> None:
    count = smooth((t - BEGIN) / DRAW)
    shown = round(len(self.blocks) * count)
    leaving = t - HOLD
    there = smooth(t / 0.5) * (1 - smooth(leaving / 0.6))
    block(0, 0, width, height, color(NIGHT, 0.8 * there))  # nothing of the scene behind the map
    self._draw_paper(width, height, there)
    for column, row in self._road:  # all of the way is there from the start, and lights up
      block(column * GRID, row * GRID, GRID, GRID, color(ROAD, 0.62 * there))
    for i, (column, row) in enumerate(self.blocks):
      x, y, tint = column * GRID, row * GRID, color_at(i / len(self.blocks))
      if leaving > 0:
        dx, up, late = self._drift[i]
        p = clamp01((leaving - late) / (FADE - late))
        if p < 1:
          block(x + dx * p, y - up * p * p, GRID, GRID, color(tint, 1 - p))
      elif i < shown:
        new = clamp01(1 - (shown - i) / 14) if count < 1 else 0.0  # the end of it is white hot
        block(x, y, GRID, GRID, color(mix(tint, WHITE, new)))
      else:
        block(x, y, GRID, GRID, color(ROAD, there))
    if not self.blocks:
      return
    (x0, y0), (x1, y1) = self.blocks[0], self.blocks[-1]
    end_mark((x1 + 0.5) * GRID, (y1 + 0.5) * GRID, smooth((t - BEGIN - DRAW) / 0.3) * there)
    start_mark((x0 + 0.5) * GRID, (y0 + 0.5) * GRID, there)

  def _draw_paper(self, width: float, height: float, alpha: float) -> None:
    if self.square < SQUARE_LEAST:
      return
    tint = color(WHITE, 0.09 * alpha)
    for i in range(int(width / self.square) + 1):
      block(AREA[0] - 12 + i * self.square, 0, 1, height, tint)
    for i in range(int(height / self.square) + 1):
      block(0, i * self.square + 14, width, 1, tint)
