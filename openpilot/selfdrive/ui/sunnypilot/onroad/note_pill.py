"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

One short note under the speed on the comma 3X: why sunnypilot is slowing down, or how long you have been in traffic.
It makes way for every alert, and makes no sound. See driving_notes.py for where the notes come from.
"""
import raylib_nb as rl

from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
from openpilot.sunnypilot.selfdrive.ui.speed_notes import Why
from openpilot.system.ui.lib.application import gui_app, FontWeight
from openpilot.system.ui.lib.text_measure import measure_text_cached

AlertSize = log.SelfdriveState.AlertSize

TOP, HEIGHT, PADDING = 335, 92, 38  # pixels below the top of the camera picture. Under the speed's unit
FONT_SIZE = 52
DOT_RADIUS, DOT_GAP = 11, 24
FADE_SECONDS = 0.25
AMBER, WHITE, GREEN = (255, 176, 46), (255, 255, 255), (128, 216, 166)


def minutes(seconds: float) -> str:
  return f"{max(1, int(seconds // 60))} min"


def current_note(notes, is_metric: bool, slowdowns: bool = True, timer: bool = True) -> tuple[str, tuple[int, int, int]] | None:
  """The words and the color of the dot. A reason for slowing down goes before traffic."""
  why, traffic = notes.slowdown.why if slowdowns else None, notes.traffic
  if why == Why.CURVE:
    return "Slowing for curve", AMBER
  if why == Why.LIMIT:
    limit = round(notes.limit * (CV.MS_TO_KPH if is_metric else CV.MS_TO_MPH))
    return (f"Slowing for {limit} limit" if limit > 0 else "Slowing for speed limit"), AMBER
  if not timer:
    return None
  if traffic.seconds is not None:
    return f"Traffic {minutes(traffic.seconds)}", WHITE
  if traffic.cleared is not None:
    return f"Clear after {minutes(traffic.cleared)}", GREEN
  return None


class NotePill:
  def __init__(self):
    self.failed = False
    self._note: tuple[str, tuple[int, int, int]] | None = None
    self._alpha = 0.0
    self._font = gui_app.font(FontWeight.SEMI_BOLD)

  def render(self, rect: rl.Rectangle) -> None:
    if self.failed:
      return
    try:
      self._render(rect)
    except Exception:  # an extra must never take the driving screen down with it
      cloudlog.exception("note pill: switched off after an error")
      self.failed = True

  def _render(self, rect: rl.Rectangle) -> None:
    if ui_state.sm["selfdriveState"].alertSize != AlertSize.none:
      self._alpha = 0.0  # at once
      return
    options = ui_state.pixel_options
    note = current_note(ui_state.driving_notes, ui_state.is_metric, options.on(Option.SLOWDOWN), options.on(Option.TRAFFIC))
    step = 1 / (FADE_SECONDS * gui_app.target_fps)
    self._alpha = min(self._alpha + step, 1.0) if note is not None else max(self._alpha - step, 0.0)
    self._note = note or self._note
    if self._note is None or self._alpha <= 0.01:
      return

    words, dot = self._note
    size = measure_text_cached(self._font, words, FONT_SIZE)
    width = 2 * PADDING + 2 * DOT_RADIUS + DOT_GAP + size.x
    x, y = rect.x + (rect.width - width) / 2, rect.y + TOP
    rl.draw_rectangle_rounded(rl.Rectangle(x, y, width, HEIGHT), 1.0, 10, rl.Color(0, 0, 0, int(176 * self._alpha)))
    rl.draw_circle_v(rl.Vector2(x + PADDING + DOT_RADIUS, y + HEIGHT / 2), DOT_RADIUS, rl.Color(*dot, int(255 * self._alpha)))
    place = rl.Vector2(round(x + PADDING + 2 * DOT_RADIUS + DOT_GAP), round(y + (HEIGHT - size.y) / 2))
    rl.draw_text_ex(self._font, words, place, FONT_SIZE, 0, rl.Color(255, 255, 255, int(235 * self._alpha)))
