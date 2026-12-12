# Release Process Runbook

This is the version-neutral operator runbook for taking a reviewed GoldSrcOps
change from a product pull request to a stable release. It defines the order of
work, the approval boundary, and the evidence that must survive the release.
Technical container, migration, and rollback contracts remain in
[Deployment](deployment.md). Each release keeps its version-specific scope and
results in its readiness and release-notes documents.

## Goals

- keep immutable artifact identity and rollback safety;
- match verification effort to the change's failure modes;
- avoid repeating equivalent tests after a revision has already passed them;
- minimize serial waits and interactive operator steps;
- keep the repository record useful without publishing private infrastructure
  or credentials.

This runbook does not weaken required branch protection, CI, digest
verification, migration safety, authorization checks, or secret handling.

## Public And Private Records

The canonical process belongs in Git. Keep these records tracked:

- release stages, gates, stop conditions, and rollback rules;
- sanitized commands and links to repository scripts or workflows;
- release scope, compatibility claims, and known limits;
- source revision, public tag names, immutable image digests, workflow and pull
  request links, and sanitized acceptance results;
- deviations that changed the release outcome or future procedure.

Keep the operator supplement outside Git with owner-only access. It may contain:

- credentials, tokens, private keys, recovery codes, or secret values;
- host addresses, provider identifiers, account identifiers, and private
  topology details;
- exact secret locations, emergency access instructions, and local aliases;
- raw production payloads, database rows, logs, backup identifiers, and
  unsanitized evidence;
- temporary commands or diagnostic artifacts that are useful only for one
  operator session.

Repository documents may describe how to obtain a value without recording the
value itself. Do not rely on obscurity for safety: public process documentation
is acceptable, but authentication material and private runtime data are not.

## Release Inputs

Freeze these inputs before publication work starts:

| Input | Required record |
| --- | --- |
| Release version | Stable and release-candidate tag names |
| Candidate source | Exact reviewed commit reachable from `main` |
| Change class | Highest applicable class from the risk table below |
| Affected runtime | API, Web, AlertReceiver, database, workers, game host, or infrastructure |
| Compatibility | Database, API, authentication, and mixed-version constraints |
| Rollback | Previous known-good digests for every affected runtime plus any separate recovery plan |
| Evidence plan | Required repository and target-environment checks |
| Claim boundary | What the release proves and what remains unverified |

Changing the version or candidate source requires a refreshed identity record
and appropriate verification before publication or rollout. Routine review
fixes and merge/tag revision transitions within the agreed milestone do not
require another confirmation. A material expansion of the requested outcome,
target environment, runtime scope, risk class, compatibility claim, or rollback
boundary requires a new decision. Published artifacts remain immutable.

## Risk Classification

