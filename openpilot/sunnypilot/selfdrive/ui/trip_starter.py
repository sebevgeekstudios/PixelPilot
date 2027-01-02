"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Keeps trip_upload.py running if you set up a site of your own, and trip_live.py if you connected your ABRP account. Without
/data/x3_upload.json and /data/x3_abrp.json it does nothing at all.
"""
import os
import subprocess
import sys
import time

from openpilot.common.hardware import PC
from openpilot.common.swaglog import cloudlog

SETTINGS = "/data/x3_upload.json"
SETTINGS_ABRP = "/data/x3_abrp.json"
LOOK = 10.0                    # seconds
AGAIN, AGAIN_LONGEST = 60.0, 3600.0  # seconds before it is started again, twice as long each time it stops


class TripStarter:
  def __init__(self, path: str = SETTINGS, enabled: bool = not PC, program: str = "trip_upload"):
    self._path = path
    self._program = program
    self._enabled = enabled
    self._next = 0.0
    self._wait = AGAIN
    self._process: subprocess.Popen | None = None

  def update(self, now: float | None = None) -> None:
    now = time.monotonic() if now is None else now
    if not self._enabled or now < self._next:
      return
    self._next = now + LOOK
    try:
      if self._process is not None:
        if self._process.poll() is None:
          return
        self._process = None
        self._next = now + self._wait
        self._wait = min(AGAIN_LONGEST, self._wait * 2)
      elif os.path.exists(self._path):
        self._process = subprocess.Popen([sys.executable, "-m", f"openpilot.sunnypilot.selfdrive.ui.{self._program}"],
                                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:  # an extra must never take the interface down with it
      cloudlog.exception("trip starter: switched off after an error")
      self._enabled = False
