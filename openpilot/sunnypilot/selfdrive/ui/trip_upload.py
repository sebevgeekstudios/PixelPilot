"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Sends your trips to your own site. It does nothing unless you put /data/x3_upload.json on the device, with the address of
your site and its upload key. PixelPilot comes without one.

It is a program of its own, started by the interface. It gets only the processor time that nothing else wants, rests between
small pieces of work while you drive, reads only recordings that are finished, and subscribes to none of the messages that the
driving software sends. Each finished minute is boiled down and kept in /data/pixelpilot. While you drive, if you switched that
on, one small file with the drive so far goes out each minute. The whole trip follows when you have parked. A few words go along
about how far it is, so the site can say if it has everything, and if the device can be reached. While the parked car charges,
trip_charge.py follows that, and one small file about it goes out each minute. trip_settings.py has the settings, if you
switched that on.
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from openpilot.sunnypilot.selfdrive.ui import trip_charge, trip_maker, trip_settings

SETTINGS = "/data/x3_upload.json"
OPTIONS = "/data/x3_options.json"
STORE = "/data/pixelpilot"
RECORDINGS = "/data/media/0/realdata"
PARAMS = "/data/params/d"

LITTLE_CORES = {0, 1, 2, 3}  # the driving software steers from the other four
LOOK = 5.0                   # seconds between looks for something to do
SETTLED = 15.0               # seconds a recording has not changed
LIVE_EVERY = 55.0            # seconds
TELL_EVERY, TELL_PARKED = 55.0, 600.0  # seconds between two reports of how far it is: while there is work, and without
BACKUP_AFTER = 300.0         # seconds without another change, so a few changes make one backup
DRIVES = "/data/x3_drives.json"
BACKUPS = 10                 # kept on the site
ASK_EVERY = 20.0             # seconds between two looks for settings to change, only when parked
MODEL_EVERY = 60.0           # seconds, for a driving model that waits for Wi-Fi
GONE = 120.0                 # seconds. A recording that is still locked after this was cut off by the power
MOST, NOTES_MOST = 950, 10_000  # in a day: uploads, and notes. The free plan of the site allows 1000 and 100,000
NOTES = ("live", "state", "charge")  # small, sent often, and only the last one counts. The site keeps them in its database
HOT_PARKED, HOT_DRIVING = 65, 85  # degrees. Above 75 a parked 3X will not start a drive
LEAST_MEMORY = 500           # MB
READ_TIMEOUT = 180           # seconds
WORK, REST = .01, 2          # while driving it reads this many seconds, then rests this many times as long. A minute takes it half a minute
REST_LONGEST = .5            # seconds
TRIES = 3
WAIT_LONGEST = 900.0         # seconds between two tries when the site cannot be reached


def load(path, otherwise=None):
  try:
    with open(path) as f:
      return json.load(f)
  except (OSError, ValueError):
    return otherwise


def save(path, data):
  temporary = path + ".tmp"
  with open(temporary, "w") as f:
    json.dump(data, f, separators=(",", ":"))
    f.flush()
    os.fsync(f.fileno())
  os.replace(temporary, path)  # never half a file, also when the power goes


def settings(path=SETTINGS):
  """None when there are none, or they are not safe to use."""
  s = load(path)
  if not isinstance(s, dict) or not all(isinstance(s.get(k), str) and s[k] for k in ("address", "key")):
    return None
  if not re.match(r"https://[\w.-]+$|http://(127\.0\.0\.1|localhost):\d+$", s["address"]):
    return None
  return s