Use the highest applicable class. Uncertainty selects the broader class. The
detailed gate matrix is maintained in [Deployment](deployment.md#risk-based-release-gates).

| Class | Typical change | Target-environment evidence |
| --- | --- | --- |
| D0 | Documentation only | No production action |
| R1 | Additive read-only API or Web behavior | Digest-pinned rollout and a short read-only production smoke |
| R2 | State-changing behavior, authentication, worker, queue, or schema change | R1 plus the focused authorization, migration, queue, command, or worker rehearsal |
| R3 | Infrastructure, recovery, or SLO-policy change | Dedicated recovery, continuity, or policy exercise |

A long soak or prospective SLO window is independent evidence. It blocks a
claim that depends on that window, not unrelated product development or a
release whose claim boundary does not depend on it.

## Public Pilot MVP Verification

The current public deployment is a pilot without an uptime or SLO promise.
Its release checks should prove the changed behavior and preserve a recovery
boundary, not try to prove mature-service reliability on every small edit.
Record one concrete claim and its failure modes before selecting checks:

- Documentation and release-record changes need only the required
  documentation CI path; they do not need a game session, target restart, or
  repeat of an accepted host transition.
- Small application changes need focused local tests and the required PR CI
  once per reviewed revision. A later tag for the unchanged behavior does not
  justify a second manual test suite or a fresh interactive login.
- For R1 pilot rollouts, use one fresh health and changed-surface check on the
  deployed digest. A fixed three-minute sampling interval is not a default
  gate; add observation time only when the changed behavior or a claimed SLO
  depends on it.
- Ask for a player session only when the changed behavior cannot be checked
  meaningfully without a player. One short consenting-player scenario is
  enough for a narrow solo-mechanic claim; do not require the same player to
  repeat it after a docs-only commit, tag, or unchanged image promotion.
- For R2/R3, rehearse only the changed authorization, durable-state,
  transition, or recovery boundary. Reuse earlier evidence when its exact
  reviewed inputs and running target are unchanged; a new host policy or a
  failed gate still needs its own focused checks.

An untested behavior may remain an explicit MVP limitation, not a passing
result. Accepting that risk does not permit lost queue data, leaked secrets,
unbounded retries, a missing rollback path, or a deployment with unknown
artifact identity. Stop and reclassify if the actual change reaches one of
those boundaries.

## Approval Bundle

The owner's standing authorization for this repository treats a request to
implement, continue, or release an agreed milestone as authorization for its
ordinary delivery. Explicit narrower instructions, including read-only,
local-only, no push, or no deployment, take precedence. Record the exact version,
revision, runtime, risk, artifact identity, and rollback inputs before execution;
this technical freeze does not create another consent checkpoint.

The following standard sequence is covered where applicable to that milestone:

1. ordinary branch push without force;
2. pull request creation against `main`;
3. squash merge after required checks pass and GitHub reports the pull request
   mergeable;
4. creation, local verification, and push of signed annotated release-candidate
   and stable tags;
5. publication and verification of every immutable image in the frozen runtime scope;
6. the reviewed digest-pinned rollout and bounded target checks;
7. rollback of only the affected components to the recorded known-good digests
   when a documented gate fails;
8. creation and squash merge of the final evidence pull request after its
   required checks pass.

Do not ask for another confirmation after implementation, at artifact freeze,
or before an ordinary action inside the agreed milestone. Use only applicable
stages: addon-only packages require their immutable package and host acceptance
flow, not unrelated image or tag publication; game-server installation requires
an empty server immediately before stopping it. A D0 follow-up has no rollout.
Stop and obtain a new decision when any of these conditions appears:

- the requested outcome, target environment, affected runtime, risk class,
  compatibility claim, or rollback boundary materially expands;
- a force push, history rewrite, tag replacement, registry deletion, or other
  destructive operation becomes necessary;
- a database restore, down migration, data correction, queue drain, manual
  command retry, or unplanned production mutation is proposed;
- an operation has an uncertain outcome and repeating it could duplicate a
  side effect;
- a new credential, identity, permission, provider configuration, or secret
  transport is required;
- the rollback plan cannot restore the recorded boundary.

Reuse a valid authenticated session. Request interactive login only when the
session is absent or expired, and request a secret only through the trusted
local or provider prompt that consumes it. Never request a secret in chat.

## Ordered Release Flow

### 1. Close The Product Revision

1. Keep implementation, release notes, and the pending readiness record in one
   product pull request when practical.
2. Run focused local tests while developing. Let the required pull request jobs
   provide one CI pass for the classified change scope below.
3. Review the final diff and classify the release risk.
4. Push normally, create the pull request, and wait for every required check.
5. Squash merge only when the checks are green and the pull request is
   mergeable.
6. Do not repeat the same complete local suite on an unchanged tree merely to
   reproduce green CI. Investigate any disagreement instead.

When a separate readiness-only pull request is unavoidable, keep it
documentation-only so the fail-closed documentation fast path can validate it.

### CI Scope For Game Addons

Pull requests and pushes to `main` select `addon-only` only when every changed
path is documentation or an explicit addon input in
[`resolve-change-scope.ps1`](../tools/ci/resolve-change-scope.ps1). The list covers
the weapon and map addons, their dictionaries, configuration, compiler fixtures,
package builders, supplemental installer and isolated checks. Both sides of a
rename are classified. Shared toolchain, CI, application, infrastructure and
unknown paths retain full CI. Missing revisions or an empty diff also retain
full CI. Manual runs and candidate tags remain full; stable tags retain their
existing promotion checks.

The addon path preserves the existing check names:

- `Quality Gate` validates the CI routing contract and tracked documentation.
- `Map Menu Compile` compiles both addons and their fixtures with the pinned
  toolchain, validates dictionaries and builds/verifies their packages.
- `Container Smoke` requires successful scope and compilation checks,
  runs both isolated addon installer/rollback fixtures and the 26 gameplay
  engine scenarios. The two positive groups verify the same compiled-fixture
  and native-module inputs before their results are combined. Six independent
  negative controls verify failure propagation, including an intentional
  assertion and a missing map language provider.
  Both runtime and AMXX errors fail the required check. Bounded synthetic
  diagnostics are retained for seven days even after failure.
- `Browser Smoke` records that browser execution is unnecessary for this scope.

The addon path omits .NET restore/format/build/test/audit, control-plane container
execution and Playwright. Documentation and stable-promotion runs get a small
Ubuntu confirmation from `Map Menu Compile`; they do not start a Windows
compiler runner or leave a skipped ancestor in the publication dependency chain.

When player-data backup is installed, addon acceptance also requires updating
its hash-bound backup baseline using the accepted manifest and the reviewed old
baseline hash. Follow [the weekly backup runbook](game-player-data-schedule.md#обновление-addon-и-сверка-неисполненного-слота),
then require the backup host preflight/postflight to pass. Preserve the old
baseline and runtime identities. Apply the same gate after addon rollback;
never waive unrelated baseline drift or mark an interrupted backup successful.
For enabled schema-2 updates, use the [claimed addon workflow](v2.64-addon-upgrade-workflow.md)
with its compatible source tree and frozen read-only acceptance probe. Its
pending journal blocks repeat execution and scheduled capture after an uncertain outcome.

The required engine gate covers weapons, preferences, real nVault reload,
menus, ranks, profile, K/D, saved streaks and leaderboard/lookup regressions.
Map-menu cases cover RU/EN with and without the language provider, stale menus,
mapcycle consistency, voting guards and native timeleft forwarding. See the
[map engine extension](v2.91-map-engine-ci.md) and
[combat engine extension](v2.92-combat-engine-ci.md) for coverage and claim limits.
It uses hash-verified archives and digest-pinned images, without engine network
access or published ports. The setup and local command are documented in
[engine CI](v2.90-engine-ci.md). Add a focused scenario when a changed mechanic
is outside this coverage; client rendering remains a separate acceptance gate.
None of these CI checks connects to the live game server. Validate changes to this
routing with `tools/smoke/ci-release-fast-path.ps1`; routing changes themselves
use full CI. Remote run results and measured time savings remain separate
evidence from local checks.

### 2. Freeze Candidate Identity

1. Record the exact `main` revision and the commit and file inventory since the
   preceding stable tag.
2. Confirm the release-candidate and stable tags are unused and satisfy the tag
   contract in [Deployment](deployment.md#publish-and-version-the-image).
3. Complete the compatibility, rollback, evidence, and claim-boundary inputs.
4. Retain the previous production digests and private rollback data in the
   owner-only operator record.

Do not tag a moving branch or an unreviewed commit.

### 3. Publish The Candidate

1. Create and locally verify the signed annotated release-candidate tag at the
   frozen revision, then push that tag.
2. Require the tag workflow to run the full repository gate and publish every
   image in the frozen runtime scope. For v2.19 and later this includes the
   AlertReceiver image when that runtime is affected.
3. Require independent published-image smoke jobs and verify the source
   revision, OCI metadata, and immutable digest for each image.
4. Record the candidate identity in the sanitized release record and the
   rollback-sensitive details in the private operator record.

The candidate tag does not create a stable GitHub Release or a mutable
`latest` reference.

### 4. Roll Out By Digest

1. Capture a sanitized pre-rollout baseline for the affected runtime and the
   dependencies implicated by the change. Add durable state, backup
   freshness, or wider continuity checks only when their boundary is touched.
2. Run only the preflight and focused rehearsal required by the classified
   risk. An R1 release does not require a fresh restore rehearsal, game-host
   activation, or unrelated recovery exercise.
3. Deploy the verified candidate digests and recreate only the affected
   components.
4. Do not reconfigure or restart an unaffected database, proxy, telemetry
   service, game host, identity provider, or worker merely to complete the
   release.

Database and other state-changing operations follow their dedicated runbooks
and are never implied by an R1 application rollout.

### 5. Accept Or Roll Back

Use the [repeatable acceptance tools](release-acceptance.md) for the covered
addon/search boundary. Production RCON belongs on the existing control-plane;
the local game-host probe is restricted to isolated engine fixtures.

For an R1 pilot release, take one fresh read-only sample after rollout and
verify the relevant items below. Add repeated samples only when a changed
failure mode or the release claim requires an observation interval:

- health of the affected API or Web runtime;
- candidate version, source revision, and exact digests for every affected
  runtime image;
- no unexpected restart of the affected runtime;
- the changed read surface through an existing authorized session;
- only the queue, incident, command, A2S, bot, backup, or dependency
  invariants implicated by the changed boundary;
- no credential, token, private payload, or unauthorized mutation control is
  exposed.

R2 and R3 releases add their focused rehearsal without repeating unrelated
historical exercises. Stop on the first unexplained failure. Preserve evidence
and use the recorded rollback plan; do not mutate durable state to make a check
pass.

### 6. Promote The Accepted Candidate

1. Confirm production retained the candidate and every required acceptance gate
   passed.
2. Create and verify the signed annotated stable tag at the exact candidate
   revision, then push it.
3. Require stable publication to promote every accepted candidate digest
   without rebuilding.
4. Verify every stable reference resolves to its accepted digest,
   published-image smoke passes, and the GitHub Release is present.

Never move or replace a published tag. Correct a released artifact with a new
patch version.

### 7. Close The Repository Record

After stable publication, use one short evidence pull request to:

- replace pending readiness results with sanitized candidate, rollout,
  acceptance, and stable-publication evidence;
- update release notes and the README release pointer where applicable;
- link the product pull request, required workflows, and GitHub Release;
- record anomalies, rollback attempts, and claim limits without including
  private operator data.

Run the required documentation checks and squash merge the evidence pull
request. A separate pull request for each intermediate release stage is not the
default.

## Parallel Work

`Container Smoke` runs alongside `Quality Gate` after successful scope resolution
and addon compilation. The two Engine Smoke groups run separately from the
negative controls and container checks. The gameplay evidence job combines
the 25- and 1-scenario groups before the full CI path consumes their records.
It downloads the exact artifacts identified by the producing jobs, including
when GitHub reuses outputs of successful dependencies on a job retry. The
joined receipt requires matching fixture, nVault and source hashes.
Quality, container and browser checks all remain required for merge and image
publication. The evidence comes from the same workflow run. On a
broken revision, container work can now continue while Quality Gate fails; the
tradeoff is reduced waiting on successful runs, not lower runner usage.
See [release timing](ci-release-timing-2026-10.md).

Use unavoidable wait time without crossing release gates:

- while product CI runs, draft readiness and release notes;
- while post-merge checks run, prepare the candidate inventory and private
  rollback record;
- while candidate images publish, prepare read-only preflight and acceptance
  commands without changing production;
- while production samples accumulate, draft the sanitized evidence section;
- while stable promotion runs, finish the combined evidence pull request.

Do not parallelize competing production mutations, stable publication before
candidate acceptance, or a tag operation before candidate identity is frozen.

## Time Budgets

These are diagnostic targets, not safety gates or reliability claims. CI queue
time, provider incidents, and a genuinely required interactive login are
reported separately.

| Stage | R1 target after product development is complete |
| --- | --- |
| Product PR review, CI, and merge | 20-40 minutes |
| Candidate freeze and tag | 5-10 minutes of operator work |
| Candidate publication | One CI run, normally no manual wait between jobs |
| Digest rollout and short acceptance | 5-15 minutes for the focused pilot check; longer only when the changed boundary needs it |
| Stable promotion | One promotion CI run that reuses candidate gates, promotes without rebuild, and smoke-tests the stable digests |
| Combined evidence PR | 10-20 minutes |

The working target for an uncomplicated R1 pilot release is 45-75 minutes
after the product revision is ready, excluding external queue or outage time. If a stage
exceeds its budget, identify the actual blocker instead of adding repeated
checks or confirmation loops. R2 and R3 releases use budgets appropriate to
their explicit rehearsal or recovery scope.

A push of the canonical stable tag `vX.Y.Z` selects the stable-promotion CI
path. Required check names remain present, but the complete quality, container,
and browser suites are not repeated for the unchanged candidate revision.
Candidate tags and manual publication recovery remain on the full path.

On stable pushes, Container Smoke accepts the expected Engine Smoke skips.
Each image publisher must see successful Quality Gate, Container Smoke and
Browser Smoke results. Each image check requires its own publisher to succeed.
The final check fails if any of the three image checks fails or is skipped.
Check all six job results even on older revisions without the final check.

If the stable tag exists but publication is incomplete, stop before creating
the GitHub Release. Reconcile the signed tag, accepted revision, candidate
digests, registry references and any existing release. Preserve the tag.
After approval, use the CI workflow's manual recovery input `release_tag`
with the existing stable tag on the reviewed revision. Leave
`recover_single_manifest_wrapper` disabled for missing references. Verify
the three published digests and their smoke results before closing the release.

## Failure Rules

- A failed repository, publication, identity, preflight, health,
  authorization, or continuity gate stops forward progress.
- Roll back only through the reviewed path and only to recorded immutable
  artifacts. Application rollback and database recovery are separate
  decisions.
- Do not automatically retry an operation with an uncertain side effect.
- Preserve failed artifact identity and sanitized evidence for diagnosis.
- Keep long-running monitoring independent unless its result is an explicit
  claim gate for this release.

## Completion Checklist

- [ ] Product revision is reviewed and merged through protected `main`.
- [ ] Version, risk class, compatibility, rollback, and claim boundary are
      frozen.
- [ ] Signed candidate tag and every affected image digest are independently
      verified.
- [ ] Applicable production preflight and acceptance checks pass.
- [ ] Stable tag promotes the exact accepted digests without rebuilding.
- [ ] GitHub Release and published-image smoke are complete.
- [ ] One sanitized evidence pull request is merged.
- [ ] Private evidence remains owner-only and no secret entered Git history.

## Related Runbooks

- [Deployment](deployment.md)
- [Smoke test](smoke-test.md)
- [PostgreSQL backup and restore](postgresql-backup.md)
- [Security](security.md)
- [Observability](observability.md)
