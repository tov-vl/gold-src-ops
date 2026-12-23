#!/usr/bin/env bash
# Run only inside the networkless Engine Smoke image.
set -Eeuo pipefail
ulimit -c 0
source /inputs/stage.sh
if [[ $1 == build ]]; then
    cd "$amxx/scripting"
    chmod +x amxxpc
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    cp /inputs/goldsrcops_adaptive_rounds.sma .
    ./amxxpc goldsrcops_adaptive_rounds.sma GOLDSRCOPS_ROUNDS_HOST=1 -d1 -iinclude -E -orounds.amxx
    printf 'HOST_BINARY '
    base64 -w0 rounds.amxx
    echo
    exit 0
fi
cp /inputs/goldsrcops_weapon_selection.amxx "$amxx/plugins/"
cp /inputs/goldsrcops_adaptive_rounds.amxx "$amxx/plugins/"
cp /inputs/plugins-goldsrcops-rounds.ini "$amxx/configs/"
printf '%s\n' goldsrcops_weapon_selection.amxx goldsrcops_team_spawns.amxx > "$amxx/configs/plugins.ini"
sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg
source /inputs/console.sh
./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
    -ip 0.0.0.0 -port 27025 +maxplayers 32 +map "$1" <&3 > "$log" 2>&1 &
pid=$!
wait_for 'Executing AMX Mod X Configuration File' 16
send goldsrcops_rounds_status goldsrcops_weapons_status
wait_for 'ADAPTIVE_STATUS version=' 5
wait_for 'WEAPON_SELECTION_STATUS version=0.42.0 enabled=1' 5
send quit
wait "$pid"
grep '^ADAPTIVE_' "$log"
if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|invalid (player|entity)|errors=[1-9]' "$log" ||
    compgen -G "$amxx/logs/error_*.log" >/dev/null; then
    tail -n 75 "$log"
    exit 1
fi
