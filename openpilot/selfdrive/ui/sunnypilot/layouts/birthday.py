"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Where you can give your birthday, for a boot scene with balloons. Only the month and the day, and it stays on the device.
"""
import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.pixel_options import DAYS
from openpilot.system.ui.lib.application import FontWeight, MousePos
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.sunnypilot.widgets.pixels import GOLD

MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def birthday_text() -> str:
  birthday = ui_state.pixel_options.birthday
  return f"{tr(MONTHS[birthday[0] - 1])} {birthday[1]}" if birthday else ""


class Birthday(ParkedCard):
  def __init__(self):
    super().__init__()
    self.month, self.day = ui_state.pixel_options.birthday or (1, 1)
    self.buttons: dict[str, rl.Rectangle] = {}

  def _handle_mouse_release(self, mouse_pos: MousePos):
    point = rl.Vector2(mouse_pos.x, mouse_pos.y)
    pressed = next((name for name, area in self.buttons.items() if rl.check_collision_point_rec(point, area)), "")
    if pressed in ("month-", "month+"):
      self.month = (self.month - 1 + (1 if pressed == "month+" else -1)) % 12 + 1
      self.day = min(self.day, DAYS[self.month - 1])
    elif pressed in ("day-", "day+"):
      self.day = (self.day - 1 + (1 if pressed == "day+" else -1)) % DAYS[self.month - 1] + 1
    elif pressed in ("save", "remove"):
      ui_state.pixel_options.set_birthday((self.month, self.day) if pressed == "save" else None)
      self._close()
    elif pressed == "cancel":
      self._close()

  def _draw(self, rect: rl.Rectangle) -> None:
    middle = rect.x + rect.width / 2
    self._text(tr("Your birthday"), middle, rect.y + 90, 92, FontWeight.SEMI_BOLD, align=0.5)
    self._text(tr("For balloons on the day. It is only kept on this device."), middle, rect.y + 206, 46, FontWeight.NORMAL, 0.7, align=0.5)
    for i, (name, words) in enumerate((("month", tr(MONTHS[self.month - 1])), ("day", str(self.day)))):
      y = rect.y + 330 + i * 190
      for sign, x in (("-", middle - 560), ("+", middle + 410)):
        self.buttons[name + sign] = rl.Rectangle(x, y, 150, 150)
        self._button(self.buttons[name + sign], sign, main=False)
      self._text(words, middle, y + 24, 100, FontWeight.SEMI_BOLD, 1.0, GOLD, align=0.5)
    choices = [("cancel", tr("Cancel")), ("save", tr("Save"))]
    if ui_state.pixel_options.birthday is not None:
      choices.insert(1, ("remove", tr("Remove")))
    left = middle - (len(choices) * 420 - 40) / 2
    for i, (name, words) in enumerate(choices):
      self.buttons[name] = rl.Rectangle(left + i * 420, rect.y + rect.height - 230, 380, 130)
      self._button(self.buttons[name], words, main=name == "save")