class Store:
  """What is kept on the device: for each recording its minutes (signals and raw messages) and its digest."""
  def __init__(self, folder=STORE):
    self.folder = folder
    os.makedirs(folder, mode=0o700, exist_ok=True)
    self.digests, self.have = {}, {}
    for path in glob.glob(os.path.join(folder, "*.digest.json")):
      d = load(path)
      if isinstance(d, dict) and "route" in d:
        self.digests[d["route"]] = d
    for path in glob.glob(os.path.join(folder, "*.signals.gz")):
      route = os.path.basename(path)[:-len(".signals.gz")]
      d = self.digests.get(route, {})  # it knows the minutes, unless some were added after it. Reading years of drives takes long
      self.have[route] = set(d["have"]) if d.get("have") and d.get("size") == os.path.getsize(path) else {m["n"] for m in self.minutes(route)}

  def path(self, route, kind):
    return os.path.join(self.folder, f"{route}.{kind}.gz")

  def minutes(self, route, kind="signals"):
    found = {}
    try:
      with gzip.open(self.path(route, kind), "rt") as f:
        for line in f:
          m = json.loads(line)
          found[m["n"]] = m
    except FileNotFoundError:
      pass
    except (OSError, EOFError, ValueError):  # the power went while it was written. What came before it still counts
      self._mend(route, kind, found)
    return [found[n] for n in sorted(found)]

  def rows(self, route):
    minutes = self.minutes(route)
    return minutes, trip_maker.rows_of(minutes, self.minutes(route, "raw") if trip_maker.needs_raw(minutes) else None)

  def _write(self, path, minutes, mode):
    with open(path, mode) as f:
      f.write(b"".join(gzip.compress(json.dumps(m, separators=(",", ":")).encode() + b"\n", 9) for m in minutes))
      f.flush()
      os.fsync(f.fileno())

  def _mend(self, route, kind, found):
    self._write(self.path(route, kind) + ".tmp", found.values(), "wb")
    os.replace(self.path(route, kind) + ".tmp", self.path(route, kind))

  def add(self, minute):
    route = minute["route"]
    self._write(self.path(route, "raw"), [{k: minute[k] for k in ("route", "n", "clock", "raw")}], "ab")
    self._write(self.path(route, "signals"), [{k: v for k, v in minute.items() if k != "raw"}], "ab")  # last: this one counts
    self.have.setdefault(route, set()).add(minute["n"])

  def stale(self, route):
    """{minute} that were read by an older version, which did not keep the driving model or your hand on the wheel."""
    return set(self.digests.get(route, {}).get("old", ()))

  def compact(self, route):
    """After minutes were read again: without what they replaced."""
    for kind in ("raw", "signals"):
      self._mend(route, kind, {m["n"]: m for m in self.minutes(route, kind)})

  def refresh(self):
    """Makes the digests that are missing or old. A recording without a usable time gets an empty one."""
    newest = 0
    for route, have in sorted(self.have.items()):  # the 3X numbers them in order
      d = self.digests.get(route)
      if d is None or d["minutes"] != len(have) or d["version"] != trip_maker.VERSION or \
         d.get("size") != os.path.getsize(self.path(route, "signals")):
        minutes, rows = self.rows(route)
        d = trip_maker.digest(route, minutes, rows)
        if d and not trip_maker.by_gps(minutes) and d["start"] < newest:  # its own clock was still behind
          d = None
        d = d or {"version": trip_maker.VERSION, "route": route, "minutes": len(have), "empty": True}
        d |= {"have": sorted(have), "size": os.path.getsize(self.path(route, "signals")), "old": [m["n"] for m in minutes if "model" not in m]}
        save(os.path.join(self.folder, f"{route}.digest.json"), d)
        self.digests[route] = d
      newest = max(newest, d.get("end", 0))

  def usable(self):
    return [d for d in self.digests.values() if not d.get("empty")]


def finished(root, have, now):
  """[(route, minute, file)] that are recorded and not in the store yet, oldest first."""
  found = []
  for path in glob.glob(os.path.join(root, "*", "rlog.zst")):
    m = re.fullmatch(r"([0-9a-f]{8})--([0-9a-f]+)--(\d+)", os.path.basename(os.path.dirname(path)))
    if m is None or int(m[3]) in have.get(f"{m[1]}-{m[2]}", ()):
      continue
    try:
      if not os.path.exists(path[:-len("zst")] + "lock") and now - os.stat(path).st_mtime > SETTLED:
        found.append((f"{m[1]}-{m[2]}", int(m[3]), path))
    except OSError:
      pass  # deleted just now
  return sorted(found)


def coming(root, have, now):
  """How many recorded minutes are not in the store yet, with those that were finished only just now."""
  settled, count = {path for _, _, path in finished(root, have, now)}, 0
  for path in glob.glob(os.path.join(root, "*", "rlog.zst")):
    m = re.fullmatch(r"([0-9a-f]{8})--([0-9a-f]+)--(\d+)", os.path.basename(os.path.dirname(path)))
    if m is None or int(m[3]) in have.get(f"{m[1]}-{m[2]}", ()):
      continue
    try:
      count += path in settled or now - os.stat(path).st_mtime < GONE
    except OSError:
      pass
  return count


