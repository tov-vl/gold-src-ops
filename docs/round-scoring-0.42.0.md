# Round scoring - game addon 0.42.0

## Player behavior

A player could earn credit during the delay after the engine had already
decided the round. The deciding event still counts. A later death ends
the victim's current life but does not advance addon totals, saved ranks,
streaks or rewards. Scoring resumes when the engine clears the verdict.
The native scoreboard, event producer and game settings stay unchanged.

## Verification

The [engine regression](round-objectives-engine-acceptance.md#scoring-after-a-verdict)
checks a death after defuse and the next round. Isolated checks also cover
both teams winning by elimination and a hostage rescue. The local 0.42.0
build passed the three objective cases, map stats, persistent stats and
saved streak checks. Synthetic players cannot confirm the human pilot.

## Release gates

1. Require full PR and main CI. Download the main fixtures and engine
   evidence, verify their digests, source identities and objective results.
2. Assemble the [paired refresh](paired-player-storage-installer.md#refresh-the-accepted-pair-to-0420)
   from the verified 0.41.0 package. Check that the plugin is the only
   changed payload. Bind the ZIP and manifest digests to the signed
   `player-storage-v0.42.0-rc.1` tag and independently verify the download.
3. Before an R3 installation, check the exact host profile and empty server.
   Freeze the rollback inputs. Require verified backup and independent
   recovery, both candidate starts, unchanged storage and healthy runtime.
   Preserve player progress on rollback. Reconcile any uncertain operation.
4. Promote the accepted bytes unchanged to `player-storage-v0.42.0`.
   Record the independent stable download check and production result here.

Publication and production acceptance are pending.
