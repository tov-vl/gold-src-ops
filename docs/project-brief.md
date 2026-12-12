# GoldSrcOps project brief

GoldSrcOps combines a .NET operations portfolio with a public Counter-Strike
1.6 server. The first question for an operator is whether the server is
reachable and what changed. For a player it is how to join, understand the
rules and get back into play.

## Who uses it

- A visitor can check the public server status and find connection instructions
  on `/play`. Public projections are bounded by [access policies](security.md).
- A player can use familiar CS 1.6 controls, return to play quickly, check a
  profile and keep preferences across eligible sessions. Session-only play
  has different persistence guarantees from an authenticated Steam session.
- A Reader investigates availability, incidents and game activity. An Operator
  can also perform guarded actions and review their outcomes.
- The owner keeps service and player data recoverable, reviews warning evidence
  and decides whether a release or gameplay change addresses a real problem.

## Engineering scope

The original v1 MVP covered registration, A2S polling, snapshots, incidents,
authenticated commands, metrics and health checks. See [v1 readiness](v1-readiness.md)
and the [original brief](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/project-brief.md#original-mvp-goal).

The [modular monolith](architecture.md) keeps domain rules, use cases,
protocol adapters and HTTP contracts separate. PostgreSQL stores the
control-plane record. Web handles authenticated sessions server-side.
The [game event agent](game-events.md) can deliver events across interruptions.
[Player storage](player-storage-0.40.0-release.md) lives on the game side and
has a [separate backup procedure](game-player-data-backup.md).

A useful engineering demonstration follows a poll failure into an incident,
an operator response into its audit record, or an interrupted delivery into
reconciliation. Use the [local demo](demo.md) or the dated
[portfolio walkthrough](portfolio-walkthrough.md) within its recorded scope.

## Product boundaries

Keep the existing fast-reentry profile, familiar handling and rank system
while collecting player feedback. Favor clear guidance, fair re-entry and
reliable progress over adding mechanics. The project does not cover hosting
billing, a generic multi-engine platform or a paid gameplay economy.

A lab run can demonstrate technical behavior. Only participants can say
whether the experience is understandable and worth repeating. Start with the
[two-player pilot](gameplay-pilot.md), then assess voluntary returns in
[small community sessions](community-growth.md).

## Planning and evidence

Use the [roadmap](roadmap.md) for objectives and dependencies, the
[backlog](backlog.md) for work items and the [release overview](../README.md#release-status)
for publication status. The [release index](release-index.md) and
[milestone history](milestone-history.md) link to dated decisions and evidence.
