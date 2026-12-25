"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Draws something made for a small screen on a big one. The road scenes are laid out for a screen 240 to 270 pixels high,
so on the comma 3X they get a canvas of that size, enlarged. They are shapes and not pictures, so they stay sharp.
"""
from collections.abc import Iterator
from contextlib import contextmanager

import raylib_nb as rl

CANVAS_HEIGHT = 270


@contextmanager
def enlarged(rect: rl.Rectangle) -> Iterator[rl.Rectangle]:
  """Everything drawn inside goes on the canvas this gives you, which covers rect."""
  k = rect.height / CANVAS_HEIGHT
  rl.rl_push_matrix()
  try:
    rl.rl_translatef(rect.x, rect.y, 0)
    rl.rl_scalef(k, k, 1.0)
    yield rl.Rectangle(0, 0, rect.width / k, CANVAS_HEIGHT)
  finally:
    rl.rl_pop_matrix()
