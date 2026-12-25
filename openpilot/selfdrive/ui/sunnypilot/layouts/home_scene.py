"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The home screen of the comma 3X: a greeting, your car and whether it is ready, over the little car, parked in the season
and under the sky as they are outside right now. Along the bottom are your week, your last drive and your bests.

The device keeps no time zone, so the time of day is worked out from its last GPS position. Without one, or before the
clock is set, it says "Welcome back" under an evening sky.
"""
import datetime

import numpy as np
import raylib_nb as rl

from openpilot.common.constants import CV
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.selfdrive.ui.car_name import current_car
from openpilot.sunnypilot.selfdrive.ui.drive_log import Best, Week
from openpilot.sunnypilot.selfdrive.ui.sky import last_position, local_hour, moon_phase, sun_height
from openpilot.system.ui.lib.application import gui_app, FontWeight
from openpilot.system.ui.lib.multilang import tr, tr_noop, trn
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.sunnypilot.widgets.pixel_scene import NIGHT_HOUR, SUNRISE_HOUR, SUNSET_HOUR, PixelScene, Season, season_now
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, WHITE, RGB, block, color, mix

REFRESH_INTERVAL = 2.0  # seconds
HORIZON, CAR_AT, SUN_AT = 0.545, 0.78, 0.775  # clear of the text and the cards
TRAVEL = 40.84  # where along the road it is parked, with its wheels straight

# height of the sun in degrees, and the hour in the scene that looks like it
MORNING_SUN = ((-12.0, 4.4), (2.0, SUNRISE_HOUR), (15.0, 8.5))
EVENING_SUN = ((-12.0, NIGHT_HOUR), (-5.0, 20.0), (2.0, SUNSET_HOUR), (15.0, 16.5))

EVENING = 19.2

GREEN, AMBER, GREY = (48, 209, 88), (255, 159, 10), (150, 150, 155)
CARD, CARD_HEIGHT, CARD_GAP, CARD_PAD = (10, 10, 20), 330, 25, 44
WEEKDAYS = tr_noop("MTWTFSS")  # one letter for each day, Monday first


def greeting(hour: float | None) -> str:
  if hour is None:
    return tr("Welcome back")
  if 4 <= hour < 12:
    return tr("Good morning")
  if 12 <= hour < 17:
    return tr("Good afternoon")
  return tr("Good evening")


def scene_hour(now_utc: datetime.datetime | None, position: tuple[float, float] | None) -> float:
  """The hour in the scene that looks like it does outside, from the height of the sun."""
  if now_utc is None or position is None:
    return EVENING
  height, climbing = sun_height(now_utc, *position)
  heights, hours = zip(*(MORNING_SUN if climbing else EVENING_SUN), strict=True)
  return round(float(np.interp(height, heights, hours)), 1)


def readiness(alert_count: int, car: str, always_offroad: bool) -> tuple[str, RGB]:
  if alert_count > 0:
    return trn("{n} thing needs a look", "{n} things need a look", alert_count).format(n=alert_count), AMBER
  if always_offroad:
    return tr("Always offroad is on"), AMBER
  if not car:
    return tr("Start your car to set up"), GREY
  return tr("Ready to drive"), GREEN


def distance_text(meters: float, is_metric: bool) -> str:
  value = meters / 1000 if is_metric else meters * CV.MS_TO_MPH / 3600
  number = f"{value:.1f}" if value < 100 else f"{value:.0f}"
  return f"{number} {tr('km') if is_metric else tr('mi')}"


def duration_text(seconds: float) -> str:
  minutes = round(seconds / 60)
  return tr("{n} min").format(n=minutes) if minutes < 60 else tr("{h} h {m} min").format(h=minutes // 60, m=minutes % 60)


class HomeScene:
  def __init__(self):
    self._scene: PixelScene | None = None
    self._season: Season = season_now()
    self._hour = EVENING
    self._phase: float | None = None
    self._greeting = greeting(None)
    self._car = ""
    self._always_offroad = False
    self._week: Week | None = None
    self._refreshed = float("-inf")
    self._pixels: np.ndarray | None = None
    self._painted: tuple | None = None

  def _refresh(self) -> None:
    now = datetime.datetime.now(datetime.UTC) if system_time_valid() else None
    position = last_position(ui_state.params.get("LastGPSPositionFused"))
    self._greeting = greeting(local_hour(now, position[1]) if now and position else None)
    self._hour = scene_hour(now, position)
    self._season = season_now()
    self._phase = moon_phase(now) if now else None
    self._car = current_car(ui_state)
    self._always_offroad = ui_state.params.get_bool("OffroadMode")
    self._week = ui_state.drive_memory.week(ui_state.params)

  def draw_background(self, rect: rl.Rectangle) -> None:
    """The scene stands still, so it is drawn once and its pixels are put back every frame until the sky has changed.
    That is several times faster than drawing it again, and than a texture on this renderer."""
    now = rl.get_time()
    if now - self._refreshed > REFRESH_INTERVAL:
      self._refreshed = now
      self._refresh()
    rl.cpu.target_raylib()
    screen = rl.cpu.screen()  # at the screen's own resolution
    k = screen.shape[1] / gui_app.width
    place = screen[:, round(rect.x * k):round((rect.x + rect.width) * k)]
    # as high as the screen and not turned on its side, or these are not the pixels of this place
    whole = rect.y == 0 and round(rect.height * k) == screen.shape[0]
    painted = self._hour, self._season.name, self._phase_step(), place.shape
    if whole and self._pixels is not None and self._painted == painted:
      np.copyto(place, self._pixels)
      return
    self._draw_scene(rect)
    if whole:
      rl.cpu.target_raylib()
      self._pixels, self._painted = place.copy(), painted

  def _phase_step(self) -> int | None:
    return None if self._phase is None else round(self._phase * 200)  # the moon does not change by the minute

  def _draw_scene(self, rect: rl.Rectangle) -> None:
    scene = PixelScene(rect.width, rect.height, self._season, HORIZON, CAR_AT)
    scene.paint(self._hour, 2.0, TRAVEL, lamps=0.0, sun_x=SUN_AT, phase=self._phase)
    if self._scene is not None:
      self._scene.close()
    self._scene = scene  # it has to stay until this frame is on the screen
    scene.show(rect)
    # so the text reads at midday too
    rl.draw_rectangle_gradient_h(int(rect.x), int(rect.y), int(rect.width * 0.66), int(rect.height), rl.Color(6, 8, 22, 150), rl.Color(6, 8, 22, 0))

  @staticmethod
  def _text(words: str, x: float, y: float, size: int, weight: FontWeight, alpha: float = 1.0, tint: RGB = WHITE, align: float = 0.0) -> float:
    font = gui_app.font(weight)
    width = measure_text_cached(font, words, size).x
    rl.draw_text_ex(font, words, rl.Vector2(round(x - width * align), round(y)), size, 0, color(tint, alpha))
    return width

  @staticmethod
  def _fit(words: str, sizes: tuple[int, ...], weight: FontWeight, room: float) -> int:
    font = gui_app.font(weight)
    return next((size for size in sizes if measure_text_cached(font, words, size).x <= room), sizes[-1])

  def draw_content(self, rect: rl.Rectangle, alert_count: int, room_on_the_right: float = 0) -> None:
    room = rect.width - room_on_the_right
    x, y = rect.x + 20, rect.y + 60
    self._text(self._greeting, x, y, self._fit(self._greeting, (150, 120, 96), FontWeight.SEMI_BOLD, room - 40), FontWeight.SEMI_BOLD)
    car = self._car or tr("No car detected yet")
    self._text(car, x + 4, y + 185, self._fit(car, (68, 56, 46), FontWeight.NORMAL, room - 40), FontWeight.NORMAL, 0.72)
    words, tint = readiness(alert_count, self._car, self._always_offroad)
    width = measure_text_cached(gui_app.font(FontWeight.MEDIUM), words, 48).x
    block(x, y + 300, width + 130, 96, color(CARD, 0.6))
    for i in range(4):  # a lamp of four blocks
      block(x + 34 + (i % 2) * 18, y + 332 + (i // 2) * 18, 14, 14, color(tint))
    self._text(words, x + 90, y + 320, 48, FontWeight.MEDIUM, 0.92)

    memory = ui_state.drive_memory
    if memory.last is None or room_on_the_right > 0:
      return  # nothing to tell yet, or no room next to the setup card
    top, metric = rect.y + rect.height - CARD_HEIGHT, ui_state.is_metric
    wide = (rect.width - 2 * CARD_GAP) * 0.46
    narrow = (rect.width - 2 * CARD_GAP - wide) / 2
    self._draw_week(rl.Rectangle(rect.x, top, wide, CARD_HEIGHT), self._week, metric)
    self._draw_facts(rl.Rectangle(rect.x + wide + CARD_GAP, top, narrow, CARD_HEIGHT), tr("Last drive"),
                     [distance_text(memory.last.distance, metric), duration_text(memory.last.duration),
                      tr("Smoothness {n}").format(n=memory.last.smoothness)])
    bests = memory.log.bests
    facts = [distance_text(bests.get(Best.DISTANCE, 0), metric), tr("{t} steered in one go").format(t=duration_text(bests.get(Best.STEERED, 0)))]
    if Best.SMOOTH in bests:
      facts.append(tr("Smoothness {n}").format(n=round(bests[Best.SMOOTH])))
    self._draw_facts(rl.Rectangle(rect.x + wide + narrow + 2 * CARD_GAP, top, narrow, CARD_HEIGHT), tr("Your bests"), facts, GOLD)

  def _draw_facts(self, card: rl.Rectangle, title: str, facts: list[str], tint: RGB = WHITE, used: float = 0) -> None:
    block(card.x, card.y, card.width, card.height, color(CARD, 0.78))
    x, room = card.x + CARD_PAD, card.width - 2 * CARD_PAD - used
    self._text(title, x, card.y + 32, 38, FontWeight.MEDIUM, 0.62)
    self._text(facts[0], x, card.y + 86, self._fit(facts[0], (84, 70, 58), FontWeight.SEMI_BOLD, room), FontWeight.SEMI_BOLD, 1.0, tint)
    for i, words in enumerate(facts[1:]):
      self._text(words, x, card.y + 200 + i * 54, self._fit(words, (40, 34, 28), FontWeight.NORMAL, room), FontWeight.NORMAL, 0.85)

  def _draw_week(self, card: rl.Rectangle, week: Week | None, metric: bool) -> None:
    distances = week.distances if week is not None else (0.0,) * 7
    facts = [distance_text(sum(distances), metric)]
    if week is not None:
      facts += [trn("{n} drive", "{n} drives", week.drives).format(n=week.drives), tr("{n}% steered for you").format(n=round(100 * week.steered_share))]
    self._draw_facts(card, tr("This week"), facts, used=7 * 46 + 14)
    step, bottom, tall, most = 46, card.y + card.height - 88, 190, max(*distances, 1.0)
    left = card.x + card.width - CARD_PAD - 7 * step + 16
    for i, (letter, distance) in enumerate(zip(tr(WEEKDAYS), distances, strict=False)):
      x, today = left + i * step, week is not None and i == week.today
      stack = max(1, round(tall / 19 * distance / most)) if distance > 0 else 0
      for k in range(tall // 19):
        lit = k < stack
        block(x, bottom - 15 - k * 19, 30, 15, color(mix(CORAL, GOLD, k * 19 / tall) if lit and today else WHITE, (1.0 if today else 0.55) if lit else 0.08))
      self._text(letter, x + 15, bottom + 16, 32, FontWeight.SEMI_BOLD if today else FontWeight.MEDIUM, 1.0 if today else 0.55, align=0.5)
