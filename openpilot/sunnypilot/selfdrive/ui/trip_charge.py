"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Follows a charge while the car is parked. Nothing is recorded then, but a Hyundai Ioniq 5 keeps talking on its bus as it charges.
Part of trip_upload.py, so only there if you set up your own site.

The messages lie in a piece of shared memory. Each program that subscribes to them takes one of a few places there, for good, and
when those run out all are thrown off for a moment. So this does not subscribe. It only looks at that memory, which nothing else
can notice, and never while the car is on. It sends the car nothing.
"""
import mmap
import os
import struct
import time
from datetime import UTC, datetime

from openpilot.sunnypilot.selfdrive.ui import trip_maker, trip_signals

QUEUE = "/dev/shm/msgq_can"
READERS = 25                 # places for subscribers, as in msgq.h. The header is this many times three numbers, and three more
HEADER = 8 * (3 + 3 * READERS)
BUS = 1
EVENTS = 150                 # the newest 1.5 seconds: everything needed comes at least five times a second
BOOT_CLOCK = getattr(time, "CLOCK_BOOTTIME", time.CLOCK_MONOTONIC)  # what the messages are timed with
STALE = 5.0                  # seconds. The car went to sleep
NEEDED = (0x2FA, 0x3B5)
WANTED = (*NEEDED, 0x2B5, 0x31A, 0x330)

MEASURE_EVERY = 10.0         # seconds
LEAST_KW = 0.5               # an ordinary outlet gives about 1
FAST_KW = 20.0               # more than any home charger
MISSES = 3                   # this many times without charging, and it stopped
SAME_CHARGE = 30 * 60        # seconds. Going on within this is still the same charge
LONGEST_GAP = 10 * 60        # seconds between two measurements that the energy is still counted over
SHORTEST_KWH = 0.1


def newest(path=QUEUE, count=EVENTS):
  """The newest messages in the queue, oldest first, without anyone noticing. Empty when it wrote over them meanwhile."""
  try:
    with open(path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
      def written():
        where = struct.unpack_from("<Q", m, 8)[0]
        return where >> 32, where & 0xFFFFFFFF
      cycle, end = written()
      if end > len(m) - HEADER:
        return []
      starts, at = [], 0
      while at < end:  # from the start of the memory to where it is writing now
        size = struct.unpack_from("<q", m, HEADER + at)[0]
        if size <= 0 or at + 8 + size > end:
          return []
        starts.append((at, size))
        at += (size + 8 + 7) & -8
      starts = starts[-count:]
      found = [m[HEADER + at + 8:HEADER + at + 8 + size] for at, size in starts]
      later, now = written()
      intact = later == cycle or (later == cycle + 1 and starts and now < starts[0][0])
      return found if intact else []
  except (OSError, ValueError, struct.error):
    return []


def listen(path=QUEUE, now=None):
  """{address: data} of what the car said just now. Empty when it sleeps."""
  from openpilot.cereal import log
  found, now = {}, time.clock_gettime(BOOT_CLOCK) if now is None else now
  try:
    for data in newest(path):
      with log.Event.from_bytes(data) as e:
        if e.which() == "can" and now - e.logMonoTime / 1e9 < STALE:
          found |= {c.address: bytes(c.dat) for c in e.can if c.src == BUS and c.address in WANTED}
  except Exception:  # not a message after all
    return {}
  return found


def measure(messages):
  """What the battery does, or None when the car does not say."""
  if any(len(messages.get(a, b"")) < 18 for a in NEEDED):
    return None
  b, volts = messages[0x2FA], trip_signals.pack_volts(messages[0x3B5])
  if volts < 550 or not b[15]:
    return None
  found = {"soc": b[15] / 2, "volt": volts, "amp": trip_signals.s16(b, 8) / 10, "bat_lo": b[10], "bat_hi": b[11]}
  found["kw"] = round(-volts * found["amp"] / 1000, 2)  # above zero when it charges
  for address, data in messages.items():
    found |= trip_signals.decode(address, data)
  if len(messages.get(0x2B5, b"")) > 10:
    found["soc_bms"] = messages[0x2B5][10] / 2
  if len(messages.get(0x31A, b"")) > 8 and messages[0x31A][8]:
    found["out"] = messages[0x31A][8] / 2 - 40
  return found


class Charge:
  """One charge, from the measurements. data is what is kept, in the same form as a charge out of a recording."""
  def __init__(self, data=None):
    self.data, self.part = data, []

  def add(self, t, m):
    d = self.data
    if d is None:
      d = self.data = {"start": t, "end": t, "from": m["soc"], "to": m["soc"], "kwh": 0.0, "peak": 0.0, "out": m.get("out"), "curve": [], "last": {}}
    elif t - d["end"] <= LONGEST_GAP:
      d["kwh"] += max(0.0, (m["kw"] + d["last"].get("kw", m["kw"])) / 2 * (t - d["end"]) / 3600)
    d |= {"end": t, "to": m["soc"], "peak": max(d["peak"], m["kw"]), "out": d["out"] if d["out"] is not None else m.get("out"),
          "last": {k: m.get(k) for k in ("kw", "soc", "soc_bms", "volt", "bat_lo", "bat_hi", "out", "v12", "cell_lo", "cell_hi", "to_80", "to_full")}}
    if d["curve"] and d["curve"][-1][1] == m["soc"] and self.part:  # one point for each half percent: the mean of it
      d["curve"].pop()
    else:
      self.part = []
    self.part.append(m["kw"])
    d["curve"].append([t, m["soc"], round(sum(self.part) / len(self.part), 2), m["volt"], m["bat_lo"], m["bat_hi"]])

  def session(self):
    """As trip_maker.py knows a charge."""
    d = self.data
    return {**{k: d[k] for k in ("start", "end", "from", "to", "out", "curve", "last")}, "kwh": round(d["kwh"], 2), "peak": round(d["peak"], 1)}


def now_is():
  return datetime.now(UTC).timestamp()


class Charging:
  """Looks now and then whether the car charges. Keeps every charge in charges.json, and the one under way in charging.json."""
  def __init__(self, folder, load, save, clock=time.monotonic, wall=None, hear=listen):
    self.path, self.open_path = os.path.join(folder, "charges.json"), os.path.join(folder, "charging.json")
    self.load, self.save, self.clock, self.wall, self.hear = load, save, clock, wall or now_is, hear
    kept = load(self.path, [])
    self.done = kept if isinstance(kept, list) else []
    now = load(self.open_path)
    self.now = Charge(now) if isinstance(now, dict) and "curve" in now else None
    self.active, self.misses, self.next, self.saved = self.now is not None, 0, float("-inf"), float("-inf")

  def step(self, newest_known=0):
    """True when a charge was just finished. newest_known: no time before this can be right. The clock starts months behind."""
    if self.clock() < self.next:
      return False
    self.next = self.clock() + MEASURE_EVERY
    t = round(self.wall())
    if t < max(newest_known, self.now.data["end"] if self.now else 0):
      return False
    m = measure(self.hear())
    if m is not None and m["kw"] >= LEAST_KW:
      ended = self.finish() if self.now is not None and t - self.now.data["end"] > SAME_CHARGE else False
      self.now = self.now or Charge()
      self.now.add(t, m)
      was, self.active, self.misses = self.active, True, 0
      if self.clock() - self.saved >= 60 or not was:
        self.keep()
      return ended
    if self.now is None:
      return False
    self.misses += 1
    if self.misses == MISSES:
      self.active = False
      self.keep()
    return self.finish() if t - self.now.data["end"] > SAME_CHARGE else False

  def keep(self):
    self.saved = self.clock()
    self.save(self.open_path, self.now.data | {"active": self.active})  # the home screen reads it, too

  def finish(self):
    """It is over: also when the car goes on. True when it was worth keeping."""
    if self.now is None:
      return False
    session, self.now, self.active, self.misses = self.now.session(), None, False, 0
    good = session["kwh"] >= SHORTEST_KWH
    if good and not any(c["start"] == session["start"] for c in self.done):
      self.done.append(session)
      self.save(self.path, self.done)
    if os.path.exists(self.open_path):
      os.remove(self.open_path)
    return good

  def note(self):
    """What the site shows while it charges, or just stopped. None when there is nothing."""
    if self.now is None:
      return None
    s = self.now.session()
    return {"charging": self.active, "t": s["end"], "now": s.pop("last"), "session": trip_maker.charged(s)}
