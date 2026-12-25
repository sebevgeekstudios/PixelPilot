"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The first thing on the comma 3X after it boots: the little car drives through the season outside while ten blocks fill up.
A precompiled build has no loading screen to put it on, so it comes up with the interface: for a few seconds, only right
after a boot, and it is gone at once when it is time for the driving view or you touch the screen.
"""
import time

import raylib_nb as rl

from openpilot.cereal import log
from openpilot.common.swaglog import cloudlog
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.ui.sunnypilot.layouts.look import car_paint, season_now
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import PixelScene, Season
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, WHITE, block, color, mix, smooth
from openpilot.system.ui.sunnypilot.widgets.wordmark import COLUMNS, draw_wordmark
from openpilot.system.ui.widgets import Widget

NetworkType = log.DeviceState.NetworkType
JUST_BOOTED = 180.0  # seconds since the device was switched on. Later than this it is only the interface that restarted
SECONDS, FILL, FADE = 5.5, 4.4, 0.5
LONGEST_WAIT = 4.5  # seconds more, for the clock
SPEED = 34  # cells of the scene per second
BLOCKS, BLOCK, STEP = 10, 40, 52  # the charge at the bottom
LOGO = 16  # one block of the name, twice as large as those of the scene


class BootIntro(Widget):
  def __init__(self, season: Season | None = None):
    super().__init__()
    self._season = season or season_now()
    self._scene: PixelScene | None = None
    self._start: float | None = None
    self._end = SECONDS

  @staticmethod
  def wanted() -> bool:
    return time.monotonic() < JUST_BOOTED and not ui_state.driving_view

  @staticmethod
  def _clock_is_coming() -> bool:
    """The device has no time of its own. It gets it a few seconds after a boot when there is a network, and home looks wrong until then."""
    return not system_time_valid() and ui_state.sm["deviceState"].networkType != NetworkType.none

  def hide_event(self):
    super().hide_event()
    if self._scene is not None:
      self._scene.close()

  def _close(self) -> None:
    if gui_app.get_active_widget() is self:
      gui_app.pop_widget()

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    self._close()

  def _render(self, rect: rl.Rectangle):
    now = rl.get_time()
    if self._start is None:
      self._start = now
    t = now - self._start
    if self._end - FADE <= t < SECONDS - FADE + LONGEST_WAIT and self._clock_is_coming():
      self._end = t + FADE
    if t > self._end or ui_state.driving_view:
      self._close()
      return
    try:
      self._draw(rect, t)
    except Exception:  # nothing about the look of this is worth holding up the start
      cloudlog.exception("boot intro: closed after an error")
      self._close()

  def _draw(self, rect: rl.Rectangle, t: float) -> None:
    if self._scene is None:
      self._scene = PixelScene(rect.width, rect.height, self._season, color=car_paint())
    a, b = self._season.hours
    self._scene.paint(a + (b - a) * smooth(t / FILL), t, SPEED * t, lamps=smooth((t - 0.3) / 0.4))
    self._scene.show(rect)

    draw_wordmark(rect.x + (rect.width - COLUMNS * LOGO) / 2, rect.y + 80, LOGO, shadow=LOGO // 2)
    for words, weight, size, y in (("based on sunnypilot", FontWeight.MEDIUM, 40, 0.20), (self._season.words, FontWeight.SEMI_BOLD, 64, 0.26)):
      if words:
        width = measure_text_cached(gui_app.font(weight), words, size).x
        for off, tint in ((5, color((0, 0, 0), 0.35)), (0, color(WHITE))):
          at = rl.Vector2(round(rect.x + (rect.width - width) / 2 + off), round(rect.y + rect.height * y + off))
          rl.draw_text_ex(gui_app.font(weight), words, at, size, 0, tint)

    left, y = rect.x + (rect.width - BLOCKS * STEP + STEP - BLOCK) / 2, rect.y + rect.height - 84
    for i in range(BLOCKS):
      lit = smooth(t / FILL * BLOCKS - i)
      block(left + i * STEP, y, BLOCK, BLOCK, color((10, 12, 26), 0.55))
      if lit > 0:
        block(left + i * STEP, y, BLOCK, BLOCK, color(mix(CORAL, GOLD, i / BLOCKS), lit))

    fade = smooth((t - (self._end - FADE)) / FADE)
    if fade > 0:
      rl.draw_rectangle(int(rect.x), int(rect.y), int(rect.width), int(rect.height), color((0, 0, 0), fade))
