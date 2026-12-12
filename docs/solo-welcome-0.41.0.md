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

Publication and rollout are pending. Freeze the compiled addon from the
accepted main CI run with its matching dictionary. Retain the accepted
[0.40.0 pair](player-storage-0.40.0-release.md) for rollback. Keep the
nVault module, loader, configuration and vault format unchanged.

The [original installer](paired-player-storage-installer.md) handles the
stock-to-paired transition. It cannot install this update. Before rollout,
rehearse a paired-to-paired R3 transition and rollback on an isolated host.
Bind both changed files, the installed receipt, persistent marker and
[backup baseline](game-player-data-schedule.md) to their old and new hashes.
Require an empty server immediately before stop, verified backup and
independent startup, runtime and backup checks in both directions.
A standalone addon ZIP is insufficient for production.
