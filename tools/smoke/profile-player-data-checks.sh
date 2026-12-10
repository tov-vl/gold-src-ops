#!/usr/bin/env bash
set -e

report=${1:?Timing report path is required}
printf 'scenario\telapsedMs\texitCode\n' > "$report"

profile() {
    local scenario=$1 start end status=0
    shift
    start=${EPOCHREALTIME/./}
    "$@" || status=$?
    end=${EPOCHREALTIME/./}
    printf '%s\t%d\t%d\n' "$scenario" "$(((end - start) / 1000))" "$status" >> "$report"
    return "$status"
}

profile 'Recovery input validation' python3 -B ./tools/player-data-recovery/test-inputs.py
profile 'Recovery runner syntax' bash -n ./tools/player-data-recovery/run.sh
PYTHONDONTWRITEBYTECODE=1 profile 'Player data bundle' python3 ./tools/smoke/player-data-bundle.py
profile 'Player data capture' sudo bash ./tools/smoke/player-data-capture.sh
PYTHONDONTWRITEBYTECODE=1 profile 'Player data scheduling policy' python3 ./tools/smoke/player-data-schedule.py
profile 'Player data maintenance' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/player-data-maintenance.py
profile 'Player data uncertain operation' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/player-data-uncertain.py
profile 'Addon upgrade' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/addon-upgrade.py
PYTHONDONTWRITEBYTECODE=1 profile 'Addon runtime probe' python3 ./tools/smoke/addon-runtime-probe.py
PYTHONDONTWRITEBYTECODE=1 profile 'Release acceptance Python' python3 ./tools/smoke/release-acceptance.py
profile 'Release acceptance Node' node --test ./tools/smoke/release-acceptance.test.cjs
profile 'Addon upgrade runtime syntax' bash -n ./tools/smoke/game-addon-upgrade-runtime.sh
profile 'Addon upgrade guard syntax' bash -n ./ops/gameserver/addon-upgrade-guard.sh
PYTHONDONTWRITEBYTECODE=1 profile 'Player data monitor' python3 ./tools/smoke/player-data-monitor.py
PYTHONDONTWRITEBYTECODE=1 profile 'Game event agent monitor' python3 ./tools/smoke/agent-monitor.py
PYTHONDONTWRITEBYTECODE=1 profile 'Storage monitor' python3 ./tools/smoke/storage-monitor.py
PYTHONDONTWRITEBYTECODE=1 profile 'Host resource monitor' python3 ./tools/smoke/resource-monitor.py
profile 'Agent dashboard' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/agent-monitor-dashboard.py
profile 'Agent alerts dashboard' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/agent-monitor-dashboard.py --alerts
profile 'Storage dashboard' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/agent-monitor-dashboard.py --storage
profile 'Overview dashboard' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/agent-monitor-dashboard.py --overview
profile 'Resources dashboard' sudo env PYTHONDONTWRITEBYTECODE=1 python3 ./tools/smoke/agent-monitor-dashboard.py --resources
profile 'Player data monitor units' systemd-analyze verify ./ops/production/systemd/goldsrcops-player-data-monitor.service ./ops/production/systemd/goldsrcops-player-data-monitor.timer
profile 'Game event agent monitor units' systemd-analyze verify ./ops/production/systemd/goldsrcops-game-event-agent-monitor.service ./ops/production/systemd/goldsrcops-game-event-agent-monitor.timer
profile 'Storage monitor units' systemd-analyze verify ./ops/production/systemd/goldsrcops-game-host-storage-monitor.service ./ops/production/systemd/goldsrcops-game-host-storage-monitor.timer
profile 'Host resource monitor units' systemd-analyze verify ./ops/production/systemd/goldsrcops-game-host-resource-monitor.service ./ops/production/systemd/goldsrcops-game-host-resource-monitor.timer
PYTHONDONTWRITEBYTECODE=1 profile 'Player data monitor stack' python3 ./tools/smoke/player-data-monitor-stack.py
PYTHONDONTWRITEBYTECODE=1 profile 'Owner notifications' python3 ./tools/smoke/owner-notifications.py
PYTHONDONTWRITEBYTECODE=1 profile 'Monitoring watchdog' python3 ./tools/smoke/monitoring-watchdog.py
profile 'Player data schedule smoke' sudo bash ./tools/smoke/player-data-schedule.sh
profile 'Restic backup and Recover' pwsh -NoProfile -File ./tools/smoke/player-data-backup.ps1
profile 'Recovery runtime syntax' bash -n ./tools/smoke/game-player-data-recovery-runtime.sh
