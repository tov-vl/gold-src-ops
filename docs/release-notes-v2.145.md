# API and Web v2.145.0 - Next game

Planned release. The announcement is optional. No game is scheduled
by installing this version.

## For players

When a host and a guest agree on a game, the play page can show a
30-minute meeting window in Moscow time. The Russian and English pages
show the same time. Anyone can join without registering. The invitation
does not reserve a place or count as a connected player.

An open page updates when the host cancels and hides the announcement
when the window ends. With scripts disabled, reload before joining.
The server panel still shows the latest observed occupancy.

## For operators

Open **Configuration** > **Next game** to review both translations,
check Moscow time and UTC, then confirm publication or cancellation.
Readers can view the saved state. To change the time, cancel first.
If a response is lost, check the saved state before any new submission.

The API requires one additive migration before rollout. See the
[operator guide](next-game.md#operator-workflow) and
[release checklist](next-game.md#release-boundary).
