# Next game on /play

The [release candidate](#release-boundary) supports a hosted evening after
[PLAY-2](backlog.md#after-the-pilot). A host and a guest agree on a time in
their usual chat. A visitor can join the same public server without signing
up. The time is an invitation. Only the server query supplies occupancy.
The announcement reserves no places and triggers no game command.

## Operator workflow

1. Open **Servers**, select the server and follow **Configuration** >
   **Next game**. Readers can inspect the saved state. An operator can
   schedule a game for the enabled public join target while monitoring
   continues. A missing API response blocks editing.
2. Enter the date and time in Moscow (UTC+3) as a whole minute in the
   future, up to seven days ahead. Select **Review announcement**.
   Check the date, both time zones and both languages. The preview
   illustrates a server with free places. This step makes no public change.
3. Confirm only after the host and a guest agree and an open game is
   approved. Choose **Publish**. Look for **Saved announcement verified**.
   Send the date, time, time zone and localized play URL together in the
   agreed channel. The [shared URL](invitation-journey-ru.md#product-19)
   opens the current guide. It carries no date or reservation. There is
   no automated message, new tracking parameter or participant record.
4. To withdraw a future or current invitation, choose **Review cancellation**,
   confirm removal and use **Cancel announcement**. Check **Cancellation
   verified** and tell the group in the original chat. To move a game,
   cancel first, agree on the new time, then schedule again. Cancellation
   remains possible for an inactive server with a current entry.

A review lasts up to ten minutes, ending sooner at the start for publication
or at the end for cancellation. A consumed or expired review cannot be used
again. Web keeps pending reviews and reconciliation details in bounded
process memory. A restart can discard this context.

**If the response is lost**, read the saved state. **Check saved state**
issues a GET only. Web confirms this particular change when the next
revision, last operation ID and stored time (or null) all match. An unchanged
revision leaves the outcome unknown. A different change or lost review
context cannot prove who saved the time. Reconcile with the operator before
any new submission. Never infer failure from an empty public page.

## What players see

| Situation | Behavior on `/play` and `/play?lang=en` |
| --- | --- |
| No valid time | The normal page, with no empty card. |
| Before the start | Localized date and 30-minute range in Moscow time. The invitation requires a fresh online observation with at least two free places. |
| During the window | The heading changes to "Scheduled session" or "Время встречи". The actual population stays separate. |
| Fewer than two free places or uncertain status | The time stays visible with a reminder to check the server. Ordinary link sharing remains available with one free place. |
| Cancellation, missing schedule or unsuccessful refresh | Remove the announcement on receipt. The existing connection controls follow their own status rules. |
| At start plus 30 minutes | Hide locally on the next active tick. A fresh server render also excludes the expired time. |

The window includes the start and excludes the end. Web shows both dates
when the range crosses midnight. The page uses server UTC plus elapsed
monotonic time, regardless of the device clock or time zone. Counting from
request start can move the displayed transition earlier by transit time.

The [existing refresh](../src/GoldSrcOps.Web/wwwroot/public-status.js) uses
the same-language Web page. There is no browser request to the API. The
15-second public API cache and 60-second refresh can delay publication or
withdrawal by about 75 seconds plus delivery time in an active tab. The
request timeout is eight seconds. Discard the displayed time on failure,
when hidden, or after 70 seconds without a fresh snapshot. Recheck on
return, subject to the existing five-second limit. Without JavaScript a
static page shows the time at render and asks the player to reload.

## Data boundary

- [Protected API](../src/GoldSrcOps.Api/Endpoints/NextGameEndpoints.cs)
  exposes GET and POST at `/api/servers/{id}/next-game`. Reader policy
  permits GET. Operator policy is required for a confirmed `publish` or
  `cancel`. Private responses use `no-store`. The [Web forms](../src/GoldSrcOps.Web/Endpoints/NextGameEndpoints.cs)
  require an operator subject, antiforgery and a single-use review bound
  to that subject, server, revision, operation and time.
- The [public join response](../src/GoldSrcOps.Contracts/Monitoring/PublicServerJoinResponse.cs)
  adds only `nextGameStartsAtUtc`, omitted when unavailable. The extra
  indexed lookup has a 250 ms cancellation budget. Parent cancellation
  propagates. No IDs, operator text, participants or proofs of attendance
  enter the public response.
- [Storage](../src/GoldSrcOps.Infrastructure/Persistence/EfNextGameRepository.cs)
  keeps one row per inventory server. Public reads do not write. The
  first insert competes on the primary key. Subsequent edits compare an
  independent revision. A stale edit returns 409. Cancellation clears the
  time and retains the new revision. Expiry is derived from the time and
  requires no worker, cleanup or extra write.

## Release boundary

[API and Web v2.145.0](release-notes-v2.145.md) is planned as an
[R2 release](deployment.md#risk-based-release-gates) because it adds
a table and an operator write. [PR #729](https://github.com/tov-vl/gold-src-ops/pull/729)
passed [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/53143816519).
On January 1, the [signed tag](https://github.com/tov-vl/gold-src-ops/tree/v2.145.0-rc.1)
passed [candidate CI](https://github.com/tov-vl/gold-src-ops/actions/runs/53145939716).
Independent GHCR reads verified the image manifests and layers. PRODUCT-17
checked the target read-only and rehearsed recovery, migration and compatibility
with the previous API on synthetic data. Target rollout, acceptance and
stable promotion remain pending. A release does not schedule a game.

The candidate predates [JOIN-8](invitation-journey-ru.md#join-8) and
[JOIN-9](invitation-journey-ru.md#join-9). The [mobile sharing trial](invitation-journey-ru.md#join-10)
and [meeting shortcut](invitation-journey-ru.md#product-20) were tested
together locally. Delivering these Web changes requires a new
build with its own checks. Keep the published images unchanged.

1. Preserve the final [JOIN-5 interval](v2.144-player-pages.md#join-5-measurement-boundary)
   before restarting Web. Obtain R2 approval, repeat preflight and recheck
   both candidate images by digest using the [release process](release-process.md).
   Leave AlertReceiver and the game host unchanged.
2. Before rollout, match the running images to the rollback records for
   [API v2.138.0](v2.138-public-counts.md) and
   [Web v2.144.0](v2.144-player-pages.md#stable-publication). Stop on
   drift. Require a fresh backup and an isolated restore and migration
   rehearsal. Check that the previous API still reads the migrated data.
3. Run [one migration job](deployment.md#apply-migrations) from the
   candidate API image. Ordinary startup does not migrate. Update API,
   verify readiness and compatibility with the earlier Web, then update
   Web. Keep existing worker counts, AlertReceiver and the game host.
4. Verify health, the public pages without a scheduled time, anonymous
   denial, Reader access without edit controls and the Operator review
   path. Do not publish a test game to the public site. Stop and
   reconcile discrepancies before any stable promotion.

The [additive migration](../src/GoldSrcOps.Infrastructure/Persistence/Migrations/20270101115317_AddServerNextGames.cs)
creates an empty table with its own primary key and a restrictive foreign
key. No inventory rewrite or backfill is required. Adding the foreign key
can wait on concurrent inventory writes. Bound lock waits for the migration
job, inspect its outcome before retrying and keep applications on the old
version if it did not commit. The foreign key prevents deleting a referenced
server, including one with a cancelled or expired entry.

Older readers ignore the new optional property. The new Web treats an
older API with no management endpoint as unavailable and hides the public
block when the time is absent. Wait for all instances to update before
scheduling. Verify the empty public view and private permissions without
creating a public test event.

Before an application rollback, reconcile any uncertain write, cancel an
active invitation when possible and notify its recipients. Return Web
and API to the earlier versions, keeping the additive table. A database
downgrade would discard the revision and the time. After a restore or
an emergency rollback, recheck any unexpired row before restoring
public visibility. Keep an invalid announcement hidden until cancelled.

## Local verification

Run the two test projects in sequence with the filter
`FullyQualifiedName~NextGame`. PostgreSQL tests use disposable databases.
Set `GOLDSRCOPS_RUN_BROWSER_TESTS=true` for the Web run with the pinned
Chromium installed. The browser cases exercise real page markup and the
refresh script with controlled snapshots and clocks. They cover separate
conditions from the elapsed-time check on the isolated stack.

An isolated run on 2027-01-01 exercised the Web forms, API and a
disposable PostgreSQL 16 database with a synthetic operator and server.
The initial publication and cancellation both matched the saved state.
Two open Chromium tabs (Russian and English) removed the cancelled time
after 59.85 seconds. The replacement appeared after about 59.57 seconds.
With real clocks, the titles changed at the start. At the end of the
30-minute window the Russian page hid the card 868 ms after expiry
and the English page after 118 ms. Neither page needed a reload.

A separate final-build check used a near-expiry fixture after the normal
publication and cancellation flow. Both pages hid it about 0.85 seconds
after the end. The operator could schedule another game. Expiry produced
no write, command or server configuration change. The four screens fit
ten viewport widths from 320 to 1440 pixels. Static HTML in both languages
included the reload instruction when JavaScript was disabled.

The migration also ran against an existing inventory under contention.
A 500 ms lock timeout returned SQLSTATE `55P03` with no partial table or
migration history. With the writer released, migration and a second
no-op application succeeded. These are local observations only. They
do not establish live sign-in, actual turnout or a production latency
guarantee.
