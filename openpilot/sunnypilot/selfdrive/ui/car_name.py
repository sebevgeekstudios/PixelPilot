"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

A readable name for the car, from sunnypilot's own list of cars.
"""
import json
import os

from openpilot.common.basedir import BASEDIR

CAR_LIST_JSON = os.path.join(BASEDIR, "openpilot", "sunnypilot", "selfdrive", "car", "car_list.json")


def car_known(CP) -> bool:
  return CP is not None and CP.carFingerprint not in ("", "MOCK") and not CP.notCar


def load_platforms() -> dict[str, dict]:
  try:
    with open(CAR_LIST_JSON) as f:
      return json.load(f)
  except (OSError, ValueError):
    return {}


def car_name(fingerprint: str, brand: str, platforms: dict[str, dict], bundle: dict | None = None) -> str:
  """
  A readable name for a detected platform, such as "Toyota Corolla" for TOYOTA_COROLLA_TSS2.

  platforms is sunnypilot's car_list.json. One platform covers several models, so this picks the
  plainest one of the car's own make. bundle is the CarPlatformBundle param: a car picked by hand
  names itself.
  """
  if bundle and bundle.get("platform") == fingerprint and bundle.get("make") and bundle.get("model"):
    return f"{bundle['make']} {bundle['model']}"

  models = [car for car in platforms.values() if car.get("platform") == fingerprint and car.get("make") and car.get("model")]
  own_make = [car for car in models if car["make"].lower() == brand.lower()]
  models = own_make or models
  if not models:
    return fingerprint.replace("_", " ").title()

  best = min(models, key=lambda car: (len(car["model"]), car["model"]))
  return f"{best['make']} {best['model']}"


def current_car(ui_state) -> str:
  """The car this device is in. Empty when there has not been one."""
  CP = ui_state.CP
  if not car_known(CP):
    return ""
  name = car_name(CP.carFingerprint, CP.brand, load_platforms(), ui_state.params.get("CarPlatformBundle"))
  return name.split(" (")[0]  # one platform covers several trims, so do not guess which of them this is
