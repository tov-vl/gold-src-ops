#!/usr/bin/env bash
# No network, no YaPB, stock storage addon, one independent test plugin.
set -Eeuo pipefail
ulimit -c 0
level=$2
source /inputs/stage.sh
flags=()
bind=(+ip 127.0.0.1)
if [[ $1 == admin-host ]]; then
    flags=(GOLDSRCOPS_ROUNDS_HOST=1)
    bind=(-ip 0.0.0.0)
    sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg
fi
(
    cd "$amxx/scripting"
    chmod +x amxxpc
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    cp /inputs/{admin-test,goldsrcops_adaptive_rounds}.sma .
    ./amxxpc admin-test.sma "${flags[@]}" -iinclude -E -o../plugins/admin-test.amxx
)
cp /inputs/goldsrcops_weapon_selection.amxx "$amxx/plugins/"
printf '%s\n' goldsrcops_weapon_selection.amxx goldsrcops_team_spawns.amxx admin-test.amxx > "$amxx/configs/plugins.ini"
source /inputs/console.sh
./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
    "${bind[@]}" -port 27025 +maxplayers 32 +map "$level" <&3 > "$log" 2>&1 &
pid=$!
wait_for 'Executing AMX Mod X Configuration File' 16
send goldsrcops_weapons_status test_round_admin
wait_for 'ADAPTIVE_ADMIN complete=1' 90
send quit
wait "$pid"
grep -q 'WEAPON_SELECTION_STATUS version=0.42.0 enabled=1' "$log"
grep '^ADAPTIVE_' "$log"
if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|invalid (player|entity)|errors=[1-9]' "$log" ||
    compgen -G "$amxx/logs/error_*.log" >/dev/null; then
    tail -n 75 "$log"
    exit 1
fi
