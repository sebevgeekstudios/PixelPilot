"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Which parts of PixelPilot are switched on, the color of the car, your birthday if you gave it, and the last news you have
seen. Everything is on until you switch it off.

It is kept in a small file on the device and not in params, because new params need everything to be compiled again.
"""
import json
import os
from enum import StrEnum

from openpilot.common.hardware import PC
from openpilot.common.hardware.hw import Paths
from openpilot.common.swaglog import cloudlog


DAYS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)  # in each month


class Option(StrEnum):
  HOME = "home"
  BOOT = "boot"
  RECAP = "recap"
  PARK_RECAP = "park_recap"
  PARK = "park"
  GAP = "gap"
  SLOWDOWN = "slowdown"
  TRAFFIC = "traffic"


def birthday_of(value) -> tuple[int, int] | None:
  """A month and a day, or nothing."""
  if not (isinstance(value, list | tuple) and len(value) == 2 and all(isinstance(n, int) for n in value)):
    return None
  month, day = value
  return (month, day) if 1 <= month <= 12 and 1 <= day <= DAYS[month - 1] else None


def file_path() -> str:
  return os.path.join(Paths.comma_home() if PC else "/data", "x3_options.json")


class PixelOptions:
  def __init__(self, path: str | None = None):
    self._path = path or file_path()
    self._off: set[Option] = set()
    self.news_seen = 0
    self.car_color = ""
    self.birthday: tuple[int, int] | None = None
    try:
      with open(self._path) as f:
        data = json.load(f)
      self._off = {option for option in Option if option in data.get("off", [])}
      self.news_seen = int(data.get("news_seen", 0))
      self.car_color = str(data.get("car_color", ""))
      self.birthday = birthday_of(data.get("birthday"))
    except FileNotFoundError:
      pass
    except Exception:  # cut short, or not ours: everything is on
      cloudlog.exception("pixel options: could not read the file")

  def on(self, option: Option) -> bool:
    return option not in self._off

  def set(self, option: Option, on: bool) -> None:
    if on:
      self._off.discard(option)
    else:
      self._off.add(option)
    self._save()

  def set_car_color(self, name: str) -> None:
    self.car_color = name
    self._save()

  def set_birthday(self, birthday: tuple[int, int] | None) -> None:
    self.birthday = birthday
    self._save()

  def see_news(self, number: int) -> None:
    if number > self.news_seen:
      self.news_seen = number
      self._save()

  def _save(self) -> None:
    temporary = self._path + ".tmp"
    try:
      with open(temporary, "w") as f:
        json.dump({"off": sorted(self._off), "news_seen": self.news_seen, "car_color": self.car_color, "birthday": self.birthday}, f)
        f.flush()
        os.fsync(f.fileno())
      os.replace(temporary, self._path)  # never half a file, also when the power goes
    except OSError:  # a full disk. It holds until the next start
      cloudlog.exception("pixel options: could not save them")
