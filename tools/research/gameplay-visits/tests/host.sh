#!/usr/bin/env bash
# The engine and both file transitions share one disposable Linux filesystem.
set -Eeuo pipefail
ulimit -c 0
[[ $(ls /sys/class/net) == lo && $(id -u) == 1000 ]]
server=/tmp/rehearsal/var/lib/goldsrc/server
if [[ $1 == seed ]]; then
    source /inputs/stage.sh
    [[ $PWD == /tmp/server && ! -e $server ]]
    sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg
    (
        cd "$amxx/scripting"
        chmod +x amxxpc
        export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
        for plugin in goldsrcops_map_menu goldsrcops_game_events; do
            cp "/inputs/$plugin.sma" .
            ./amxxpc "$plugin.sma" -d1 -iinclude -E -o"../plugins/$plugin.amxx"
        done
    )
    cp /inputs/goldsrcops_{weapon_selection,adaptive_rounds}.amxx "$amxx/plugins/"
    printf 'goldsrcops_game_events.amxx\n' > "$amxx/configs/plugins.ini"
    for item in maps:map_menu rounds:adaptive_rounds team-spawns:team_spawns weapons:weapon_selection; do
        printf 'goldsrcops_%s.amxx\n' "${item#*:}" > "$amxx/configs/plugins-goldsrcops-${item%:*}.ini"
    done
    [[ ! -e $amxx/plugins/goldsrcops_visits.amxx && ! -e $amxx/configs/plugins-goldsrcops-visits.ini ]]
    if grep -qi 'sockets' "$amxx/configs/modules.ini"; then exit 1; fi
    sha256sum "$amxx"/configs/{modules.ini,plugins*.ini,plugins/goldsrcops-*.cfg} \
        "$amxx"/data/lang/goldsrcops-*.txt "$amxx"/plugins/goldsrcops*.amxx \
        "$amxx"/modules/{sockets,nvault}_amxx_i386.so > /tmp/stock.sha256
    mkdir -p /tmp/rehearsal/var/lib/goldsrc
    cd /tmp
    mv /tmp/server "$server"
    echo 'VISITS_SEED verified'
    exit
fi
[[ $1 == staged || $1 == reboot || $1 == restored ]]
cd "$server"
export HOME=/tmp LD_LIBRARY_PATH="$PWD"
amxx=cstrike/addons/amxmodx
vault=$amxx/data/vault
spool=$amxx/data/goldsrcops-spool/incoming
sha256sum --strict -c --status /tmp/stock.sha256
source /inputs/console.sh
unlink /tmp/practice-console
trap 'echo "CHECK_FAILED line=$LINENO"; if [[ -f $log ]]; then grep -Ei "ADAPTIVE_|VISITS_|STATUS|Sockets|Fail|Error|Unknown|bad load" "$log" | tail -20; fi' ERR

check_idle() {
    local sockets=(/proc/net/tcp)
    if [[ -e /proc/net/tcp6 ]]; then sockets+=(/proc/net/tcp6); fi
    awk '$2 ~ /:9B3F$/ || $3 ~ /:9B3F$/ { used=1 } END { if (used) exit 1 }' "${sockets[@]}"
    [[ -d $spool && -z $(ls -A "$spool") ]]
}

check_map() {
    local level=$1 stage=$2 bomb=1
    if [[ $level == cs_office ]]; then bomb=0; fi
    wait_for "Mapchange to $level" 12
    wait_for 'Executing AMX Mod X Configuration File' 12
    send goldsrcops_weapons_status goldsrcops_maps_status goldsrcops_rounds_status goldsrcops_events_status
    if [[ $stage != restored ]]; then send goldsrcops_visits_status; fi
    send 'amxx plugins' 'amxx modules' "echo PROFILE_$level"
    wait_for "PROFILE_$level" 5
    local log=/tmp/current.log
    sed -n "/Mapchange to $level/,\$p" /tmp/practice.log > "$log"
    grep -Fq 'WEAPON_SELECTION_STATUS version=0.43.0 enabled=1' "$log"
    grep -Fq 'MAP_MENU_STATUS version=0.2.0 enabled=1 cycle_ready=1' "$log"
    grep -Fq 'ADAPTIVE_READY hooks=5' "$log"
    grep -Fq "ADAPTIVE_STATUS version=0.1.0 slots=32 lan=0 practice=0 bomb=$bomb" "$log"
    grep -Fq '[GoldSrcOps] enabled=1 pending=0 max_pending=1000 emitted=0 failed=0 ' "$log"
    if [[ $stage != restored ]]; then
        [[ $(grep -Fxc 'VISITS_PILOT active=0 waiting=0 consumed=0' "$log") == 1 ]]
        grep -Eqi 'sockets .*running' "$log"
    elif grep -Eqi 'sockets .*running|goldsrcops_visits|VISITS_' "$log"; then
        return 1
    fi
    check_idle
    echo "PROFILE $stage $level verified"
}

check_idle
./hlds_linux -norestart -nobreakpad -insecure -nomaster -game cstrike -console -strictportbind \
    -ip 0.0.0.0 -port 27025 +sv_lan 0 +maxplayers 32 +map de_train <&3 > "$log" 2>&1 &
pid=$!
check_map de_train "$1"
label=VAULT
if [[ $1 == restored ]]; then label=RESTORED; fi
if [[ $1 == staged ]]; then
    count=1
    for level in de_dust2 de_inferno de_nuke cs_office; do
        send "changelevel $level"
        wait_for "Mapchange to $level" 10
        end=$((SECONDS + 12))
        until [[ $(grep -Fc 'Executing AMX Mod X Configuration File' "$log") == $((count + 1)) ]]; do
            kill -0 "$pid"
            (( SECONDS < end ))
            sleep 0.05
        done
        check_map "$level" staged
        count=$((count + 1))
    done
fi
send quit
wait "$pid"
if [[ $1 == staged ]]; then
    [[ $(grep -c '^VISITS_' "$log") == 5 ]]
elif [[ $1 == reboot ]]; then
    [[ $(grep -c '^VISITS_' "$log") == 1 ]]
fi
if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|invalid (player|entity)|errors=[1-9]|VISITS_(SENT|STARTED|DISCARDED|V1|DROPS)|window_cs=|first_spawn=|saw_gate=|stages=' "$log" ||
    compgen -G "$amxx/logs/error_*.log" >/dev/null; then exit 1; fi
check_idle
sha256sum --strict -c --status /tmp/stock.sha256
for stem in goldsrcops-player-stats-v1 goldsrcops-player-preferences-v1; do
    [[ -s $vault/$stem.vault && ! -s $vault/$stem.journal && $(stat -c %s "$vault/$stem.vault") -le 1536 ]]
    printf '%s %s %s\n' "$label" "$stem" "$(base64 -w0 "$vault/$stem.vault")"
done
