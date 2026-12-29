# AquaBalance emulator report

Android 34, Pixel 6, x86_64. Passed 31 of 33.

| # | Step | Result | Note |
|---|---|---|---|
| 1 | install | OK |  |
| 2 | first launch: consent screen, no permission dialog yet | OK |  |
| 3 | consent: switch to Russian | OK |  |
| 4 | consent: Continue without ticks is blocked | OK |  |
| 5 | consent: tick 3 boxes, notifications on, continue | OK |  |
| 6 | welcome: Start | OK |  |
| 7 | profile step 1: name, weight 80 | OK |  |
| 8 | profile step 2: activity, calculate | OK |  |
| 9 | result: go to tracker | OK |  |
| 10 | home: menu button stays visible when scrolled | FAIL |  |
| 11 | drink 250 and +100 | OK |  |
| 12 | undo last entry | OK |  |
| 13 | large intake warning | OK |  |
| 14 | glass tab: custom size 275 | OK |  |
| 15 | history tab | OK |  |
| 16 | profile tab | OK |  |
| 17 | paywall without Play | OK |  |
| 18 | quick settings tile (free -> paywall) | OK |  |
| 19 | debug PRO switch | OK |  |
| 20 | quick settings tile (PRO -> +glass) | FAIL |  |
| 21 | sheets: notifications + test reminder | OK |  |
| 22 | sheets: special situations (doctor mode warning) | OK |  |
| 23 | sheets: diary and PDF (PRO) | OK |  |
| 24 | pages: awards, weekly, containers, legal | OK |  |
| 25 | reminders scheduled | OK |  |
| 26 | reminder fires (clock jump) | OK |  |
| 27 | restart keeps data | OK |  |
| 28 | Hebrew RTL | OK |  |
| 29 | dark theme | OK |  |
| 30 | large font 1.3 | OK |  |
| 31 | rotation | OK |  |
| 32 | back: tab -> menu -> home -> exit | OK |  |
| 33 | monkey 3000 | OK |  |
