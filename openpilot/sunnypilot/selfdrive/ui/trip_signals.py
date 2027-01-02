"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

What else a Hyundai Ioniq 5 says on its bus: found by comparing its messages with drives, not in any manual. Needs nothing but
Python itself. trip_reader.py uses it for every message, and trip_maker.py for older recordings, which have the messages of
every tenth second only.

Unproven, though each fits what the car did: left, to_80, to_full, humid, loop, ac, map_limit, and which part each heat_ belongs to.
"""


def s16(b, i): return int.from_bytes(b[i:i + 2], "little", signed=True)
def u16(b, i): return int.from_bytes(b[i:i + 2], "little")


def pack_volts(b):  # of message 3B5. The bits above it say something else, while the car charges from an outlet
  return u16(b, 16) & 0x3FF


def _cells(b):  # volts of the lowest and highest cell, and of the 12 volt system
  return {"cell_lo": b[6] / 50, "cell_hi": b[7] / 50, "v12": b[14] / 10} if b[6] > 100 and b[14] > 80 else {}


def _drive(b):  # kW to the wheels, below zero when they give it back. All zeros while the car starts
  return {"wheels": s16(b, 20) / 256, "heat_1": b[19] - 40, "heat_2": b[23] - 40} if b[19] else {}


def _motor(b):
  return {"rpm": s16(b, 3), "heat_3": b[13] - 40, "heat_4": b[12] - 40} if b[13] else {}


def _range(b):  # miles, as on the dash. The car says 0 while it starts and as it turns off
  miles = u16(b, 3) >> 4
  return {"range": miles} if miles else {}


MORE = {
  0x2FA: _cells,
  0x250: _drive,
  0x10A: _motor,
  0x255: lambda b: {"heat_dc": b[12] - 100} if b[10] else {},
  0x25A: lambda b: {"left": round(u16(b, 12) * 0.00212, 2), "spent": u16(b, 30) / 10},  # kWh: left in the battery, and used since the start
  0x315: _range,
  0x330: lambda b: {"to_full": u16(b, 8) // 60, "to_80": u16(b, 10) // 60},  # minutes at a fast charger
  0x360: lambda b: {"loop": b[28], "ac": b[14]},  # degrees of what warms the battery, and how hard the compressor works
  0x31A: lambda b: {"humid": b[14] / 2},
  0x035: lambda b: {"pedal": round(b[5] / 2.55)},
  0x060: lambda b: {"press": u16(b, 16) & 0x3FF},
  0x1FA: lambda b: {"sign": b[14] if b[14] < 250 else 0},  # mph, by the car's own camera
  0x4A3: lambda b: {"map_limit": b[1] if b[1] < 250 else 0},
}
MEANS = ("wheels", "pedal")  # change too fast for the last one of a second
NAMES = ("wheels", "pedal", "cell_lo", "cell_hi", "v12", "rpm", "heat_1", "heat_2", "heat_3", "heat_4", "heat_dc", "left", "spent", "range",
         "to_full", "to_80", "loop", "ac", "humid", "press", "sign", "map_limit")


def decode(address, data):
  """{name: value} of one message. Nothing for messages it does not know, or that are too short."""
  try:
    return MORE[address](data) if address in MORE else {}
  except IndexError:
    return {}


def unwrapped(wheels, power):
  """The message only goes to 128 kW and then starts again at the other end. The power of the battery, in kW, tells which it is."""
  return wheels + 256 * round((power - wheels) / 256)


def moment(messages):
  """All of it out of one set of messages, {"2fa": "00ff..."}, with what is left of the power for everything but driving."""
  found, payload = {}, {int(a, 16): bytes.fromhex(x) for a, x in messages.items()}
  for address, data in payload.items():
    found |= decode(address, data)
  battery, volts = payload.get(0x2FA, b""), payload.get(0x3B5, b"")
  if "wheels" in found and len(battery) > 9 and len(volts) > 17 and pack_volts(volts) > 550:
    power = pack_volts(volts) * s16(battery, 8) / 10000
    found["other"] = power - unwrapped(found["wheels"], power)
  return found
