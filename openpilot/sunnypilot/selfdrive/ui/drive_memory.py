"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Measures each drive on the comma 3X and remembers the totals: see drive_tracker.py and drive_log.py for what those are.

It is kept in a small file on the device and not in a param, because new params need everything to be compiled again. The
file has daily totals, your bests and the numbers of the last drive. No places and no times. Nothing uploads it.
"""
import datetime
import json
import os
import time
from dataclasses import dataclass

from openpilot.cereal import custom
from openpilot.common.hardware import PC
from openpilot.common.hardware.hw import Paths
from openpilot.common.swaglog import cloudlog
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.navigation.helpers import latest_gps_source
from openpilot.sunnypilot.selfdrive.ui.drive_log import DriveLog, Saved, Week
from openpilot.sunnypilot.selfdrive.ui.drive_tracker import Drive, DriveTracker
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


class DriveMemory:
  def __init__(self, path: str | None = None):
    self.failed = False
    self.tracker = DriveTracker()
    self.log = DriveLog()
    self.last: LastDrive | None = None
    self._path = path or file_path()
    self._place_time = float("-inf")
    self._finished: tuple[float, Drive, Saved] | None = None
    self._load()

  def _load(self) -> None:
    try:
      with open(self._path) as f:
        data = json.load(f)
      self.log = DriveLog.load(data.get("log"))
      last = data.get("last")
      if last:
        self.last = LastDrive(float(last[0]), float(last[1]), int(last[2]))
    except FileNotFoundError:
      pass
    except Exception:  # cut short, or not ours: begin again
      cloudlog.exception("drive memory: could not read the file")

  def _save(self) -> None:
    last = self.last
    data = {"log": self.log.dump(), "last": [round(last.distance), round(last.duration), last.smoothness] if last else None}
    temporary = self._path + ".tmp"
    with open(temporary, "w") as f:
      json.dump(data, f)
      f.flush()
      os.fsync(f.fileno())
    os.replace(temporary, self._path)  # never half a file, also when the power goes

  def week(self, params) -> Week | None:
    day = today(params)
    return self.log.week(day) if day is not None else None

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
    if drive is not None and drive.distance >= SHORTEST_DRIVE:
      self._finish(drive, now, today(ui_state.params))

  def _finish(self, drive: Drive, now: float, day: datetime.date | None) -> None:
    saved = self.log.add(drive, day)
    self.last = LastDrive(drive.distance, drive.duration, drive.smoothness)
    self._finished = now, drive, saved
    try:
      self._save()
    except OSError:  # a full disk. The recap still comes up
      cloudlog.exception("drive memory: could not save the drive")

  def take_finished(self, now: float | None = None) -> tuple[Drive, Saved] | None:
    """The drive that just ended, once."""
    finished, self._finished = self._finished, None
    if finished is None or (time.monotonic() if now is None else now) - finished[0] > SHOW_WITHIN:
      return None
    return finished[1], finished[2]
