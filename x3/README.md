# How PixelPilot stays up to date

This branch keeps `pixelpilot` up to date: sunnypilot's `staging` plus the changes in `x3/3x.patch`.

Once a day `.github/workflows/update-3x.yaml` looks for a new `staging`. If there is one, it applies the patch, runs its
tests and opens the real screens against the source that `staging` was made from. Only if all of that passes does it
replace `pixelpilot`. The version before it stays available as `pixelpilot-previous`.

If a run fails, `pixelpilot` is left as it was. The red step says why; usually the patch needs an update for the new version.

- Run it by hand: Actions, "update my 3X", "Run workflow".
- Change the screens: replace `x3/3x.patch`. The job starts by itself.
- Tell people about it: write `NEWS` in `whats_new.py` anew and make `NUMBER` one higher. The card comes up once on each device.
- Say what an update brings: put a line on top of `NOTES` in `update_notes.py`, with a number one higher. The update prompt and the software settings show it.
- Go back to the official version: install `installer.comma.ai/sunnypilot/staging`.

The patch may only touch the interface. The job refuses it if it touches driving code or anything that needs compiling.
When a drive starts the device shows "PixelPilot" where sunnypilot would say that this branch is not tested. It is not an official sunnypilot branch.

This project uses software from Haibin Wen and SUNNYPILOT LLC and is licensed under a custom license requiring permission for use.
