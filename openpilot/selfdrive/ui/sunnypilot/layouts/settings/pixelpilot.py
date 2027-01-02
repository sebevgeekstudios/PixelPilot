"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Everything you can set about PixelPilot: how it looks, a switch for each thing it adds to the screen, and what it remembers.
All of it works at once.
"""
from functools import partial

import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.birthday import birthday_text
from openpilot.selfdrive.ui.sunnypilot.layouts.car_color import NAMES, color_name
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_screens import clear_drives, show_birthday, show_car_color, show_whats_new
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.multilang import tr, tr_noop
from openpilot.system.ui.sunnypilot.widgets.list_view import button_item_sp, toggle_item_sp
from openpilot.system.ui.widgets import DialogResult, Widget
from openpilot.system.ui.widgets.confirm_dialog import ConfirmDialog, alert_dialog
from openpilot.system.ui.widgets.scroller_tici import Scroller

SWITCHES = (
  (Option.HOME, tr_noop("Pixel Home Screen"), tr_noop("The scenery, your week, your last drive and your bests. Off brings back sunnypilot's home screen.")),
  (Option.BOOT, tr_noop("Boot Scene"), tr_noop("A few seconds of the season outside when the device starts.")),
  (Option.RECAP, tr_noop("Recap After a Drive"), tr_noop("Comes up when you park. Without it, you can still tap Last drive on the pixel home screen.")),
  (Option.PARK_RECAP, tr_noop("Recap While in Park"),
   tr_noop("Also after 30 seconds in park with the car on, then the home screen until you leave park. Needs Recap After a Drive.")),
  (Option.PARK, tr_noop("Home Screen Until You Leave Park"),
   tr_noop("With the car on, the camera waits until you leave park. To see it sooner, tap the round button at the bottom left.")),
  (Option.GAP, tr_noop("Following Gap"), tr_noop("A line behind the car ahead while you drive, with the seconds when the gap gets short.")),
  (Option.SLOWDOWN, tr_noop("Slowdown Notes"), tr_noop("Says when sunnypilot slows down for a curve or a speed limit.")),
  (Option.TRAFFIC, tr_noop("Traffic Timer"), tr_noop("Says how long you have been in stop-and-go traffic.")),
)


class PixelPilotLayout(Widget):
  def __init__(self):
    super().__init__()
    options = ui_state.pixel_options
    self._switches = {option: toggle_item_sp(partial(tr, title), partial(tr, words), options.on(option), partial(options.set, option))
                      for option, title, words in SWITCHES}
    news = button_item_sp(lambda: tr("What's New"), lambda: tr("VIEW"), lambda: tr("What the last PixelPilot update changed."),
                          callback=show_whats_new, enabled=ui_state.is_offroad)
    car = button_item_sp(lambda: tr("Car Color"), lambda: tr("CHANGE"), lambda: tr("The color of the little car on every screen."),
                         callback=show_car_color, enabled=ui_state.is_offroad)
    car.action_item.set_value(lambda: tr(NAMES[color_name()]))
    birthday = button_item_sp(lambda: tr("Birthday"), lambda: tr("CHANGE") if ui_state.pixel_options.birthday else tr("ADD"),
                              lambda: tr("Balloons when the device starts on your birthday. It is only kept on this device."),
                              callback=show_birthday, enabled=ui_state.is_offroad)
    birthday.action_item.set_value(birthday_text)
    clear = button_item_sp(lambda: tr("Clear Drive Data"), lambda: tr("CLEAR"),
                           lambda: tr("Erases PixelPilot's totals, bests, milestones and last recap. It does not erase sunnypilot's own recordings, " +
                                      "or anything already uploaded."),
                           callback=self._ask_to_clear, enabled=ui_state.is_offroad)
    self._scroller = Scroller([car, birthday, *self._switches.values(), news, clear], line_separator=True, spacing=0)

  @staticmethod
  def _ask_to_clear() -> None:
    def answered(result: DialogResult) -> None:
      if result == DialogResult.CONFIRM and not clear_drives():
        gui_app.push_widget(alert_dialog(tr("Some of it could not be erased. Restart the device and try again.")))

    gui_app.push_widget(ConfirmDialog(tr("Erase your totals, bests, milestones and last recap? This cannot be undone."), tr("Erase"), callback=answered))

  def _render(self, rect: rl.Rectangle):
    self._scroller.render(rect)

  def show_event(self):
    super().show_event()
    self._scroller.show_event()
