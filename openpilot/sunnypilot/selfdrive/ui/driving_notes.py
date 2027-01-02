"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Feeds the comma 3X's driving notes: why sunnypilot is slowing down (speed_notes.py) and how long you have been in
traffic (traffic.py). It only reads what is already published. Nothing reads it to drive.

It runs with the UI state and not with the driving screen, so the traffic time keeps counting while settings are open.
"""
import time

from openpilot.cereal import custom
from openpilot.common.constants import CV
from openpilot.common.swaglog import cloudlog
from openpilot.sunnypilot.selfdrive.ui.speed_notes import Slowdown
from openpilot.sunnypilot.selfdrive.ui.traffic import TrafficWatch

PlanSource = custom.LongitudinalPlanSP.LongitudinalPlanSource
CURVE_SOURCES = (PlanSource.sccVision, PlanSource.sccMap)
MAX_STEP = 1.0  # seconds. After a longer gap than this nobody knows what happened in between


class DrivingNotes:
  def __init__(self):
    self.failed = False
    self.limit = 0.0  # m/s, 0 when not known
    self.reset()

  def reset(self) -> None:
    self.slowdown, self.traffic = Slowdown(), TrafficWatch()
    self._last: float | None = None

  def update(self, ui_state, now: float | None = None) -> None:
    if self.failed:
      return
    try:
      self._update(ui_state, time.monotonic() if now is None else now)
    except Exception:  # an extra must never take the driving screen down with it
      cloudlog.exception("driving notes: switched off after an error")
      self.reset()
      self.failed = True

  def _update(self, ui_state, now: float) -> None:
    if not ui_state.started:
      if self._last is not None:
        self.reset()
      return
    if not ui_state.received_since_started("carState"):
      return
    sm = ui_state.sm
    car_state = sm["carState"]
    step, self._last = 0.0 if self._last is None else min(now - self._last, MAX_STEP), now

    planned = ui_state.received_since_started("longitudinalPlanSP") and sm.valid["longitudinalPlanSP"]
    plan = sm["longitudinalPlanSP"]
    resolver = plan.speedLimit.resolver
    self.limit = resolver.speedLimit if planned and resolver.speedLimitValid else 0.0

    car_ahead = sm.valid["radarState"] and sm["radarState"].leadOne.present
    self.traffic.update(now, step, car_state.vEgo, car_ahead, self.limit)

    # with your foot on the gas, or on a car whose speed sunnypilot does not set, it is not sunnypilot that slows down
    sets_speed = ui_state.has_longitudinal_control or ui_state.has_icbm
    if not (planned and sets_speed and sm["selfdriveState"].enabled) or car_state.gasPressed:
      self.slowdown.clear()
      return
    held_limit = resolver.speedLimitFinalLast if plan.speedLimit.assist.active else None
    self.slowdown.update(now, plan.longitudinalPlanSource in CURVE_SOURCES, plan.vTarget, car_state.vEgo,
                         car_state.vCruise * CV.KPH_TO_MS, held_limit)
