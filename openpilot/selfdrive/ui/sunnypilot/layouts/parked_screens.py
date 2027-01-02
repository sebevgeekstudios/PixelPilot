"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Puts up the screens that lie over the home screen of the parked comma 3X: the scene after a boot, the recap after a drive,
what is new, and the ones you open yourself. If one cannot be made, the interface goes on as if it was not there.
"""
from dataclasses import replace

from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.sunnypilot.layouts.birthday import Birthday
from openpilot.selfdrive.ui.sunnypilot.layouts.boot_intro import BootIntro
from openpilot.selfdrive.ui.sunnypilot.layouts.car_color import CarColor
from openpilot.selfdrive.ui.sunnypilot.layouts.drive_art import DriveArt
from openpilot.selfdrive.ui.sunnypilot.layouts.drive_recap import DriveRecap
from openpilot.selfdrive.ui.sunnypilot.layouts.five_weeks import FiveWeeks
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.selfdrive.ui.sunnypilot.layouts.trip_view import TripView
from openpilot.selfdrive.ui.sunnypilot.layouts.whats_new import WhatsNew
from openpilot.selfdrive.ui.ui_state import device, ui_state
from openpilot.sunnypilot.selfdrive.ui.car_name import current_car
from openpilot.sunnypilot.selfdrive.ui.drive_tracker import Drive
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
from openpilot.system.ui.lib.application import gui_app

RECAP_AFTER = 30.0  # seconds in park with the car on

_route: tuple[Drive, DriveArt] | None = None  # the picture of the last drive, until the next one or a restart


def show_boot_intro() -> None:
  try:
    if ui_state.pixel_options.on(Option.BOOT) and BootIntro.wanted():
      gui_app.push_widget(BootIntro())
  except Exception:
    cloudlog.exception("could not show the boot intro")


def _draw_route() -> None:
  """Right after a drive: makes the picture of the route, and forgets the places."""
  global _route
  recent = ui_state.drive_memory.recent
  if recent is None or not recent[0].places:
    return
  try:
    _route = recent[0], DriveArt(recent[0].places, ui_state.is_metric)
  except Exception:
    cloudlog.exception("could not draw the route")
  finally:
    recent[0].places.clear()


def _route_of(drive: Drive) -> DriveArt | None:
  return _route[1] if _route is not None and _route[0] is drive else None


def _show_recap_in_park() -> None:
  """You are waiting in park with the car on: the drive so far, and then the home screen until you leave park."""
  options, wait = ui_state.pixel_options, ui_state.park_wait
  if wait.parked_for() < RECAP_AFTER or not (options.on(Option.RECAP) and options.on(Option.PARK_RECAP)):
    return
  try:
    so_far = ui_state.drive_memory.take_so_far(ui_state)
    if so_far is not None:
      recap = DriveRecap(so_far[0], current_car(ui_state), so_far[1], car_on=True)
      wait.rest()
      ui_state.reset_onroad_sleep_timer()  # in case the screen is set to dim or go dark on a drive
      gui_app.push_widget(recap)
  except Exception:
    cloudlog.exception("could not show the recap in park")
    wait.show_driving()


def close_parked_screens() -> None:
  """Nobody has touched the screen for a while. With the car off it goes dark now, or the screensaver comes over it, and what was
  open would still be there the next time you look."""
  screen = gui_app.get_active_widget()
  if not ui_state.ignition and isinstance(screen, DriveRecap | ParkedCard):
    gui_app.pop_widget()


def show_parked_screens(on_home: bool, on_road: bool = False) -> None:
  """Call this from the main screen only: that does not run while a dialog is open over it."""
  _draw_route()
  if on_road and not ui_state.is_body:
    _show_recap_in_park()
  if not on_home or ui_state.driving_view or ui_state.is_body:
    return
  # with the car on, the last drive is over and done with. What is new can still be read, until you leave park
  finished = None if ui_state.ignition or ui_state.started else ui_state.drive_memory.take_finished()
  try:
    if finished is not None and ui_state.pixel_options.on(Option.RECAP):
      gui_app.push_widget(DriveRecap(finished[0], current_car(ui_state), finished[1], _route_of(finished[0])))
    elif device.awake and WhatsNew.wanted():
      show_whats_new()
  except Exception:
    cloudlog.exception("could not show the drive recap")


def _show(card: type[ParkedCard]) -> None:
  try:
    gui_app.push_widget(card())
  except Exception:
    cloudlog.exception("could not show a card")


def show_whats_new() -> None:
  _show(WhatsNew)


def show_car_color() -> None:
  _show(CarColor)


def show_birthday() -> None:
  _show(Birthday)


def clear_drives() -> bool:
  """Everything PixelPilot remembers about your drives. False when some of it could not be removed."""
  global _route
  _route = None
  return ui_state.drive_memory.clear()


def show_last_recap() -> None:
  memory = ui_state.drive_memory
  if memory.recent is None:
    return
  drive, saved = memory.recent
  try:
    week = memory.week(ui_state.params)  # as it is now
    saved = replace(saved, week=week if week is not None and week.drives > 0 else None, trip=memory.last_trip())
    gui_app.push_widget(DriveRecap(drive, current_car(ui_state), saved, _route_of(drive), again=True))
  except Exception:
    cloudlog.exception("could not show the last recap")


def show_five_weeks() -> None:
  try:
    today = ui_state.drive_memory.day(ui_state.params)
    if today is not None:
      gui_app.push_widget(FiveWeeks(ui_state.drive_memory.log, today, ui_state.is_metric))
  except Exception:
    cloudlog.exception("could not show the last five weeks")


def show_trip() -> None:
  try:
    memory = ui_state.drive_memory
    trip = memory.trip(ui_state.params)
    if trip is not None:
      gui_app.push_widget(TripView(trip, memory.day(ui_state.params), ui_state.is_metric))
  except Exception:
    cloudlog.exception("could not show the trip")
