"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Puts up the two screens the comma 3X shows by itself while parked: the sunrise after a boot, and the recap after a drive.
If either cannot be made, the interface goes on as if it was not there.
"""
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.sunnypilot.layouts.boot_intro import BootIntro
from openpilot.selfdrive.ui.sunnypilot.layouts.drive_recap import DriveRecap
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.car_name import current_car
from openpilot.system.ui.lib.application import gui_app


def show_boot_intro() -> None:
  try:
    if BootIntro.wanted():
      gui_app.push_widget(BootIntro())
  except Exception:
    cloudlog.exception("could not show the boot intro")


def show_recap_after_drive(on_home: bool) -> None:
  """Call this from the main screen only: that does not run while a dialog is open over it."""
  if not on_home or ui_state.ignition or ui_state.is_body:
    return
  finished = ui_state.drive_memory.take_finished()
  if finished is None:
    return
  try:
    gui_app.push_widget(DriveRecap(finished[0], current_car(ui_state), finished[1]))
  except Exception:
    cloudlog.exception("could not show the drive recap")
