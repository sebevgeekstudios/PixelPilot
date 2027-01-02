"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Tells A Better Routeplanner (ABRP) how the drive goes: battery, power, speed and location, every five seconds. It does nothing
unless you put /data/x3_abrp.json on the device, with a key and a token of your own ABRP account. PixelPilot comes without one.

It is a program of its own, started by the interface. It gets only the processor time that nothing else wants, and listens to none
of the messages that the driving software sends: it reads the recording along while that is still being written. The recorder hands
its data to the file a few times a second, so what it knows is about a second old. Nothing is kept on the device.
"""
import glob
import json
import os
import re
import signal
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

import zstandard

from openpilot.cereal import log
from openpilot.sunnypilot.selfdrive.ui import trip_signals
from openpilot.sunnypilot.selfdrive.ui.trip_upload import HOT_DRIVING, LEAST_MEMORY, RECORDINGS, STORE, free_memory, hottest, load, parked, save, step_back, \
                                                          wall_time

SETTINGS = "/data/x3_abrp.json"
ADDRESS = "https://api.iternio.com/1/tlm/send"
EVERY = 5.0             # seconds between two points, what ABRP asks for
IDLE = 5.0              # seconds between looks for a drive
FRESH = 10.0            # seconds. An older level or power is not sent
FRESH_PLACE = 5.0
WAIT_LONGEST = 60.0     # seconds between two tries without a connection
WAIT_REFUSED = 900.0    # and when ABRP does not take the key
CHUNK = 1 << 20
CHARGE_KW, FAST_KW = -1.0, -15.0  # a home charger gives 11 at most
MILE = 1.609344         # km

_event = log.Event.schema.node.struct
WHICH = _event.discriminantOffset * 2
KINDS = {f.name: f.discriminantValue for f in _event.fields}
CAN, STATE, GPS = KINDS["can"], KINDS["carState"], KINDS["gpsLocation"]


def settings(path=SETTINGS):
  """None when there are none, or they are switched off."""
  s = load(path)
  return s if isinstance(s, dict) and all(isinstance(s.get(k), str) and s[k] for k in ("key", "token")) else None


def messages(data):
  """[(kind, time, start, end)] of the whole messages in there, and where the rest begins. kind is None if it has to be opened to know."""
  found, i = [], 0
  while i + 8 <= len(data):
    count = struct.unpack_from("<I", data, i)[0] + 1
    head = (4 + 4 * count + 7) // 8 * 8
    if count > 512:
      raise ValueError("not a recording")
    if i + head > len(data):
      break
    end = i + head + 8 * sum(struct.unpack_from(f"<{count}I", data, i + 4))
    if end > len(data):
      break
    root = struct.unpack_from("<i", data, i + head)[0] if end - i - head >= 8 else 2
    at = i + head + 8 + (root >> 2) * 8
    if root & 3 == 0 and at + WHICH + 2 <= end:
      found.append((struct.unpack_from("<H", data, at + WHICH)[0], struct.unpack_from("<Q", data, at)[0] / 1e9, i, end))
    else:
      found.append((None, 0.0, i, end))
    i = end
  return found, i


def newest(root):
  """The recording that is being written now."""
  found = []
  for path in glob.glob(os.path.join(root, "*", "rlog.lock")):
    m = re.fullmatch(r"([0-9a-f]{8})--([0-9a-f]+)--(\d+)", os.path.basename(os.path.dirname(path)))
    if m:
      found.append((m[1], int(m[3]), path[:-len("lock")] + "zst"))
  return max(found)[2] if found else None


class Follower:
  """Reads a recording while it grows, and goes on with the next one."""
  def __init__(self, root=RECORDINGS):
    self.root, self.path, self.file, self.left = root, None, None, b""

  def close(self):
    if self.file is not None:
      self.file.close()
    self.path, self.file, self.left = None, None, b""

  def _open(self, path):
    self.close()
    self.file, self.path = open(path, "rb"), path
    self.unpack = zstandard.ZstdDecompressor().decompressobj()

  def read(self, drive):
    """Gives what is new to the drive. False when nothing is being recorded."""
    now = newest(self.root)
    if self.file is None:
      if now is None:
        return False
      self._open(now)
    while True:
      self._rest(drive)
      if now is None or now == self.path:
        return now is not None
      self._open(now)

  def _rest(self, drive):
    while data := self.file.read(CHUNK):
      self.left += self.unpack.decompress(data)
      found, end = messages(self.left)
      for kind, t, a, b in found:
        if kind is None or drive.wants(kind, t):
          with log.Event.from_bytes(self.left[a:b]) as m:
            drive.add(m)
      self.left = self.left[end:]


class Drive:
  """The last of everything ABRP wants to know."""
  def __init__(self):
    self.last, self.power, self.volts, self.clock, self.time, self.state_at = {}, deque(), None, None, 0.0, float("-inf")

  def wants(self, kind, t):
    self.time = max(self.time, t)
    if kind == STATE:  # a hundred a second
      return t - self.state_at >= .2
    return kind in (CAN, GPS)

  def put(self, t, **values):
    self.last |= {k: (t, x) for k, x in values.items()}

  def add(self, m):
    t, kind = m.logMonoTime / 1e9, m.which()
    self.time = max(self.time, t)
    if kind == "can":
      for c in m.can:
        if c.src == 1 and c.address in (0x2FA, 0x3B5, 0x31A, 0x1B0, 0x225, 0x315):
          self.message(t, c.address, bytes(c.dat))
    elif kind == "carState":
      self.state_at = t
      self.put(t, speed=m.carState.vEgo * 3.6, park=str(m.carState.gearShifter) == "park")
    elif kind == "gpsLocation" and m.gpsLocation.hasFix:
      g = m.gpsLocation
      self.put(t, lat=round(g.latitude, 6), lon=round(g.longitude, 6), elevation=round(g.altitude, 1))
      if g.unixTimestampMillis > 1.6e12:
        self.clock = g.unixTimestampMillis / 1000 - t

  def message(self, t, address, b):
    if address == 0x3B5 and len(b) > 17:
      volts = trip_signals.pack_volts(b)
      self.volts = volts if volts > 550 else None  # nothing real yet while the car starts
    elif address == 0x2FA and len(b) > 15 and self.volts:
      amp = trip_signals.s16(b, 8) / 10
      self.power.append((t, self.volts * amp / 1000))
      self.put(t, soc=b[15] / 2, voltage=self.volts, current=amp, batt_temp=(b[10] + b[11]) / 2)
      while self.power[0][0] < t - EVERY:
        self.power.popleft()
    elif address == 0x31A and len(b) > 8 and b[8]:
      self.put(t, ext_temp=b[8] / 2 - 40)
    elif address == 0x1B0 and len(b) > 21 and b[21]:
      self.put(t, cabin_temp=b[21] / 2 - 40)
    elif address == 0x225 and len(b) > 11:
      self.put(t, odometer=round(int.from_bytes(b[9:12], "little") / 10, 1))
    elif address == 0x315 and (found := trip_signals.decode(address, b)):
      self.put(t, est_battery_range=round(found["range"] * MILE))

  def point(self, now):
    """What ABRP gets: metric, and power is above zero when the battery gives it. None without a battery level of this moment."""
    fresh = {k: x for k, (t, x) in self.last.items() if self.time - t <= (FRESH_PLACE if k in ("lat", "lon", "elevation") else FRESH)}
    if "soc" not in fresh or not self.power or "speed" not in fresh:
      return None
    park = fresh.pop("park")
    power = sum(p for _, p in self.power) / len(self.power)
    slow = {k: self.last[k][1] for k in ("ext_temp", "cabin_temp", "odometer", "est_battery_range") if k in self.last}
    charging = park and power < CHARGE_KW
    return slow | fresh | {"utc": round(min(now, self.time + self.clock) if self.clock else now), "speed": round(fresh["speed"], 1), "power": round(power, 2),
                           "is_parked": int(park), "is_charging": int(charging), "is_dcfc": int(charging and power < FAST_KW)}


def send(s, point, address=ADDRESS):
  """What ABRP says to it. The key goes in a header and the token in the body, so neither is ever in an address."""
  if s.get("model"):
    point = point | {"car_model": s["model"]}
  body = urllib.parse.urlencode({"token": s["token"], "tlm": json.dumps(point, separators=(",", ":"))}).encode()
  request = urllib.request.Request(address, body, {"Authorization": f"APIKEY {s['key']}", "User-Agent": "pixelpilot"})
  with urllib.request.urlopen(request, timeout=10) as r:
    answer = json.loads(r.read(100_000))
  return answer.get("status") if isinstance(answer, dict) else None


class Sender:
  def __init__(self, root=RECORDINGS, path=SETTINGS, folder=STORE, address=ADDRESS, is_parked=parked, clock=time.monotonic):
    self.follower, self.path, self.folder, self.address, self.is_parked, self.clock = Follower(root), path, folder, address, is_parked, clock
    self.drive, self.seen, self.sent, self.last, self.trouble = Drive(), 0.0, 0, None, None
    self.wait, self.not_before = 0.0, float("-inf")

  def step(self):
    """One look at the drive. Seconds until the next, or None when it is switched off."""
    s = settings(self.path)
    if s is None:
      return None
    if self.is_parked():
      self.follower.close()
      self.drive, self.seen = Drive(), 0.0
      return IDLE
    if hottest() > HOT_DRIVING or free_memory() < LEAST_MEMORY:
      self.trouble = "hot, or short of memory"
      return IDLE
    try:
      if not self.follower.read(self.drive):
        return IDLE
    except Exception as e:  # half a recording, or one that was deleted just now
      self.trouble = f"could not read along ({type(e).__name__})"
      self.follower.close()
      return IDLE
    if self.clock() < self.not_before or self.drive.time <= self.seen:
      return EVERY
    point = self.drive.point(wall_time())
    self.seen = self.drive.time
    if point is not None:
      self._send(s, point)
    return EVERY

  def _send(self, s, point):
    try:
      status = send(s, point, self.address)
      self.wait, self.trouble = 0.0, None if status == "ok" else "ABRP did not take it"
      if status == "ok":
        self.sent, self.last = self.sent + 1, round(wall_time())
    except (OSError, ValueError, urllib.error.URLError) as e:  # without the key or the token in it
      code = getattr(e, "code", None)
      self.trouble = f"ABRP: {code or type(e).__name__}"
      self.wait = WAIT_REFUSED if code in (401, 403) else min(WAIT_LONGEST, max(EVERY, self.wait * 2))
      self.not_before = self.clock() + self.wait

  def status(self):
    save(os.path.join(self.folder, "abrp.json"), {"at": round(wall_time()), "sent": self.sent, "last": self.last, "trouble": self.trouble})


def main():
  step_back()
  signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
  os.makedirs(STORE, mode=0o700, exist_ok=True)
  parent, sender, told, told_at = os.getppid(), Sender(), None, 0.0
  while os.getppid() == parent:  # the interface stopped or started again: so does this
    began = time.monotonic()
    wait = sender.step()
    if wait is None:
      break
    if sender.trouble != told or began - told_at > 60:
      sender.status()
      told, told_at = sender.trouble, began
    time.sleep(max(.5, wait - (time.monotonic() - began)))


if __name__ == "__main__":
  main()
