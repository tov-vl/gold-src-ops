# First solo visit - Player Storage 0.45.0

Release preparation for PRODUCT-6. The last accepted build is
[0.44.0](player-first-visit-0.44.0.md). Publication and production
acceptance are pending.

## What the first player sees

The player who joins an empty server can receive one private chat hint.
The [addon](../samples/amxmodx-weapon-selection/goldsrcops_weapon_selection.sma)
waits for the weapon menus to close and the round freeze to end. It checks
the current weapon because `/guns` changes the next spawn.

- A ready MP5, AK-47 or M4A1 with at least six rounds in the magazine
  gets the suggestion to fire two short bursts at one spot.
- Otherwise the message suggests exploring the map. This includes a
  pistol in hand, reloading or a weapon that cannot fire yet.

Both [translations](../samples/amxmodx-weapon-selection/goldsrcops-player-menu.txt)
include the invitation address. The 30-second window starts when the first
weapon menu opens. A freeze does not extend it. A second connection,
another menu, death, respawn or disconnect cancels a pending message.
The fourth line of `/help` always includes the address, even after expiry.
Russian uses `goldsrcops.com/play` and English adds `?lang=en`.
All five lines and the five-second cooldown remain in place.

## Isolated evidence

In the PRODUCT-4 and PRODUCT-5 comparison, the first test shot after
the hint succeeded on 10 of 10 fresh-map starts, up from 0 of 10.
On running maps it succeeded on 10 of 10 in both builds. The synthetic
test covered both sides on five maps. The address appeared in `/help`
in all 23 matched scenarios, up from zero.

Seven of eleven Steam OpenGL trials on Dust2 qualified for visual review.
One lacked Steam confirmation, one retained a client menu after server
closure and two stopped at menu recognition. The six ordinary trials
covered Russian and English at 1280x800 and 1920x1200. Each hint fit
on one line clear of the score. It was visible in frames captured
1.680-1.762 seconds after menu exit. These are capture times.
In the seventh trial the menu stayed open for 32.41 seconds. No automatic
invitation appeared. The full address was visible in the five-line
`/help` response when requested 46 seconds after spawn.

These trials used the same executable code before the version bump.
The address is displayed as text. Sending an invitation, understanding
the drill and choosing to stay still need human observation in
[PLAY-1](gameplay-pilot.md).

## Local release checks

The versioned plugin passed 26 Engine Smoke scenarios. The installer
passed 76 tests. Nine additional cases used the assembled 0.45.0 files
and signed 0.44.0 inputs, including rollback after each of six writes.
The tests used synthetic vaults, both native readers, an encrypted local
backup copy and simulated service management.

A separate isolated engine loaded the pair on Dust2, Inferno, Nuke,
Train, Office and back on Dust2. A cold start and rollback preserved
eight values and their timestamps across two vaults. In a separate
capacity check all 32 synthetic clients spawned and moved on every map.

## Release boundary

Use the [paired installer](paired-player-storage-installer.md#prepare-a-refresh-from-0440-to-0450)
for an R3 refresh from signed 0.44.0 with Team Spawns 0.1.1 and stock
Adaptive Rounds 0.1.0. Keep the loader, configuration, nVault module,
process contract 1 and both guards unchanged. Preserve current player
data on rollback. This release adds no bot, new scoring rule, telemetry
or Web change. The separate practice package still targets 0.44.0.
