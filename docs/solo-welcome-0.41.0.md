# Solo welcome - game addon 0.41.0

## Player experience

The first living player on an empty server gets one extra private chat line
with the existing welcome. It suggests exploring the map or inviting a friend
via [the join page](https://goldsrcops.com/play). The player language setting
selects Russian or English. No invitation is sent automatically.

The server checks for a single client both on entry and when the welcome
runs. Pending connections, spectators and bots count as other clients.
An active menu suppresses the extra line. A normal respawn does not repeat
it. Reconnecting or reloading the map can start a new welcome cycle.
The usual menu, rank, loadout and storage behavior is unchanged.

## Acceptance and release boundary

Engine Smoke requires `PLAYER_SOLO_WELCOME_SMOKE` in the player menu case.
It covers both translations, private delivery, respawn, an open menu, a
second client connecting during the delay and a spectator leaving before
the welcome. Synthetic clients cannot establish visual readability or
whether a visitor stays.

## Stable release on 2026-12-13

[First-player hint #647](https://github.com/tov-vl/gold-src-ops/pull/647) and
[paired upgrade #648](https://github.com/tov-vl/gold-src-ops/pull/648) shipped
from [dbad1dc](https://github.com/tov-vl/gold-src-ops/commit/dbad1dce199043dcb80eb86bc32407d64fcbac99)
after the [telemetry test fix #649](https://github.com/tov-vl/gold-src-ops/pull/649).
[Full main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/49045376452)
passed. The 26 engine scenarios included two private hints across the two
languages with no solo welcome failures.

[Stable 0.41.0](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.41.0)
promotes [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.41.0-rc.1)
without rebuilding or redeploying. Both signed annotated tags point to the
same commit and bind the same archive.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `player-storage-v0.41.0-rc.1.zip` (25,263,217 bytes) |
| SHA-256 | `8892d40148b00f83ee1aa17bf2112868e8defb38f3b63b4d70f11247b99dfedb` |
| Pair manifest SHA-256 | `224a2ac196222fc8096833382b0c828cdfc3067cef11e88527f2d173448798b8` |

Independent downloads of the ZIP and checksum matched byte for byte.
Verification covered all 29 entries, their paths and modes, the manifest,
the accepted CI outputs and the source revision. The filename and embedded
manifest retain the candidate identity and pre-deployment status. Verify
the download against the signed tag. GitHub reported release immutability
disabled.

## Production acceptance

The [schema-3 paired upgrade](paired-player-storage-installer.md#refresh-the-accepted-pair-to-0410)
retained the [0.40.0](player-storage-0.40.0-release.md) nVault binary, loader,
configuration, vault format and process contract 1. The isolated rehearsal
covered installation and rollback. The live transition updated the plugin,
dictionary, installed receipt, persistent marker and
[backup baseline](game-player-data-schedule.md) on an empty server.

The first attempt stopped before replacing any files. Preparing temporary
copies for the two native readers exceeded the 12-second budget. The remote
archive and independent restore had already succeeded. Reconciliation
matched the original request, receipt, restored archive and closed player
files. The continuation used private memory-backed scratch space for the
readers and kept the original time limit, durable journal and failure record.
It reused the verified restore without repeating the first backup. No rollback
was needed. The service spent about 2 h 32 min stopped across both intervals.

Both 0.41.0 starts passed. Independent restores of the two distinct snapshots
matched their respective archive hashes. Both readers confirmed unchanged
player data across the upgrade. All 26 baseline rows matched. The independent
runtime check verified 24 distinct baseline files, the local server query and
player lookup. It found no pending operation or AMXX error. The game event
agent retained its process. No live player joined for this acceptance.
