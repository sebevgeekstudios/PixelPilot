"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

A screen that lies over the home screen of the parked comma 3X, on the season outside at night. A tap closes it, and so do
the driving view and the screen going dark.
"""
import raylib_nb as rl

from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.sunnypilot.layouts.look import car_paint, season_now
from openpilot.selfdrive.ui.ui_state import device, ui_state
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import NIGHT_HOUR, PixelScene
from openpilot.system.ui.sunnypilot.widgets.pixels import GOLD, NIGHT, WHITE, RGB, block, color
from openpilot.system.ui.widgets import Widget


class ParkedCard(Widget):
  VEIL = 0.8  # how much of the scene is hidden

  def __init__(self):
    super().__init__()
    self._scene: PixelScene | None = None

  def hide_event(self):
    super().hide_event()
    if self._scene is not None:
      self._scene.close()
      self._scene = None

  def _close(self) -> None:
    if gui_app.get_active_widget() is self:
      gui_app.pop_widget()

  def _failed(self) -> None:
    """After an error, before it closes."""

  def _update_state(self):
    super()._update_state()
    if ui_state.driving_view or not device.awake:  # not at ignition: the car can be on for long before a drive starts
      self._close()

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    self._close()

  def _render(self, rect: rl.Rectangle):
    try:
      if self._scene is None:
        self._scene = self._new_scene(rect)
      self._scene.show(rect, NIGHT, self.VEIL)
      self._draw(rect)
    except Exception:  # an extra must never take the interface down with it
      cloudlog.exception("parked card: closed after an error")
      self._failed()
      self._close()

  def _new_scene(self, rect: rl.Rectangle) -> PixelScene:
    scene = PixelScene(rect.width, rect.height, season_now(), color=car_paint())
    scene.paint(NIGHT_HOUR, 2.0, 0.0, lamps=0.0)
    return scene

  def _button(self, area: rl.Rectangle, words: str, main: bool = True) -> None:
    block(area.x, area.y, area.width, area.height, color(GOLD if main else WHITE, 1.0 if main else 0.16))
    self._text(words, area.x + area.width / 2, area.y + area.height / 2 - 31, 56, FontWeight.SEMI_BOLD, tint=NIGHT if main else WHITE, align=0.5)

  def _draw(self, rect: rl.Rectangle) -> None:
    raise NotImplementedError

  @staticmethod
  def _text(words: str, x: float, y: float, size: int, weight: FontWeight, alpha: float = 1.0, tint: RGB = WHITE, align: float = 0.0) -> None:
    font = gui_app.font(weight)
    width = measure_text_cached(font, words, size).x
    rl.draw_text_ex(font, words, rl.Vector2(round(x - width * align), round(y)), size, 0, color(tint, alpha))
