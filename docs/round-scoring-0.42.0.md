# Round scoring - game addon 0.42.0

## Player behavior

A player could earn credit during the delay after the engine had already
decided the round. The deciding event still counts. A later death ends
the victim's current life but does not advance addon totals, saved ranks,
streaks or rewards. Scoring resumes when the engine clears the verdict.
The native scoreboard, event producer and game settings stay unchanged.

## Release and verification

[0.42.0](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.42.0)
was released on 2026-12-14. [PR #653](https://github.com/tov-vl/gold-src-ops/pull/653)
passed [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/49253319061)
and [full main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/49271085951).
The six verified CI artifacts covered 26 engine scenarios and 47 paired
installer tests. The [engine regression](round-objectives-engine-acceptance.md#scoring-after-a-verdict)
checks a death after defuse and scoring in the next round. Isolated tests
also covered both teams winning by elimination, hostage rescue, saved
stats and streaks.

The signed [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.42.0-rc.1)
and stable tags point to [the same commit](https://github.com/tov-vl/gold-src-ops/commit/49bcb4b2826d2459b4c49a85d4a36b7cbf9155cb).
Promotion reused the accepted files without rebuilding or deploying again.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `player-storage-v0.42.0-rc.1.zip` (25,263,612 bytes) |
| SHA-256 | `7fc2a0310e6e01ce710312f1b3508e6dc0a9b21cdc7a1ee8ec604c595208d6b6` |
| Pair manifest SHA-256 | `a15b8f46ece441e39d0840667dd81ff67246825b6556c8a4c5e48c25c32d3946` |

Independent downloads of the ZIP and checksum matched byte for byte.
All 29 entries passed path, mode and content checks against the manifest,
source, CI outputs and signed predecessor. The filename and embedded
manifest retain the candidate identity and pre-deployment status. GitHub
reported release immutability disabled. Verify the ZIP digest against the
signed stable tag.

## Production acceptance

The [R3 upgrade](paired-player-storage-installer.md#refresh-the-accepted-pair-to-0420)
from [0.41.0](solo-welcome-0.41.0.md) ran on an empty server. It changed
the plugin, installation receipt, backup baseline and persistent marker.
The nVault module, process contract 1, vault format, dictionary, loader,
configuration and both guards stayed unchanged.

Independent restores of two distinct encrypted snapshots matched the SHA-256
of their respective closed archives. Both readers confirmed that keys,
values and timestamps were preserved across the first candidate start.
Both 0.42.0 starts passed. The final check confirmed the loaded module,
all 24 baseline files, server queries and an unchanged event agent.
No pending operation remained and no rollback was needed.

The two intervals from service stop to start totaled 5 min 8 s. The host
showed high I/O pressure during the transition. These timings measure
service state. The [two-player pilot](gameplay-pilot.md) remains open.
