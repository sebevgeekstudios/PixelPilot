"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

What a PixelPilot update brings, for the update prompt and the software settings. sunnypilot shows the top of its changelog
there, which knows nothing of PixelPilot and is about an older version than the one on staging.

The version you have shows the prompt for one you do not have yet. So it reads the NOTES of the update that was downloaded,
out of this very file in there. They are only read, never run. Without them, as on another branch, sunnypilot's notes stay.

To tell about a new version: put it on top of NOTES, with a number one higher.
"""
import ast
import html
import os

from openpilot.common.swaglog import cloudlog

NOTES = (
  (18, ("Drives arrive on your own site again. Since note 13 most minutes were read and then thrown away",
        "Your own site says so when minutes of a drive could not be read")),
  (17, ("The home screen shows a charge: how full, how fast and how long", "Your own site keeps backups of your settings and your totals",
        "Your own site can alert your phone about the 12 volt battery and the tires", "A drive without GPS is no longer left out there",
        "All of this only if you set up a site")),
  (16, ("July 4th gets flags along the road, the Statue of Liberty and fireworks like stars",)),
  (15, ("Your own site follows a charge while the car is parked, also at home",)),
  (14, ("On your own site, being parked for 2 hours starts a new trip. It was 6",)),
  (13, ("Uploading to your own site while you drive takes smaller bites, so it stays out of the way of the driving model",)),
  (12, ("Your own site can also pick the driving model, if you allow it on the 3X",)),
  (11, ("Your own site can show your settings, and change them while the car is off, if you allow it on the 3X",)),
  (10, ("Your own site gets the health of your car: 12 volt battery, tires and cells",)),
  (9, ("Your own site keeps the last range from the dash, not the 0 the car sends as it turns off",)),
  (8, ("Your own site can say if your drives have arrived, if you set one up",)),
  (7, ("Live data for A Better Routeplanner, if you connect your account", "Without it, nothing is sent")),
  (6, ("More from the car for your own site, if you set one up", "Where the energy went, cell voltages, battery heating")),
  (5, ("Your trips on a site of your own, if you set one up", "Without one, nothing is uploaded")),
  (4, ("Your trips: on a day with several stops, all your drives together", "In the recap, and on the home screen until the next day")),
  (3, ("A recap after 30 seconds in park with the car on", "The last page of the recap closes by itself",
       "Settings, Software says when a downloaded update is waiting", "FINISH gets it ready without Wi-Fi")),
  (2, ("The home screen stays up until you leave park", "The boot scene also shows when the car is already on")),
  (1, ("The roof matches the color of your car", "New five-spoke wheels", "Update notes that are about PixelPilot")),
)
HERE = "openpilot/sunnypilot/selfdrive/ui/update_notes.py"
MOST = 8  # lines. More than that nobody reads

Notes = tuple[tuple[int, tuple[str, ...]], ...]


def downloaded_update() -> str:
  """Where the updater puts an update which is ready to be installed. See updated.py."""
  return os.path.join(os.getenv("UPDATER_STAGING_ROOT", "/data/safe_staging"), "finalized")


def read_notes(path: str) -> Notes:
  with open(path, encoding="utf-8") as f:
    tree = ast.parse(f.read())
  for node in tree.body:
    if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "NOTES" for target in node.targets):
      return tuple((int(number), tuple(str(line) for line in lines)) for number, lines in ast.literal_eval(node.value))
  raise ValueError("there are no notes in it")


def _version(description: str) -> str:
  return description.split(" / ", maxsplit=1)[0].strip()


def _page(title: str, version: str, lines: list[str], nothing: str) -> str:
  based = f"<p>Based on sunnypilot {html.escape(version)}</p>" if version else ""
  shown = "".join(f"<li>{html.escape(line)}</li>" for line in lines[:MOST])
  return f"<h1>{title}</h1>{based}" + (f"<ul>{shown}</ul>" if shown else f"<p>{nothing}</p>")


def _about_update(stock: str, description: str, current: str) -> str:
  theirs = read_notes(os.path.join(downloaded_update(), HERE))
  mine = max(number for number, _ in NOTES)
  version = _version(description)
  page = _page("PixelPilot update", version, [line for number, lines in theirs if number > mine for line in lines],
               "Nothing new in PixelPilot itself. This one brings small fixes, or the latest from sunnypilot.")
  # sunnypilot's own notes, once they are about the version this brings
  heading = stock.split("</h1>", maxsplit=1)[0]
  return page + stock if version and version != _version(current) and version in heading else page


class UpdateNotes:
  """Asked for every frame, so it keeps what it said last."""
  def __init__(self):
    self._asked: tuple[str, str, str] | None = None
    self._said = ""

  def about_update(self, stock: str, description: str, current: str) -> str:
    """What the update that is ready brings. The descriptions are the updater's, of the update and of what you have."""
    asked = (stock, description, current)
    if asked != self._asked:
      try:
        self._said = _about_update(*asked)
      except FileNotFoundError:  # not PixelPilot
        self._said = stock
      except Exception:
        cloudlog.exception("update notes: showing sunnypilot's after an error")
        self._said = stock
      self._asked = asked
    return self._said

  @staticmethod
  def about_current(description: str) -> str:
    """What came with the version you have."""
    return _page("PixelPilot", _version(description), list(NOTES[0][1]), "")


update_notes = UpdateNotes()
