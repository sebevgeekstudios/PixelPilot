"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The recap after a drive on the comma 3X: the little car comes to a stop while it gets dark, then come the numbers, the line
of the drive, the trip it is part of, your week and how smooth it was, all in square blocks. It is laid out on a small canvas and drawn enlarged
(see big_canvas.py). A tap goes on to the next page, and starting the car closes it. After the last page it closes by itself.
Opened again from the home screen, it begins with the numbers. In park with the car on, it stays until you leave park.
"""
import math
from collections.abc import Callable

import raylib_nb as rl

from openpilot.common.constants import CV
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.sunnypilot.layouts import drive_art
from openpilot.selfdrive.ui.sunnypilot.layouts.home_scene import duration_text, stops_text, trip_title
from openpilot.selfdrive.ui.sunnypilot.layouts.look import car_paint, season_now
from openpilot.selfdrive.ui.ui_state import device, ui_state
from openpilot.sunnypilot.selfdrive.ui.drive_log import Best, Record, Saved, Trip, Week
from openpilot.sunnypilot.selfdrive.ui.drive_tracker import HARD_BRAKE, SHORTEST_SCORED, Drive
from openpilot.sunnypilot.selfdrive.ui.milestones import Kind, Milestone
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos
from openpilot.system.ui.lib.multilang import tr, tr_noop, trn
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.sunnypilot.widgets.big_canvas import CANVAS_HEIGHT, enlarged
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import NIGHT_HOUR, SUNSET_HOUR, PixelScene
from openpilot.system.ui.sunnypilot.widgets.pixels import AMBER, CORAL, GOLD, MINT, NIGHT, WHITE, RGB, block, clamp01, color, mix, smooth
from openpilot.system.ui.widgets import Widget

STOP_SECONDS = 3.6  # the road has come to a stop
SUNSET_SECONDS = 4.6  # it is dark, and the recap comes up
ROAD_SPEED = 34  # cells of the scene per second, before it slows down
RECORD_AT, RECORD_SECONDS = 2.6, 4.0  # on the recap page
ROWS_FADE, CARD_FADE = 0.35, 0.5  # seconds
PAGE_SECONDS = 5.6  # then the next one slides in
LAST_PAGE_SECONDS = 10.0  # then you are back home
SLIDE_SECONDS = 0.7

LEFT, TOP = 24, 14  # the canvas is a little higher than the comma four's screen
SCREEN_ON_SECONDS = 60
STAT_WIDTH = 172
STAT_FONT_SIZES = (60, 54, 48)
CAR_FONT_SIZES = (26, 22, 18)
CAR_GAP = 24  # least space between the title and the car
BAR_HEIGHT = 14
BAR_BLOCKS = 41
VEIL = NIGHT
STAR = ("...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", ".#...#.")
TRIP_ROWS = 6  # drives of a trip that fit under each other
WEEKDAYS = tr_noop("MTWTFSS")  # one letter for each day, Monday first


def star(x: float, y: float, size: float, tint: rl.Color) -> None:
  """A star of blocks. x and y are its middle, size that of one block."""
  for row, cells in enumerate(STAR):
    for column, cell in enumerate(cells):
      if cell == "#" and size > 0.3:
        block(x + (column - 3.5) * size, y + (row - 3.5) * size, size, size, tint)


def stats(drive: Drive, is_metric: bool, count: float = 1.0) -> list[tuple[str, str]]:
  """The three numbers with their labels. count runs from 0 to 1 while they count up."""
  distance = drive.distance / 1000 * (1.0 if is_metric else CV.KPH_TO_MPH)
  top = drive.top_speed * (CV.MS_TO_KPH if is_metric else CV.MS_TO_MPH)
  minutes = max(1, round(drive.duration / 60))

  if minutes < 100:
    time_text, time_label = str(round(minutes * count)), trn("minute", "minutes", minutes)
  else:
    shown = round(minutes * count)
    time_text, time_label = f"{shown // 60}:{shown % 60:02d}", tr("hours")
  return [
    (f"{distance * count:.{1 if distance < 99.95 else 0}f}", tr("km") if is_metric else tr("miles")),
    (time_text, time_label),
    (str(round(top * count)), tr("top km/h") if is_metric else tr("top mph")),
  ]


def alerts_text(count: int) -> str:
  return trn("{n} alert", "{n} alerts", count).format(n=count) if count else tr("no alerts")


def distance_text(meters: float, is_metric: bool) -> tuple[str, str]:
  distance = meters / 1000 * (1.0 if is_metric else CV.KPH_TO_MPH)
  return f"{distance:.{1 if distance < 99.95 else 0}f}", tr("km") if is_metric else tr("miles")


def record_text(record: Record, is_metric: bool) -> tuple[str, str]:
  if record.best == Best.STEERED:
    minutes = round(record.value / 60)
    return tr("Longest steered stretch"), tr("{n} min").format(n=minutes) if minutes < 60 else tr("{h} h {m} min").format(h=minutes // 60, m=minutes % 60)
  return tr("Longest drive"), " ".join(distance_text(record.value, is_metric))


def brakes_text(count: int) -> str:
  return trn("{n} hard brake", "{n} hard brakes", count).format(n=count) if count else tr("No hard brakes")


def against_best_text(score: int, before: int | None) -> str:
  if before is None:
    return tr("Your first score")
  if score > before:
    return tr("A new best")
  if score == before:
    return tr("Same as your best")
  return trn("{n} point from your best", "{n} points from your best", before - score).format(n=before - score)


def line_text(drive: Drive, is_metric: bool) -> str:
  """27.0 miles, 38 minutes"""
  (distance, unit), (duration, label), _ = stats(drive, is_metric)
  return f"{distance} {unit}, {duration} {label}"


class DriveRecap(Widget):
  def __init__(self, drive: Drive, car: str, saved: Saved | None = None, art: drive_art.DriveArt | None = None, again: bool = False,
               car_on: bool = False):
    super().__init__()
    self._drive = drive
    self._car = car
    self._saved = saved = saved or Saved()
    self._is_metric = ui_state.is_metric
    self._scene = PixelScene(4 * 2 * CANVAS_HEIGHT, 4 * CANVAS_HEIGHT, season_now(), color=car_paint())
    self._painted = False  # once the car stands still, so does the picture
    self._skip = SUNSET_SECONDS if again else 0.0
    self._until_drive = again or car_on  # those come up while the car can be on
    self._start = rl.get_time() - self._skip

    self._pages: list[Callable[[rl.Rectangle, float], None]] = [self._render_recap]
    if saved.milestone is not None:
      self._pages.append(lambda rect, t: self._render_milestone(rect, t, saved.milestone))
    self._art = art or drive_art.DriveArt(drive.places, self._is_metric)
    drive.places.clear()  # from here on there is only the picture
    self._art_page = -1
    if self._art.ready_to_show:
      self._art_page = len(self._pages)
      self._pages.append(self._render_art)
    if saved.trip is not None:
      title = trip_title(saved.trip, ui_state.drive_memory.day(ui_state.params))
      self._pages.append(lambda rect, t: self._render_trip(rect, t, saved.trip, title))
    if saved.week is not None:
      self._pages.append(lambda rect, t: self._render_week(rect, t, saved.week))
    if drive.moving >= 60 * SHORTEST_SCORED:
      self._pages.append(self._render_smooth)
    self._page = 0
    self._page_start = self._start + SUNSET_SECONDS

  @property
  def _elapsed(self) -> float:
    return rl.get_time() - self._start

  def show_event(self):
    super().show_event()
    self._start = rl.get_time() - self._skip
    self._page, self._page_start = 0, self._start + SUNSET_SECONDS
    self._painted = False
    device.set_override_interactive_timeout(SCREEN_ON_SECONDS)  # the screen would go dark halfway

  def hide_event(self):
    super().hide_event()
    self._scene.close()
    device.set_override_interactive_timeout(None)

  def _next_page(self):
    if self._page + 1 < len(self._pages):
      self._page += 1
      self._page_start = rl.get_time()
    else:
      self._close()

  def _close(self):
    if gui_app.get_active_widget() is self:
      gui_app.pop_widget()

  def _update_state(self):
    super()._update_state()
    leaving = ui_state.driving_view if self._until_drive else ui_state.ignition
    seconds = PAGE_SECONDS if self._page + 1 < len(self._pages) else LAST_PAGE_SECONDS
    if self._page == self._art_page:  # nothing is left of it at the end, so there is nothing more to look at
      seconds = drive_art.SECONDS
    if leaving or not device.awake:  # or the screen went dark: next time you want to see home
      self._close()
    elif rl.get_time() - self._page_start >= seconds:
      self._next_page()

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    if self._elapsed < SUNSET_SECONDS:
      self._start = rl.get_time() - SUNSET_SECONDS
      self._page_start = rl.get_time()
    else:
      self._next_page()

  @staticmethod
  def _text(words: str, x: float, y: float, size: int, weight: FontWeight, alpha: float, tint: RGB = WHITE, align: float = 0.0):
    font = gui_app.font(weight)
    width = measure_text_cached(font, words, size).x
    rl.draw_text_ex(font, words, rl.Vector2(round(x - width * align), round(y)), size, 0, color(tint, alpha))

  @staticmethod
  def _fit(words: str, sizes: tuple[int, ...], weight: FontWeight, room: float) -> int:
    font = gui_app.font(weight)
    return next((size for size in sizes if measure_text_cached(font, words, size).x <= room), sizes[-1])

  def _render(self, rect: rl.Rectangle):
    try:
      self._draw_scene(rect)
      with enlarged(rect) as canvas:
        self._draw(canvas)
    except Exception:  # an extra must never take the interface down with it
      cloudlog.exception("drive recap: closed after an error")
      self._close()

  def _draw_scene(self, rect: rl.Rectangle):
    t = self._elapsed
    if t < SUNSET_SECONDS or not self._painted:
      moving = min(t, STOP_SECONDS)
      travel = ROAD_SPEED * (moving - moving ** 2 / (2 * STOP_SECONDS))
      hour = SUNSET_HOUR - 0.6 + (NIGHT_HOUR - SUNSET_HOUR + 0.6) * smooth(t / SUNSET_SECONDS)
      self._scene.paint(hour, t, travel, lamps=1 - smooth((t - STOP_SECONDS) / 0.6))
      self._painted = t >= SUNSET_SECONDS
    self._scene.show(rect, VEIL, 0.80 * smooth((t - SUNSET_SECONDS) / 0.8) if t > SUNSET_SECONDS else 0.0)

  def _draw(self, rect: rl.Rectangle):
    t = self._elapsed
    goodbye = smooth((t - 0.6) / 0.8) * (1 - smooth((t - 3.7) / 0.7))
    if goodbye > 0.01:
      self._text(tr("That's a wrap"), rect.width / 2, 26, 52, FontWeight.SEMI_BOLD, goodbye, align=0.5)
    if t > SUNSET_SECONDS:
      self._render_pages(rect, rl.get_time() - self._page_start)

  def _render_pages(self, rect: rl.Rectangle, t: float):
    """The page you are on. The one before it slides out to the left."""
    arrived = smooth(t / SLIDE_SECONDS) if self._page > 0 else 1.0
    if arrived < 1:
      self._shifted(-rect.width * arrived, lambda: self._pages[self._page - 1](rect, 60.0))
    # it starts counting up once most of it is in view
    self._shifted(rect.width * (1 - arrived), lambda: self._pages[self._page](rect, t - (0.4 if self._page > 0 else 0.0)))

  @staticmethod
  def _shifted(x: float, draw: Callable[[], None]):
    rl.rl_push_matrix()
    try:
      rl.rl_translatef(x, TOP, 0)
      draw()
    finally:
      rl.rl_pop_matrix()

  def _render_recap(self, rect: rl.Rectangle, t: float):
    up = smooth(t / 0.8)
    drop = 22 * (1 - up)
    count = smooth((t - 0.3) / 1.5)
    right = rect.width - LEFT

    title = tr("Nice drive")
    self._text(title, LEFT, 12 + drop, 38, FontWeight.SEMI_BOLD, up)
    room = right - LEFT - CAR_GAP - measure_text_cached(gui_app.font(FontWeight.SEMI_BOLD), title, 38).x
    self._text(self._car, right, 20 + drop, self._fit(self._car, CAR_FONT_SIZES, FontWeight.ROMAN, room), FontWeight.ROMAN, 0.6 * up, align=1.0)

    # sized for the final numbers, so nothing changes size while they count up
    size = min(self._fit(value, STAT_FONT_SIZES, FontWeight.DISPLAY, STAT_WIDTH - 12) for value, _ in stats(self._drive, self._is_metric))
    for i, (value, label) in enumerate(stats(self._drive, self._is_metric, count)):
      x = LEFT + i * STAT_WIDTH
      self._text(value, x, 58 + (STAT_FONT_SIZES[0] - size) * 0.8 + drop, size, FontWeight.DISPLAY, up)
      self._text(label, x + 2, 124 + drop, 24, FontWeight.MEDIUM, 0.6 * up)
    # the rows below make way for a record before its card comes up, so the two are never on top of each other
    rows = up * (1 - self._record_shown(t - RECORD_AT + ROWS_FADE, ROWS_FADE)) if self._saved.record is not None else up
    traffic = round(self._drive.traffic / 60)
    if traffic > 0:
      late = smooth((t - 1.6) / 0.5)
      self._text(tr("{n} min in traffic").format(n=traffic), LEFT + STAT_WIDTH + 2, 152 + 6 * (1 - late), 20, FontWeight.SEMI_BOLD, late * rows, AMBER)

    y, full = 184 + drop, right - LEFT
    share = self._drive.steered_share
    lit = math.ceil(BAR_BLOCKS * share * count - 0.5)
    for i in range(BAR_BLOCKS):  # like the charge of a battery
      block(LEFT + i * full / BAR_BLOCKS, y, 10, BAR_HEIGHT, color(mix(CORAL, GOLD, i / BAR_BLOCKS), rows) if i < lit else color(WHITE, 0.13 * rows))
    self._text(tr("{n}% steered for you").format(n=round(100 * share * count)), LEFT, y + 21, 26, FontWeight.MEDIUM, 0.92 * rows)
    self._text(alerts_text(self._drive.alerts), right, y + 21, 26, FontWeight.MEDIUM, 0.6 * rows, align=1.0)
    if self._saved.record is not None:
      self._render_record(rect, t - RECORD_AT, *record_text(self._saved.record, self._is_metric))

  def _record_shown(self, t: float, fade: float) -> float:
    """How far the record is in view, t seconds after it began to come up. It leaves with the page, or on its own when this is the only one."""
    if len(self._pages) > 1:
      return smooth(t / fade)
    # what makes way for it goes first, and comes back last
    gone = RECORD_SECONDS + (fade + CARD_FADE if fade == ROWS_FADE else 0.0)
    return smooth(t / fade) * (1 - smooth((t - gone) / fade))

  def _render_record(self, rect: rl.Rectangle, t: float, words: str, value: str):
    """A gold card in the place of the bottom rows of the recap."""
    up = self._record_shown(t, CARD_FADE)
    if up <= 0.01:
      return
    card = rl.Rectangle(LEFT - 6, 176 + 24 * (1 - up), rect.width - 2 * LEFT + 12, 62)
    block(card.x, card.y, card.width, card.height, color(mix(VEIL, GOLD, 0.16), up))
    for i in range(int(card.width // 9)):  # a row of lamps above and below
      for y in (card.y, card.y + card.height - 5):
        block(card.x + i * 9 + 1, y, 5, 5, color(GOLD, up * (0.35 + 0.65 * (math.sin(t * 5 - i * 0.35) > 0))))
    shine = (t - 0.4) / 0.9
    if 0 < shine < 1:
      x = card.x + 20 + (card.width - 90) * shine
      for i in range(6):
        rl.draw_rectangle(int(x + i * 7), int(card.y + 2), 7, int(card.height - 4), color(GOLD, 0.16 * math.sin(math.pi * (i + 0.5) / 6)))
    pop = 1 + 0.35 * math.sin(math.pi * clamp01((t - 0.25) / 0.45))
    star(card.x + 34, card.y + 31, 4 * pop * up, color(GOLD, up))
    self._text(words, card.x + 62, card.y + 17, 27, FontWeight.SEMI_BOLD, up)
    self._text(value, card.x + card.width - 20, card.y + 17, 27, FontWeight.BOLD, up, GOLD, align=1.0)

  def _render_art(self, rect: rl.Rectangle, t: float):
    self._art.draw(t, rect.width, rect.height)
    words = smooth((t - drive_art.DRAW) / 0.6) * (1 - smooth((t - drive_art.HOLD - 0.2) / 0.8))
    if words > 0.01:
      self._text(tr("This drive"), rect.width - LEFT, 184, 32, FontWeight.SEMI_BOLD, words, align=1.0)
      self._text(line_text(self._drive, self._is_metric), rect.width - LEFT, 218, 21, FontWeight.MEDIUM, 0.66 * words, align=1.0)
      drive_art.start_mark(LEFT + 6, 198, words)
      self._text(tr("Start"), LEFT + 18, 187, 21, FontWeight.MEDIUM, 0.8 * words)
      drive_art.end_mark(LEFT + 92, 206, words)
      self._text(tr("End"), LEFT + 105, 187, 21, FontWeight.MEDIUM, 0.8 * words)
      # the scale: as wide as one square of the paper
      wide = self._art.square
      for x, y, w, h in ((LEFT, 230, wide, 2), (LEFT, 225, 2, 7), (LEFT + wide - 2, 225, 2, 7)):
        block(x, y, w, h, color(WHITE, 0.6 * words))
      unit = tr("km") if self._is_metric else tr("mi")
      self._text(f"{self._art.square_number:g} {unit}", LEFT + wide + 9, 218, 21, FontWeight.MEDIUM, 0.66 * words)

  def _render_milestone(self, rect: rl.Rectangle, t: float, milestone: Milestone):
    """A round number, under blocks that rain down."""
    middle, there = rect.width / 2, smooth(t / 0.4)
    for i in range(70):
      late, speed = (i * 37 % 100) / 50, 46 + i * 29 % 40
      fall = (t - late) * speed
      if fall > 0:
        y = -TOP - 10 + (fall % (rect.height + 20) if t < 4 else fall)  # after a while no new ones come
        x = (i * 83 + 9 * math.sin(t * 1.6 + i)) % rect.width
        size = 5 + i % 3
        block(x, y, size, size, color((CORAL, GOLD, MINT, (120, 170, 255))[i % 4], 0.75 * there))
    count = smooth((t - 0.2) / 1.3)
    number = f"{round(milestone.number * count):,}"
    size = self._fit(f"{milestone.number:,}", (104, 92, 80), FontWeight.DISPLAY, rect.width - 2 * LEFT)
    self._text(tr("Milestone"), middle, 8, 30, FontWeight.SEMI_BOLD, 0.8 * there, align=0.5)
    self._text(number, middle, 38 + (104 - size) / 2, size, FontWeight.DISPLAY, there, GOLD, align=0.5)
    unit = tr("kilometers") if milestone.is_metric else tr("miles")
    words = tr("{unit} steered for you") if milestone.kind == Kind.STEERED else tr("{unit} with PixelPilot")
    self._text(words.format(unit=unit), middle, 172, 32, FontWeight.SEMI_BOLD, there, align=0.5)
    self._text(tr("Next stop: {n}").format(n=f"{milestone.next:,}"), middle, 217, 23, FontWeight.MEDIUM, 0.6 * smooth((t - 1.5) / 0.5), align=0.5)

  def _render_trip(self, rect: rl.Rectangle, t: float, trip: Trip, title: str):
    """The drives of the day, one under the other. The last one is the one you just did."""
    count = smooth(t / 1.2)
    self._text(title, LEFT, 12, 38, FontWeight.SEMI_BOLD, 1.0)
    before = trip.distance - trip.legs[-1].distance
    total, unit = distance_text(before + trip.legs[-1].distance * count, self._is_metric)
    size = self._fit(distance_text(trip.distance, self._is_metric)[0], (76, 66, 56), FontWeight.DISPLAY, 240)
    self._text(total, LEFT, 60 + (76 - size) * 0.8, size, FontWeight.DISPLAY, 1.0)
    self._text(unit, LEFT + 2, 134, 26, FontWeight.MEDIUM, 0.6)
    words = f"{stops_text(trip.stops)}, {duration_text(trip.duration)}"
    self._text(words, LEFT + 2, 172, self._fit(words, (26, 22, 18), FontWeight.MEDIUM, 240), FontWeight.MEDIUM, 0.92)
    self._text(tr("{n}% steered for you").format(n=round(100 * trip.steered_share)), LEFT + 2, 202, 24, FontWeight.MEDIUM, 0.6)

    legs, left, blocks, step = trip.legs[-TRIP_ROWS:], 316, 14, 10
    top = 66 + (TRIP_ROWS - len(legs)) * 14
    most = max(*(leg.distance for leg in legs), 1)
    for i, leg in enumerate(legs):
      y, last = top + i * 28, i == len(legs) - 1
      bright = 1.0 if last else 0.55
      self._text(str(len(trip.legs) - len(legs) + i + 1), left - 12, y - 4, 20, FontWeight.MEDIUM, bright, align=1.0)
      lit = max(1, round(blocks * leg.distance / most * (count if last else 1.0)))
      for k in range(blocks):
        tint = color(mix(CORAL, GOLD, k / blocks) if last else WHITE, bright) if k < lit else color(WHITE, 0.07)
        block(left + k * step, y, step - 2, 14, tint)
      self._text(distance_text(leg.distance, self._is_metric)[0], rect.width - LEFT, y - 4, 20, FontWeight.SEMI_BOLD, bright, align=1.0)

  def _render_week(self, rect: rl.Rectangle, t: float, week: Week):
    count = smooth(t / 1.2)
    self._text(tr("This week"), LEFT, 12, 38, FontWeight.SEMI_BOLD, 1.0)
    before = max(week.distance - self._drive.distance, 0.0)
    total, unit = distance_text(before + (week.distance - before) * count, self._is_metric)
    size = self._fit(distance_text(week.distance, self._is_metric)[0], (76, 66, 56), FontWeight.DISPLAY, 240)
    self._text(total, LEFT, 60 + (76 - size) * 0.8, size, FontWeight.DISPLAY, 1.0)
    self._text(unit, LEFT + 2, 134, 26, FontWeight.MEDIUM, 0.6)
    self._text(trn("{n} drive", "{n} drives", week.drives).format(n=week.drives), LEFT + 2, 172, 26, FontWeight.MEDIUM, 0.92)
    self._text(tr("{n}% steered for you").format(n=round(100 * week.steered_share)), LEFT + 2, 202, 24, FontWeight.MEDIUM, 0.6)

    left, bottom, step = 286, 196, 33
    most = max(*week.distances, 1.0)
    for i, (letter, distance) in enumerate(zip(tr(WEEKDAYS), week.distances, strict=False)):
      x, today = left + i * step, i == week.today
      stack = round(13 * distance / most * (count if today else 1.0)) if distance > 0 else 0
      for k in range(13):  # blocks of 11, one on top of the other
        lit = k < max(stack, 1 if distance > 0 else 0)
        tint = color(mix(CORAL, GOLD, k / 13) if today else WHITE, 1.0 if today else 0.55) if lit else color(WHITE, 0.07)
        block(x, bottom - 9 - k * 11, 20, 9, tint)
      self._text(letter, x + 10, bottom + 8, 22, FontWeight.SEMI_BOLD if today else FontWeight.MEDIUM, 1.0 if today else 0.5, align=0.5)

  def _render_smooth(self, rect: rl.Rectangle, t: float):
    score, before = self._drive.smoothness, self._saved.smooth_before
    right = rect.width - LEFT
    self._text(tr("Smooth drive") if score >= 80 else tr("Smoothness"), LEFT, 12, 38, FontWeight.SEMI_BOLD, 1.0)
    self._text(self._car, right, 20, self._fit(self._car, CAR_FONT_SIZES, FontWeight.ROMAN, 230), FontWeight.ROMAN, 0.6, align=1.0)

    count, known = smooth(t / 2.2), smooth((t - 2.2) / 0.5)
    lit = round(score * count)
    for i in range(100):  # one block for every point, from the bottom up
      x, y = LEFT + (i % 10) * 14, 66 + (9 - i // 10) * 11
      tint = color(mix(MINT, WHITE, 0.55 * clamp01(1 - (lit - i) / 6) * (count < 1))) if i < lit else color(WHITE, 0.10)
      block(x, y, 12, 9, tint)
      if before is not None and i == before - 1:
        block(x, y, 12, 9, color(GOLD, known))
    self._text(str(lit), LEFT, 178, 60, FontWeight.DISPLAY, 1.0)
    self._text(tr("of 100"), LEFT + 6 + measure_text_cached(gui_app.font(FontWeight.DISPLAY), str(score), 60).x, 206, 22, FontWeight.MEDIUM, 0.6)

    left, mark = 200, self._render_line(rl.Rectangle(200, 70, right - 200, 90), count)
    self._text(brakes_text(self._drive.hard_brakes), left, 178, 25, FontWeight.MEDIUM, 0.92 * (mark if self._drive.hard_brakes else count))
    if before is not None:
      words = tr("Best: {n}").format(n=max(before, score))
      star(right - measure_text_cached(gui_app.font(FontWeight.SEMI_BOLD), words, 25).x - 18, 193, 3 * known, color(GOLD, known))
      self._text(words, right, 178, 25, FontWeight.SEMI_BOLD, known, GOLD, align=1.0)
    self._text(against_best_text(score, before), left, 206, 25, FontWeight.MEDIUM, 0.6 * known)

  def _render_line(self, area: rl.Rectangle, count: float) -> float:
    """The speed over the drive, drawn while the score counts up, and orange where you braked hard. Returns how far the first of those has come up."""
    line, bottom = self._drive.line, area.y + area.height
    rl.draw_line_ex(rl.Vector2(area.x, bottom + 6), rl.Vector2(area.x + area.width, bottom + 6), 1.5, color(WHITE, 0.14))
    if len(line) < 2:
      return count
    fastest, last = max(*(speed for speed, _ in line), 1.0), len(line) - 1
    columns = int(area.width // 7)
    hard = [False] * columns
    speeds = [0.0] * columns
    for i, (speed, brake) in enumerate(line):
      k = min(i * columns // (last + 1), columns - 1)
      hard[k], speeds[k] = hard[k] or brake > HARD_BRAKE, max(speeds[k], speed)
    for k in range(1, columns):  # a short drive has fewer points than there are columns
      if not any(i * columns // (last + 1) == k for i in range(k * (last + 1) // columns, min((k + 1) * (last + 1) // columns + 2, last + 1))):
        speeds[k] = speeds[k - 1]
    for k in range(int(columns * count)):
      stack = max(1, round(area.height / 7 * speeds[k] / fastest))
      tint = CORAL if hard[k] else MINT
      for row in range(stack):
        block(area.x + k * 7, bottom - 1 - row * 7, 5, 5, color(tint, 1.0 if row == stack - 1 or hard[k] else 0.28))
    marks = [k * last / columns for k in range(columns) if hard[k]]
    return smooth((count - marks[0] / last) / 0.08) if marks else count
