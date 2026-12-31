# Release and milestone index

[Published components](../README.md#release-status) | [Active work](backlog.md) |
[Earlier backlog](milestone-history.md) | [Operations](README.md#operate-and-recover)

These are records of work by milestone. A row can cover configuration, a
rehearsal or an addon with its own version. Check the linked notes for the
actual publication and acceptance boundary. A dash means there is no separate
document of that type in this index.

## Separate components

- Archive trigger - [decision](archive-trigger-decision.md),
  [implementation](archive-trigger-implementation-plan.md), [acceptance](archive-trigger-progress.md),
  [rollout](archive-trigger-rollout.md) and [publication](archive-trigger-publication.md).
- Player storage - [installer](paired-player-storage-installer.md) and
  [0.40.0 acceptance and release](player-storage-0.40.0-release.md).
- Game addon - [solo welcome 0.41.0](solo-welcome-0.41.0.md),
  [round scoring 0.42.0](round-scoring-0.42.0.md),
  [player interface 0.43.0](player-interface-0.43.0.md),
  [first visit 0.44.0](player-first-visit-0.44.0.md) and
  [solo hints 0.45.0 release and acceptance](player-solo-hints-0.45.0.md).
- Team Spawns - [0.1.0 capacity](team-spawns-0.1.0.md) and
  [0.1.1 starting directions and five-map acceptance](team-spawns-0.1.1.md).
- Adaptive Rounds - [0.1.0 release and production acceptance](adaptive-rounds-0.1.0.md).
- Client Lab - [readiness](client-lab-readiness.md), [controller](client-controller.md),
  [controller acceptance](client-controller-readiness.md) and [updater](client-updater-recovery.md).

## Find a milestone

[100-141](#monitoring-and-operator-reports) |
[80-99](#player-guidance-and-service-health) |
[61-79](#backup-and-public-pages) |
[40-60](#player-experience-and-persistence) |
[23-39](#managed-game-server) |
[10-22](#game-events-and-delivery) |
[Earlier](#control-plane-foundation)

## Monitoring and Operator reports

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.144 | [Public pages and mobile search](v2.144-player-pages.md) | Web verified | [Notes](release-notes-v2.144.md) |
| v2.143 | [System sharing for play invitations](v2.143-play-share.md) | Web verified | [Notes](release-notes-v2.143.md) |
| v2.142 | [Mobile invitations and navigation](v2.142-mobile-layout.md) | Web verified | [Notes](release-notes-v2.142.md) |
| v2.141 | [Public connection actions](v2.141-play-actions.md) | Web verified | [Notes](release-notes-v2.141.md) |
| v2.140 | [Sharing after joining](v2.140-play-sharing.md) | Web verified | [Notes](release-notes-v2.140.md) |
| v2.139 | [Finding and joining the server](v2.139-public-search.md) | Web verified | [Notes](release-notes-v2.139.md) |
| v2.138 | [Public server counts](v2.138-public-counts.md) | API and Web verified | [Notes](release-notes-v2.138.md) |
| v2.137 | [Live server capacity](v2.137-play-capacity.md) | Web verified | [Notes](release-notes-v2.137.md) |
| v2.136 | [Community pages](v2.136-community-site.md) | Web verified | [Notes](release-notes-v2.136.md) |
| v2.135 | [Public link previews](v2.135-public-links.md) | Web verified | [Notes](release-notes-v2.135.md) |
| v2.134 | [First visit and sharing](v2.134-play-invite.md) | Web verified | [Notes](release-notes-v2.134.md) |
| v2.133 | [Public player guide](v2.133-play-guide.md) | Web verified | [Notes](release-notes-v2.133.md) |
| v2.132 | [Archive trigger source in Operator health](v2.132-archive-trigger-source.md) | - | [Notes](release-notes-v2.132.md) |
| v2.131 | [Operator command dispatcher health](v2.131-operator-command-dispatch-health.md) | - | [Notes](release-notes-v2.131.md) |
| v2.130 | [Command dispatcher liveness](v2.130-command-dispatch-liveness.md) | - | [Notes](release-notes-v2.130.md) |
| v2.129 | [Retention in the Operator health report](v2.129-retention-health-report.md) | - | [Notes](release-notes-v2.129.md) |
| v2.128 | [Snapshot retention health in the Operator portal](v2.128-operator-retention-health.md) | - | [Notes](release-notes-v2.128.md) |
| v2.127 | [Snapshot retention worker liveness](v2.127-retention-liveness.md) | - | [Notes](release-notes-v2.127.md) |
| v2.126 | [Complete Operator diagnostic report](v2.126-complete-health-report.md) | - | [Notes](release-notes-v2.126.md) |
| v2.125 | [Incident delivery in the operations overview](v2.125-incident-delivery-health.md) | - | [Notes](release-notes-v2.125.md) |
| v2.124 | [Operator operations health overview](v2.124-operator-health-overview.md) | - | [Notes](release-notes-v2.124.md) |
| v2.123 | [Polling health in the Operator report](v2.123-operator-polling-report.md) | - | [Notes](release-notes-v2.123.md) |
| v2.122 | [Polling health in the Operator portal](v2.122-operator-polling-health.md) | - | [Notes](release-notes-v2.122.md) |
| v2.121 | [A2S polling liveness](v2.121-polling-liveness.md) | - | [Notes](release-notes-v2.121.md) |
| v2.120 | [Archive health in the Operator report](v2.120-operator-archive-report.md) | - | [Notes](release-notes-v2.120.md) |
| v2.119 | [Bounded source completeness and Archive window diagnostics](v2.119-archive-completeness.md) | - | [Notes](release-notes-v2.119.md) |
| v2.118 | [Archive health in the Operator portal](v2.118-archive-health.md) | - | [Notes](release-notes-v2.118.md) |
| v2.117 | [Archive catch-up and independent schedule observation](v2.117-archive-reliability.md) | - | - |
| v2.116 | [Recorded credential expiry notifications](v2.116-credential-notifications.md) | - | [Notes](release-notes-v2.116.md) |
| v2.115 | [Minute-precision credential expiry](v2.115-minute-credential-expiry.md) | - | [Notes](release-notes-v2.115.md) |
| v2.114 | [Operational credential expiry metadata](v2.114-credential-expiry.md) | - | [Notes](release-notes-v2.114.md) |
| v2.113 | [Downloadable Operator health report](v2.113-operator-health-report.md) | - | [Notes](release-notes-v2.113.md) |
| v2.112 | [First checks for Operator game-host warnings](v2.112-operator-warning-guidance.md) | - | [Notes](release-notes-v2.112.md) |
| v2.111 | [Active game-host warnings in the Operator portal](v2.111-operator-health-warnings.md) | - | [Notes](release-notes-v2.111.md) |
| v2.110 | [Operator game-host health](v2.110-operator-game-host-health.md) | - | [Notes](release-notes-v2.110.md) |
| v2.109 | [Renderer evidence in the client campaign controller](v2.109-campaign-renderer-evidence.md) | - | [Notes](release-notes-v2.109.md) |
| v2.108 | [Process-bound client renderer evidence](v2.108-client-renderer-evidence.md) | - | [Notes](release-notes-v2.108.md) |
| v2.107 | [Private game-host health overview](v2.107-game-health-overview.md) | - | [Notes](release-notes-v2.107.md) |
| v2.106 | [Independent monitoring heartbeat](v2.106-monitoring-watchdog.md) | - | [Notes](release-notes-v2.106.md) |
| v2.105 | [Game-host RAM and CPU observation](v2.105-game-resource-monitor.md) | - | [Notes](release-notes-v2.105.md) |
| v2.104 | [Game-host storage observation](v2.104-game-storage-monitor.md) | - | [Notes](release-notes-v2.104.md) |
| v2.103 | [Agent health publication after interrupted writes](v2.103-agent-health-publication.md) | - | [Notes](release-notes-v2.103.md) |
| v2.102 | [Owner notifications for player-data backup](v2.102-backup-notifications.md) | - | [Notes](release-notes-v2.102.md) |
| v2.101 | [Actual player-copy engine recovery](v2.101-player-data-engine-recovery.md) | - | [Notes](release-notes-v2.101.md) |
| v2.100 | [Next-spawn loadout in the profile](v2.100-profile-loadout.md) | - | [Notes](release-notes-v2.100.md) |

## Player guidance and service health

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.99 | [Respawn and protection guide](v2.99-respawn-rules.md) | - | [Notes](release-notes-v2.99.md) |
| v2.98 | [Owner notification delivery](v2.98-owner-notifications.md) | - | [Notes](release-notes-v2.98.md) |
| v2.97 | [In-stack game-event agent warnings](v2.97-agent-alerts.md) | - | [Notes](release-notes-v2.97.md) |
| v2.96 | [Passive game-event agent monitoring](v2.96-agent-monitoring.md) | - | [Notes](release-notes-v2.96.md) |
| v2.95 | [Local game-event agent diagnostics](v2.95-agent-health.md) | - | [Notes](release-notes-v2.95.md) |
| v2.94 | [Public status freshness](v2.94-status-freshness.md) | - | [Notes](release-notes-v2.94.md) |
| v2.93 | [Gameplay rules in the client](v2.93-gameplay-rules.md) | - | - |
| v2.92 | [Required combat engine smoke](v2.92-combat-engine-ci.md) | - | - |
| v2.91 | [Required map-menu engine smoke](v2.91-map-engine-ci.md) | - | - |
| v2.90 | [Required gameplay engine smoke](v2.90-engine-ci.md) | - | - |
| v2.89 | [Отметка выбранного оружия](v2.89-weapon-selection-markers.md) | - | - |
| v2.88 | [Корректное округление K/D](v2.88-kd-rounding.md) | - | - |
| v2.87 | [Текущий счет в профиле](v2.87-profile-session-score.md) | - | - |
| v2.86 | [Ранги в игровом рейтинге](v2.86-leaderboard-ranks.md) | - | - |
| v2.85 | [Заголовки игровых окон RU/EN](v2.85-player-motd-titles.md) | - | - |
| v2.84 | [Справочник рангов в игре](v2.84-player-rank-guide.md) | - | - |
| v2.83 | [Границы цветовых акцентов в чате](v2.83-player-chat-token-boundaries.md) | - | - |
| v2.82 | [Цветная подсказка при входе](v2.82-player-welcome-color.md) | - | - |
| v2.81 | [Настройки без лишних сообщений в чат](v2.81-player-settings-feedback.md) | - | - |
| v2.80 | [Полная справка в пяти сообщениях чата](v2.80-player-help-chat-budget.md) | - | - |

## Backup and public pages

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.79 | Partial search after an empty result | [Readiness](v2.79-readiness.md) | [Notes](release-notes-v2.79.md) |
| v2.78 | Partial player search | [Readiness](v2.78-readiness.md) | [Notes](release-notes-v2.78.md) |
| v2.77 | Player search countdown | [Readiness](v2.77-readiness.md) | [Notes](release-notes-v2.77.md) |
| v2.76 | Exact-name player search | [Readiness](v2.76-readiness.md) | [Notes](release-notes-v2.76.md) |
| v2.75 | [Rank progress in the public leaderboard](v2.75-leaderboard-rank-progress.md) | [Readiness](v2.75-readiness.md) | [Notes](release-notes-v2.75.md) |
| v2.74 | [Player rank guide](v2.74-player-rank-guide.md) | [Readiness](v2.74-readiness.md) | [Notes](release-notes-v2.74.md) |
| v2.73 | Public Web API warnings | [Readiness](v2.73-readiness.md) | [Notes](release-notes-v2.73.md) |
| v2.72 | [Public API read observability](v2.72-public-api-observability.md) | [Readiness](v2.72-readiness.md) | [Notes](release-notes-v2.72.md) |
| v2.71 | [Complete public API response deadline](v2.71-public-response-deadline.md) | [Readiness](v2.71-readiness.md) | [Notes](release-notes-v2.71.md) |
| v2.70 | [Player connection help](v2.70-player-connection-help.md) | [Readiness](v2.70-readiness.md) | [Notes](release-notes-v2.70.md) |
| v2.69 | [Keyboard navigation and readable public pages](v2.69-public-accessibility.md) | [Readiness](v2.69-readiness.md) | [Notes](release-notes-v2.69.md) |
| v2.68 | [Актуальный статус на открытой главной](v2.68-public-status-refresh.md) | [Readiness](v2.68-readiness.md) | [Notes](release-notes-v2.68.md) |
| v2.67 | [Единый язык публичного сайта](v2.67-public-status-language.md) | [Readiness](v2.67-readiness.md) | [Notes](release-notes-v2.67.md) |
| v2.66 | [Язык публичных страниц](v2.66-public-language.md) | [Readiness](v2.66-readiness.md) | [Notes](release-notes-v2.66.md) |
| v2.65 | [Движковая репетиция обновления addon](v2.65-addon-engine-rehearsal.md) | - | - |
| v2.64 | [Проверяемое обновление addon](v2.64-addon-upgrade-workflow.md) | - | - |
| v2.63 | [Читаемость игрового интерфейса](v2.63-player-interface.md) | - | - |
| v2.62 | [Ручные backup в мониторинге](v2.62-manual-backup-monitoring.md) | - | - |
| v2.61 | [Согласование backup baseline и неисполненного слота](v2.61-backup-reconciliation.md) | - | - |

## Player experience and persistence

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.60 | [Актуальный статус на странице подключения](v2.60-play-status-refresh.md) | [Readiness](v2.60-readiness.md) | [Notes](release-notes-v2.60.md) |
| v2.59 | [Обновление рейтинга на открытой странице](v2.59-leaderboard-refresh.md) | [Readiness](v2.59-readiness.md) | [Notes](release-notes-v2.59.md) |
| v2.58 | [Свежесть публичного рейтинга](v2.58-leaderboard-monitoring.md) | [Readiness](v2.58-readiness.md) | [Notes](release-notes-v2.58.md) |
| v2.57 | [Публичный топ-10](v2.57-public-leaderboard.md) | [Readiness](v2.57-readiness.md) | [Notes](release-notes-v2.57.md) |
| v2.56 | [Страница для нового игрока](v2.56-player-guide.md) | [Readiness](v2.56-readiness.md) | [Notes](release-notes-v2.56.md) |
| v2.55 | [Единый профиль игрока](v2.55-player-profile.md) | - | - |
| v2.54 | [Сохраненный рекорд серии убийств](v2.54-saved-streak.md) | - | - |
| v2.53 | [Личное место в общем рейтинге](v2.53-player-standing.md) | - | - |
| v2.52 | [Общий рейтинг игроков](v2.52-player-leaderboard.md) | - | - |
| v2.51 | [Мониторинг backup игровых данных](v2.51-player-data-monitoring.md) | - | - |
| v2.50 | [Еженедельный backup игровых данных](v2.50-weekly-player-data-backup.md) | - | - |
| v2.49 | [Резервное копирование игровых данных](v2.49-player-data-backup.md) | - | - |
| v2.48 | [Player Help](v2.48-player-help.md) | - | - |
| v2.47 | [Persistent HUD Preference](v2.47-hud-preference.md) | - | - |
| v2.46 | [HUD Continuity And Menu Coexistence](v2.46-hud-continuity.md) | - | - |
| v2.45 | [HUD Recovery And Readability](v2.45-hud-recovery.md) | - | - |
| v2.44 | [Kill Streaks](v2.44-kill-streaks.md) | - | - |
| v2.43 | [Kill Ammo Refill](v2.43-kill-ammo.md) | - | - |
| v2.42 | [Kill Health Restore](v2.42-kill-heal.md) | - | - |
| v2.41 | [Player HUD](v2.41-player-hud.md) | - | - |
| v2.40 | [Player Settings](v2.40-player-settings.md) | - | - |

## Managed game server

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.39 | [Player Preferences](v2.39-player-preferences.md) | - | - |
| v2.38 | [Bilingual Map Menu](v2.38-map-menu-language.md) | - | - |
| v2.37 | [Bilingual Player Menu](v2.37-player-menu.md) | - | - |
| v2.36 | [Rank Feedback](v2.36-rank-feedback.md) | - | - |
| v2.35 | [Player Ranks](v2.35-player-ranks.md) | - | - |
| v2.34 | [Persistent Player Stats](v2.34-persistent-stats.md) | - | - |
| v2.33 | [Map Stats](v2.33-map-stats.md) | - | - |
| v2.32 | [First Spawn](v2.32-first-spawn.md) | - | - |
| v2.31 | [Map Menu](v2.31-map-menu.md) | - | - |
| v2.30 | [Spawn Loadout](v2.30-spawn-loadout.md) | - | - |
| v2.29 | [Weapon Selection](v2.29-weapon-selection.md) | - | - |
| v2.28 | [Fast Re-entry Loadout](v2.28-fast-reentry-loadout.md) | - | - |
| v2.27 | [Fast Re-entry Product Slice](v2.27-fast-reentry.md) | [Readiness](v2.27-readiness.md) | [Notes](release-notes-v2.27.md) |
| v2.26 | [Persistent Gameplay Telemetry Readiness](v2.26-persistent-gameplay-telemetry.md) | [Readiness](v2.26-readiness.md) | [Notes](release-notes-v2.26.md) |
| v2.25 | [Public Game Boundary](v2.25-public-game-boundary.md), [Public Server Join](v2.25-public-server-join.md) | [Readiness](v2.25-readiness.md) | [Notes](release-notes-v2.25.md) |
| v2.24 | [Guarded Game-Server Autostart](v2.24-guarded-gameserver-autostart.md) | - | - |
| v2.23 | [Managed Game-Server Profile](v2.23-managed-server-profile.md) | - | - |

## Game events and delivery

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.22 | End-to-end delivery readiness | [Readiness](v2.22-readiness.md) | [Notes](release-notes-v2.22.md) |
| v2.21 | Provider delivery overview | [Readiness](v2.21-readiness.md) | [Notes](release-notes-v2.21.md) |
| v2.20 | [Provider Delivery Operations](v2.20-provider-delivery-operations.md) | [Readiness](v2.20-readiness.md) | [Notes](release-notes-v2.20.md) |
| v2.19 | [Permanent Receiver Readiness](v2.19-permanent-receiver-readiness.md), [Post-Release Provider Canary](v2.19-provider-canary.md) | [Readiness](v2.19-readiness.md) | [Notes](release-notes-v2.19.md) |
| v2.18 | Pending delivery triage | [Readiness](v2.18-readiness.md) | [Notes](release-notes-v2.18.md) |
| v2.17 | Alert delivery overview | [Readiness](v2.17-readiness.md) | [Notes](release-notes-v2.17.md) |
| v2.16 | Activity pagination | [Readiness](v2.16-readiness.md) | [Notes](release-notes-v2.16.md) |
| v2.15 | Bounded activity windows | [Readiness](v2.15-readiness.md) | [Notes](release-notes-v2.15.md) |
| v2.14 | Scoped activity investigation | [Readiness](v2.14-readiness.md) | [Notes](release-notes-v2.14.md) |
| v2.13 | Gameplay activity timeline | [Readiness](v2.13-readiness.md) | [Notes](release-notes-v2.13.md) |
| v2.12 | Latest round overview | [Readiness](v2.12-readiness.md) | [Notes](release-notes-v2.12.md) |
| v2.11 | [Game-Event Pilot](v2.11-game-event-pilot.md) | - | - |
| v2.10 | Game events and sandbox agent | [Readiness](v2.10-readiness.md) | [Notes](release-notes-v2.10.md) |

## Control plane foundation

| Milestone | Scope and evidence | Readiness | Notes |
| --- | --- | --- | --- |
| v2.9 | Recent activity | [Readiness](v2.9-readiness.md) | [Notes](release-notes-v2.9.md) |
| v2.8 | Server trends | [Readiness](v2.8-readiness.md) | [Notes](release-notes-v2.8.md) |
| v2.7 | Incident investigation | [Readiness](v2.7-readiness.md) | [Notes](release-notes-v2.7.md) |
| v2.6 | Fleet triage | [Readiness](v2.6-readiness.md) | [Notes](release-notes-v2.6.md) |
| v2.5 | Guarded server lifecycle | [Readiness](v2.5-readiness.md) | [Notes](release-notes-v2.5.md) |
| v2.4 | [Availability Evidence Exporter](v2.4-availability-evidence-exporter.md), [External Availability Monitoring](v2.4-external-availability-monitoring.md), [Public Dashboard Deployment](v2.4-public-dashboard-deployment.md), [Reader Portal](v2.4-reader-portal.md), [Synthetic Monitoring Provider Decision](v2.4-synthetic-monitoring-provider-decision.md), [Synthetic Monitoring Rollout](v2.4-synthetic-monitoring-rollout.md) | [Readiness](v2.4-readiness.md) | [Notes](release-notes-v2.4.md) |
| v2.3 | [Controlled Game-Server Baseline](v2.3-controlled-gameserver-baseline.md), [Game-Server Provider Decision](v2.3-gameserver-provider-decision.md), [Reference Production Deployment Plan](v2.3-production-deployment.md) | [Readiness](v2.3-readiness.md) | [Notes](release-notes-v2.3.md) |
| v2.2 | [RCON Response Reliability](v2.2-rcon-response-reliability.md) | [Readiness](v2.2-readiness.md) | [Notes](release-notes-v2.2.md) |
| v2.1 | Dead-letter recovery | [Readiness](v2.1-readiness.md) | [Notes](release-notes-v2.1.md) |
| v2 | [Alert Delivery And Transactional Outbox](v2-alert-outbox.md) | [Readiness](v2-readiness.md) | [Notes](release-notes-v2.md) |
| v1.1 | Container and deployment checks | [Readiness](v1.1-readiness.md) | [Notes](release-notes-v1.1.md) |
| v1 | Control plane MVP | [Readiness](v1-readiness.md) | [Notes](release-notes-v1.md) |
