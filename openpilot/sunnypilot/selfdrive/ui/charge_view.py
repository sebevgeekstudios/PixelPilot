"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

What the home screen shows while the car charges. trip_charge.py measures it and keeps it in a small file, which this only reads.
It runs only if you set up your own site, so without one there is never a charge here.
"""
from dataclasses import dataclass
import json
import os

PATH = "/data/pixelpilot/charging.json"
FRESH = 150.0    # seconds. The file is written once a minute
FAST_KW = 20.0   # more than any home charger. Those slow down near the end, and the car knows better when
ENOUGH = 3.0     # percent that has to be added before the rest can be worked out from it


@dataclass(frozen=True)
class ChargeNow:
  level: float           # percent
  kw: float
  added: float           # kWh
  goal: int              # the level that comes next: 80, or 100
  minutes: float | None  # until then


def charge_of(data, now: float) -> ChargeNow | None:
  """None when it does not charge, or that was a while ago."""
  if not isinstance(data, dict) or not data.get("active") or not -FRESH < now - data["end"] < FRESH:
    return None
  last, level, kw = data["last"], data["to"], data["last"]["kw"]
  if level is None or not kw > 0:
    return None
  goal, gained, minutes = 80 if level < 80 else 100, level - data["from"], None
  if kw > FAST_KW:
    minutes = last.get("to_80" if goal == 80 else "to_full")
  elif gained >= ENOUGH:
    minutes = data["kwh"] / gained * (goal - level) / kw * 60
  return ChargeNow(level, kw, data["kwh"], goal, minutes if minutes and minutes > 0 else None)


class ChargeView:
  """Reads the file again only when it has changed."""
  def __init__(self, path: str = PATH):
    self._path = path
    self._seen: int | None = None
    self._data = None

  def now(self, wall: float) -> ChargeNow | None:
    try:
      changed = os.stat(self._path).st_mtime_ns
      if changed != self._seen:
        with open(self._path) as f:
          self._data = json.load(f)
        self._seen = changed
      return charge_of(self._data, wall)
    except (OSError, ValueError, KeyError, TypeError):  # there is none, or it is not what it should be
      return None
