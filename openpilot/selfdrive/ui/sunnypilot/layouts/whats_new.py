"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

What changed in PixelPilot, once after each update that has something to tell. Settings, PixelPilot shows it again.

To tell about a new version: write NEWS anew, and make NUMBER one higher.
"""
import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import FontWeight, MousePos
from openpilot.system.ui.lib.multilang import tr, tr_noop
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, block, color, mix
from openpilot.system.ui.sunnypilot.widgets.wordmark import COLUMNS, draw_wordmark

NUMBER = 3
NEWS = (
  (tr_noop("Home stays up while you are in park"), tr_noop("The camera comes up when you leave park.")),
  (tr_noop("See the camera sooner"), tr_noop("In park, tap the round button at the bottom left.")),
  (tr_noop("Rather have the camera at once?"), tr_noop("Switch this off in Settings, then PixelPilot.")),
  (tr_noop("Your car got new wheels"), tr_noop("And its roof has the color you picked.")),
)
READ_AFTER = 8.0  # seconds on the screen. Then it does not come back, also when you did not touch it
LOGO = 9
BUTTON_WIDTH, BUTTON_HEIGHT = 420, 124


class WhatsNew(ParkedCard):
  def __init__(self):
    super().__init__()
    self._start: float | None = None

  @staticmethod
  def wanted() -> bool:
    return ui_state.pixel_options.news_seen < NUMBER

  def _failed(self) -> None:
    ui_state.pixel_options.see_news(NUMBER)

  def _handle_mouse_release(self, mouse_pos: MousePos):
    ui_state.pixel_options.see_news(NUMBER)
    super()._handle_mouse_release(mouse_pos)

  def _draw(self, rect: rl.Rectangle) -> None:
    now = rl.get_time()
    self._start = now if self._start is None else self._start
    if now - self._start > READ_AFTER:
      ui_state.pixel_options.see_news(NUMBER)
    middle, left = rect.x + rect.width / 2, rect.x + 500
    draw_wordmark(middle - COLUMNS * LOGO / 2, rect.y + 80, LOGO)
    self._text(tr("What's new"), middle, rect.y + 172, 92, FontWeight.SEMI_BOLD, align=0.5)
    for i, (title, words) in enumerate(NEWS):
      y = rect.y + 334 + i * 132
      block(left, y + 14, 34, 34, color(mix(CORAL, GOLD, i / max(len(NEWS) - 1, 1))))
      self._text(tr(title), left + 76, y, 58, FontWeight.SEMI_BOLD)
      self._text(tr(words), left + 76, y + 64, 44, FontWeight.NORMAL, 0.7)
    self._button(rl.Rectangle(middle - BUTTON_WIDTH / 2, rect.y + rect.height - BUTTON_HEIGHT - 60, BUTTON_WIDTH, BUTTON_HEIGHT), tr("Got it"))
