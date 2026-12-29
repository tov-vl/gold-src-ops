# First visit - player storage 0.44.0

Release preparation for [GAME-20](gameplay-product-review-ru.md#game-20)
from [PR #714](https://github.com/tov-vl/gold-src-ops/pull/714).
The public baseline remains [0.43.0](player-interface-0.43.0.md).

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

## Release boundary

Prepare `player-storage-v0.44.0-rc.1` from the reviewed main revision
after full CI. The candidate must use the exact verified CI plugin and
matching dictionary. A local preview cannot be promoted. The R3 scope
is the existing 32-slot game host with stock Adaptive Rounds 0.1.0 and
Team Spawns 0.1.1. Keep process contract 1, the loader, configuration,
native module and existing storage guards. This change excludes the Web
release, Solo Practice, Gameplay Visits and backup scheduling.

Before any rollout verify the signed candidate and its downloaded ZIP,
refresh the host inventory and freeze the rollback inputs. The target
requires an empty-server check before each stop, a closed backup and
independent recovery, and both starts with the expected version, player
lookup, storage, map and round checks. A classified rollback restores
the previous files without reverting valid player progress. An uncertain
write keeps the operation pending for reconciliation.
