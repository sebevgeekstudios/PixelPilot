# PixelPilot

**A pixel-art look, drive stats and quieter driving notes for sunnypilot on the comma 3X.**

![The home screen on a spring afternoon](images/home_day.png)

PixelPilot is sunnypilot's `staging` branch with a different interface. It changes only what the screen shows. Steering, braking, driver monitoring and the safety code are sunnypilot's own, unchanged.

> [!IMPORTANT]
> This is an unofficial hobby project. It is not affiliated with or supported by sunnypilot, comma.ai or Hyundai. It is experimental, comes with no warranty, and you are responsible for driving at all times. Please don't take problems with it to the sunnypilot team.

## What you get

### A home screen that matches outside
A greeting, your car, whether it is ready to drive, and your week so far. The scenery changes with the season, and the sky follows the sun where you are. The trees with lights are only there in December.

| Summer night | Fall afternoon |
|:---:|:---:|
| ![Home on a summer night](images/home_night.png) | ![Home on a fall afternoon](images/home_fall.png) |
| **January morning** | **December evening** |
| ![Home on a January morning](images/home_morning.png) | ![Home on a December evening](images/home_evening.png) |

### Boot scenes for the season
Five seasonal scenes:

| Spring · Mar 20 to May 31 | Summer · Jun 1 to Sep 21 |
|:---:|:---:|
| ![Spring](images/boot_spring.png) | ![Summer](images/boot_summer.png) |
| **Fall · Sep 22 to Nov 30** | **December · Dec 1 to 30** |
| ![Fall](images/boot_fall.png) | ![December](images/boot_winter.png) |
| **Winter · Jan 3 to Mar 19** | |
| ![Winter](images/boot_plain_winter.png) | |

And seven for special days:

| Fourth of July · Jul 4 | Halloween · Oct 25 to Nov 1 |
|:---:|:---:|
| ![Fourth of July](images/boot_fourth_of_july.png) | ![Halloween](images/boot_halloween.png) |
| **Thanksgiving · fourth Thursday of November** | **New Year · Dec 31 to Jan 2** |
| ![Thanksgiving](images/boot_thanksgiving.png) | ![New Year](images/boot_new_year.png) |
| **Valentine's Day · Feb 14** | **St. Patrick's Day · Mar 17** |
| ![Valentine's Day](images/boot_valentines_day.png) | ![St. Patrick's Day](images/boot_st_patricks_day.png) |
| **Your birthday · if you add it** | |
| ![Your birthday](images/boot_birthday.png) | |

### Your car's color
Pick one of eight colors in **Settings → PixelPilot**. The car changes on every screen.

![Picking a color for the car](images/car_color.png)

### A screensaver with your car
With sunnypilot's screensaver switched on, your car drives across a black screen and turns around at the edges.

![The screensaver](images/screensaver.png)

### A recap when you park
Your numbers, the shape of your route, today's trip, your week, and how smooth the drive was. Tap to skip ahead. It closes by itself after the last page, or when you start the car.

It also comes up after 30 seconds in park with the car on, with the drive so far. Then you are on the home screen until you leave park, which brings the camera right back. So does a message from sunnypilot. If you switch the car off without driving on, it does not come up again.

| The car pulls over | Your numbers |
|:---:|:---:|
| ![The car comes to a stop](images/recap_sunset.png) | ![Miles, minutes and top speed](images/recap_1b.png) |
| **Your route** | **Your week** |
| ![The route, from start to end, with a scale](images/recap_2.png) | ![The week](images/recap_3.png) |
| **How smooth it was** | **Today's trip, on a day with several stops** |
| ![Smoothness](images/recap_4.png) | ![Each drive of the day and the total](images/recap_trip.png) |

The route page draws the way you went from GPS, with a start, an end and a scale. It is not a street map: it has no street names, and it is turned to fit the screen, so north is not always up.

Tap **Last drive** on the home screen to see it again. The route stays until your next drive or a restart; the numbers stay after a restart too.

### Home until you leave park
With the car on, the home screen stays up until you leave park. Then the camera takes over for the rest of the drive. It also comes up right away when sunnypilot has something to tell you, or when it cannot tell which gear you are in.

To see the camera while you are still in park, tap the round button at the bottom left. sunnypilot itself starts as it always does.

### Milestones
The recap celebrates round numbers: 100, 250, 500 and 1,000 miles and on from there, both for how far you have driven with PixelPilot and for how much of that it steered. It counts kilometers if your device is set to metric.

![A thousand miles with PixelPilot](images/milestone.png)

### Your trips
On a day with at least two stops, or one stop and more than 62 miles (100 km), PixelPilot puts all your drives together: how far, how long, how many stops, and how much of it was steered for you. It is a page in the recap, and it takes the place of your bests on the home screen until the next day. Tap **Today's trip** there to see each drive.

A stop is where you switched the car off. Waiting in park with the car on is not one, but the recap in park counts the drive so far.

