"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Turns the minutes that trip_reader.py made into the pages of the companion app. Needs nothing but Python itself, so a
computer can use it as well as the 3X.

digest() boils one recording down to a few numbers. combine() makes the index of all trips out of those, so years of drives
do not have to be read again for every new one. page() and raw_page() make the files of one trip, from its own recordings.
"""
import statistics
from collections import defaultdict
from datetime import UTC, datetime, tzinfo
from itertools import pairwise

try:
  from openpilot.sunnypilot.selfdrive.ui import trip_signals
except ImportError:  # on a computer, next to this file
  import trip_signals

VERSION = 5                 # one higher when the pages change, so all of them are made again
MILE = 1609.344
NEW_TRIP = 2 * 3600         # a longer break than this starts a new trip
RECENT = 200                # miles. What the car used over about the last this many tells how far it gets now
CHARGE_KW, CHARGE_S = -2.0, 60
SAME_STOP = 12 * 3600       # a higher battery level after a break up to this long was a charge there
SAME_CHARGE = 30 * 60       # seconds between two parts of one charge
SHORTEST = 400              # meters. Less is not a drive
TIRES = ("tp1", "tp2", "tp3", "tp4")
HOLD = ("soc", "soc_bms", "soc_fine", "bat_lo", "bat_hi", "coolant_1", "coolant_2", "out", "cabin", "odo", *TIRES,
        "gear", "steer", "full", "set", "limit", "volt")
PAGE = ("t", "v", "kw", "volt", "amp", "soc", "soc_bms", "bat_lo", "bat_hi", "out", "cabin", "lat", "lon", "alt", "steer", "full", "accel", "angle", "ahead",
        "set", "limit", "kw_max", "kw_min", *TIRES, "coolant_1", "coolant_2", "hand", *trip_signals.NAMES)
NOW = ("soc", "soc_bms", "volt", "bat_lo", "bat_hi", "out", "cabin", "odo", *TIRES, "gear", "range", "to_80", "v12", "cell_lo", "cell_hi")
RAW_STEP = 60               # seconds between the raw messages shown
REST_MOST = 150             # voltages kept for each percent of a drive
WARMER = 8                  # degrees that the loop is warmer than the battery when it heats it
RESTING = 13.2              # volts. Above this the 12 volt battery was being charged already when the recording began
COLD_TIRES = 3 * 3600       # tires say most after standing this long
FLAT, LOW_TIRE = 12.0, 26    # volts while driving, when it should be charged, and psi. Worth telling at once
NORMAL = {"v12": 8, "tires": 5, "cells": 5}  # this many before it knows what is normal for this car
LIVE_STEP = 10              # seconds between the points of the drive you are on


def needs_raw(minutes):
  """Made before the reader knew all of the signals."""
  return any("wheels" not in m["cols"] for m in minutes)


def fill_in(seconds, raw_minutes):
  """The signals that older minutes do not have, out of the messages kept every ten seconds."""
  for m in raw_minutes or ():
    for t, messages in m["raw"].items():
      r = seconds.get(int(t) - 1) or seconds.get(int(t) - 2)
      if r is None or r.get("wheels") is not None:
        continue
      found = trip_signals.moment(messages)
      other = found.pop("other", None)
      found["wheels"] = round(r["kw"] - other, 2) if other is not None and r["kw"] is not None else None  # the other power changes little in a second
      r.update({k: x for k, x in found.items() if r.get(k) is None})


def by_gps(minutes):
  return any(m["clock"] for m in minutes)


def clock_of(minutes):
  """By GPS. A drive without a fix goes by the 3X's own clock, which can only be behind: the latest is the best one."""
  clocks, own = [m["clock"] for m in minutes if m["clock"]], [m["own"] for m in minutes if (m.get("own") or 0) > 1.6e9]
  return statistics.median(clocks) if clocks else max(own, default=None)


