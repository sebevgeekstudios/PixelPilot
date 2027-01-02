"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Measures each drive on the comma 3X and remembers the totals: see drive_tracker.py and drive_log.py for what those are.

It is kept in a small file on the device and not in a param, because new params need everything to be compiled again. The
file has daily totals, your bests, the drives of your last day, and the numbers and speed line of the last drive. No places and no times of day. Nothing
uploads it.
"""
import copy
import datetime
import json
import math
import os
import time
from dataclasses import dataclass, replace

from openpilot.cereal import custom
from openpilot.common.hardware import PC
from openpilot.common.hardware.hw import Paths
from openpilot.common.swaglog import cloudlog
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.navigation.helpers import latest_gps_source
from openpilot.sunnypilot.selfdrive.ui.drive_log import Best, DriveLog, Record, Saved, Trip, Week
from openpilot.sunnypilot.selfdrive.ui.drive_tracker import Drive, DriveTracker
from openpilot.sunnypilot.selfdrive.ui.milestones import Kind, Milestone, new_milestone
from openpilot.sunnypilot.selfdrive.ui.sky import last_position, local_time

MADSState = custom.ModularAssistiveDrivingSystem.ModularAssistiveDrivingSystemState

SHORTEST_DRIVE = 400.0  # meters, a quarter of a mile. Moving the car in the driveway is not a drive
PLACE_PERIOD = 1.0  # seconds
SHOW_WITHIN = 60.0  # seconds. After that you have left, or are busy with something else


def steering(ui_state) -> bool:
  """Whether sunnypilot is steering, with or without the cruise control."""
  if ui_state.sm.valid["selfdriveStateSP"]:
    mads = ui_state.sm["selfdriveStateSP"].mads
    if mads.available:
      return mads.enabled and mads.state != MADSState.paused
  return ui_state.status.value in ("engaged", "lat_only")


def file_path() -> str:
  root = Paths.comma_home() if PC else "/data"
  return os.path.join(root, "x3_drives.json")


def today(params) -> datetime.date | None:
  """The day where the car is. None while the device does not know the time or the place."""
  position = last_position(params.get("LastGPSPositionFused"))
  if position is None or not system_time_valid():
    return None
  local = local_time(datetime.datetime.now(datetime.UTC), position[1])
  return local.date() if local is not None else None


@dataclass(frozen=True)
class LastDrive:
  distance: float  # meters
  duration: float  # seconds
  smoothness: int


NUMBERS = ("duration", "distance", "top_speed", "moving", "steered", "steered_distance", "longest_steered", "roughness", "traffic")
COUNTS = ("alerts", "hard_brakes")


def dump_recap(drive: Drive, saved: Saved) -> dict:
  """Without the places: those are never written down. The week and the trip are worked out again when they are needed."""
  record, milestone = saved.record, saved.milestone
  return {
    **{name: round(getattr(drive, name), 2) for name in NUMBERS}, **{name: getattr(drive, name) for name in COUNTS},
    "line": [[round(speed, 1), round(brake, 1)] for speed, brake in drive.line],
    "record": [str(record.best), round(record.value)] if record else None, "smooth_before": saved.smooth_before,
    "milestone": [str(milestone.kind), milestone.number, milestone.is_metric] if milestone else None,
  }


def load_recap(data: dict) -> tuple[Drive, Saved]:
  """Raises an error for anything that is not what dump_recap made."""
  numbers = {name: float(data[name]) for name in NUMBERS}
  line = [(float(speed), float(brake)) for speed, brake in data["line"]]
  if not all(math.isfinite(n) and n >= 0 for n in (*numbers.values(), *(n for point in line for n in point))):
    raise ValueError("not a drive")
  record, before, milestone = data["record"], data["smooth_before"], data.get("milestone")
  drive = Drive(**numbers, **{name: int(data[name]) for name in COUNTS}, line=line)
  return drive, Saved(Record(Best(record[0]), float(record[1])) if record else None, None, int(before) if before is not None else None,
                      Milestone(Kind(milestone[0]), int(milestone[1]), bool(milestone[2])) if milestone else None)


class DriveMemory:
  def __init__(self, path: str | None = None):
    self.failed = False
    self.tracker = DriveTracker()
    self.log = DriveLog()
    self.last: LastDrive | None = None
    self.recent: tuple[Drive, Saved] | None = None  # all of the last drive, to open its recap again
    self._path = path or file_path()
    self._place_time = float("-inf")
    self._finished: tuple[float, Drive, Saved] | None = None
    self._told = 0.0  # how far this drive was when you saw the recap in park
    self._load()

  def _load(self) -> None:
    try:
      with open(self._path) as f:
        data = json.load(f)
      self.log = DriveLog.load(data.get("log"))
      last = data.get("last")
      if last:
        self.last = LastDrive(float(last[0]), float(last[1]), int(last[2]))
      if self.last is not None and data.get("recap"):
        self.recent = load_recap(data["recap"])
    except FileNotFoundError:
      pass
    except Exception:  # cut short, or not ours: begin again
      cloudlog.exception("drive memory: could not read the file")

  def _save(self) -> None:
    last = self.last
    data = {"log": self.log.dump(), "last": [round(last.distance), round(last.duration), last.smoothness] if last else None,
            "recap": dump_recap(*self.recent) if self.recent else None}
    temporary = self._path + ".tmp"
    with open(temporary, "w") as f:
      json.dump(data, f)
      f.flush()
      os.fsync(f.fileno())
    os.replace(temporary, self._path)  # never half a file, also when the power goes

  @property
  def last_day(self) -> datetime.date | None:
    """The day of your last drive."""
    return max(self.log.days, default=None)

  def day(self, params) -> datetime.date | None:
    """Today. The device does not know it until it has the time from the network or GPS, and until then it is the day of your last drive."""
    return today(params) or self.last_day

  def week(self, params) -> Week | None:
    day = self.day(params)
    return self.log.week(day) if day is not None else None

  def trip(self, params) -> Trip | None:
    """Today's, up to the last time you parked."""
    return self.log.trip(self.day(params))

  def last_trip(self) -> Trip | None:
    """The one your last drive was part of."""
    trip = self.log.trip(self.last_day)
    # a drive on a day the device did not know is in no trip
    return trip if trip is not None and self.last is not None and abs(trip.legs[-1].distance - self.last.distance) <= 1 else None

  def update(self, ui_state, now: float | None = None) -> None:
    if self.failed:
      return
    try:
      self._update(ui_state, time.monotonic() if now is None else now)
    except Exception:  # an extra must never take the interface down with it
      cloudlog.exception("drive memory: switched off after an error")
      self.failed = True

  def _update(self, ui_state, now: float) -> None:
    live = ui_state.started and ui_state.received_since_started("carState")
    sm = ui_state.sm
    car_state, selfdrive_state = sm["carState"], sm["selfdriveState"]
    resolver = sm["longitudinalPlanSP"].speedLimit.resolver
    self.tracker.update(now, ui_state.ignition, ui_state.started,
                        speed=car_state.vEgo if live else 0.0,
                        shown_speed=(car_state.vEgoCluster or car_state.vEgo) if live else 0.0,  # some cars do not report it
                        steering=live and steering(ui_state),
                        alert_type=selfdrive_state.alertType if live else "", alert_status=selfdrive_state.alertStatus.raw if live else 0,
                        accel=car_state.aEgo if live else 0.0, car_ahead=sm["radarState"].leadOne.present,
                        speed_limit=resolver.speedLimit if live and resolver.speedLimitValid else 0.0)
    if live and now - self._place_time >= PLACE_PERIOD:
      self._place_time = now
      source = latest_gps_source(sm)
      if source is not None:
        self.tracker.add_place(now, sm[source].latitude, sm[source].longitude, sm[source].horizontalAccuracy)

    drive = self.tracker.take_finished()
    if drive is not None:
      seen, self._told = self._told, 0.0
      if drive.distance >= SHORTEST_DRIVE:
        self._finish(drive, now, today(ui_state.params), ui_state.is_metric)
        if drive.distance - seen < SHORTEST_DRIVE:  # you saw all of it in park
          self._finished = None

  def _finish(self, drive: Drive, now: float, day: datetime.date | None, is_metric: bool = False) -> None:
    before = self.log.total
    saved = self.log.add(drive, day)
    saved = replace(saved, milestone=new_milestone(before, self.log.total, is_metric))
    self.last = LastDrive(drive.distance, drive.duration, drive.smoothness)
    self.recent, self._finished = (drive, saved), (now, drive, saved)
    try:
      self._save()
    except OSError:  # a full disk. The recap still comes up
      cloudlog.exception("drive memory: could not save the drive")

  def clear(self) -> bool:
    """Forgets all of it, on the device too. False when the file could not be removed."""
    self.log, self.last, self.recent, self._finished = DriveLog(), None, None, None
    done = True
    for path in (self._path, self._path + ".tmp"):
      try:
        os.remove(path)
      except FileNotFoundError:
        pass
      except OSError:
        cloudlog.exception("drive memory: could not remove the file")
        done = False
    return done

  def take_so_far(self, ui_state) -> tuple[Drive, Saved] | None:
    """The drive you are on, for a recap in park. Once, until you have driven on. Nothing is saved: that is for the end of the drive."""
    drive = self.tracker.so_far
    if self.failed or drive is None or drive.distance - self._told < SHORTEST_DRIVE:
      return None
    self._told = drive.distance
    drive, log = copy.deepcopy(drive), copy.deepcopy(self.log)
    before = log.total
    saved = log.add(drive, today(ui_state.params))
    return drive, replace(saved, milestone=new_milestone(before, log.total, ui_state.is_metric))

  def take_finished(self, now: float | None = None) -> tuple[Drive, Saved] | None:
    """The drive that just ended, once."""
    finished, self._finished = self._finished, None
    if finished is None or (time.monotonic() if now is None else now) - finished[0] > SHOW_WITHIN:
      return None
    return finished[1], finished[2]