![Today's trip: four drives along a road, and what they add up to](images/trip.png)

### Your last five weeks
Tap **This week** on the home screen for a square for every day, brighter the further you drove.

![Five weeks of driving, one square for each day](images/five_weeks.png)

### Alerts that say what is wrong
The home screen says "Update failed" or "Device overheated" instead of only counting alerts. Tap it to read more.

### Small notes while you drive
- **Following gap:** a line behind the car ahead. The gap in seconds appears only when it drops below 1.8 seconds.
- **Why it is slowing down:** "Slowing for curve" or "Slowing for 45 limit", when sunnypilot controls the speed and those sunnypilot features are on.
- **Traffic timer:** how long you have been stuck in stop-and-go highway traffic.

| Close gap | Slowing for a curve |
|:---:|:---:|
| ![A close gap](images/gap_very_close.png) | ![Slowing for a curve](images/note_curve.png) |
| **Traffic timer** | **Comfortable gap** |
| ![Traffic timer](images/note_traffic.png) | ![A comfortable gap](images/gap_comfortable.png) |

These are information, not warnings. They make no sound, and nothing uses them to drive.

### Make it yours
**Settings → PixelPilot** is where you pick the car's color, add your birthday and erase your drive data. It also has a switch for the home screen, boot scene, recap, recap while in park, home until you leave park, following gap, slowdown notes and traffic timer. After an update with something new, a short card tells you what changed. You can open it again from there.

![The PixelPilot settings](images/settings.png)

*Screenshots are made on a computer with sample data, and the route is made up.*

## Will it work for me?

| | |
|---|---|
| **comma 3X** | Yes, this is what it is made for |
| **comma 3, comma four** | Not supported |
| **Car** | Any car that sunnypilot's `staging` supports. The pixel car is always an Ioniq 5, in the color you pick |

## Install

> [!WARNING]
> Uninstalling your current software resets the 3X and erases what is stored on it. Write down your settings and save any drives you want to keep first.

1. Park, and connect the 3X to Wi-Fi.
2. Go to **Settings → Software → Uninstall** and confirm.
3. Go through setup, choose **Custom Software**, and enter:
   ```
   evgs.xyz/pixelpilot
   ```
   If that does not work, enter `sebevgeekstudios/pixelpilot`. Both install the same thing.
4. Put your settings back, and try the screens while parked before you drive.

When a drive starts, the screen says "PixelPilot" where sunnypilot shows an orange "This branch is not tested" message for every unofficial branch. This is still one of those: it is not tested by sunnypilot. All other messages are sunnypilot's own, unchanged.

**To go back to sunnypilot**, uninstall the same way and enter `sunnypilot/staging`.

## Updates

Once a day, a job looks for a new sunnypilot `staging`. It adds these screens, runs the tests, and opens the real interface. Only if all of that passes is the new version published. Otherwise you stay on the last one that worked. [How that works](x3/README.md).

When an update is downloaded but not ready to install, **Settings → Software** says so. Tap **FINISH** to get it ready, also without Wi-Fi, as long as the 3X is online.

## Your data

- Daily totals for five weeks, your all-time distance, your bests, the distance and length of each drive on the last day you drove, and the numbers and speed graph of your last drive are kept in a small file on the device. It has no locations or times of day. Your switches, car color and birthday (month and day, if you add it) are in a second small file. PixelPilot uploads neither, unless you set up your own site.
- **PixelPilot uploads nothing unless you set up your own site or connect your ABRP account.** There is no switch for either on the 3X. Your site needs a private file on the 3X, `/data/x3_upload.json`, with the address of your site and its key. With that file, the 3X reads its own recordings and keeps your trips in `/data/pixelpilot`, **with locations and times**, and sends them to your site after you park, or also while you drive if you turn that on. It also tells your site whether it is on and how much is still to come. While the parked car charges, it reads the battery level, power and temperature that the car sends, keeps each charge there too, and updates your site every minute. The home screen shows that charge, too. A few minutes after you change a setting, it sends your site a backup of the settings that sunnypilot marks for one, and both small files above. Passwords, keys and who may log in to the 3X are never in it, and your site cannot put a backup back. It also tells your site when the 12 volt battery or a tire needs a look, so the site can alert your phone. If you add `"settings"` to that file, it sends your sunnypilot settings too: `"view"` only shows them, `"looks"` also lets your site change what the screen shows, and `"driving"` also most of how it steers and cruises, and the driving model. It only changes settings on a fixed list, with sunnypilot's own rules, and only while the car is off. It only knows the signals of a Hyundai Ioniq 5. The site itself is not part of this project.

  ![The home screen while the car charges](images/home_charging.png)

- **A Better Routeplanner (ABRP)** needs another private file, `/data/x3_abrp.json`, with a `key` and a `token` of your own ABRP account. With that file, the 3X sends ABRP your battery level, power, speed and **live location** every five seconds while you drive. It keeps none of it. ABRP's own terms apply to what it gets. Also only for a Hyundai Ioniq 5.
- **Clear Drive Data** in **Settings → PixelPilot** erases the totals, bests, milestones and last recap. It cannot be undone. It keeps your switches, color and birthday, and it does not touch sunnypilot's own recordings or anything already uploaded.
- The route is held in memory, only to draw it after the drive, and is not saved by PixelPilot, unless you set up your own site.
- `evgs.xyz` is a short link run through short.io. When you install with it, the 3X's setup screen sends its serial number along with the request, as it does for any address. Use the longer address to skip the short link.
- sunnypilot's own logging and uploads work as they always do, and can include your location. Its settings control that.

## Credits

- [sunnypilot](https://github.com/sunnypilot/sunnypilot) and [openpilot](https://github.com/commaai/openpilot) make all of the driving software.
- [tjinp20's sunnypilot fork](https://github.com/tjinp20/sunnypilot/tree/c4-screens) for the comma four is where this began. The drive tracking, route line, following gap, slowdown and traffic timer code comes from there, adapted for the 3X.
- The pixel-art scenes, 3X layouts and update job were made for this project, with help from [Claude](https://claude.com/claude-code).

## License

This project uses software from Haibin Wen and SUNNYPILOT LLC and is licensed under a custom license requiring permission for use.

It is free and open source. Commercial, for-profit or closed source use needs written permission from sunnypilot. See [LICENSE.md](LICENSE.md).
