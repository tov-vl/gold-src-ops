# First visit - player storage 0.44.0

[Player Storage 0.44.0](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.44.0)
brings [GAME-20](gameplay-product-review-ru.md#game-20) from
[PR #714](https://github.com/tov-vl/gold-src-ops/pull/714) to the public server.

## Player behavior

The first Russian or English message explains that `/guns` changes the
next spawn. A player who joined an empty server can receive one chat
invitation after closing the weapon menus. The English link keeps
`?lang=en`. No additional panel opens. The next one-second update can
show the invitation even with the score HUD disabled.

The 30-second limit starts when the primary menu opens. It expires
without closing the menu. A second connection, another menu, death,
respawn or disconnect cancels a pending invitation. Returning to the
same slot cannot inherit it.

## Isolated verification

The versioned player plugin and both languages passed the 26 Engine Smoke
scenarios with the signed 0.43.0 storage module. The menu fixture checks
the exact first message and invitation in both languages, exit from the
primary menu, the pistol submenu, expiration and cancellation. The earlier
[Steam checks](gameplay-product-review-ru.md#game-20) used the same
gameplay logic before the version change. Human comprehension and the
guest's next action remain open for PLAY-1.

The [paired installer](paired-player-storage-installer.md) passed 67
offline checks, including invalid profile rejection, two starts, rollback
after each of the six file replacements, preservation of new progress and
interrupted writes. The fixture uses synthetic vaults, both native readers
and encrypted readback in a separate local directory. Service management
and remote storage are simulated.

## Release on 2026-12-29

[PR #715](https://github.com/tov-vl/gold-src-ops/pull/715) prepared the addon for
the 32-slot host. [PR checks](https://github.com/tov-vl/gold-src-ops/actions/runs/52568934345)
and [full main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/52571711233)
passed. Both builds passed 26 engine scenarios and 67 installer tests.
In isolation, each downloaded build passed nine further scenarios with
45 verified receipts, including rollback after each of six writes.

The signed [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.44.0-rc.1)
and [stable](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.44.0)
tags point to [the same revision](https://github.com/tov-vl/gold-src-ops/commit/5a90dfc606fffc879b2a986ec20654e2892ac7e3).
The stable release reused the two accepted files without rebuilding or
reinstalling the addon.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `player-storage-v0.44.0-rc.1.zip` (25,268,242 bytes) |
| SHA-256 | `e6d7bd573420158b091f11c175eb3cbccf490d2d013548d70fc28caeb23abc10` |
| Pair manifest SHA-256 | `e9e7f115e3d7a2a9dacbc36c04d28e91eb7160c9046ddde4fc5507bf4d1021a3` |

Independent downloads of the stable ZIP and its checksum matched rc.1
byte for byte. All 29 entries matched the candidate. The release manifest
retains the candidate tag and its pre-deployment status. GitHub reported
release immutability disabled. Verify the digest against the signed tag.

## Production acceptance

The schema 3 R3 upgrade from [0.43.0](player-interface-0.43.0.md)
updated the plugin, dictionary, receipt, Adaptive Rounds checksum table,
backup baseline and activation marker. The loader, configuration, nVault
module, process contract 1 and both storage guards stayed unchanged.

The server was empty before both stops. Independent restores of the
encrypted snapshots taken before and after the upgrade matched the
SHA-256 of their respective closed archives. Both native readers agreed
on player values and timestamps. Both starts on Dust2 passed with
[Team Spawns 0.1.1](team-spawns-0.1.1.md) and stock
[Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md).

All 37 host checks passed again after acceptance. Verification covered
32 distinct baseline paths, eight Adaptive Rounds entries, player lookup,
11 live settings and startup signals for the HUD, rules, help and profile.
A2S and the public site agreed on 32 free slots and zero bots.
The event agent stayed running. No pending operation or AMXX error
remained. No rollback was needed.

The production check used no game client. PLAY-1 still needs two people.
The Web release, Gameplay Visits and backup schedules were outside this
upgrade. The [Solo Practice rc.3 pair](solo-practice-installer.md#bot-68-local-0430-pair)
targets 0.43.0. It needs a compatible build and fresh checks before any
installation on 0.44.0.
