"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Colors and small shapes shared by the comma 3X's own screens.
"""
import raylib_nb as rl

RGB = tuple[float, float, float]

WHITE = (255, 255, 255)
AMBER = (255, 170, 60)
GOLD = (255, 206, 110)
CORAL = (255, 104, 84)
MINT = (92, 224, 176)
NIGHT = (7, 9, 22)


def clamp01(value: float) -> float:
  return max(0.0, min(1.0, value))


def smooth(t: float) -> float:
  t = clamp01(t)
  return t * t * (3 - 2 * t)


def mix(a: RGB, b: RGB, t: float) -> RGB:
  t = clamp01(t)
  return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


def color(rgb: RGB, alpha: float = 1.0) -> rl.Color:
  return rl.Color(int(rgb[0]), int(rgb[1]), int(rgb[2]), int(255 * clamp01(alpha)))


def block(x: float, y: float, w: float, h: float, tint: rl.Color) -> None:
  """A square-cornered block on whole pixels."""
  rl.draw_rectangle(round(x), round(y), max(1, round(w)), max(1, round(h)), tint)
