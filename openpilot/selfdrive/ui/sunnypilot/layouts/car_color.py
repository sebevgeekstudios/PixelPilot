"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Where you pick the color of the little car. It changes everywhere at once.
"""
import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.look import car_paint, season_now
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import FontWeight, MousePos
from openpilot.system.ui.lib.multilang import tr, tr_noop
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import CAR_COLORS, PixelScene
from openpilot.system.ui.sunnypilot.widgets.pixels import NIGHT, WHITE, block, color

NAMES = {"silver": tr_noop("Silver"), "white": tr_noop("White"), "gray": tr_noop("Gray"), "black": tr_noop("Black"),
         "blue": tr_noop("Blue"), "teal": tr_noop("Teal"), "green": tr_noop("Green"), "red": tr_noop("Red")}
WIDTH, HEIGHT, STEP = 180, 120, 220
DAY_HOUR = 10.0


def color_name() -> str:
  name = ui_state.pixel_options.car_color
  return name if name in CAR_COLORS else "silver"


class CarColor(ParkedCard):
  VEIL = 0.0

  def __init__(self):
    super().__init__()
    self.swatches: dict[str, rl.Rectangle] = {}
    self.done = rl.Rectangle(0, 0, 0, 0)

  def _new_scene(self, rect: rl.Rectangle) -> PixelScene:
    scene = PixelScene(rect.width, rect.height, season_now(), 0.52, color=car_paint())
    scene.paint(DAY_HOUR, 2.0, 0.0, lamps=0.0)
    return scene

  def _handle_mouse_release(self, mouse_pos: MousePos):
    point = rl.Vector2(mouse_pos.x, mouse_pos.y)
    for name, area in self.swatches.items():
      if rl.check_collision_point_rec(point, rl.Rectangle(area.x - 20, area.y - 20, area.width + 40, area.height + 90)):
        ui_state.pixel_options.set_car_color(name)
        if self._scene is not None:
          self._scene.close()
          self._scene = None
        return
    if rl.check_collision_point_rec(point, self.done):
      self._close()

  def _draw(self, rect: rl.Rectangle) -> None:
    rl.draw_rectangle_gradient_v(int(rect.x), int(rect.y), int(rect.width), 300, color(NIGHT, 0.6), color(NIGHT, 0.0))
    self._text(tr("Pick your color"), rect.x + 110, rect.y + 76, 92, FontWeight.SEMI_BOLD)
    self.done = rl.Rectangle(rect.x + rect.width - 110 - 340, rect.y + 70, 340, 120)
    self._button(self.done, tr("Done"))
    top, left = rect.y + rect.height - 266, rect.x + (rect.width - len(CAR_COLORS) * STEP + STEP - WIDTH) / 2
    block(rect.x, top - 46, rect.width, rect.height, color(NIGHT, 0.86))
    for i, (name, paint) in enumerate(CAR_COLORS.items()):
      area = self.swatches[name] = rl.Rectangle(left + i * STEP, top, WIDTH, HEIGHT)
      picked = name == color_name()
      if picked:
        block(area.x - 10, area.y - 10, WIDTH + 20, HEIGHT + 20, color(WHITE))
        block(area.x - 4, area.y - 4, WIDTH + 8, HEIGHT + 8, color(NIGHT))
      block(area.x, area.y, WIDTH, HEIGHT, color(paint.body))
      block(area.x, area.y, WIDTH, 16, color(paint.bright))
      block(area.x, area.y + HEIGHT - 24, WIDTH, 24, color(paint.shade))
      self._text(tr(NAMES[name]), area.x + WIDTH / 2, area.y + HEIGHT + 24, 44, FontWeight.SEMI_BOLD if picked else FontWeight.NORMAL,
                 1.0 if picked else 0.7, align=0.5)