def rows_of(minutes, raw_minutes=None):
  """One dict per second, with the real time. A second cut in two by the end of a recording file is counted once."""
  clock, seconds = clock_of(minutes), {}
  if clock is None:
    return []
  for m in minutes:
    for values in m["rows"]:
      r = dict(zip(m["cols"], values, strict=True))
      old = seconds.get(r["t"])
      seconds[r["t"]] = r if old is None else r | {k: x for k, x in old.items() if x is not None}
  fill_in(seconds, raw_minutes)
  rows, held = [], {}
  for t, r in sorted(seconds.items()):
    if r["out"] == -40:  # the first moments after a start have no real values yet
      r["out"] = None
    if r.get("range") == 0:  # the same, and as the car turns off. Newer recordings leave it out themselves
      r["range"] = None
    if r["volt"] is not None and r["volt"] < 550:
      r["volt"] = r["kw"] = r["kw_max"] = r["kw_min"] = None
    for k in HOLD:  # sent less often than once a second
      if r.get(k) is None:
        r[k] = held.get(k)
      else:
        held[k] = r[k]
    r["t"] = round(t + clock)
    rows.append(r)
  return rows


def split_charges(rows):
  """[(is_charge, rows)]: in park, with energy going in, for a while."""
  flags, runs, i = [r["gear"] == "p" and (r["kw"] or 0) < CHARGE_KW for r in rows], [], 0
  while i < len(rows):
    j = i
    while j < len(rows) and flags[j] == flags[i]:
      j += 1
    if flags[i] and j - i >= CHARGE_S:
      runs.append((i, j))
    i = j
  parts, at = [], 0
  for i, j in runs:
    parts += [(False, rows[at:i]), (True, rows[i:j])]
    at = j
  return [(c, r) for c, r in [*parts, (False, rows[at:])] if r]


def first(rows, key, last=False):
  return next((r[key] for r in (reversed(rows) if last else rows) if r.get(key) is not None), None)


def place(rows, last=False):
  return next(([r["lat"], r["lon"]] for r in (reversed(rows) if last else rows) if r.get("lat") is not None), None)


def mean(values, digits=1):
  values = [v for v in values if v is not None]
  return round(sum(values) / len(values), digits) if values else None


def sums(rows):
  """What describe() needs of these rows. Two of these can be added up, with add()."""
  moving = [r for r in rows if (r["v"] or 0) > 0.5]
  out = [r["out"] for r in rows if r["out"] is not None]
  other = [r["kw"] - r["wheels"] for r in rows if r.get("wheels") is not None and r["kw"] is not None]
  heated = [r["loop"] - r["bat_hi"] >= WARMER for r in rows if r.get("loop") is not None and r["bat_hi"] is not None]
  return {"start": rows[0]["t"], "end": rows[-1]["t"], "meters": sum(r["v"] or 0 for r in rows), "moving": len(moving),
          "used": sum(max(r["kw"] or 0, 0) for r in rows) / 3600, "regen": -sum(min(r["kw"] or 0, 0) for r in rows) / 3600,
          "from": first(rows, "soc"), "to": first(rows, "soc", True), "steered": sum(r["steer"] or 0 for r in moving),
          "top": max((r["v"] or 0) for r in rows), "peak": max(r["kw_max"] or 0 for r in rows), "low": min(r["kw_min"] or 0 for r in rows),
          "out": [sum(out), len(out)], "other": [sum(other), len(other)], "heated": [sum(heated), len(heated)], "seconds": len(rows),
          "braked": sum(r["brake"] or 0 for r in moving), "alt": [first(rows, "alt"), first(rows, "alt", True)], "a": place(rows), "b": place(rows, True)}


