"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

A backup of your settings for your own site: those that sunnypilot itself marks as worth one, and the switches of PixelPilot.
Keys, and who may get into the 3X, are never in it. Neither is anything about your drives.

trip_upload.py starts this to make one. Putting one back is only done over SSH: with "compare" it reads a backup and tells what
would change, with "apply" it changes that, with the car off. The site has no way to ask for it.
"""
import base64
import binascii
import json
import os
import sys

OPTIONS = "/data/x3_options.json"
# keys, ways in, the phone company, what the car measures by itself, and a list that is downloaded again anyway
NEVER = frozenset(("SecOCKey", "GithubSshKeys", "GithubUsername", "SshEnabled", "AdbEnabled", "EnableCopyparty", "EnableGithubRunner",
                   "BluetoothAllowed", "GsmApn", "LiveDelay", "ModelManager_ModelsCache", "ModelManager_ModelsCache_Chestnut"))
LONGEST = 20_000  # bytes of one setting


def names(params):
  from openpilot.common.params import ParamKeyFlag
  return sorted({k.decode() if isinstance(k, bytes) else k for k in params.all_keys(ParamKeyFlag.BACKUP)} - NEVER)


def options(path=OPTIONS):
  try:
    with open(path) as f:
      found = json.load(f)
    return found if isinstance(found, dict) else None
  except (OSError, ValueError):
    return None


def make(params, path=OPTIONS):
  """Each setting as the bytes that sunnypilot keeps, in base64, so none of them has to be understood here."""
  from openpilot.sunnypilot.sunnylink.utils import get_param_as_byte
  from openpilot.sunnypilot.selfdrive.ui.trip_reader import model_of
  kept = {k: get_param_as_byte(k, params) for k in names(params)}
  return {"kind": "pixelpilot backup", "settings": {k: base64.b64encode(v).decode() for k, v in kept.items() if v is not None and len(v) <= LONGEST},
          "options": options(path), "model": model_of({"ModelManager_ActiveBundle": get_param_as_byte("ModelManager_ActiveBundle", params)})}


def differences(backup, params, path=OPTIONS):
  """[(name, value now, value in the backup)] as bytes. Only what may be in a backup counts, whatever the file says."""
  from openpilot.sunnypilot.sunnylink.utils import get_param_as_byte
  if not isinstance(backup, dict) or backup.get("kind") != "pixelpilot backup" or not isinstance(backup.get("settings"), dict):
    raise ValueError("not a backup")
  found = []
  for k in names(params):
    if k in backup["settings"]:
      try:
        then = base64.b64decode(backup["settings"][k], validate=True)
      except (binascii.Error, TypeError, ValueError):
        continue
      now = get_param_as_byte(k, params)
      if now != then:
        found.append((k, now, then))
  now, then = options(path), backup.get("options")
  if isinstance(then, dict) and now != then:
    found.append(("PixelPilot's own switches", json.dumps(now).encode(), json.dumps(then).encode()))
  return found


def apply(backup, params, path=OPTIONS, parked=None):
  """Gives (changed, refused). It stops when the car goes on."""
  from openpilot.sunnypilot.sunnylink.utils import save_param_from_base64_encoded_string
  parked = parked or (lambda: params.get_bool("IsOffroad"))
  changed, refused = [], []
  for k, _, then in differences(backup, params, path):
    if not parked():
      raise RuntimeError("the car is on")
    try:
      if k in backup["settings"]:
        save_param_from_base64_encoded_string(k, base64.b64encode(then).decode())
      else:
        with open(path + ".tmp", "wb") as f:
          f.write(then)
          f.flush()
          os.fsync(f.fileno())
        os.replace(path + ".tmp", path)
      changed.append(k)
    except Exception:  # a setting this version no longer has, or that is now of another kind
      refused.append(k)
  return changed, refused


def main():
  from openpilot.common.params import Params
  params, what = Params(), sys.argv[1] if len(sys.argv) > 1 else "make"
  if what == "make":
    json.dump(make(params), sys.stdout, sort_keys=True)
  elif what == "compare":
    words = [[k, *(None if v is None else v.decode(errors="replace") for v in pair)] for k, *pair in differences(json.load(sys.stdin), params)]
    json.dump(words, sys.stdout)
  elif what == "apply":
    json.dump(apply(json.load(sys.stdin), params), sys.stdout)


if __name__ == "__main__":
  main()