class Uploader:
  def __init__(self, s, store, state=None):
    self.s, self.store = s, store
    self.path = os.path.join(store.folder, "sent.json")
    self.sent = load(self.path, {})
    self.sent = {"files": self.sent.get("files", {}), "trips": self.sent.get("trips", {}), "day": self.sent.get("day"),
                 "count": self.sent.get("count", 0), "notes": self.sent.get("notes", 0), "backup": self.sent.get("backup"),
                 "stats": self.sent.get("stats")}
    self.watch = None  # what the last index says needs a look. None until there is one

  def left(self, name=""):
    day = time.strftime("%Y-%m-%d", time.gmtime())  # the site counts by this day, too
    if self.sent["day"] is None or self.sent["day"] < day:  # after a start the clock is months behind, until it is online
      self.sent["day"], self.sent["count"], self.sent["notes"] = day, 0, 0
    return NOTES_MOST - self.sent["notes"] if name in NOTES else MOST - self.sent["count"]

  def send(self, name, body, method="PUT"):
    if self.left(name) <= 0:
      raise OSError("enough for today")
    headers = {"Authorization": f"Bearer {self.s['key']}", "User-Agent": "pixelpilot", "Content-Type": "application/gzip"}
    request = urllib.request.Request(f"{self.s['address']}/{name}.json", body, headers, method=method)
    self.sent["notes" if name in NOTES else "count"] += 1
    with urllib.request.urlopen(request, timeout=60) as r:
      r.read()

  def file(self, name, data):
    """Sends it if it is not there yet."""
    body = data if isinstance(data, bytes) else gzip.compress(json.dumps(data, separators=(",", ":")).encode(), 9, mtime=0)
    mark = hashlib.sha256(body).hexdigest()
    if self.sent["files"].get(name) != mark:
      self.send(name, body)
      self.sent["files"][name] = mark
      save(self.path, self.sent)

  def ask(self):
    """The settings you asked to change on the site. None when there are none."""
    request = urllib.request.Request(f"{self.s['address']}/asks.json", headers={"Authorization": f"Bearer {self.s['key']}", "User-Agent": "pixelpilot"})
    try:
      with urllib.request.urlopen(request, timeout=20) as r:
        ask = json.loads(r.read(100_000) or b"null")
    except urllib.error.HTTPError as e:
      if e.code in (404, 405):  # none, or an older site
        return None
      raise
    except ValueError:
      return None
    kinds = {"id": str, "at": int, "changes": list}
    good = isinstance(ask, dict) and all(isinstance(ask.get(k), kind) for k, kind in kinds.items()) and all(isinstance(c, dict) for c in ask["changes"])
    return ask if good else None

  def backup(self, data, stamp):
    """Sends it when it is not the same as the last one, and takes the oldest off the site."""
    last, mark = self.sent["backup"] or {}, hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    if last.get("mark") == mark:
      return
    name = f"backup-{stamp}"
    self.send(name, gzip.compress(json.dumps(data, separators=(",", ":")).encode(), 9, mtime=0))
    names = [n for n in last.get("names", []) if n != name] + [name]
    self.sent["backup"] = {"mark": mark, "names": names}
    save(self.path, self.sent)
    while len(names) > BACKUPS:
      self.send(names[0], None, "DELETE")
      names.pop(0)
      save(self.path, self.sent)

  def stats(self, data):
    """The totals and bests. In a file of this install, so a 3X that starts from nothing does not replace those of before."""
    mine, mark = self.sent["stats"] or {"id": secrets.token_hex(4)}, hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    if mine.get("mark") == mark:
      return
    self.send(f"stats-{mine['id']}", gzip.compress(json.dumps(data, separators=(",", ":")).encode(), 9, mtime=0))
    self.sent["stats"] = mine | {"mark": mark}
    save(self.path, self.sent)

  def note(self, name, data):
    self.send(name, gzip.compress(json.dumps(data, separators=(",", ":")).encode(), 9, mtime=0))
    save(self.path, self.sent)
    return True

  def live(self, route):
    """True when it was sent. It is not before this is a drive."""
    data = trip_maker.live(self.store.minutes(route), self.store.usable())
    if data is not None:
      self.note("live", data)
    return data is not None or None

  def everything(self, keep_going=lambda: True, followed=()):
    """Brings the site up to date. True when it is; what was sent before an interruption is not sent again."""
    self.store.refresh()
    digests = self.store.usable()
    zone = ZoneInfo(self.s["zone"]) if self.s.get("zone") else None
    app = trip_maker.combine(digests, zone, (load(OPTIONS, {}) or {}).get("birthday"), followed)
    if app is None:
      return True
    self.watch = [k for k in ("v12", "tires") if app["watch"][k]["state"] == "look"]
    counts = {d["route"]: [d["minutes"], d["size"]] for d in digests}  # the size, as a minute can be read again
    for trip in app["trips"]:
      routes = trip_maker.routes_of(trip, digests)
      mark = json.dumps([trip_maker.VERSION, [[r, counts[r]] for r in routes]])
      if self.sent["trips"].get(trip["id"]) == mark:
        continue
      if not keep_going():
        return False
      self.file(f"trip-{trip['id']}", trip_maker.page(trip, [self.store.rows(r)[1] for r in routes]))
      self.file(f"raw-{trip['id']}", trip_maker.raw_page(trip, [m for r in routes for m in self.store.minutes(r, "raw")]))
      self.sent["trips"][trip["id"]] = mark
      save(self.path, self.sent)
    for route, count in counts.items():  # all of it, so the history does not depend on this device
      if self.sent["trips"].get(route) != count:
        if not keep_going():
          return False
        for kind in ("signals", "raw"):
          with open(self.store.path(route, kind), "rb") as f:
            self.file(f"log-{route}-{kind}", f.read())
        self.sent["trips"][route] = count
        save(self.path, self.sent)
    mark = hashlib.sha256(json.dumps(app | {"built": 0}).encode()).hexdigest()  # goes last, so it never points at something that is not there
    if self.sent["files"].get("app") != mark:
      self.send("app", gzip.compress(json.dumps(app, separators=(",", ":")).encode(), 9, mtime=0))
      self.sent["files"]["app"] = mark
      save(self.path, self.sent)
    ids = {t["id"] for t in app["trips"]}
    for name in [n for n in self.sent["files"] if n.split("-", 1)[0] in ("trip", "raw") and n.split("-", 1)[1] not in ids]:
      self.send(name, None, "DELETE")
      del self.sent["files"][name]
      self.sent["trips"].pop(name.split("-", 1)[1], None)
      save(self.path, self.sent)
    return True


