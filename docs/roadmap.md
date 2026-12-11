# GoldSrcOps Roadmap

Updated on 2026-12-11 against accepted `main` revision `cbaf913` and its
[green push CI](https://github.com/tov-vl/gold-src-ops/actions/runs/48802535029).
This update records CI timings after PRs #633-#635. The 2026-12-09 update
recorded isolated Steam map-cycle acceptance from PR #622.
The earlier repository planning baseline
is `2b33081022ad54061fa8c8e1f4efef4a3f3ad1e0`; runtime identities remain in their
own release and acceptance records.

This is the current planning order. It replaces the priorities in the
2026-10-28 roadmap proposal; historical release and acceptance records remain
evidence for their own revisions. Updating this plan does not implement or
release the proposed stages. Freeze each delivery boundary before execution
using the [release process](release-process.md).

## Accepted Baseline

GoldSrcOps has two connected goals: a reliable, auditable backend control plane
and a usable CS 1.6 community server with familiar shooting and low downtime.
Development should advance a concrete operator or player outcome.

- Public status freshness, game-event agent observation, owner notifications
  and respawn/protection guidance from the earlier roadmap are complete. See
  [v2.94](v2.94-status-freshness.md), [v2.96](v2.96-agent-monitoring.md),
  [v2.98](v2.98-owner-notifications.md) and [v2.99](v2.99-respawn-rules.md).
- The accepted monitoring baseline includes game-host health, backup, storage,
  resources, credential dates, incident delivery, Archive, polling and retention,
  plus an [independent monitoring watchdog](v2.106-monitoring-watchdog.md).
  [v2.130](v2.130-command-dispatch-liveness.md) adds private command dispatcher
  cycle observation and warnings. [v2.131](v2.131-operator-command-dispatch-health.md)
  exposes them through the Operator API, detail, overview and report.
- The [client lab](client-lab.md) supports bounded autonomous checks. Fresh
  [RU/EN weapon acceptance](client-guns-acceptance.md#fresh-renderer-required-matrix-accepted-on-2026-11-08)
  passed with process-bound OpenGL evidence. This is evidence for those
  scenarios, not arbitrary gameplay, performance or two-player balance.
- [Remote archive capacity maintenance](client-updater-recovery.md#remote-archive-capacity-maintenance)
  passed target acceptance. A signed plan and apply preserved 128 archived
  packages and let the updater free 14 of 16 inbox slots over two ordinary ticks.
- The [offline updater recovery procedure](client-updater-recovery.md#offline-reconciliation-after-interruption)
  now covers predecessor capture, binding the sender's Apply claim, independent
  verification of an interrupted archive and review of a held directory return.
  [PR #604](https://github.com/tov-vl/gold-src-ops/pull/604) and
  [PR #605](https://github.com/tov-vl/gold-src-ops/pull/605) are in `main`.
- The [offline first-spawn verifier](../tools/client-lab/README.md#offline-first-spawn-evidence)
  from [PR #602](https://github.com/tov-vl/gold-src-ops/pull/602) checks the
  isolated 0.40.0 scenario using two frames, an independent server observation
  and a process-bound OpenGL review. The separate
  [manual first-spawn scenario](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
  passed on the isolated 0.40.0 fixture and in one public run on 2026-12-04.
- The [isolated Steam map-cycle acceptance](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
  verified re-entry for the same Steam session after a natural map change.
  The first spawn restored AK-47 and Desert Eagle before another weapon
  selection, and movement was confirmed 7.303 seconds after map load.
- [Archive trigger 2.132.1](archive-trigger-publication.md#stable-release-on-2026-12-08)
  promoted the same bytes tested in [rc.2 R3 acceptance](archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08).
  Both post-cutover hourly slots passed. Independent Recovery of the second
  verified SHA-256 and reproduced the report. The earlier
  [2.132.0 assessment](archive-trigger-progress.md#seven-day-assessment-on-2026-11-22)
  verified 168 of 168 hourly slots in its own trial.
- [Multiplayer technical checks](automated-multiplayer-acceptance.md),
  [native producer checks](round-ended-producer-engine-acceptance.md),
  [natural objectives](round-objectives-engine-acceptance.md) and
  [end-to-end telemetry](native-telemetry-acceptance.md) have full PR/main CI and
  independent artifact evidence. Their synthetic actors do not establish human
  gameplay quality, balance or demand.
- The [PostgreSQL backup rehearsal](postgresql-backup.md#logical-backup-rpo-rehearsals)
  met the one-hour RPO for synthetic accepted telemetry after one missed slot
  in a dedicated Backblaze B2 test repository. Two local runs also verified
  recovery of an interrupted attempt and preservation of the previous verified
  copy when the receipt was missing.
- The [cross-provider backup rehearsal](postgresql-backup.md#cross-provider-rehearsal)
  met the one-hour RPO for synthetic accepted telemetry. A separate recovery
  host restored four reserve snapshots after source shutdown, and the runner
  accepted the receipt while the primary test path remained blocked. Maximum
  recovery-point age was 48m 45.913s.
- Production control-plane PostgreSQL keeps its [daily backup schedule](postgresql-backup.md#production-cadence-decision).
  All 14 scheduled cycles in the November audit passed. An isolated restore of
  the latest scheduled copy passed with the deployed API image.

The [backlog](backlog.md) retains milestone status and acceptance links. This
roadmap owns future priorities; it is not a live production health report.

## Now, Next And Later

| Order | Outcome | Dependency | Completion criterion |
| --- | --- | --- | --- |
| Product priority when participants are available | Validate the existing mode with two human players | Two independent Steam accounts and a controlled session | Use the prepared protocol and result form, record observed results and failures, and select at most one evidenced follow-up |
| During client changes | Maintain the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection) and [map-cycle regression](../tools/client-lab/README.md#isolated-map-cycle) | Existing signed runner, captured-frame replay and isolated fixture | Verify first-spawn hints or the first loadout and controlled movement after a natural map change when the affected scenario needs live acceptance |
| During routine operations | Verify hourly Archive, daily PostgreSQL backups and weekly player-data backups | Existing schedules, observer and runbooks | Verify receipts on schedule and investigate a newly missed or unverified slot using the preserved history |
| Completed | v2.131 command dispatcher health across Operator views | Accepted v2.130 observation contract | Independent API/Web and authenticated eight-source UI/report acceptance passed |
| Assessment completed | Assess the external Archive trigger over seven days | Accepted rc.4, single automatic owner and independent observer | 168 slots verified, maximum success age 1h 2m 9s, zero closed coverage gaps and fresh independent Recovery |
| Stable published | Archive trigger 2.132.1 | Accepted rc.2, two automatic slots and independent Recovery of the second | Signed stable tag at the candidate revision and independently verified byte-identical assets |
| Resumption verified | [Restore forward Archive coverage](archive-trigger-rollout.md#forward-archive-resumption-on-2026-11-30) | Preserve the prior ledger and its `Unknown` claim, then admit one automatic writer | The 20:53 and 21:53 MSK slots each passed Archive and independent Recovery. Coverage from 2026-11-25 17:48 to 2026-11-29 20:48 MSK remains unverified. |
| Technical baseline accepted | Native gameplay and real agent/API/PostgreSQL/Reader telemetry acceptance | Pinned isolated engine fixtures | Full PR/main CI and independent downloaded-artifact verification passed; human acceptance remains separate |
| Technical acceptance completed | Queue capacity, concurrent import/delivery and restart acceptance | Existing telemetry harness and verified native inputs | Full PR/main CI, independent artifacts and separate replays passed: deferred bytes and identity preserved, drain without duplicates, permanent failure retained without automatic replay |
| Technical acceptance completed | Parallel telemetry server isolation | Existing harness, two actual agents and synthetic machine credentials | Healthy server progresses during another server's outage; cross-server ingest is denied without a write; retained backlog drains without duplicates and Reader history stays separated |
| Stable and production accepted | [Player-data process-crash recovery](player-storage-0.40.0-release.md) | Paired addon and i386 nVault, schema-2 guard transition | Full CI, production A2S/RCON, both independent Recover checks, same-byte stable ZIP verification |
| Isolated acceptance completed | [One-hour logical-backup RPO for accepted telemetry](postgresql-backup.md#logical-backup-rpo-rehearsals) | Dedicated B2 test repository, separate reader and disposable PostgreSQL | After one missed 30-minute slot, the catch-up started at 45 minutes. Independent Recover measured a maximum verified recovery-point age of 45m 48.477s. |
| Cross-provider test acceptance completed | [Recover from the reserve while the primary test path is unavailable](postgresql-backup.md#cross-provider-rehearsal) | Two dedicated S3 test repositories, isolated source and separate recovery host | All four restores and receipt admission completed during the controlled outage with the source stopped. The measured maximum recovery-point age was 48m 45.913s against a one-hour target. |
| After the pilot | Improve one evidenced gameplay problem | Pilot findings | One map/spawn adjustment or mechanic passes technical and player acceptance |
| Later | Human activity analysis and community growth | Real visits and an agreed observation window | Decisions use actual human activity with explicit coverage limits |

Archive investigation and player availability do not block unrelated bounded
development. A useful two-player pilot can proceed when participants become
available. The [pilot protocol](gameplay-pilot.md) and
[result form](templates/gameplay-pilot-result.md) are prepared while waiting.
The [server preflight](gameplay-pilot.md#freeze-immediately-before-playing)
provides a repeatable read-only snapshot immediately before the session.
Its [first completed sample](gameplay-pilot.md#server-preflight-evidence-on-2026-11-22)
matched all 77 checks with zero players and bots.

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

Use the next three ordinary full CI runs on `main` with the same job set to
check whether the slowdown recurs. If API Container Smoke repeatedly accounts
for the largest delay on the critical path, measure its build, startup and
check phases before changing it.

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

## Isolated Queue Acceptance While Waiting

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

## Parallel Server Acceptance While Waiting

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

## Player Data Crash Recovery While Waiting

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

## Gameplay Pilot And Follow-up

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

Plan a 30-45 minute controlled session with two independent human players and
accounts. The second client-lab laptop using the same Steam account is not a
substitute. Keep existing ranks, familiar weapon handling and the fast-reentry
mode as the baseline.

Use the [prepared protocol](gameplay-pilot.md) and copy the
[result template](templates/gameplay-pilot-result.md) into a new private session
record. The [Russian participant brief](gameplay-pilot-participants-ru.md) gives
actors A/B their sequence and reporting format. Freeze actual installed
versions/configuration immediately before play;
the preparation's source revision is not an installed-version claim. Distinguish
core and conditional scenarios, retain failed repeats and every untested reason,
and select at most one follow-up. If no evidenced issue is found, select none.

Record actual checks of respawn timing and protection, damage and protection
cancellation on attack, eligible HP/ammunition rewards, team behavior, native
map voting, round objectives and progress across reconnect. Note time to the
next encounter, repeated kills near spawn and unclear rules. Record the tested
build/configuration, failed or untested cases and a prioritized follow-up.

No new addon release is required just to run the pilot. Two players provide
interaction evidence, not retention statistics or a balance claim for a busy
server. Reuse the client lab for visual regressions and change it only when a
specific acceptance scenario needs support.

Choose at most one follow-up from the findings. A small-map or spawn adjustment
must respect the [map menu's exact five-map contract](../samples/amxmodx-map-menu/README.md).
Any mapcycle change needs matching policy and tests. An external plugin needs
reviewed source/license, pinned compatibility, hook and asset checks, plus a
bounded rollback. Avoid duplicating the existing rank and persistence system.

## Deferred Until There Is Evidence Or A Dependency Is Met

- Bots: remain disabled for this plan. Before a bot experiment, address the
  producer's empty/bot-only/mixed roster behavior; its current round guard
  excludes HLTV but does not suppress bot-only activity. This is a prerequisite,
  not a claim of a current production incident.
  The [native producer checks](round-ended-producer-engine-acceptance.md) now
  lock that existing behavior with full PR/main CI and independent artifact
  evidence; a suppression-policy change remains a separate decision.
- Human activity aggregation: wait for real visits and explicit agreement on
  the observation window. Synthetic or solo checks cannot establish demand.
- Plugin packs, combat-advantage VIP, economies, skins and additional modes:
  require a demonstrated player need. Do not accumulate mechanics in advance.
- Generic engine support, service extraction, a broker or infrastructure
  expansion: require observed scaling, ownership or failure-isolation pressure.
- Automated live updater archive return or expanded client access requires a
  concrete recovery need and its own authority and rollback review. Use the
  operator-reviewed offline procedure for the current recovery scope.
- More frequent PostgreSQL backups or a second production storage provider
  require a changed recovery objective. The daily decision remains the
  production baseline.
- Sandbox entitlements and payments: not near-term priorities; real payments
  remain outside scope pending a separate product decision and sandbox work.

Update this roadmap after each accepted milestone or material dependency
change. Update backlog priorities in the same change, and keep detailed release
evidence in its owning milestone documents.
