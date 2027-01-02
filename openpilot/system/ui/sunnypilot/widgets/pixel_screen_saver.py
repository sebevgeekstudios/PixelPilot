"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The screensaver of PixelPilot: its name above your car, which drives about on a black screen and turns around at the edges.
When to show it, for how long and how it moves is all sunnypilot's own screensaver.
"""
from collections.abc import Callable

import raylib_nb as rl

from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import CAR_LENGTH, CELL, PLAIN_WINTER, Paint, PixelScene
from openpilot.system.ui.sunnypilot.widgets.screen_saver import ScreenSaverSP
from openpilot.system.ui.sunnypilot.widgets.wordmark import COLUMNS, ROWS, draw_wordmark

LOGO, GAP = 11, 34  # one block of the name, and the room between it and the car
WIDE, HIGH, ROAD = 140, 34, 20  # the picture of the car with the light of its lamps, in cells
CAR_X, CAR_TOP = 12, 4  # where the car is in it


class PixelScreenSaver(ScreenSaverSP):
  def __init__(self, params: Params, paint: Callable[[], Paint]):
    super().__init__(params=params)
    self._paint = paint
    self._scene: PixelScene | None = None
    self._broken = False
    self._travel = 0.0
    self.vx, self.vy = 130.0, 70.0

  def _measure(self):
    if self._broken:
      super()._measure()
      return
    self.logo_width = CAR_LENGTH * CELL
    self.logo_height = ROWS * LOGO + GAP + (HIGH - CAR_TOP) * CELL

  def hide_event(self):
    super().hide_event()
    self._forget()

  def _forget(self):
    if self._scene is not None:
      self._scene.close()
      self._scene = None

  def _render(self, rect: rl.Rectangle):
    if not self._broken:
      try:
        self.set_rect(rect)
        self._draw()
        return -1
      except Exception:  # sunnypilot's own is always there
        cloudlog.exception("screensaver: back to the stock one after an error")
        self._broken = True
        self._forget()
        self._measure()
    return super()._render(rect)

  def _draw(self) -> None:
    if self._scene is None:
      self._scene = PixelScene(WIDE * CELL, HIGH * CELL, PLAIN_WINTER, ROAD / HIGH, (CAR_X + CAR_LENGTH / 2) / WIDE, self._paint())
    self._travel += abs(self.vx) * rl.get_frame_time() / CELL
    rl.clear_background(rl.BLACK)
    x, y, left = round(self.x), round(self.y), self.vx < 0
    self._scene.paint_car_only(rl.get_time(), self._travel, left)
    before = WIDE - CAR_X - CAR_LENGTH if left else CAR_X  # what is in the picture to the left of the car
    self._scene.show(rl.Rectangle(x - before * CELL, y + ROWS * LOGO + GAP - CAR_TOP * CELL, WIDE * CELL, HIGH * CELL))
    draw_wordmark(x + (CAR_LENGTH * CELL - COLUMNS * LOGO) // 2, y, LOGO)