def parked(folder=PARAMS):
  try:
    with open(os.path.join(folder, "IsOffroad")) as f:
      return f.read().strip() == "1"
  except OSError:
    return False


def hottest():
  worst = 0.0
  for path in glob.glob("/sys/class/thermal/thermal_zone*/type"):
    try:
      with open(path) as f:
        if not f.read().startswith("cpu"):
          continue
      with open(path[:-len("type")] + "temp") as f:
        worst = max(worst, int(f.read()) / 1000)
    except (OSError, ValueError):
      pass
  return worst


def free_memory():
  try:
    with open("/proc/meminfo") as f:
      return next(int(line.split()[1]) / 1024 for line in f if line.startswith("MemAvailable"))
  except (OSError, StopIteration):
    return float("inf")


def step_back():
  """Only the time that nothing else wants. The disk follows from it."""
  if hasattr(os, "sched_setscheduler"):
    os.sched_setscheduler(0, os.SCHED_IDLE, os.sched_param(0))
    os.sched_setaffinity(0, LITTLE_CORES & os.sched_getaffinity(0) or os.sched_getaffinity(0))


class Rests:
  """Has this program rest between small pieces of work while you drive. Lowest in line is not enough: it also takes the memory's time,
  and that kept the driving model waiting."""
  def __init__(self, is_parked=parked, worked=time.process_time, sleep=time.sleep):
    self.is_parked, self.worked, self.sleep = is_parked, worked, sleep
    self.since = worked()

  def start(self):
    signal.signal(signal.SIGPROF, self.rest)
    signal.setitimer(signal.ITIMER_PROF, WORK, WORK)  # counts only the time that it works

  def stop(self):
    """Before the program ends. Python lets go of the signal first, and the next one would end it as if it had failed."""
    signal.setitimer(signal.ITIMER_PROF, 0)
    signal.signal(signal.SIGPROF, signal.SIG_IGN)

  def rest(self, *_):
    if not self.is_parked():
      self.sleep(min(REST_LONGEST, REST * max(0.0, self.worked() - self.since)))
    self.since = self.worked()


