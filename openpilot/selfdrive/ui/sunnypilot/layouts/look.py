"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

How the little pixel world looks for you: the season or holiday of today, your birthday included, and the color of your car.
"""
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.sunnypilot.widgets import pixel_scene
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import Paint, Season, paint_named


def season_now() -> Season:
  return pixel_scene.season_now(ui_state.pixel_options.birthday, ui_state.drive_memory.last_day)


def car_paint() -> Paint:
  return paint_named(ui_state.pixel_options.car_color)
