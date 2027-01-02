"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Keeps the home screen up when the car is switched on, until it leaves park. This is only about which screen you see:
sunnypilot starts as it always does.

Whatever is not plainly a car waiting in park brings the driving view, and it then stays for the rest of the drive. So does
every message, but for the greeting at the start and the one about calibrating, which is there for as long as you are parked.

It also knows how long you have been back in park during a drive, for the recap that comes up then. From there on it is as at
the start: the home screen, until the car leaves park or there is something to tell.
"""
import time

from opendbc.car.structs import car
from openpilot.common.swaglog import cloudlog
from openpilot.sunnypilot.selfdrive.ui.pixel_options import Option

Gear = car.CarState.GearShifter
STARTING = 15.0  # seconds that sunnypilot has to say what the car does
SILENT = 3.0  # seconds without a word, after it did
MOVING = 0.5  # m/s
GREETING = 5.0  # seconds, as long as sunnypilot shows it
GREET_WITHIN = 60.0  # seconds after leaving park. Later it would only be in the way
GREETINGS = ("startup/", "startupMaster/")
CAN_WAIT = GREETINGS + ("calibrationIncomplete/", "calibrationRecalibrating/")


class ParkWait:
  def __init__(self):
    self.waiting = False
    self._started = False
    self._since = 0.0
    self._greeted = False  # there was a greeting, and you did not see it
    self._left: float | None = None
    self._greeting_since: float | None = None
    self._parked_since: float | None = None
    self._resting = False  # waiting again during a drive, also with the option off

  def update(self, ui_state, now: float | None = None) -> None:
    now = time.monotonic() if now is None else now
    try:
      self._update(ui_state, now)
    except Exception:
      if self.waiting:
        cloudlog.exception("park wait: showing the driving view after an error")
      self.waiting = self._resting = False
      self._parked_since = None

  def _update(self, ui_state, now: float) -> None:
    if not ui_state.started:
      self.waiting = self._started = self._greeted = self._resting = False
      self._left = self._greeting_since = self._parked_since = None
      return
    if not self._started:
      self._started, self._since = True, now
      self.waiting = ui_state.pixel_options.on(Option.PARK)
    if not self.waiting:
      parked = ui_state.received_since_started("carState") and ui_state.sm["carState"].gearShifter == Gear.park and not self._must_show(ui_state, now)
      if not parked:
        self._parked_since = None
      elif self._parked_since is None:
        self._parked_since = now
      return
    ss = ui_state.sm["selfdriveState"]
    greeting = ui_state.received_since_started("selfdriveState") and ss.alertType.startswith(GREETINGS)
    self._greeted |= greeting
    wanted = self._resting or ui_state.pixel_options.on(Option.PARK)
    if not wanted or self._must_show(ui_state, now):
      self.show_driving(now)
      self._greeted &= not greeting  # you see it now

  def _must_show(self, ui_state, now: float) -> bool:
    sm = ui_state.sm
    starting = now - self._since < STARTING
    for service in ("carState", "selfdriveState"):
      if not ui_state.received_since_started(service):
        if not starting:
          return True
      elif now - sm.recv_time[service] > SILENT:
        return True

    if ui_state.received_since_started("selfdriveState"):
      ss = sm["selfdriveState"]
      if ss.enabled or (ss.alertSize != 0 and not ss.alertType.startswith(CAN_WAIT)):
        return True
    if ui_state.received_since_started("carState"):
      cs = sm["carState"]
      if abs(cs.vEgo) > MOVING or cs.gearShifter not in (Gear.park, Gear.unknown):
        return True
      if (cs.gearShifter == Gear.unknown or not cs.canValid) and not starting:
        return True
    return False

  def show_driving(self, now: float | None = None) -> None:
    if self.waiting:
      self.waiting = self._resting = False
      self._left = time.monotonic() if now is None else now

  def parked_for(self, now: float | None = None) -> float:
    """Seconds that the driving view has been up in park, with nothing to tell."""
    if self._parked_since is None:
      return 0.0
    return (time.monotonic() if now is None else now) - self._parked_since

  def rest(self) -> None:
    """Back to the home screen, until the car leaves park."""
    self.waiting = self._resting = True
    self._parked_since = None

  def greeting(self, now: float | None = None) -> bool:
    """Is it time for the greeting that came while you saw the home screen? Ask only when there is no other message."""
    now = time.monotonic() if now is None else now
    if not self._greeted or self._left is None:
      return False
    if self._greeting_since is None:
      self._greeting_since = now
    self._greeted = now - self._greeting_since < GREETING and now - self._left < GREET_WITHIN
    return self._greeted
