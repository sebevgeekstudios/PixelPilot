"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The gap meter on the comma 3X: a line on the road behind the car ahead, and next to that car how many seconds you are
behind it, only while that is less than 1.8. See gap_meter.py for when.

With sunnypilot longitudinal control the stock chevron already marks the car ahead, so only the seconds are added. If
"Display Metrics Below Chevron" shows the time already, nothing is.
"""
import numpy as np
import raylib_nb as rl

from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.controls.radard import RADAR_TO_CAMERA
from openpilot.selfdrive.ui.sunnypilot.onroad.chevron_metrics import ChevronOptions
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.gap_meter import CLOSE, VERY_CLOSE, GapMeter
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
from openpilot.system.ui.lib.application import gui_app, FontWeight
from openpilot.system.ui.lib.polygon import draw_polygon
from openpilot.system.ui.lib.text_measure import measure_text_cached

WHITE, AMBER, RED = (255, 255, 255), (255, 176, 46), (255, 92, 60)
OPACITY = 0.85
FONT_SIZE = 88
SIDE, RIGHT, BOTTOM = 28, 60, 330  # room next to the car, and to the edges of the camera picture
BAR_WIDTH, BAR_MIN, BAR_MAX = 1.8, 8.0, 24.0  # meters wide, pixels tall
NEAREST = 3.0  # meters. Closer than this there is no road to see
STALE_SECONDS = 0.5


def tint(gap: float) -> tuple[int, int, int]:
  return RED if gap < VERY_CLOSE else AMBER if gap < CLOSE else WHITE


class GapLine:
  def __init__(self):
    self.meter = GapMeter()
    self.failed = False
    self._last = float("-inf")
    self._font = gui_app.font(FontWeight.BOLD)

  def draw(self, model_renderer, rect: rl.Rectangle) -> None:
    """Call it every frame, after the path is drawn."""
    if self.failed or not ui_state.pixel_options.on(Option.GAP):
      return
    try:
      self._draw(model_renderer, rect)
    except Exception:  # an extra must never take the driving screen down with it
      cloudlog.exception("gap meter: switched off after an error")
      self.failed = True

  def _draw(self, model_renderer, rect: rl.Rectangle) -> None:
    now = rl.get_time()
    dt, self._last = now - self._last, now
    if dt > STALE_SECONDS or not ui_state.received_since_started("carState"):
      self.meter.clear()
    self.meter.update(min(dt, 0.1), self._lead(), ui_state.sm["carState"].vEgo)

    chevron = ui_state.has_longitudinal_control
    if chevron and ui_state.chevron_metrics in (ChevronOptions.TTC_ONLY, ChevronOptions.ALL):
      return
    if self.meter.gap is None or self.meter.line <= 0:
      return
    bar = self._bar(model_renderer, max(self.meter.ahead, NEAREST) + RADAR_TO_CAMERA, self.meter.side)
    if bar is None:
      return

    shade = tint(self.meter.shown)
    if not chevron:
      draw_polygon(rect, bar, rl.Color(*shade, int(255 * OPACITY * self.meter.line)))
    alpha = min(self.meter.line, self.meter.number)
    if alpha > 0.01:
      self._draw_seconds(f"{self.meter.shown:.1f} s", bar, rect, shade, alpha)

  @staticmethod
  def _lead() -> tuple[float, float] | None:
    if not ui_state.received_since_started("radarState") or not ui_state.sm.valid["radarState"]:
      return None
    lead = ui_state.sm["radarState"].leadOne
    return (max(lead.dRel, 0.0), lead.yRel) if lead.present else None

  @staticmethod
  def _bar(model_renderer, ahead: float, side: float) -> np.ndarray | None:
    """Where on the screen a line on the road goes, right behind a car this far ahead: far left, far right, near right, near left."""
    path = model_renderer._path.raw_points
    if len(path) == 0:
      return None
    x = np.array([ahead, ahead, ahead * 0.8, ahead * 0.8])
    y = -side + model_renderer._camera_offset + np.array([-1, 1, 1, -1]) * BAR_WIDTH / 2
    z = np.interp(x, path[:, 0], path[:, 2]) + model_renderer._path_offset_z
    points = model_renderer._car_space_transform @ np.vstack((x, y, z))
    if (points[2] < 1e-3).any():
      return None
    bar = (points[:2] / points[2]).T
    height = bar[2, 1] - bar[1, 1]
    if not np.isfinite(bar).all() or height <= 0:
      return None
    bar[2:] = bar[[1, 0]] + (bar[2:] - bar[[1, 0]]) * np.clip(height, BAR_MIN, BAR_MAX) / height
    return bar.astype(np.float32)

  def _draw_seconds(self, words: str, bar: np.ndarray, rect: rl.Rectangle, shade: tuple[int, int, int], alpha: float) -> None:
    size = measure_text_cached(self._font, words, FONT_SIZE)
    left, right = bar[:, 0].min(), bar[:, 0].max()
    x = float(np.clip(right + SIDE, rect.x + RIGHT, rect.x + rect.width - RIGHT - size.x))
    y = float(np.clip(bar[:, 1].min() - 0.32 * (right - left) - size.y / 2, rect.y + RIGHT, rect.y + rect.height - BOTTOM - size.y))
    rl.draw_text_ex(self._font, words, rl.Vector2(round(x) + 4, round(y) + 4), FONT_SIZE, 0, rl.Color(0, 0, 0, int(200 * alpha)))
    rl.draw_text_ex(self._font, words, rl.Vector2(round(x), round(y)), FONT_SIZE, 0, rl.Color(*shade, int(255 * alpha)))
