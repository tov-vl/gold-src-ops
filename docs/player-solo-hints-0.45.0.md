# First solo visit - Player Storage 0.45.0

[Player Storage 0.45.0](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.45.0) shipped on
2026-12-31. The first player can try a short exercise while waiting
and find the invitation address again in `/help`.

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

## Release on 2026-12-31

[PR #726](https://github.com/tov-vl/gold-src-ops/pull/726) passed its
[checks](https://github.com/tov-vl/gold-src-ops/actions/runs/52946762552)
and [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/52948699429).
GitHub verified the signatures on [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.45.0-rc.1)
and [stable](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.45.0).
Both tags point to [the same commit](https://github.com/tov-vl/gold-src-ops/commit/4d9726eeac2f77bb8a36e2ec2ad56e0671581a77).
Promotion reused the accepted ZIP and checksum without rebuilding the
package or restarting the server.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `player-storage-v0.45.0-rc.1.zip` (25,269,401 bytes) |
| ZIP SHA-256 | `58e799ef827a9e48d69564dd3bc723f71acbf1acc0a1643c734ecfeaa9e946a3` |
| Pair manifest SHA-256 | `64c819d7e264bb7ffc69a207bec884acbb78c1b1100b7a7ad0fe91e81ece9395` |

An independent download from stable matched both candidate files byte
for byte. The ZIP contained exactly the release manifest and 28 payload
files. All sizes and SHA-256 values matched. The embedded manifest still
identifies rc.1 and records `productionAcceptance` as `pending` because
it predates deployment. GitHub reported release immutability disabled.
Use the signed stable tag to verify the ZIP digest.

## Production acceptance

The first candidate download stopped early. A fresh download in a
separate directory matched the signed digest and the approved build
before deployment began. The [paired installer](paired-player-storage-installer.md#prepare-a-refresh-from-0440-to-0450)
applied the schema 3 plan in one R3 operation. It replaced the plugin,
dictionary, receipt, Adaptive Rounds checksum table, backup baseline and
activation marker. The loader, configuration, nVault module, process
contract 1 and both storage guards stayed unchanged. The rollback plan
specified [0.44.0](player-first-visit-0.44.0.md) with current player data.

The server was empty at both stops. Independent restores of the encrypted
snapshots taken before and after the upgrade matched the bytes and SHA-256
of each corresponding archive. Both native readers confirmed that the
player keys, values and timestamps were identical across the two phases.
Both starts on Dust2 passed with [Team Spawns 0.1.1](team-spawns-0.1.1.md)
and stock [Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md).

All 37 host checks passed again before promotion. They covered 32 distinct
baseline paths, eight Adaptive Rounds entries, 11 live settings and startup
signals for the HUD, rules, help and profile. A2S and the public API agreed
on 32 free slots and zero bots. The event agent kept running. No operation
remained pending and no AMXX error or rollback was recorded.

Production acceptance used no game client. The release left scoring,
telemetry, Web and backup schedules unchanged. [Solo Practice](solo-practice-installer.md)
remains off. Its previous builds target earlier player addons.
