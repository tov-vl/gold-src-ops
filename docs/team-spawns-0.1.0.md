# Team Spawns 0.1.0 - 32-slot server

Released on 2026-12-15. The [addon](../samples/amxmodx-team-spawns/README.md)
adds team starts when a supported map loads. A systemd drop-in sets the
server limit to 32. The original four-slot unit, map files, team balancing,
freeze time and player data format remain unchanged.

## Release identity

[Gameplay PR #657](https://github.com/tov-vl/gold-src-ops/pull/657) and
[installer PR #658](https://github.com/tov-vl/gold-src-ops/pull/658) shipped
together. [Installer CI](https://github.com/tov-vl/gold-src-ops/actions/runs/49521895554)
and [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/49524287840)
passed. The signed [candidate](https://github.com/tov-vl/gold-src-ops/releases/tag/team-spawns-v0.1.0-rc.1)
and [stable](https://github.com/tov-vl/gold-src-ops/releases/tag/team-spawns-v0.1.0)
tags point to [dc6e8f7](https://github.com/tov-vl/gold-src-ops/commit/dc6e8f70817ec3d674e0b6790af8fa853d212ea1).
Stable reused both assets without a rebuild or another rollout.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `team-spawns-v0.1.0-rc.1.zip` (4,769 bytes) |
| ZIP SHA-256 | `b59fcb08d7d634867c494f99c282dc0f61ab8262412bfbbde20c13dcd6cabcea` |
| Manifest SHA-256 | `fde109b447a3fc8f4e87b34296e7fb6aa1298362d159e042f74dcafa05bea382` |

GitHub reported release immutability disabled. Verify the signed stable
tag and compare the ZIP digest with its message. The checksum file retains
the original candidate filename. An independent fetch verified both tag
signatures. The downloaded stable ZIP matched the candidate and both CI
packages byte for byte. Checks covered the exact three entries, modes,
plugin and loader hashes, manifest version, 32 slots and five map hashes.
The [installer](../ops/gameserver/team-spawn-install.py) and helpers come
from the tagged source. All nine installation inputs matched the signed
inventory.

## Acceptance and rollback

The isolated rehearsal exercised the transition from 4 to 32 slots and
back to 4, including closed vault integrity. It ran 32 simulated clients
through the rotation. The live R3 rollout used an empty server with
temporary admission control. The original baseline and unit were retained.
The installer ran once. The existing startup checks and the new checksum
condition passed. The first status reply arrived during initialization.
Subsequent local and remote A2S checks confirmed Dust2 and 32 slots within
the 90-second startup budget.

| Operator transition | Original starts per team | Added per team | Final per team |
| --- | ---: | ---: | ---: |
| Inferno | 16 | 5 | 21 |
| Nuke | 10 | 14 | 24 |
| Train | 12 | 9 | 21 |
| Office | 10 | 11 | 21 |
| Dust2 | 20 | 0 | 20 |

All five commands succeeded on the same game process. For map changes,
the plugin marker appeared in the Operator command history. The service
journal captured the initial Dust2 skip. A2S confirmed 32 slots on each
map. No unexpected restart, AMXX error or out-of-memory event was observed.

[Player storage 0.42.0](round-scoring-0.42.0.md) passed independent
acceptance with 28 distinct baseline files, working lookup, unchanged
vault records and timestamps, and no pending operation. The agent kept
running. The original network policy was restored and both external A2S
and the public status showed 32 slots. The [rollback procedure](../samples/amxmodx-team-spawns/README.md#host-preparation-and-rollback)
removes the overlay and restores the previous baseline. Production did
not need rollback.

The live check measured advertised capacity on an empty server.
Performance with 32 simultaneous human clients, team balance and the
[two-player pilot](gameplay-pilot.md) remain unverified.