def read(path):
  """In a process of its own, so its memory is given back and it cannot hang this one."""
  done = subprocess.run([sys.executable, "-m", "openpilot.sunnypilot.selfdrive.ui.trip_upload", "--read", path],
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=READ_TIMEOUT, check=True)
  clock, rows, raw, more = json.loads(done.stdout)
  return clock, rows, raw, more


def wall_time():
  """Only to compare with files. It jumps when the device learns the time, so nothing is timed with it."""
  return datetime.now(UTC).timestamp()


def run_settings(task):
  """In a process of its own: what it needs to know the car takes a lot of memory."""
  done = subprocess.run([sys.executable, "-m", "openpilot.sunnypilot.selfdrive.ui.trip_settings"], input=json.dumps(task).encode(),
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, check=True)
  return json.loads(done.stdout)


def make_backup():
  done = subprocess.run([sys.executable, "-m", "openpilot.sunnypilot.selfdrive.ui.trip_backup"], stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60, check=True)
  return json.loads(done.stdout)


def switches(path=OPTIONS):
  """Changes when one of PixelPilot's own switches does."""
  try:
    return os.stat(path).st_mtime_ns
  except OSError:
    return None


class Backups:
  """Sends a copy of the settings some minutes after you changed any."""
  def __init__(self, uploader, clock, run=make_backup, signature=lambda: (trip_settings.signature(), switches()), drives=DRIVES):
    self.drives = drives
    self.uploader, self.clock, self.run, self.signature = uploader, clock, run, signature
    self.seen, self.since, self.done = None, clock(), None

  def step(self, newest_known=0):
    drives = load(self.drives, None)
    if isinstance(drives, dict) and drives.get("log"):
      self.uploader.stats(drives)
    now = self.signature()
    if now != self.seen:
      self.seen, self.since = now, self.clock()
    t = wall_time()
    if self.seen == self.done or self.clock() - self.since < BACKUP_AFTER or t < max(newest_known, 1.6e9):  # the clock starts months behind
      return True
    try:
      data = self.run()
    except (OSError, subprocess.SubprocessError, ValueError):  # not worth holding up the rest. Again after the next change
      self.done = self.seen
      return True
    self.uploader.backup(data, datetime.fromtimestamp(t, UTC).strftime("%Y-%m-%d-%H%M"))
    self.done = self.seen
    return True


class Remote:
  """Keeps the settings on the site up to date, and makes the changes you ask for there."""
  def __init__(self, uploader, clock, run=run_settings, signature=trip_settings.signature):
    self.uploader, self.clock, self.run, self.signature = uploader, clock, run, signature
    self.level, self.next, self.seen, self.done = trip_settings.level_of(uploader.s), float("-inf"), None, None
    self.again = float("-inf")  # when to look at a driving model that is under way

  def step(self):
    if self.clock() < self.next:
      return True
    self.next = self.clock() + ASK_EVERY
    if self.level is None:
      if "settings" in self.uploader.sent["files"]:  # switched off: the site forgets them
        self.uploader.file("settings", {"level": None})
      return True
    ask, now = self.uploader.ask(), self.signature()
    if now != self.seen or self.clock() >= self.again or (ask is not None and ask["id"] != self.done):
      try:
        report = self.run({"level": self.level, "ask": ask})
      except (subprocess.SubprocessError, ValueError) as e:
        self.next = self.clock() + WAIT_LONGEST
        raise OSError("settings") from e
      model = (report.get("model") or {}).get("state")
      self.again = self.clock() + {"downloading": 0, "waiting": MODEL_EVERY}.get(model, float("inf"))
      self.uploader.file("settings", report)
      self.seen, self.done = now, ask and ask["id"]
    return True


