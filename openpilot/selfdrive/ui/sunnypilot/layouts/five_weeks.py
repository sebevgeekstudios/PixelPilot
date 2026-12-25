"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Your last five weeks on the comma 3X: a square for every day, brighter the further you drove. A tap on "This week" on the
home screen opens it. The device keeps no more days than these.
"""
import datetime
import math

import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.home_scene import WEEKDAYS, distance_text
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.sunnypilot.selfdrive.ui.drive_log import Day, DriveLog
from openpilot.system.ui.lib.application import FontWeight
from openpilot.system.ui.lib.multilang import tr, trn
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, NIGHT, WHITE, block, color, mix

LEFT, TOP = 110, 90
CELL, STEP = 122, 134
GRID_LEFT, GRID_TOP = 1010, 236
DIM = (62, 44, 62)  # a day with hardly any distance


def date_text(date: datetime.date) -> str:
  return f"{date:%b} {date.day}"


class FiveWeeks(ParkedCard):
  def __init__(self, log: DriveLog, today: datetime.date, is_metric: bool):
    super().__init__()
    self._today, self._metric = today, is_metric
    self._weeks = log.weeks(today)
    self._days = [day for _, days in self._weeks for day in days if day is not None and day.drives > 0]
    self._total = log.total[0]
    self._most = max((day.distance for day in self._days), default=0.0)

  def _draw(self, rect: rl.Rectangle) -> None:
    x, y = rect.x + LEFT, rect.y + TOP
    self._text(tr("Last five weeks"), x, y, 84, FontWeight.SEMI_BOLD)
    total, drives = sum(day.distance for day in self._days), sum(day.drives for day in self._days)
    self._text(distance_text(total, self._metric), x, y + 180, 150, FontWeight.SEMI_BOLD, 1.0, GOLD)
    moving = sum(day.moving for day in self._days)
    steered = round(100 * sum(day.steered for day in self._days) / moving) if moving > 0 else 0
    facts = [trn("{n} drive", "{n} drives", drives).format(n=drives),
             trn("{n} day on the road", "{n} days on the road", len(self._days)).format(n=len(self._days)),
             tr("{n}% steered for you").format(n=steered),
             tr("Biggest day: {d}").format(d=distance_text(self._most, self._metric)),
             tr("All time: {d}").format(d=distance_text(self._total, self._metric))]
    for i, words in enumerate(facts):
      self._text(words, x + 4, y + 390 + i * 76, 52, FontWeight.NORMAL, 0.85)
    self._text(tr("Tap to close"), x + 4, rect.y + rect.height - 130, 40, FontWeight.NORMAL, 0.5)

    left, top = rect.x + GRID_LEFT, rect.y + GRID_TOP
    for i, letter in enumerate(tr(WEEKDAYS)):
      self._text(letter, left + i * STEP + CELL / 2, top - 62, 42, FontWeight.MEDIUM, 0.6, align=0.5)
    for row, (monday, days) in enumerate(self._weeks):
      y = top + row * STEP
      self._text(date_text(monday), left - 34, y + 38, 40, FontWeight.MEDIUM, 0.6, align=1.0)
      for i, day in enumerate(days):
        self._draw_day(left + i * STEP, y, monday + datetime.timedelta(days=i), day)
      distance = sum(day.distance for day in days if day is not None)
      if distance > 0:
        self._text(distance_text(distance, self._metric), left + 7 * STEP + 18, y + 38, 40, FontWeight.SEMI_BOLD, 0.92)

  def _draw_day(self, x: float, y: float, date: datetime.date, day: Day | None) -> None:
    if day is None:
      block(x, y, CELL, CELL, color(WHITE, 0.03))
      return
    if date == self._today:
      block(x - 5, y - 5, CELL + 10, CELL + 10, color(WHITE))
      block(x, y, CELL, CELL, color(NIGHT))
    if day.drives == 0:
      block(x, y, CELL, CELL, color(WHITE, 0.08))
      self._text(str(date.day), x + 12, y + 8, 30, FontWeight.MEDIUM, 0.45)
      return
    share = math.sqrt(day.distance / self._most) if self._most > 0 else 0.0  # or one long trip leaves all others dark
    block(x, y, CELL, CELL, color(mix(DIM, CORAL, share * 1.6) if share < 0.625 else mix(CORAL, GOLD, (share - 0.625) / 0.375)))
    ink = NIGHT if share > 0.55 else WHITE
    self._text(str(date.day), x + 12, y + 8, 30, FontWeight.MEDIUM, 0.75, ink)
    self._text(distance_text(day.distance, self._metric).split()[0], x + CELL / 2, y + 54, 44, FontWeight.SEMI_BOLD, 1.0, ink, align=0.5)