def add(parts):
  one, end = dict(parts[0]), parts[-1]
  for p in parts[1:]:
    one |= {k: one[k] + p[k] for k in ("meters", "moving", "used", "regen", "steered", "seconds", "braked")}
    one |= {"top": max(one["top"], p["top"]), "peak": max(one["peak"], p["peak"]), "low": min(one["low"], p["low"])}
    one |= {k: [one[k][0] + p[k][0], one[k][1] + p[k][1]] for k in ("out", "other", "heated")}
    one["alt"] = [one["alt"][0] if one["alt"][0] is not None else p["alt"][0], p["alt"][1] if p["alt"][1] is not None else one["alt"][1]]
    one |= {"from": one["from"] if one["from"] is not None else p["from"], "to": p["to"] if p["to"] is not None else one["to"],
            "a": one["a"] or p["a"], "b": p["b"] or one["b"]}
  return one | {"end": end["end"]}


def describe(s):
  low, high = s["alt"]
  part = {k: s[k][0] / s[k][1] if s[k][1] >= 6 else None for k in ("other", "heated")}  # older drives have a few seconds of each minute
  return {"start": s["start"], "end": s["end"], "miles": round(s["meters"] / MILE, 2), "moving": s["moving"], "used": round(s["used"] - s["regen"], 3),
          "regen": round(s["regen"], 2), "from": s["from"], "to": s["to"], "steered": round(s["steered"] / max(s["moving"], 1), 3),
          "top": round(s["top"] * 3600 / MILE), "peak": round(s["peak"]), "best_regen": round(-s["low"]),
          "out": round(s["out"][0] / s["out"][1], 1) if s["out"][1] else None, "climb": round(high - low) if low is not None else None,
          "braked": round(s["braked"] / max(s["moving"], 1), 3), "other": round(part["other"] * s["seconds"] / 3600, 2) if part["other"] is not None else None,
          "heated": round(part["heated"] * s["seconds"]) if part["heated"] is not None else None, "a": s["a"], "b": s["b"]}


def line_fit(xs, ys):
  mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
  xx = sum((x - mx) ** 2 for x in xs)
  slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / xx if xx else 0
  return slope, my - slope * mx


def resistance(rows):
  """How far the voltage drops for each ampere, over five minutes at a time: [battery temperature, level, ohm, time]."""
  found = []
  for i in range(0, len(rows) - 299, 300):
    part = [r for r in rows[i:i + 300] if r["volt"] is not None and r["amp"] is not None]
    xs, ys = [], []
    for k in range(10, len(part) - 10):  # against the 20 seconds around it, so the slow drop in level does not count
      near = part[k - 10:k + 11]
      xs.append(part[k]["amp"] - sum(r["amp"] for r in near) / 21)
      ys.append(part[k]["volt"] - sum(r["volt"] for r in near) / 21)
    if len(xs) < 200 or statistics.pstdev(xs) < 8:
      continue
    slope, base = line_fit(xs, ys)
    left = sum((y - base - slope * x) ** 2 for x, y in zip(xs, ys, strict=True))
    total = sum((y - sum(ys) / len(ys)) ** 2 for y in ys)
    if total and 1 - left / total > .8:
      warmth = mean((r["bat_lo"] + r["bat_hi"]) / 2 for r in part if r["bat_lo"] is not None)
      found.append([warmth, mean(r["soc"] for r in part), round(-slope, 4), part[0]["t"]])
  return found


