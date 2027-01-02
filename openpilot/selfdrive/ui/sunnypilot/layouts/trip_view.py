"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Today's trip on the comma 3X: the drives of a day with several stops, one under the other along a road, and what they add up to.
A tap on "Today's trip" on the home screen opens it.
"""
import datetime

import raylib_nb as rl

from openpilot.selfdrive.ui.sunnypilot.layouts.home_scene import distance_text, duration_text, stops_text, trip_title
from openpilot.selfdrive.ui.sunnypilot.layouts.parked_card import ParkedCard
from openpilot.sunnypilot.selfdrive.ui.drive_log import Leg, Trip
from openpilot.system.ui.lib.application import FontWeight
from openpilot.system.ui.lib.multilang import tr, trn
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, NIGHT, WHITE, block, color, mix

LEFT, TOP = 110, 90
ROAD_LEFT, ROAD_TOP, ROAD_HEIGHT = 1010, 110, 860
MOST_ROWS, MOST_STEP = 6, 172
STOP = 44  # the square of a stop
BLOCKS, BLOCK_STEP = 44, 22


class TripView(ParkedCard):
  def __init__(self, trip: Trip, today: datetime.date | None, is_metric: bool):
    super().__init__()
    self._trip, self._metric = trip, is_metric
    self._title = trip_title(trip, today)

  def _draw(self, rect: rl.Rectangle) -> None:
    trip, x, y = self._trip, rect.x + LEFT, rect.y + TOP
    self._text(self._title, x, y, 84, FontWeight.SEMI_BOLD)
    self._text(distance_text(trip.distance, self._metric), x, y + 180, 150, FontWeight.SEMI_BOLD, 1.0, GOLD)
    facts = [tr("{t} on the road").format(t=duration_text(trip.duration)),
             stops_text(trip.stops),
             tr("{n}% steered for you").format(n=round(100 * trip.steered_share)),
             tr("Longest drive: {d}").format(d=distance_text(max(leg.distance for leg in trip.legs), self._metric))]
    for i, words in enumerate(facts):
      self._text(words, x + 4, y + 390 + i * 76, 52, FontWeight.NORMAL, 0.85)
    self._text(tr("Tap to close"), x + 4, rect.y + rect.height - 130, 40, FontWeight.NORMAL, 0.5)
    self._draw_legs(rect.x + ROAD_LEFT, rect.y + ROAD_TOP)

  def _draw_legs(self, x: float, top: float) -> None:
    legs = self._trip.legs
    hidden = len(legs) - MOST_ROWS + 1 if len(legs) > MOST_ROWS else 0  # one row tells about those
    rows = len(legs) - hidden + (hidden > 0)
    step = min(ROAD_HEIGHT / rows, MOST_STEP)
    y = top + (ROAD_HEIGHT - rows * step) / 2
    middle = x + STOP / 2
    for i in range(int((rows - 1) * step // 24)):  # the road from one stop to the next
      block(middle - 4, y + STOP / 2 + i * 24, 8, 14, color(WHITE, 0.28))
    if hidden:
      self._stop(x, y, False)
      earlier = sum(leg.distance for leg in legs[:hidden])
      words = trn("{n} earlier drive", "{n} earlier drives", hidden).format(n=hidden)
      self._text(f"{words}, {distance_text(earlier, self._metric)}", x + 90, y - 4, 48, FontWeight.MEDIUM, 0.7)
      y += step
    most = max(*(leg.distance for leg in legs[hidden:]), 1)
    for i, leg in enumerate(legs[hidden:]):
      self._draw_leg(x, y + i * step, leg, most, last=i == len(legs) - hidden - 1)

  @staticmethod
  def _stop(x: float, y: float, last: bool) -> None:
    block(x, y, STOP, STOP, color(GOLD if last else WHITE))
    block(x + 10, y + 10, STOP - 20, STOP - 20, color(NIGHT))

  def _draw_leg(self, x: float, y: float, leg: Leg, most: int, last: bool) -> None:
    self._stop(x, y, last)
    steered = round(100 * leg.steered / leg.moving) if leg.moving > 0 else 0
    right = x + 90 + BLOCKS * BLOCK_STEP - 4
    self._text(distance_text(leg.distance, self._metric), x + 90, y - 6, 52, FontWeight.SEMI_BOLD)
    self._text(f"{duration_text(leg.duration)}, {tr('{n}% steered').format(n=steered)}", right, y, 42, FontWeight.NORMAL, 0.75, align=1.0)
    lit = max(1, round(BLOCKS * leg.distance / most))
    for k in range(BLOCKS):
      tint = color(mix(CORAL, GOLD, k / BLOCKS) if last else WHITE, 1.0 if last else 0.55) if k < lit else color(WHITE, 0.08)
      block(x + 90 + k * BLOCK_STEP, y + 66, BLOCK_STEP - 4, 24, tint)
