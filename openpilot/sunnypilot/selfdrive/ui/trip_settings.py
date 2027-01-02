"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

Shows sunnypilot's settings on your own site, and changes the ones you ask for there. Only if /data/x3_upload.json says so:
"settings" is "view", "looks" (also change what the screen shows) or "driving" (also how it steers and cruises). The site
cannot change that word.

trip_upload.py starts it when there is something to do, with the request, and it prints what the settings are after it. All
that matters is checked here, not on the site: a setting has to be on one of the two lists below, the value has to be one that
sunnypilot offers, sunnypilot's own rules for it have to hold, and the car has to be off. What the settings are called, and
their rules, come from the page that sunnypilot keeps for sunnylink, so new ones show up by themselves, but only to look at.

The driving model is one more setting here, at the level "driving". It has to be on the list that sunnypilot's own model manager
keeps, and this only tells the manager which one, the way the screen of the 3X does. The manager downloads it, checks it, and
switches when it is complete. A download waits for Wi-Fi.
"""
import functools
import json
import os
import sys

SCHEMA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "sunnylink", "settings_ui.json")
PARAMS = "/data/params/d"
STATE = "/data/pixelpilot/settings.json"
LEVELS = ("view", "looks", "driving")
TOO_OLD = 48 * 3600         # seconds. You may have forgotten about it
MOST, LOG = 40, 50          # changes in a request, and changes remembered
MODEL, DEFAULT = "DrivingModel", "default"  # not a setting of sunnypilot's own: Models takes care of it
CAR = ("CarParamsPersistent", "CarParamsSPPersistent", "CarPlatformBundle", "ModelRunnerTypeCache",
       "ModelManager_ActiveBundle", "ModelManager_DownloadRef", "ModelManager_ModelsCache")  # what the rules look at

LOOKS = frozenset((
  "OnroadScreenOffBrightness", "OnroadScreenOffTimer", "InteractivityTimeout", "ScreenSaverEnabled", "ScreenSaverTimeout",
  "BlindSpot", "TorqueBar", "ShowTurnSignals", "RoadNameToggle", "StandstillTimer", "RocketFuel", "ChevronInfo", "DevUIInfo",
  "TrueVEgoUI", "HideVEgoUI", "GreenLightAlert", "LeadDepartAlert", "RainbowMode",
))
DRIVING = frozenset((
  "Mads", "MadsMainCruiseAllowed", "MadsUnifiedEngagementMode", "MadsSteeringMode",
  "BlinkerPauseLateralControl", "BlinkerMinLateralControlSpeed", "BlinkerLateralReengageDelay",
  "EnforceTorqueControl", "LateralJerkTorqueController", "LiveTorqueParamsToggle",
  "AutoLaneChangeTimer", "RoadEdgeLaneChangeEnabled", "AutoLaneChangeBsmDelay",
  "DisengageOnAccelerator", "LongitudinalPersonality", "IntelligentCruiseButtonManagement",
  "CustomAccIncrementsEnabled", "CustomAccShortPressIncrement", "CustomAccLongPressIncrement",
  "SpeedLimitMode", "SpeedLimitPolicy", "SpeedLimitOffsetType", "SpeedLimitValueOffset", "SmartCruiseControlVision", "SmartCruiseControlMap",
  "OpenpilotEnabledToggle", "IsLdwEnabled", "AlwaysOnDM", "IsMetric", "QuietMode",
))
CRUISES = {"type": "any", "conditions": [{"type": "capability", "field": k, "equals": True} for k in ("has_longitudinal_control", "has_icbm")]}
ALSO = {("SpeedLimitMode", 3): [CRUISES]}  # rules that the 3X's own screen has, but the page for sunnylink does not
HIDDEN = ("developer", "software")  # panels that are not even shown


def level_of(settings):
  word = settings.get("settings") if isinstance(settings, dict) else None
  return word if word in LEVELS else None


def signature(folder=PARAMS):
  """Changes when any setting does, also on the 3X itself. Cheap: it reads none of them."""
  try:
    with os.scandir(folder) as entries:
      return hash(tuple(sorted((e.name, e.stat().st_mtime_ns, e.inode()) for e in entries if e.name in watched())))
  except OSError:
    return None


@functools.cache
def watched():
  return frozenset(item["key"] for _, _, item in items_of(schema())) | frozenset(CAR)


def schema(path=SCHEMA):
  with open(path) as f:
    return json.load(f)


def items_of(data):
  """[(panel, section, item)], in the order of the page. An item carries the rules of all that it is in."""
  found = []

  def add(panel, section, items, visible, enabled):
    for item in items:
      whole = {**item, "visibility": visible + (item.get("visibility") or []), "enablement": enabled + (item.get("enablement") or [])}
      found.append((panel, section, whole))
      add(panel, section, item.get("sub_items") or [], whole["visibility"], enabled)
  for panel in sorted(data["panels"], key=lambda p: p.get("order", 99)):
    if panel["id"] in HIDDEN:
      continue
    for section in panel.get("sections") or []:
      visible, enabled = section.get("visibility") or [], section.get("enablement") or []
      add(panel["label"], section.get("title") or "", section.get("items") or [], visible, enabled)
      for sub in section.get("sub_panels") or []:
        condition = [sub["trigger_condition"]] if sub.get("trigger_condition") else []
        add(panel["label"], sub.get("label") or section.get("title") or "", sub["items"], visible, enabled + condition)
  for brand, page in (data.get("vehicle_settings") or {}).items():
    only = [{"type": "capability", "field": "brand", "equals": brand}]
    add("Vehicle", page.get("title") or "", page.get("items") or [], only, [])
  return found


def allows(rules, caps, value, parked=True):
  """Whether all of these rules hold. A rule it does not know does not. value: gives the setting of this name."""
  def one(rule):
    kind = rule.get("type")
    if kind in ("offroad_only", "not_engaged"):
      return parked
    if kind == "capability":
      return caps.get(rule["field"]) == rule["equals"]
    if kind == "param":
      return value(rule["key"]) == rule["equals"]
    if kind == "param_compare":
      x, y = value(rule["key"]), rule["value"]
      return x is not None and {">": x > y, "<": x < y, ">=": x >= y, "<=": x <= y, "==": x == y, "!=": x != y}[rule["op"]]
    if kind == "not":
      return not one(rule["condition"])
    if kind in ("any", "all"):
      return (any if kind == "any" else all)([one(r) for r in rule["conditions"]])
    raise ValueError(kind)
  try:
    return all(one(r) for r in rules or ())
  except (KeyError, TypeError, ValueError):
    return False


def on_wifi():
  from openpilot.common.hardware import HARDWARE
  from openpilot.cereal import log
  kind = HARDWARE.get_network_type()
  return kind == log.DeviceState.NetworkType.wifi and not HARDWARE.get_network_metered(kind)


class Models:
  """The driving model for the 3X's own chip. What is under way is kept in state["model"], also over a restart:
  "waiting" for Wi-Fi, "downloading", or why it did not work out."""
  ACTIVE, REF = "ModelManager_ActiveBundle", "ModelManager_DownloadRef"

  def __init__(self, params, wifi=on_wifi, folder=None):
    from openpilot.sunnypilot.models.fetcher import get_cached_bundles
    from openpilot.sunnypilot.models.model_name import DEFAULT_MODEL
    self.params, self.wifi, self.folder = params, wifi, folder
    bundles = sorted(get_cached_bundles(params, "qcom"), key=lambda b: b.index, reverse=True)
    self.bundles = {b.ref: b for b in bundles if b.ref}
    self.names = {DEFAULT: f"{DEFAULT_MODEL} (Default)"} | {ref: b.displayName for ref, b in self.bundles.items()}

  def now(self):
    from openpilot.sunnypilot.models.helpers import get_selected_bundle
    bundle = get_selected_bundle(self.params)
    if bundle is None:
      return DEFAULT
    self.names.setdefault(bundle.ref, bundle.displayName)
    return bundle.ref

  def item(self, can):
    now = self.now()
    group = lambda ref: next((o.value for o in self.bundles[ref].overrides if o.key == "folder"), "") if ref in self.bundles else ""  # noqa: E731
    return {"key": MODEL, "title": "Driving Model", "panel": "Models", "section": "", "widget": "option", "value": now, "can": can,
            "options": [{"value": ref, "label": name, "group": group(ref)} for ref, name in self.names.items()]}

  def refusal(self, new, was, state):
    now, under_way = self.now(), state.get("model") or {}
    if not isinstance(new, str) or new not in self.names:
      return "value"
    if new == now:
      return None
    if now != was:
      return "changed"
    return "busy" if under_way.get("state") == "downloading" or self.params.get(self.REF) is not None else None

  def pick(self, new, state, now):
    """The model that is already there takes back what is under way."""
    before, under_way = self.now(), state.pop("model", None)
    if new == before:
      if under_way and self.params.get(self.REF) == under_way["ref"]:
        self.params.remove(self.REF)
    elif new == DEFAULT:
      self.params.remove(self.ACTIVE)
      self.log(state, now, before, new)
    else:
      state["model"] = {"ref": new, "from": before, "at": now, "state": "waiting"}

  def log(self, state, now, before, new):
    state["log"] = [*state.get("log", []), {"at": now, "key": MODEL, "from": self.names.get(before, before), "to": self.names.get(new, new)}][-LOG:]

  def go_on(self, state, allowed, is_parked, now):
    """One step further with what is under way."""
    m = state.get("model")
    if not m or m["state"] not in ("waiting", "downloading"):
      return
    asked = self.params.get(self.REF)  # before the active one: the manager sets that first, and then takes this away
    current = self.now()
    if current == m["ref"]:
      self.log(state, now, m["from"], m["ref"])
      del state["model"]
    elif m["state"] == "downloading":
      if asked is None:
        m["state"] = "failed"  # or the car was started, or it was cancelled on the 3X
      elif asked != m["ref"]:
        m["state"] = "changed"
      else:
        m["part"] = self.part(m["ref"])
    elif current != m["from"] or asked is not None:
      m["state"] = "changed"
    elif not allowed:
      m["state"] = "locked"
    elif now - m["at"] > TOO_OLD:
      m["state"] = "old"
    elif m["ref"] not in self.bundles:
      m["state"] = "value"
    elif self.wifi() and is_parked():
      self.params.put(self.REF, m["ref"], block=True)
      m["state"], m["part"] = "downloading", 0

  def part(self, ref):
    """How much of it is there, in percent, from what the manager keeps next to the file."""
    if self.folder is None:
      from openpilot.common.hardware.hw import Paths
      self.folder = Paths.model_root()
    have = total = 0
    for name in {m.artifact.fileName for m in self.bundles[ref].models if m.artifact.fileName} if ref in self.bundles else ():
      try:
        with open(os.path.join(self.folder, name + ".download")) as f:
          d = json.load(f)
        have, total = have + len(d["done"]) * d["piece_size"], total + d["total"]
      except (OSError, ValueError, KeyError, TypeError):
        pass
    return min(99, round(100 * have / total)) if total else 0


class Settings:
  def __init__(self, level, params, capabilities, data=None, models=None):
    self.models = models
    self.level, self.params, self.capabilities = level, params, capabilities
    self.items = {}
    for panel, section, item in items_of(data or schema()):
      key = item["key"]
      if any(k == key for k, _ in ALSO):
        item["options"] = [{**o, "enablement": (o.get("enablement") or []) + ALSO.get((key, o["value"]), [])} for o in item["options"]]
      self.items.setdefault(key, (panel, section, item))

  def value(self, key):
    from openpilot.common.params import ParamKeyType, UnknownKeyName
    try:
      kind = self.params.get_type(key)
      x = self.params.get(key, return_default=True)
    except UnknownKeyName:
      return None
    if kind == ParamKeyType.BOOL or (key in self.items and self.items[key][2]["widget"] == "toggle"):  # some switches are kept as a number
      return bool(x)
    return x if isinstance(x, int | float | str) else None

  def may(self, key):
    """The level that this setting needs, or None when it is only to look at."""
    return "looks" if key in LOOKS else "driving" if key in DRIVING else None

  def refusal(self, key, new, was, parked=True):
    """Why this change is not made, in one word. None when it can be."""
    from openpilot.common.params import ParamKeyType
    need = self.may(key)
    if key not in self.items or need is None or LEVELS.index(self.level) < LEVELS.index(need):
      return "locked"
    item, kind, now = self.items[key][2], self.params.get_type(key), self.value(key)
    if kind == ParamKeyType.BOOL or item["widget"] == "toggle":
      good = item["widget"] == "toggle" and isinstance(new, bool) and kind in (ParamKeyType.BOOL, ParamKeyType.INT)
    elif kind in (ParamKeyType.INT, ParamKeyType.FLOAT) and isinstance(new, int | float) and not isinstance(new, bool):
      options = item.get("options")
      caps = self.capabilities()
      if options:
        good = any(o["value"] == new and not isinstance(o["value"], str) and allows(o.get("enablement"), caps, self.value, parked) for o in options)
      elif all(isinstance(item.get(k), int | float) for k in ("min", "max", "step")):
        steps = (new - item["min"]) / item["step"]
        good = item["min"] <= new <= item["max"] and abs(steps - round(steps)) < 1e-6
      else:
        good = False
      good = good and (kind == ParamKeyType.FLOAT or new == int(new))
    else:
      good = False
    if not good:
      return "value"
    if now == new:
      return None
    if now != was or isinstance(now, bool) != isinstance(was, bool):
      return "changed"  # on the 3X, after you looked
    caps = self.capabilities()
    if not (allows(item["visibility"], caps, self.value, parked) and allows(item["enablement"], caps, self.value, parked)):
      return "rules"
    return None

  def put(self, key, new):
    from openpilot.common.params import ParamKeyType
    kind = self.params.get_type(key)
    self.params.put(key, {ParamKeyType.BOOL: bool, ParamKeyType.INT: int, ParamKeyType.FLOAT: float}[kind](new), block=True)

  def change(self, ask, state, is_parked, now):
    """Makes the changes of a request, once. False when the car was started meanwhile: the rest waits until it is parked again."""
    from openpilot.common.swaglog import cloudlog
    results = []
    old = not isinstance(ask.get("age"), int | float) or not 0 <= ask["age"] <= TOO_OLD
    for c in ask["changes"][:MOST]:
      key, new, was = c.get("key"), c.get("to"), c.get("was")
      if not isinstance(key, str):
        continue
      if not is_parked():
        return False
      if key == MODEL:
        try:
          locked = self.level != "driving" or self.models is None
          reason = "old" if old else "locked" if locked else self.models.refusal(new, was, state)
          if reason is None:
            self.models.pick(new, state, now)
        except Exception:  # its list comes from elsewhere
          cloudlog.exception("trip_settings: model")
          reason = "failed"
        results.append({"key": key, "to": new, "why": reason})
        continue
      before = self.value(key) if key in self.items else None
      reason = "old" if old else self.refusal(key, new, was)
      if reason is None and before != new:
        self.put(key, new)
        state["log"] = [*state.get("log", []), {"at": now, "key": key, "from": before, "to": new}][-LOG:]
      results.append({"key": key, "to": new, "why": reason})
    state["asked"] = ask["at"]
    state["done"] = {"id": ask["id"], "at": now, "results": results}
    return True

  def report(self, state):
    """What the site gets: each setting with its value, its rules and whether it can be changed there."""
    keep = ("key", "title", "description", "widget", "options", "min", "max", "step", "unit", "visibility", "enablement")
    found = []
    for key, (panel, section, item) in self.items.items():
      value = self.value(key)
      if value is None and item["widget"] == "info":
        continue
      need = self.may(key)
      can = need if need and LEVELS.index(self.level) >= LEVELS.index(need) else None
      found.append({"panel": panel, "section": section, "value": value, "can": can, **{k: item[k] for k in keep if item.get(k) not in (None, [])}})
    if self.models is not None:
      at = next((i for i, item in enumerate(found) if item["panel"] == "Models"), len(found))
      found.insert(at, self.models.item("driving" if self.level == "driving" else None))
    return {"level": self.level, "model": state.get("model"), "caps": self.capabilities(), "items": found,
            "done": state.get("done"), "log": state.get("log", [])[::-1]}


def main():
  from openpilot.common.params import Params
  from openpilot.common.swaglog import cloudlog
  from openpilot.sunnypilot.selfdrive.ui.trip_upload import load, parked, save, wall_time
  from openpilot.sunnypilot.sunnylink.capabilities import generate_capabilities
  task = json.load(sys.stdin)
  if task["level"] not in LEVELS:
    return
  params, state = Params(), load(STATE, {}) or {}
  try:
    models = Models(params)
  except Exception:  # sunnypilot may change how it keeps them
    cloudlog.exception("trip_settings: models")
    models = None
  s = Settings(task["level"], params, lambda: generate_capabilities(params), models=models)
  ask = task.get("ask")
  if ask and ask["at"] > state.get("asked", 0):  # each once, and never an older one again: the site can give an outdated copy for a minute
    s.change(ask, state, parked, round(wall_time()))
    save(STATE, state)
  if models is not None and state.get("model"):
    before = json.dumps(state)
    models.go_on(state, task["level"] == "driving", parked, round(wall_time()))
    if json.dumps(state) != before:
      save(STATE, state)
  json.dump(s.report(state), sys.stdout, separators=(",", ":"))


if __name__ == "__main__":
  main()
