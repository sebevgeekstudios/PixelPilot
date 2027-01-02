"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

An update that was downloaded, but cannot be installed yet. The updater forgets that its download is ready each time it
starts, which is after every drive, and only makes it ready again when it may use the network freely. On a metered one it
does not, and the software settings said "up to date" with a new version lying there.
"""
import os
import time

from openpilot.common.swaglog import cloudlog
from openpilot.sunnypilot.selfdrive.ui.update_notes import downloaded_update

LOOK_EVERY = 2.  # seconds
BRANCH = "ref: refs/heads/"


def read_head(folder: str) -> tuple[str, str]:
  """The branch and commit of a git folder, without starting git."""
  git = os.path.join(folder, ".git")
  with open(os.path.join(git, "HEAD"), encoding="utf-8") as f:
    head = f.read().strip()
  if not head.startswith(BRANCH):
    return "", head
  branch = head.removeprefix(BRANCH)
  ref = f"refs/heads/{branch}"
  try:
    with open(os.path.join(git, ref), encoding="utf-8") as f:
      return branch, f.read().strip()
  except FileNotFoundError:  # git tidied up
    with open(os.path.join(git, "packed-refs"), encoding="utf-8") as f:
      for line in f:
        commit, _, name = line.strip().partition(" ")
        if name == ref:
          return branch, commit
  return branch, ""


class UpdateWaiting:
  """Asked for every frame, so it only looks now and then."""
  def __init__(self):
    self._asked: tuple[str, str] | None = None
    self._looked = 0.
    self._waiting = False

  def __call__(self, branch: str, commit: str) -> bool:
    """Is there a download for this branch, other than the commit you have? Ask when the updater says none is ready."""
    now = time.monotonic()
    if self._asked != (branch, commit) or now - self._looked >= LOOK_EVERY:
      self._asked, self._looked = (branch, commit), now
      self._waiting = self._look(branch, commit)
    return self._waiting

  @staticmethod
  def _look(branch: str, commit: str) -> bool:
    if not branch or not commit:
      return False
    try:
      there, downloaded = read_head(downloaded_update())
    except FileNotFoundError:  # nothing was downloaded
      return False
    except Exception:
      cloudlog.exception("update waiting: could not read the download")
      return False
    return there == branch and bool(downloaded) and downloaded != commit


update_waiting = UpdateWaiting()