def steady(rows):
  """Whole minutes at a steady speed: {mph: [minutes, miles, energy]}, for each 5 mph."""
  speed = defaultdict(lambda: [0, 0.0, 0.0])
  for i in range(0, len(rows) - 59, 60):
    part = rows[i:i + 60]
    mph = [(r["v"] or 0) * 3600 / MILE for r in part]
    if min(mph) > 15 and max(mph) - min(mph) < 8:
      k = speed[str(int(sum(mph) / 60 // 5 * 5))]
      k[0] += 1
      k[1] += sum(mph) / 3600
      k[2] += sum(r["kw"] or 0 for r in part) / 3600
  return dict(speed)


def at_rest(rows):
  """{percent: [[voltage, current]]} where little current flows, evenly thinned out."""
  rest = defaultdict(list)
  for r in rows:
    if r["volt"] is not None and r["amp"] is not None and abs(r["amp"]) < 60 and r["soc"] is not None:
      rest[str(int(r["soc"]))].append([r["volt"], r["amp"]])
  return {k: v if len(v) <= REST_MOST else [v[i * len(v) // REST_MOST] for i in range(REST_MOST)] for k, v in rest.items()}


def spread(rows):
  """How far the lowest and highest cell are apart where little current flows, in millivolts. The car says it in steps of 20."""
  apart = [r["cell_hi"] - r["cell_lo"] for r in rows if r.get("cell_lo") is not None and r["amp"] is not None and abs(r["amp"]) < 60]
  return round(1000 * sum(apart) / len(apart)) if len(apart) >= 6 else None


def alarm(minute):
  """What cannot wait for the end of the drive, out of its newest minute."""
  rows, found = [dict(zip(minute["cols"], r, strict=True)) for r in minute["rows"]], []
  volts = [r["v12"] for r in rows if (r["v"] or 0) > .5 and r.get("v12") is not None]
  if len(volts) >= 3 and statistics.median(volts) < FLAT:
    found.append("v12-now")
  tires = next(([r[k] for k in TIRES] for r in reversed(rows) if all(r.get(k) for k in TIRES)), None)
  if tires and min(tires) < LOW_TIRE:
    found.append("tires-now")
  return found


def health_of(rows, whole):
  """How the 12 volt battery and the tires did on one drive. whole: it has the moment the car was turned on."""
  early = [r["v12"] for r in rows[:10] if r.get("v12") is not None] if whole else []
  charging = [r["v12"] for r in rows if (r["v"] or 0) > .5 and r.get("v12") is not None]
  tires = next((r for r in rows[:600] if all(r[k] is not None for k in TIRES)), None)
  return {"start": early[0] if early and early[0] < RESTING else None, "charging": round(statistics.median(charging), 1) if len(charging) >= 6 else None,
          "tires": [tires[k] for k in TIRES] if tires else None, "out": tires["out"] if tires else None}


def watch(health):
  """{name: {state, have, need}}: ok, learning, or look when something is not as it was. have: how many readings there are."""
  def judge(name, values, bad, now=False):
    need = NORMAL[name]
    old, new = values[:-2], values[-2:]
    look = now or (len(old) >= need and all(bad(x, old) for x in new))  # twice in a row, so one odd reading is not enough
    return {"state": "look" if look else "ok" if len(old) >= need else "learning", "have": min(len(values), need + 2), "need": need + 2}

  starts = [h["start"] for h in health if h["start"] is not None]
  charging = [h["charging"] for h in health if h["charging"] is not None][-2:]
  cold = [h["tires"] for h in health if h["cold"]]
  latest = next((h["tires"] for h in reversed(health) if h["tires"]), None)
  apart = [h["cells"] for h in health if h["cells"] is not None]

  def lost(x, old):  # one tire against the other three, as they all change with the weather
    def against(v, i): return v[i] - (sum(v) - v[i]) / 3
    return any(against(x, i) < statistics.median(against(v, i) for v in old) - 2.5 for i in range(4))
  return {"v12": judge("v12", starts, lambda x, old: x < statistics.median(old) - .6, len(charging) == 2 and max(charging) < FLAT),
          "tires": judge("tires", cold, lost, latest is not None and min(latest) < 28),
          "cells": judge("cells", apart, lambda x, old: x > statistics.median(old) + 30, len(apart) > 1 and min(apart[-2:]) > 80)}


def digest(route, minutes, rows=None):
  """Everything the index needs to know of one recording. None when it has no usable time."""
  rows = rows_of(minutes) if rows is None else rows
  if not rows:
    return None
  drives, charges, beginning = [], [], True
  model = next((m["model"] for m in minutes if m.get("model") is not None), None)  # None: read before this was kept
  for charging, part in split_charges(rows):
    if charging:
      s = sums(part)
      charges.append({"start": s["start"], "end": s["end"], "from": s["from"], "to": s["to"], "kwh": round(s["regen"], 2), "peak": round(-s["low"]),
                      "at": place(part) or place(rows, True), "seen_to": s["to"], "est": 0, "out": mean(r["out"] for r in part),
                      "curve": [[r["t"], r["soc"], -(r["kw"] or 0), r["volt"], r["bat_lo"], r["bat_hi"]] for r in part[::5]]})
    elif sum(r["v"] or 0 for r in part) > SHORTEST:
      idle = [r["kw"] for r in part if r["gear"] == "p" and r["kw"] is not None and r["kw"] > CHARGE_KW]
      drives.append({"sums": sums(part), "cut": beginning and minutes[0]["n"] > 0, "amp": sum(r["amp"] or 0 for r in part) / 3600,
                     "idle": [sum(idle), len(idle)], "model": model,
                     "temp": mean((r["bat_lo"] + r["bat_hi"]) / 2 for r in part if r["bat_lo"] is not None),
                     "ohms": resistance(part), "speed": steady(part), "rest": at_rest(part), "cells": spread(part),
                     "health": health_of(part, beginning and minutes[0]["n"] == 0 and not needs_raw(minutes[:1]))})
    beginning = False
  return {"version": VERSION, "route": route, "minutes": len(minutes), "start": rows[0]["t"], "end": rows[-1]["t"],
          "soc": [first(rows, "soc"), first(rows, "soc", True)],
          "last": {k: first(rows, k, True) for k in NOW}, "at": place(rows, True), "drives": drives, "charges": charges}


def charged(c):
  """A charge that trip_charge.py followed, as one of the index."""
  return {**{k: v for k, v in c.items() if k != "last"}, "at": c.get("at"), "seen_from": c["from"], "seen_to": c["to"], "est": 0}


def add_followed(charges, followed):
  """Puts those with the charges out of the recordings. The 3X may have recorded the first part of one, as if the car was on."""
  for c in sorted(map(charged, followed), key=lambda c: c["start"]):
    part = next((x for x in charges if -60 <= c["start"] - x["end"] < SAME_CHARGE and (x["to"] is None or c["from"] - x["to"] < 5)), None)
    if part is None:
      charges.append(c)
    else:
      part |= {"end": c["end"], "to": c["to"], "seen_to": c["to"], "kwh": round(part["kwh"] + c["kwh"], 2), "peak": max(part["peak"], c["peak"]),
               "curve": part["curve"] + c["curve"]}


def combine(digests, zone: tzinfo | None = None, birthday=None, followed=()):
  """The index, app.json. The name of a trip is its start in this time zone, None is that of the computer.
  followed: the charges of trip_charge.py."""
  digests = sorted(digests, key=lambda d: d["start"])
  if not digests:
    return None
  charges = [dict(c) for d in digests for c in d["charges"]]
  add_followed(charges, followed)
  for before, after in pairwise(digests):  # charging the 3X did not see: a higher level at the next start
    a, b = before["soc"][1], after["soc"][0]
    here = [c for c in charges if before["end"] - 600 < c["end"] <= after["start"]]
    for c in here:
      c["at"] = c["at"] or before["at"]
    seen = max(here, key=lambda c: c["end"]) if here else None
    one = min(here, key=lambda c: c["start"]) if here else None
    if one is not None and a is not None and one.get("seen_from", 0) >= a + 1 and one["start"] - before["end"] < SAME_STOP:
      one["from"] = a  # it began before the 3X was listening
    if seen is not None and seen["to"] is not None:
      a = seen["to"] if a is None else max(a, seen["to"])
    if a is None or b is None or b < a + 1 or after["start"] - (seen["end"] if seen else before["end"]) > SAME_STOP:
      continue
    if seen is None:
      seen = {"start": before["end"], "end": after["start"], "from": a, "to": a, "kwh": 0, "peak": None,
              "at": before["at"], "seen_to": a, "est": 0, "out": None, "curve": []}
      charges.append(seen)
    seen["to"], seen["next"] = b, after["start"]

  drives = sorted((x | describe(x["sums"]) for d in digests for x in d["drives"]), key=lambda x: x["start"])
  # the battery: how much charge one percent is, from the drives that used a good part of it
  long = [d for d in drives if d["from"] is not None and d["from"] - d["to"] >= 20]
  measured = []
  for d in long:
    drop = d["from"] - d["to"]
    measured.append({"t": d["end"], "from": d["from"], "to": d["to"], "ah": round(100 * d["amp"] / drop, 1),
                     "kwh": round(100 * d["used"] / drop, 1), "temp": d["temp"]})
  amp_hours = sum(d["amp"] for d in long) / sum(d["from"] - d["to"] for d in long) * 100 if long else 100.0
  ohms = [x for d in drives for x in d["ohms"]]
  ohm = statistics.median(x[2] for x in ohms) if ohms else 0.2
  rest, speed, idle, idle_seconds = defaultdict(list), defaultdict(lambda: [0, 0.0, 0.0]), 0.0, 0
  for d in drives:
    for soc, pairs in d["rest"].items():
      rest[int(soc)] += [volt + amp * ohm for volt, amp in pairs]
    for mph, found in d["speed"].items():
      speed[int(mph)] = [x + y for x, y in zip(speed[int(mph)], found, strict=True)]
    idle, idle_seconds = idle + d["idle"][0], idle_seconds + d["idle"][1]
  curve = [[s, round(statistics.median(v), 1)] for s, v in sorted(rest.items()) if len(v) > 20]
  slope, base = line_fit([c[0] for c in curve], [c[1] for c in curve]) if len(curve) > 5 else (1.4, 640)

  def stored(level):  # kWh in the battery at this level
    return amp_hours / 100 * (base * level + slope * level ** 2 / 2) / 1000

  for c in charges:
    c["est"] = round(stored(c["to"]) - stored(c["seen_to"]), 1) if c["to"] is not None and c["seen_to"] is not None else 0
    if (seen_from := c.pop("seen_from", None)) is not None:
      c["est"] = round(c["est"] + stored(seen_from) - stored(c["from"]), 1)
  charges.sort(key=lambda c: c["start"])

  health, before = [], None
  for d in drives:
    h = d["health"]
    parked = d["start"] - before if before is not None else None
    cold = h["tires"] is not None and parked is not None and parked >= COLD_TIRES
    health.append({"t": d["start"], **h, "cells": d["cells"], "cold": cold})
    before = d["end"]

  groups = []
  for d in drives:
    if not groups or d["start"] - groups[-1][-1]["end"] > NEW_TRIP:
      groups.append([])
    groups[-1].append(d)
  trips, shown = [], ("cut", "model", *describe(drives[0]["sums"])) if drives else ()
  for group in groups:
    whole = describe(add([d["sums"] for d in group]))
    name = datetime.fromtimestamp(whole["start"], UTC).astimezone(zone).strftime("%Y-%m-%d-%H%M")
    trips.append({"id": name, **whole, "driving": sum(d["end"] - d["start"] for d in group),
                  "drives": [{k: d[k] for k in shown} for d in group],
                  "charges": [i for i, c in enumerate(charges) if whole["start"] <= c["start"] <= whole["end"] + NEW_TRIP]})

  latest = digests[-1]
  now = dict(latest["last"])
  for keys in (TIRES, *((k,) for k in ("odo", "range", "to_80", "v12", "cell_lo", "cell_hi"))):  # not sent yet in a very short recording
    if now[keys[0]] is None:
      older = next((d["last"] for d in reversed(digests) if d["last"].get(keys[0]) is not None), {})
      now |= {k: older.get(k) for k in keys}
  since = max((c for c in followed if c["end"] > latest["end"]), key=lambda c: c["end"], default=None)
  if since is not None:  # it charged after the last drive
    now |= {"range": None, "to_80": None} | {k: x for k, x in since["last"].items() if k in NOW and x is not None and k != "to_80"}
    for c in charges:
      c["at"] = c["at"] or (latest["at"] if c["start"] >= latest["end"] - 600 else None)
  recent = []
  for d in (d for t in reversed(trips) for d in reversed(t["drives"])):
    recent.append(d)
    if sum(x["miles"] for x in recent) >= RECENT:
      break
  now |= {"t": since["end"] if since else latest["end"], "at": next((d["at"] for d in reversed(digests) if d["at"]), None),
          "kwh": round(stored(now["soc"]), 1) if now["soc"] is not None else None,
          "recent": round(sum(d["miles"] for d in recent) / max(sum(d["used"] for d in recent), .1), 2)}
  patterns = {"speed": [[mph, n, round(miles, 2), round(energy, 3)] for mph, (n, miles, energy) in sorted(speed.items()) if n >= 5],
              "parked_kw": round(idle / idle_seconds, 2) if idle_seconds else None, "parked_minutes": round(idle_seconds / 60)}
  return {"birthday": birthday, "built": round(datetime.now().timestamp()), "now": now, "trips": trips[::-1], "charges": charges, "patterns": patterns,
          "health": health, "watch": watch(health),
          "battery": {"measured": measured, "cells": [[d["end"], d["cells"]] for d in drives if d["cells"] is not None],
                      "ah": round(amp_hours, 1), "full": round(stored(100), 1), "ohms": ohms, "rest": curve}}


def routes_of(trip, digests):
  """The recordings a trip is made of, in order."""
  return [d["route"] for d in sorted(digests, key=lambda d: d["start"]) if d["start"] <= trip["end"] and d["end"] >= trip["start"]]


def page(trip, recordings):
  """The file of one trip: every second of its drives. recordings: the rows of each of its routes, in order."""
  rows, drive_of = [], []
  for i, d in enumerate(trip["drives"]):
    for r in (r for part in recordings for r in part if d["start"] <= r["t"] <= d["end"]):
      rows.append(r)
      drive_of.append(i)
  columns = {k: [r.get(k) for r in rows] for k in PAGE}
  return {k: v for k, v in columns.items() if k not in (*trip_signals.NAMES, "hand") or any(x is not None for x in v)} | {"drive": drive_of}


def raw_page(trip, raw_minutes):
  """The messages of one trip, one set a minute."""
  raw, shown, last = {}, [], None
  for m in raw_minutes:
    if m["clock"]:
      raw |= {round(int(t) + m["clock"]): x for t, x in m["raw"].items()}
  for t in sorted(t for t in raw if trip["start"] <= t <= trip["end"]):
    if last is None or t - last >= RAW_STEP:
      shown.append([t, raw[t]])
      last = t
  return shown


def live(minutes, digests, rows=None):
  """The drive you are on, small enough to send every minute. None before it is a drive."""
  rows = rows_of(minutes) if rows is None else rows
  drive = next((part for charging, part in reversed(split_charges(rows)) if not charging), [])
  if sum(r["v"] or 0 for r in drive) <= SHORTEST:
    return None
  now = {k: first(rows, k, True) for k in NOW}
  for k in NOW:
    if now[k] is None:
      now[k] = next((d["last"][k] for d in sorted(digests, key=lambda d: d["end"], reverse=True) if d["last"].get(k) is not None), None)
  points, last = [], None
  for r in drive:
    if r["lat"] is not None and (last is None or r["t"] - last >= LIVE_STEP):
      points.append([round(r["lat"], 5), round(r["lon"], 5), r["soc"]])
      last = r["t"]
  return {"now": now | {"t": rows[-1]["t"], "at": place(rows, True)}, "drive": describe(sums(drive)), "line": points}
