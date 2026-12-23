#!/usr/bin/env bash
# Isolated synthetic teams. The combined profile must keep YaPB disarmed.
set -Eeuo pipefail
ulimit -c 0
level=$2
source /inputs/stage.sh
flags=()
bind=(+ip 127.0.0.1)
if [[ $1 == admin-host || $1 == combined ]]; then
    flags=(GOLDSRCOPS_ROUNDS_HOST=1)
    bind=(-ip 0.0.0.0)
    sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg
fi
if [[ $1 == combined ]]; then flags+=(GOLDSRCOPS_ROUNDS_PRACTICE=1); fi
(
    cd "$amxx/scripting"
    chmod +x amxxpc
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    cp /inputs/{admin-test,goldsrcops_adaptive_rounds}.sma .
    ./amxxpc admin-test.sma "${flags[@]}" -iinclude -E -o../plugins/admin-test.amxx
)
cp /inputs/goldsrcops_weapon_selection.amxx "$amxx/plugins/"
printf '%s\n' goldsrcops_weapon_selection.amxx goldsrcops_team_spawns.amxx admin-test.amxx > "$amxx/configs/plugins.ini"
if [[ $1 == combined ]]; then
    cp -R /preview/cstrike/. cstrike/
    cp /reference/menu.amxx "$amxx/plugins/goldsrcops_map_menu.amxx"
    printf '%s\n' goldsrcops_game_events.amxx goldsrcops_map_menu.amxx >> "$amxx/configs/plugins.ini"
    chmod -R a-w cstrike/addons/yapb
fi
source /inputs/console.sh
./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
    "${bind[@]}" -port 27025 +maxplayers 32 +map "$level" <&3 > "$log" 2>&1 &
pid=$!
wait_for 'Executing AMX Mod X Configuration File' 16
if [[ $1 == combined ]]; then
    wait_for 'PRACTICE_HOST ready=1' 6
    send goldsrcops_rounds_status goldsrcops_practice_status
    wait_for 'ADAPTIVE_GATE version=1 blocked=0' 5
    wait_for 'PRACTICE_STATUS requested=0 phase=off reason=disabled quota=0 bots=0 owned_restart=0 scoring=1' 5
fi
send goldsrcops_weapons_status test_round_admin
wait_for 'ADAPTIVE_ADMIN complete=1' 90
if [[ $1 == combined ]]; then
    # The unmodified controller sees the four synthetic participants as bots.
    send goldsrcops_practice_status test_round_release
    wait_for 'phase=off reason=disabled quota=0 bots=4 owned_restart=0 scoring=1' 4
    wait_for 'ADAPTIVE_EMPTY players=0' 4
    send goldsrcops_rounds_status goldsrcops_practice_status 'echo MATCH_COMPLETE'
    wait_for MATCH_COMPLETE 5
    [[ $(grep -c '^ADAPTIVE_GATE version=1 blocked=0' "$log") == 2 ]]
    [[ $(grep -c '^PRACTICE_STATUS requested=0 phase=off reason=disabled quota=0 bots=0 owned_restart=0 scoring=1' "$log") == 2 ]]
    ! grep -q '^PRACTICE_START' "$log" || exit 1
fi
send quit
wait "$pid"
grep -q 'WEAPON_SELECTION_STATUS version=0.42.0 enabled=1' "$log"
grep '^ADAPTIVE_' "$log"
if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|invalid (player|entity)|errors=[1-9]' "$log" ||
    compgen -G "$amxx/logs/error_*.log" >/dev/null; then
    tail -n 75 "$log"
    exit 1
fi