class Worker:
  def __init__(self, uploader, root=RECORDINGS, reader=read, is_parked=parked, clock=time.monotonic, remote=None, charging=None, backups=None):
    self.uploader, self.store, self.root, self.reader, self.is_parked, self.clock = uploader, uploader.store, root, reader, is_parked, clock
    self.failed, self.synced, self.live_at, self.wait, self.not_before, self.trouble = {}, False, float("-inf"), 0.0, float("-inf"), None
    self.told, self.told_at = None, float("-inf")
    self.remote = remote or Remote(uploader, clock)
    self.charging = charging or trip_charge.Charging(self.store.folder, load, save, clock, wall_time)
    self.charge_told, self.charge_at = None, float("-inf")
    self.backups = backups or Backups(uploader, clock)
    self.low, self.alarms, self.on_road = set(), set(), False
    self.again = None  # the recordings to read again, [(route, minute, file)]. None: not looked yet

  def held_up(self, is_parked):
    if hottest() > (HOT_PARKED if is_parked else HOT_DRIVING):
      return "hot"
    return "memory" if free_memory() < LEAST_MEMORY else None

  def tell(self, is_parked, late=False):
    """Reports to the site when something changed, and now and then. late: the drive was not sent this time, so this is the sign of life."""
    if self.clock() < self.not_before:
      return
    lost = sum(n >= TRIES for path, n in self.failed.items() if os.path.exists(path))  # tried again after the next start
    left = coming(self.root, self.store.have, wall_time()) - lost if is_parked else 0
    done = is_parked and self.synced and left <= 0
    look = self.look(is_parked, done)
    kind, since = (is_parked, done, look, lost), self.clock() - self.told_at
    if kind == self.told and not late and since < (TELL_EVERY if is_parked and not done else TELL_PARKED if is_parked else float("inf")):
      return
    report = {"driving": not is_parked, "done": done, "left": max(0, left)} | ({"look": list(look)} if look is not None else {})
    if lost:
      report["lost"] = lost
    if self.online(lambda: self.note("state", report)):
      self.told, self.told_at = kind, self.clock()

  def look(self, is_parked, done):
    """What the site may send you an alert about. None when that is not known: just parked, or just started."""
    if (self.uploader.watch is None and not self.alarms) or (is_parked and not done):
      return None
    return tuple(sorted({*(self.uploader.watch or ()), *self.alarms}))

  def note(self, name, data):
    try:
      self.uploader.note(name, data)
    except urllib.error.HTTPError as e:
      if e.code != 404:  # an older site does not know these. That must not hold up the trips
        raise
    return True

  def charge(self, is_parked):
    """Follows a charge, and tells the site each minute, and when it stops."""
    newest = max((d["end"] for d in self.store.usable()), default=0)
    if self.charging.step(newest) if is_parked else self.charging.finish():
      self.synced = False  # one more for the index
    about = self.charging.note()
    if about is None or not is_parked or self.clock() < self.not_before:
      return
    kind = (about["session"]["start"], about["charging"])
    if kind != self.charge_told or (about["charging"] and self.clock() - self.charge_at >= LIVE_EVERY):
      if self.online(lambda: self.note("charge", about)):
        self.charge_told, self.charge_at = kind, self.clock()

  def step(self):
    """Does one piece of work. False when there is nothing to do now."""
    is_parked = self.is_parked()
    self.charge(is_parked)
    if not is_parked and not self.on_road:  # a new drive
      self.low, self.alarms = set(), set()
    self.on_road = not is_parked
    if not is_parked and not self.uploader.s.get("driving"):
      return False
    if is_parked and self.clock() >= self.not_before:
      self.online(self.remote.step)
      if self.synced and self.clock() >= self.not_before:
        self.online(self.backup)
    busy = self.work(is_parked)
    if is_parked == self.is_parked() and (self.synced or self.told is not None or busy or self.trouble == "hot" or not is_parked):
      self.tell(is_parked)
    return busy

  def backup(self):
    try:
      return self.backups.step(max((d["end"] for d in self.store.usable()), default=0))
    except urllib.error.HTTPError as e:
      if e.code != 404:  # an older site
        raise
      self.backups.done = self.backups.seen
      return True

  def read_again(self):
    """One minute that an older version read, if its recording is still there. True when there was one."""
    if self.again is None:
      there = finished(self.root, {}, wall_time()) if any(d.get("old") for d in self.store.digests.values()) else []
      self.again = [x for x in there if x[1] in self.store.stale(x[0])]
    if not self.again:
      return False
    route, n, path = self.again.pop(0)
    try:
      self.keep(route, n, path)
    except Exception:  # deleted just now, or damaged. What was there stays
      pass
    if not any(r == route for r, _, _ in self.again):
      self.store.compact(route)
      self.synced = False
    return True

  def keep(self, route, n, path):
    clock, rows, raw, more = self.reader(path)
    from openpilot.sunnypilot.selfdrive.ui.trip_reader import COLS
    made = {"route": route, "n": n, "clock": clock, **more, "cols": COLS, "rows": rows, "raw": raw}
    self.store.add(made)
    return made

  def work(self, is_parked):
    held_up = self.held_up(is_parked)
    self.trouble = held_up or (self.trouble if self.clock() < self.not_before else None)  # what went wrong counts until the next try
    if held_up:
      return False
    todo = [x for x in finished(self.root, self.store.have, wall_time()) if self.failed.get(x[2], 0) < TRIES]
    if todo:
      route, n, path = todo[0] if is_parked else max(todo)  # on the road the newest first, for the live view
      try:
        made = self.keep(route, n, path)
        if not is_parked:  # twice in a row, so one odd minute is not enough
          low = set(trip_maker.alarm(made))
          self.alarms |= low & self.low
          self.low = low
        self.synced = False
      except Exception as e:
        self.failed[path] = self.failed.get(path, 0) + 1
        self.trouble = f"could not read a recording ({type(e).__name__})"
      if not is_parked and self.failed.get(path) is None and self.clock() - self.live_at >= LIVE_EVERY:
        self.live_at = self.clock()
        if self.online(lambda: self.uploader.live(route)) is None:
          self.tell(False, late=True)
      return True
    if is_parked and not self.synced and self.clock() >= self.not_before:
      self.synced = bool(self.online(lambda: self.uploader.everything(self.is_parked, self.charging.done)))
      return self.synced
    return is_parked and self.synced and self.read_again()

  def online(self, work):
    try:
      done = work()
      self.wait = 0.0
      return done
    except (OSError, urllib.error.URLError) as e:  # not online, or the site said no. Without the address or the key in it
      self.trouble = f"upload: {getattr(e, 'code', None) or type(e).__name__}"
      self.wait = min(WAIT_LONGEST, max(30.0, self.wait * 2))
      self.not_before = self.clock() + self.wait
      return False

  def status(self):
    save(os.path.join(self.store.folder, "status.json"), {
      "at": round(wall_time()), "up_to_date": self.synced, "trouble": self.trouble, "minutes": sum(map(len, self.store.have.values())),
      "unreadable": sum(n >= TRIES for n in self.failed.values()), "uploads_today": self.uploader.sent["count"],
      "notes_today": self.uploader.sent["notes"], "charging": self.charging.active,
    })


def main():
  parser = argparse.ArgumentParser()
  parser.add_argument("--read", help="only read this recording, and print it")
  parser.add_argument("--settings", default=SETTINGS)
  parser.add_argument("--store", default=STORE)
  parser.add_argument("--once", action="store_true", help="stop when there is nothing left to do")
  a = parser.parse_args()
  step_back()
  if a.read:
    rests = Rests()
    rests.start()
    try:
      from openpilot.sunnypilot.selfdrive.ui.trip_reader import minute
      json.dump(minute(a.read), sys.stdout, separators=(",", ":"))
    finally:
      rests.stop()
    return
  s = settings(a.settings)
  if s is None:
    return
  signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
  parent = os.getppid()
  worker = Worker(Uploader(s, Store(a.store)))
  told = None
  while os.getppid() == parent:  # the interface stopped or started again: so does this
    busy = worker.step()
    now = (worker.synced, worker.trouble, len(worker.failed), worker.uploader.sent["count"], worker.uploader.sent["notes"])
    if now != told:
      worker.status()
      told = now
    if not busy:
      if a.once:
        break
      time.sleep(LOOK)


if __name__ == "__main__":
  main()
