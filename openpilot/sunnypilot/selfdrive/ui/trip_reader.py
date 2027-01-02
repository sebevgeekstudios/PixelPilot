"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Reads one recorded minute of a drive: one row per second of every known signal of a Hyundai Ioniq 5, and every 10 seconds
the last payload of each message on the car's bus, and the driving model that was in use. It changes nothing. Only used by trip_upload.py.
"""
import json

import zstandard

from openpilot.cereal import log
from openpilot.sunnypilot.selfdrive.ui import trip_signals

RAW_EVERY, RAW_WINDOW = 10, 2.2  # seconds. The slowest messages come every 2 seconds
PIECE = 1 << 18  # bytes to unpack at a time, so it can rest in between

AVERAGED = ("v", "kw", "volt", "amp", "accel", "angle", "ahead")
LATEST = ("soc", "soc_bms", "soc_fine", "bat_lo", "bat_hi", "coolant_1", "coolant_2", "out", "cabin", "odo", "tp1", "tp2", "tp3", "tp4", "lat", "lon", "alt",
          "gear", "steer", "full", "gas", "brake", "blink", "set", "limit", "alert", "hand")
COLS = ("t", *AVERAGED, "kw_max", "kw_min", *LATEST, *trip_signals.NAMES)


def s16(b, i): return int.from_bytes(b[i:i + 2], "little", signed=True)
def u16(b, i): return int.from_bytes(b[i:i + 2], "little")


def model_of(params):
  """The name of the driving model that was picked. Empty: none, so the one sunnypilot comes with."""
  try:
    return str(json.loads(params["ModelManager_ActiveBundle"])["displayName"])[:80]
  except (KeyError, TypeError, ValueError):
    return ""


def minute(path):
  """(the time of day at 0 of its clock, one row per second, the raw messages, {the driving model, and the time by the 3X's own clock})"""
  with open(path, "rb") as f:
    unpacked = zstandard.ZstdDecompressor().stream_reader(f)
    data = b"".join(iter(lambda: unpacked.read(PIECE), b""))
  rows, raw, volts, clock, own, model = {}, {}, None, None, None, ""

  def row(t):
    return rows.setdefault(int(t), {k: [] for k in (*AVERAGED, *trip_signals.MEANS)})

  for m in log.Event.read_multiple_bytes(data):
    w = m.which()
    if w == "can":
      t = m.logMonoTime / 1e9
      tick = int(t // RAW_EVERY + 1) * RAW_EVERY
      keep = raw.setdefault(tick, {}) if tick - t < RAW_WINDOW else None
      for c in m.can:
        if c.src != 1:
          continue
        a = c.address
        if keep is not None:
          keep[a] = bytes(c.dat)
        if a in trip_signals.MORE:
          r = row(t)
          for k, x in trip_signals.decode(a, bytes(c.dat)).items():
            if k in trip_signals.MEANS:
              r[k].append(trip_signals.unwrapped(x, r["kw"][-1]) if k == "wheels" and r["kw"] else x)
            else:
              r[k] = x
        if a == 0x2FA:
          b, r = c.dat, row(t)
          r["amp"].append(s16(b, 8) / 10)
          r["soc"], r["bat_lo"], r["bat_hi"] = b[15] / 2, b[10], b[11]
          if volts:
            r["kw"].append(volts * s16(b, 8) / 10000)
        elif a == 0x3B5:
          b, r = c.dat, row(t)
          volts = trip_signals.pack_volts(b)
          r["volt"].append(volts)
          r["coolant_1"], r["coolant_2"] = b[7], b[8]
        elif a == 0x2B5:
          row(t)["soc_bms"] = c.dat[10] / 2
        elif a == 0x235:
          row(t)["soc_fine"] = round(u16(c.dat, 9) / 512, 2)
        elif a == 0x31A:
          row(t)["out"] = c.dat[8] / 2 - 40
        elif a == 0x1B0:
          row(t)["cabin"] = c.dat[21] / 2 - 40
        elif a == 0x225:
          row(t)["odo"] = round(int.from_bytes(c.dat[9:12], "little") / 10, 1)
        elif a == 0x3A0 and c.dat[8] == 1:
          row(t).update({f"tp{i + 1}": c.dat[4 + i] for i in range(4)})
    elif w == "carState":
      s, r = m.carState, row(m.logMonoTime / 1e9)
      r["v"].append(s.vEgo)
      r["accel"].append(s.aEgo)
      r["angle"].append(s.steeringAngleDeg)
      r["gear"], r["gas"], r["brake"] = str(s.gearShifter)[0], int(s.gasPressed), int(s.brakePressed)
      r["hand"] = max(r.get("hand", 0), int(s.steeringPressed))  # you turn the wheel yourself
      r["blink"] = -1 if s.leftBlinker else 1 if s.rightBlinker else 0
      r["set"] = round(s.cruiseState.speed, 2) if s.cruiseState.enabled else 0
    elif w == "clocks":
      own = m.clocks.wallTimeNanos / 1e9 - m.logMonoTime / 1e9  # the last one: it may have been set meanwhile
    elif w == "initData":
      model = model_of({e.key: bytes(e.value) for e in m.initData.params.entries if e.key == "ModelManager_ActiveBundle"})
    elif w == "selfdriveState":
      r = row(m.logMonoTime / 1e9)
      r["full"], r["alert"] = int(m.selfdriveState.enabled), max(r.get("alert", 0), m.selfdriveState.alertStatus.raw)
    elif w == "selfdriveStateSP":
      mads = m.selfdriveStateSP.mads
      row(m.logMonoTime / 1e9)["steer"] = int(mads.enabled and str(mads.state) != "paused")
    elif w == "longitudinalPlanSP":
      x = m.longitudinalPlanSP.speedLimit.resolver
      row(m.logMonoTime / 1e9)["limit"] = round(x.speedLimit, 2) if x.speedLimitValid else 0
    elif w == "radarState":
      lead = m.radarState.leadOne
      if lead.present:
        row(m.logMonoTime / 1e9)["ahead"].append(lead.dRel)
    elif w == "gpsLocation" and m.gpsLocation.hasFix:
      g, t = m.gpsLocation, m.logMonoTime / 1e9
      row(t).update(lat=round(g.latitude, 6), lon=round(g.longitude, 6), alt=round(g.altitude, 1))
      if g.unixTimestampMillis > 1.6e12:
        clock = g.unixTimestampMillis / 1000 - t
  out = []
  for t, r in sorted(rows.items()):
    kw = r["kw"]
    r = r | {k: round(sum(r[k]) / len(r[k]), 2) if r[k] else None for k in (*AVERAGED, *trip_signals.MEANS)}
    r |= {"t": t, "kw_max": round(max(kw), 1) if kw else None, "kw_min": round(min(kw), 1) if kw else None}
    out.append([r.get(k) for k in COLS])
  return clock, out, {t: {f"{a:x}": b.hex() for a, b in sorted(x.items())} for t, x in raw.items() if len(x) > 50}, {"model": model, "own": own}
