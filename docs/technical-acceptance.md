# Technical acceptance records

These dated results support the [roadmap](roadmap.md). Each measurement applies
to the recorded revision, fixture or observation window. For current operations
use [warning triage](game-host-warning-triage.md) and the
[external timer checks](v2.117-archive-reliability.md#first-checks-for-the-external-timer).

[CI](#ci-timing-after-prs-633-635) | [Client Lab](#client-lab-evidence-and-updater-recovery) |
[Archive](#accepted-archive-trigger-and-seven-day-assessment) |
[Telemetry](#native-telemetry-and-player-interaction) | [Recovery](#backup-rehearsals)

## CI Timing After PRs #633-#635

[PR #633](https://github.com/tov-vl/gold-src-ops/pull/633) split the positive
Engine Smoke scenarios across two parallel jobs. The previous gameplay step
took 381 s. After the split, the positive scenario steps took 201 s
(round-timeout) and 209 s (remaining scenarios). The full CI run finished
9m 58s sooner in this comparison. The workflow added three jobs, so the two
runs have different job sets.

[PR #634](https://github.com/tov-vl/gold-src-ops/pull/634) ran the paired
addon/nVault rehearsal in two CI workers. [PR #635](https://github.com/tov-vl/gold-src-ops/pull/635)
ran the blocked-objective control alongside the other Engine Smoke failure
checks. Independent checks of downloaded artifacts confirmed 38 rehearsal
scenarios and 105 receipts after #634, and all six expected failures and
container cleanup after #635.

| Successful push to `main` (attempt 1) | Paired addon/nVault step | Engine Smoke failure checks | Container and engine job | Required Container Smoke | Full CI |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Before #633 (`07b47e0`)](https://github.com/tov-vl/gold-src-ops/actions/runs/48760094062) | 121 s | 141 s | 19m 28s | 21m 06s | 21m 09s |
| [After #633 (`82bfe7c`)](https://github.com/tov-vl/gold-src-ops/actions/runs/48766289846) | 100 s | 121 s | 9m 39s | 11m 08s | 11m 11s |
| [After #634 (`29cd1cf`)](https://github.com/tov-vl/gold-src-ops/actions/runs/48796886576) | 58 s | 123 s | 9m 37s | 11m 15s | 11m 23s |
| [After #635 (`cbaf913`)](https://github.com/tov-vl/gold-src-ops/actions/runs/48802535029) | 88 s | 100 s | 10m 51s | 12m 21s | 12m 25s |

Required Container Smoke is measured from the start of Change Scope until
the required check finishes. Full CI runs from the workflow start until the
last executed job finishes. The three post-merge runs executed the same 12
jobs. The paired step was 42 s faster after #634, and the failure checks were
23 s faster after #635. Total CI rose by 12 s and 62 s in those respective
comparisons. The results describe individual runs.

The [#637 run](https://github.com/tov-vl/gold-src-ops/actions/runs/48829537857)
took 12m 18s. After the Node.js 24 action updates, three full first attempts
on `main` ran the same 12 jobs. The workflow through Browser Smoke and
Container Smoke was unchanged. Exclude release tags and documentation runs.

| Push | Full CI | Required Container Smoke | Browser finish from workflow start | Gap | API step |
| --- | ---: | ---: | ---: | ---: | ---: |
| [#638](https://github.com/tov-vl/gold-src-ops/actions/runs/48849182811) | 10m 24s | 10m 20s | 10m 00s | 24 s | 129 s |
| [#641](https://github.com/tov-vl/gold-src-ops/actions/runs/48984240185) | 12m 34s | 12m 31s | 11m 49s | 45 s | 157 s |
| [#643](https://github.com/tov-vl/gold-src-ops/actions/runs/48996342904) | 11m 35s | 11m 31s | 10m 16s | 79 s | 148 s |

The last path ran through Change Scope, nVault Process Storage, Container
and engine checks and Container Smoke. Browser Smoke finished second.
At unchanged timings for other jobs, even removing all container work
would save at most the gap above. The median ceiling was 45 seconds.

API Container Smoke was the longest step in the combined job each time.
Consecutive log markers put the image build at 42-63 s, the encrypted
backup, retention and restore checks at 42-45 s and the monitoring image
pulls at 13-26 s. Starting the API and reaching health took under 2 s.
Keep the [existing job graph](backlog.md#decisions-and-maintenance).
Review it again if the gap grows consistently or a shared setup cost changes.

## Client Lab Evidence And Updater Recovery

The controlled public run on 2026-12-05 verified the Russian first-spawn menu,
`/rules`, `/guns` and process-bound OpenGL. The first spawn was confirmed
6.062 seconds after the connection entry in the client log. The runner sent
both initial choices before spawn and sent zero team or class choices after
spawn. Independent review checked all three frame hashes. The runner logged
67 observation frames over 22 seconds. The client closed the game and restored its temporary
configuration. The final read-only server check passed all 80 checks with zero
players and bots.

The preceding `spawn_menu_not_recognized` result exposed localized glare over
one half of the Russian menu title. The Windows policy suite now replays
redacted dim and bright frames. Its negative cases cover broad or one-sided
glare, missing weapon text and a late class overlay. Keep source frames and job
receipts in the private operator record. The two-player pilot keeps its own
participant and preflight gates.

The signed capacity operation from
[PR #603](https://github.com/tov-vl/gold-src-ops/pull/603) has target acceptance
recorded in the [updater runbook](client-updater-recovery.md#target-acceptance---2026-12-02).
The later [held archive return planner](client-updater-recovery.md#review-a-held-archive-return)
passed 69 client-lab tests and eight interruption cases on Windows PowerShell
5.1 and PowerShell 7, including two large-archive cases. A separate wall-clock
rehearsal verified rejection of a fresh Apply after Plan expiry. The rehearsals
used disposable copies and kept the active block and original receipts through
restart. At the next relevant maintenance, collect and pin the predecessor
before sending Apply and preserve the local claim with the signed request's
digest for reconciliation.

The [engine release pilot on 2026-12-09](client-updater-recovery.md#engine-release-target-acceptance-on-2026-12-09)
accepted signed Gateway and Engine delivery over the existing SSH connection.
Use exact-ID inbox observations to reconcile interrupted staging. Keep the
separate local administrator procedure for changes to the launcher, release
core or signing trust.

Browser Smoke passed four full local runs, including two resource-limited
runs, and the first-attempt PR and main CI for
[PR #605](https://github.com/tov-vl/gold-src-ops/pull/605). A recurring failure
would warrant investigation on its exact revision and runner.

### First entry review on 2026-12-12

The public site linked to `/play` from the status page and leaderboard in
both languages. The Steam target, visible command and copy value agreed.
Neither guide listed `/rules` or `/timeleft`. Step numbers wrapped in 12 of
16 Chromium cases across RU and EN, widths 320, 390, 720 and 1440 CSS pixels,
and text sizes 100% and 200%.

On local fixtures, both command descriptions remained available after a
503 from the server projection. At 720 pixels and double text, the original
fixed column split command names. With the updated layout, all three step
numbers and all eight command names stayed on one line each in all 16 cases.
The focused browser suite also exercised keyboard navigation, clipboard
failure, stale data and unavailable states.

The [public Web check](v2.133-play-guide.md) later confirmed both new
descriptions and all 16 layouts after delivery.

The review did not launch Steam or measure the time from the site to a
controllable spawn. The [earlier game result](#single-client-public-acceptance-on-2026-12-07)
starts at the client log entry. The human pilot remains open.

### Single-client public acceptance on 2026-12-07

One run from `7256b4a` after [PR #616](https://github.com/tov-vl/gold-src-ops/pull/616)
verified first spawn, `/rules` and `/guns` in Russian with process-bound OpenGL.
Independent review matched all three frame hashes. The verified spawn frame
was captured 8.535 seconds after the client observed the connection entry in
its log. The runner sent both initial selections before the confirmed spawn.
During 22.116 seconds of post-spawn observation, 67 frames showed no late
selection overlay, and the runner sent zero team or class choices.

The client closed the game, restored its temporary configuration and returned
to the ordinary signed runner. Independent readback matched all nine runner
hashes. The final read-only server check found zero players and bots. The
two-player pilot still requires two independent accounts and its own session
evidence.

### Map cycle on 2026-12-09

The [isolated Steam map-cycle acceptance](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
verified re-entry for the same Steam session after a natural map change.
The first spawn restored AK-47 and Desert Eagle before another weapon
selection, and movement was confirmed 7.303 seconds after map load.

## Accepted v2.131 Operator Command Dispatcher Health

The accepted v2.130 cycle metadata and three existing warning states are now
available through an Operator-only API projection, detail page, eighth overview
card and eighth source in the bounded UTF-8 health report. The complete read
flow passed independent runtime and authenticated browser/download acceptance.
See the [release evidence](v2.131-operator-command-dispatch-health.md).

Preserve these acceptance boundaries:

- Running means recent completed cycle progress, including an empty queue.
  An individual failed RCON response does not by itself mean the loop failed.
- Preserve Running, Error, Disabled, Stale and Unknown distinctions. Missing,
  invalid, duplicate or stale observations must not imply healthy progress.
- Keep worker observation time, API evaluation time and warning observation
  time distinct. Report generation does not refresh their underlying evidence.
- Preserve bounded reads, caller cancellation and source failure isolation.
  Failure of this source must not hide the other seven report sources.
- Apply existing Operator authorization and server-side BFF handling. Do not
  expose command contents, private endpoints, credentials or raw exceptions.
- Verify the projection and rendering with focused tests, then the applicable
  CI, independent runtime acceptance and authenticated UI/download checks.

The R1 release changed API and Web only. Existing monitors, warning policy,
command execution, queue behavior, database and game addon were preserved.
Exact digests and acceptance belong in the release record.

Add monitoring surfaces only for an observed failure
or an unanswered operator question. Another panel or report section is not a
milestone by itself.

## Accepted Archive Trigger And Seven-Day Assessment

The [earlier seven-day assessment](archive-trigger-decision.md) found 25 scheduled
Archives against 168 nominal hourly ticks. All 25 jobs/receipts passed, but the
median creation interval was 6h 44m and the success age in that window exceeded three
hours for 54.50% of the reconstructed window. Job queue time was only 4-6 seconds.
The 24-hour lookback prevented closed requested-window gaps in the later part of
the sample; it did not provide timely hourly archiving.

The accepted rc.4 uses an external timer on the existing control plane to
dispatch the existing GitHub writer. GitHub runners and Grafana/B2 secrets stay
in their existing environment. This removes the cron event dependency, not
GitHub API/runner or control-plane host dependencies. Defer an independent
executor unless the bounded trial fails or a stronger independence requirement
is selected.

The [implementation plan](archive-trigger-implementation-plan.md) covers one
automatic owner, durable single-attempt claims, bounded 24-hour catch-up,
uncertain-write reconciliation, precise new token authority and retained-state
rollback. Its engineering target is automatic-success age at most three hours
and no closed requested-window gaps during a prospective seven-day trial, not
a hard SLA. Keep successful execution, receipt, independent Recovery and source
completeness as separate evidence.

The [seven-day assessment](archive-trigger-progress.md#seven-day-assessment-on-2026-11-22)
verified 168 of 168 slots. Maximum success age was 1h 2m 9s, time above three
hours was zero and the union of requested windows had no closed gap. Independent
Recovery matched the SHA-256 and reproduced the report for the last slot in the
trial. That recovered window contained 1,440 evaluated source minutes, including
one bad minute and zero missing minutes. Source completeness was measured for
that exact 24-hour window. [v2.119](v2.119-archive-completeness.md) defines the
receipt-window and source metrics.

The [stable release](archive-trigger-publication.md#stable-release-on-2026-11-22)
promoted the exact accepted component assets. Hourly `53 * * * *`, the 1,440-minute export window,
independent observer and warning policy are the accepted baseline.

After the 2026-11-25 `Unknown` dispatch blocked hourly Archive, the external
timer resumed on 2026-11-30 with a new ledger generation. The original ledger
and claim history were retained. Both consecutive slots, 20:53 and 21:53 MSK,
passed independent Recovery with matching segment SHA-256 and reproducible
reports. The [runbook records the two runs and the exact coverage gap](archive-trigger-rollout.md#forward-archive-resumption-on-2026-11-30).
The seven-day assessment still describes its original observation window.

On 2026-12-02, the 21:53, 22:53 and 23:53 MSK slots passed writer and receipt
checks. On 2026-12-03, all five hourly slots from 14:53 to 18:53 MSK passed.
Each of those five runs started two seconds after its slot. The maximum
interval between validated receipts was 1h 00m 11s, and the five requested
windows covered 28 continuous hours. This observation covers the writer and
requested window boundaries. Independent Recovery and source completeness
retain their own checks. See the [first](https://github.com/tov-vl/gold-src-ops/actions/runs/47100176736)
and [last observed runs](https://github.com/tov-vl/gold-src-ops/actions/runs/47143906824).

On 2026-12-05, [R3 resumed hourly Archive](archive-trigger-rollout.md#forward-archive-resumption-on-2026-12-05) after a
ledger `Unknown` on a successful run. Independent Recovery verified its object.
The original ledger and claim were retained, and the first two natural slots
in the new generation passed independent Recovery. The runbook records the
unconfirmed interval before the first forward window.

The 24-hour export window is unrelated to the deferred 24-hour human activity
aggregation. Neither scheduling changes nor successful Recovery can reconstruct
measurements that were absent from the source.

The [2.132.1 release](archive-trigger-publication.md#stable-release-on-2026-12-08)
reused the accepted rc.2 bytes. Two hourly slots passed after cutover and
independent Recovery of the second verified the segment SHA-256 and report.
Prior unconfirmed intervals remain open in the retained history.

## Native telemetry and player interaction

The [automated multiplayer technical checks](automated-multiplayer-acceptance.md)
now have local and hosted native-engine evidence for protection, respawn and
client-state isolation alongside the existing combat/persistence suite. These synthetic
checks can run without players; they do not close the human pilot below or
establish map flow, fairness or enjoyment. Full PR/main CI and independent
artifact verification passed; human acceptance remains separate.

The [natural objective checks](round-objectives-engine-acceptance.md) additionally
have local and hosted evidence for real bomb explosion/defuse and round-time
expiry under the managed fast-reentry profile, followed by restart and event
continuity.
These controlled native stimuli preserve normal round timers and do not accept
client planting inputs or player map flow. Full PR/main CI and independent
artifact verification passed; human gameplay acceptance remains separate.

## Isolated queue acceptance

The original accepted telemetry cases deliver pre-imported records with import
disabled during dispatch. The accepted [queue recovery slice](telemetry-queue-recovery-acceptance.md)
now covers the concurrent-loop boundary with small disposable queue limits,
the real agent, HTTP API, PostgreSQL and Reader projection.

Require deferred native bytes to survive capacity pressure, existing identities
and sequence to survive restart, and one persisted row per delivered input.
Permanent failures must retain their bytes/classification across restart;
delivery of other entries is checked with capacity available. Dead letters
continue to occupy capacity. Do not clear queues or add automatic dead-letter
replay to make acceptance pass. This is bounded recovery evidence, not a
throughput benchmark, production rollout or long-duration reliability claim.

Reuse the existing native artifacts locally and require fresh artifacts in full
CI. No game-profile, producer, access, monitoring-policy or Archive change is
part of this slice. Further implementation should follow a concrete uncovered
boundary or operator/player need.

## Parallel server acceptance

The accepted queue cases exercise one agent at a time. The accepted
[server isolation slice](telemetry-server-isolation-acceptance.md) uses two
concurrent real agents with separate queues and credentials against the same
HTTP API/PostgreSQL. Preserve native bytes and independent source/sequence
identity, prove healthy progress before releasing the other server's outage,
deny a cross-server machine write and recover retained events without duplicates.
Reader checks use different intermediate native histories to detect mixing.
Full PR/main CI and downloaded-artifact checks passed for all four cases and
the existing delivery/queue regressions. Separate local replays of the four
isolation cases also passed.

Reuse existing native artifacts and unit-level authorization/race coverage.
Keep original delivery and queue-recovery regressions. Local checks, full
PR/main CI and independent downloaded artifacts are separate gates. This is
technical process/authorization isolation, not a throughput benchmark or a
new production permission model. Production, Archive and the client lab are
outside this slice; the human gameplay pilot remains separate.

## Player data crash recovery

The existing closed-vault backup/reload fixture quits normally. The new bounded
[process-crash check](player-data-crash-acceptance.md) found a real limitation:
after acknowledged scoring/settings changes, SIGKILL retained the old checkpoint
but both journals were empty. Reopening lost the new counters/settings and failed
seven assertions. That original failure remains historical evidence.

The separately approved [fix](player-data-durability-implementation.md)
uses checked journal commit and a verified atomic checkpoint in a reproducibly
built Linux i386 module. Addon 0.40.0 acknowledges only committed saves. Strict
recovery with reversed slots, a second reopen, missing-journal rejection,
save-path failures and the existing regression passed locally and in full hosted
CI. Independently downloaded artifacts and separate replay passed after PR #566.
The [paired installer](paired-player-storage-installer.md) passed the
schema-2 R3 rollout and independent host acceptance. The
[stable 0.40.0 record](player-storage-0.40.0-release.md) covers the rc.1
rollback, both off-host Recover checks and the independently verified stable
ZIP. Power-loss protection, the human pilot and Archive observation remain
separate.

On 2026-11-22, the scheduled weekly slot completed as verified. Independent
Recover matched the archived SHA-256, and the isolated stable 0.40.0 pair
opened both restored vaults. Two instrumented engine starts verified the values
and timestamps of all 78 records. See the
[weekly recovery acceptance](game-player-data-backup.md#weekly-backup-и-recover-от-22-ноября-2026).

## Backup rehearsals

The [one-hour logical backup rehearsal](postgresql-backup.md#logical-backup-rpo-rehearsals)
measured a maximum verified recovery-point age of 45m 48.477s. The separate
[cross-provider trial](postgresql-backup.md#cross-provider-rehearsal) measured
48m 45.913s. Both used isolated test data. After one missed 30-minute slot, the first
test used a catch-up at 45 minutes. Local interruption checks preserved the
previous verified copy when a receipt was missing. A separate host restored
four reserve snapshots in the second trial while the primary path was blocked.

- Production control-plane PostgreSQL keeps its [daily backup schedule](postgresql-backup.md#production-cadence-decision).
  All 14 scheduled cycles in the November audit passed. An isolated restore of
  the latest scheduled copy passed with the deployed API image.
