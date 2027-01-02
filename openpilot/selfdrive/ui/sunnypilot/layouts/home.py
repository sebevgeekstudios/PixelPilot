"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.
"""
import raylib_nb as rl
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.layouts.home import HomeLayout, HomeLayoutState, HEAD_BUTTON_FONT_SIZE, SPACING
from openpilot.selfdrive.ui.sunnypilot.layouts.home_scene import HomeScene
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_screens import show_five_weeks, show_last_recap, show_trip
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos, TextAlignment
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.lib.multilang import tr, trn
from openpilot.system.ui.sunnypilot.widgets.wordmark import COLUMNS, ROWS, draw_wordmark
from openpilot.system.ui.widgets.label import gui_label

BRAND_FONT_SIZE = 40
BRAND_DESC_SPACING = 28
BRAND_BLOCK = 6  # one block of the name


class HomeLayoutSP(HomeLayout):
  def __init__(self):
    super().__init__()
    self._scene: HomeScene | None = None
    try:
      self._scene = HomeScene()
    except Exception:
      cloudlog.exception("home scene: could not be made")

  @property
  def _shown(self) -> bool:
    return self._scene is not None and ui_state.pixel_options.on(Option.HOME)

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    if self._scene is None or self.current_state != HomeLayoutState.HOME:
      return
    point = rl.Vector2(mouse_pos.x, mouse_pos.y)
    for button, action in ((self._scene.alert_button, lambda: self._set_state(HomeLayoutState.ALERTS)),
                           (self._scene.week_button, show_five_weeks), (self._scene.drive_button, show_last_recap),
                           (self._scene.trip_button, show_trip)):
      if button is not None and rl.check_collision_point_rec(point, button):
        action()
        return

  def _render(self, rect: rl.Rectangle):
    if self._scene is not None:
      self._scene.forget_buttons()
    if self._shown:
      try:
        self._scene.draw_background(rect)
      except Exception:  # the stock home screen is always there
        cloudlog.exception("home scene: switched off after an error")
        self._scene = None
    super()._render(rect)

  def _render_home_content(self):
    if not self._shown or self._notification_image is not None:
      super()._render_home_content()
      return
    paired = ui_state.prime_state.is_paired()
    try:
      alerts = [alert.text for alert in self.offroad_alert.sorted_alerts if alert.visible]
      self._scene.draw_content(self.content_rect, alerts, room_on_the_right=0 if paired else self.right_column_rect.width + SPACING)
    except Exception:
      cloudlog.exception("home scene: switched off after an error")
      self._scene = None
      return
    if not paired:  # there is still something to set up
      self._render_right_column()

  def _render_header(self):
    font = gui_app.font(FontWeight.MEDIUM)

    version_text_width = self.header_rect.width

    if self.update_available:
      version_text_width -= self.update_notif_rect.width

      highlight_color = rl.Color(75, 95, 255, 255) if self.current_state == HomeLayoutState.UPDATE else rl.Color(54, 77, 239, 255)
      rl.draw_rectangle_rounded(self.update_notif_rect, 0.3, 10, highlight_color)

      text = tr("UPDATE")
      text_size = measure_text_cached(font, text, HEAD_BUTTON_FONT_SIZE)
      text_x = self.update_notif_rect.x + (self.update_notif_rect.width - text_size.x) // 2
      text_y = self.update_notif_rect.y + (self.update_notif_rect.height - text_size.y) // 2
      rl.draw_text_ex(font, text, rl.Vector2(int(text_x), int(text_y)), HEAD_BUTTON_FONT_SIZE, 0, rl.WHITE)

    if self.alert_count > 0:
      version_text_width -= self.alert_notif_rect.width

      highlight_color = rl.Color(255, 70, 70, 255) if self.current_state == HomeLayoutState.ALERTS else rl.Color(226, 44, 44, 255)
      rl.draw_rectangle_rounded(self.alert_notif_rect, 0.3, 10, highlight_color)

      alert_text = trn("{} ALERT", "{} ALERTS", self.alert_count).format(self.alert_count)
      text_size = measure_text_cached(font, alert_text, HEAD_BUTTON_FONT_SIZE)
      text_x = self.alert_notif_rect.x + (self.alert_notif_rect.width - text_size.x) // 2
      text_y = self.alert_notif_rect.y + (self.alert_notif_rect.height - text_size.y) // 2
      rl.draw_text_ex(font, alert_text, rl.Vector2(int(text_x), int(text_y)), HEAD_BUTTON_FONT_SIZE, 0, rl.WHITE)

    if self.update_available or self.alert_count > 0:
      version_text_width -= SPACING * 1.5

    version_right = self.header_rect.x + self.header_rect.width
    version_left = version_right - version_text_width

    # what it is based on, with the version of that. The branch and the commit are in the software settings
    version = (self.params.get("UpdaterCurrentDescription") or "").split(" / ")[0]
    description = f"based on sunnypilot {version}".strip()
    font = gui_app.font(FontWeight.NORMAL)
    brand_width = COLUMNS * BRAND_BLOCK
    room = version_text_width - brand_width - BRAND_DESC_SPACING
    size = next((size for size in (BRAND_FONT_SIZE, 34) if measure_text_cached(font, description, size).x <= room), 28)
    desc_width = min(measure_text_cached(font, description, size).x, room)
    gui_label(rl.Rectangle(version_right - desc_width, self.header_rect.y, desc_width, self.header_rect.height), description, size, rl.WHITE,
              alignment=TextAlignment.RIGHT)
    draw_wordmark(max(version_left, version_right - desc_width - BRAND_DESC_SPACING - brand_width),
                  self.header_rect.y + (self.header_rect.height - ROWS * BRAND_BLOCK) / 2, BRAND_BLOCK)
