"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Round numbers worth a small celebration: how far you have driven with PixelPilot, and how much of that it steered.
"""
from dataclasses import dataclass
from enum import StrEnum

from openpilot.common.constants import CV

NUMBERS = (100, 250, 500, 1000, 2500, 5000, 7500, 10000)
EVERY = 5000  # after the last of those


class Kind(StrEnum):
  DRIVEN = "driven"
  STEERED = "steered"


@dataclass(frozen=True)
class Milestone:
  kind: Kind
  number: int
  is_metric: bool

  @property
  def next(self) -> int:
    return next((n for n in NUMBERS if n > self.number), (self.number // EVERY + 1) * EVERY)


def in_units(meters: float, is_metric: bool) -> float:
  return meters / 1000 * (1.0 if is_metric else CV.KPH_TO_MPH)


def reached(value: float) -> int:
  """The last of the numbers that is not above this, 0 before the first."""
  if value >= NUMBERS[-1] + EVERY:
    return int(value // EVERY) * EVERY
  return max((n for n in NUMBERS if n <= value), default=0)


def new_milestone(before: tuple[float, float], after: tuple[float, float], is_metric: bool) -> Milestone | None:
  """before and after are the meters driven and those steered. The larger number is the one to tell, and driven when they are the same."""
  found = None
  for kind, old, new in zip(Kind, before, after, strict=True):
    number = reached(in_units(new, is_metric))
    if number > reached(in_units(old, is_metric)) and (found is None or number > found.number):
      found = Milestone(kind, number, is_metric)
  return found
