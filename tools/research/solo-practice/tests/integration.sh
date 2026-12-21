#!/usr/bin/env bash
# Synthetic inputs only. Called inside the networkless Engine Smoke container.
set -Eeuo pipefail
ulimit -c 0
mode=$1
if [[ $1 == rollback ]]; then
    mode=stop
    source /inputs/rollback.sh
fi
level=$2
order=$3
export HOME=/tmp
mkdir /tmp/server
cd /tmp/server
cp -R /hlds/. .
cp -R /inputs/rehlds/bin/linux32/. .
cp -R /inputs/regamedll/bin/linux32/cstrike/. cstrike/
cp -R /inputs/metamod/addons/. cstrike/addons/
tar -xzf /inputs/amxx.tar.gz -C cstrike
tar -xzf /inputs/cstrike.tar.gz -C cstrike
cp /inputs/steamclient.so .
mkdir -p "$HOME/.steam/sdk32"
cp steamclient.so "$HOME/.steam/sdk32/"
export LD_LIBRARY_PATH="$PWD"
amxx=cstrike/addons/amxmodx
spool=$amxx/data/goldsrcops-spool/incoming
vault=$amxx/data/vault
mkdir -p "$vault" "$spool" "$amxx/configs/plugins"
cp /inputs/*.vault "$vault/"
cp -R /inputs/reapi/addons/amxmodx/scripting/include/. "$amxx/scripting/include/"
cp /inputs/nvault_amxx_i386.so /inputs/reapi/addons/amxmodx/modules/reapi_amxx_i386.so "$amxx/modules/"
cp /inputs/goldsrcops-{map-menu,player-menu}.txt "$amxx/data/lang/"
cp /inputs/goldsrcops-weapon-selection.cfg "$amxx/configs/plugins/"
printf 'goldsrcops_maps_enabled 1\n' > "$amxx/configs/plugins/goldsrcops-map-menu.cfg"
cp /inputs/goldsrcops_team_spawns.amxx "$amxx/plugins/"
printf 'linux addons/amxmodx/dlls/amxmodx_mm_i386.so\n' > cstrike/addons/metamod/plugins.ini
printf 'fakemeta\nreapi\nhamsandwich\nnvault\n' > "$amxx/configs/modules.ini"
sed -i 's|^gamedll_linux .*|gamedll_linux "addons/metamod/metamod_i386.so"|' cstrike/liblist.gam
printf '%s\n' de_dust2 de_inferno de_nuke de_train cs_office > cstrike/goldsrcops-mapcycle.txt
cp /inputs/fast-reentry-loadout-v1.cfg cstrike/goldsrcops-fast-reentry-v1.cfg
printf 'sv_lan 1\nsv_allowdownload 0\nsv_allowupload 0\nexec goldsrcops-fast-reentry-v1.cfg\ngoldsrcops_events_enabled 1\n' > cstrike/server.cfg
if [[ $1 == rollback ]]; then
    retain_profile
fi
if [[ $mode != no-dictionary ]]; then
    cp /inputs/goldsrcops-practice.txt "$amxx/data/lang/"
fi
if [[ $mode != baseline && ($level == de_train || $level == de_dust2) ]]; then
    printf 'gso_lab_readiness 1\n' >> cstrike/server.cfg
fi
case $mode in
    baseline|private|off) ;;
    *)
        cp -R /inputs/addons/yapb cstrike/addons/
        if [[ $mode == no-graph ]]; then
            mv "cstrike/addons/yapb/data/graph/$level.graph" /tmp/excluded.graph
        fi
        printf 'linux addons/yapb/bin/yapb.so\n' >> cstrike/addons/metamod/plugins.ini
        ;;
esac
(
    cd "$amxx/scripting"
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    chmod +x amxxpc
    cp /inputs/*.inc /inputs/goldsrcops_weapon_selection.sma include/
    cp /inputs/{integration-player,goldsrcops_game_events,goldsrcops_map_menu,goldsrcops_weapon_selection}.sma .
    compile() {
        ./amxxpc "$1.sma" -iinclude "-o../plugins/$2.amxx" -E "${@:3}"
    }
    compile goldsrcops_map_menu goldsrcops_map_menu
    if [[ $1 == rollback ]]; then
        compile goldsrcops_game_events goldsrcops_game_events
        cp ../plugins/goldsrcops_game_events.amxx /tmp/original/
    fi
    if [[ $mode == baseline || $mode == old-producer ]]; then
        compile goldsrcops_game_events goldsrcops_game_events
    else
        compile goldsrcops_game_events goldsrcops_game_events GOLDSRCOPS_PRIVATE_PRACTICE=1
    fi
    case $mode in
        baseline) cp /inputs/goldsrcops_weapon_selection.amxx ../plugins/ ;;
        private|ready) compile goldsrcops_weapon_selection goldsrcops_weapon_selection GOLDSRCOPS_PRIVATE_PRACTICE=1 ;;
        *) compile integration-player goldsrcops_weapon_selection GOLDSRCOPS_PRIVATE_PRACTICE=1 ;;
    esac
)
if [[ ${4:-} == export && ( $mode == baseline || $mode == ready ) ]]; then
    cp "$amxx/plugins/goldsrcops_game_events.amxx" "/export/$mode.events"
    cp "$amxx/plugins/goldsrcops_weapon_selection.amxx" "/export/$mode.player"
    cp cstrike/addons/metamod/plugins.ini "/export/$mode.loader"
fi
player=goldsrcops_weapon_selection.amxx
events=goldsrcops_game_events.amxx
{
    if [[ $order == player ]]; then printf '%s\n' "$player" "$events"; else printf '%s\n' "$events" "$player"; fi
    printf 'goldsrcops_map_menu.amxx\ngoldsrcops_team_spawns.amxx\n'
} > "$amxx/configs/plugins.ini"
chmod +x hlds_linux
mkfifo /tmp/practice-console
exec 3<>/tmp/practice-console
log=/tmp/practice.log
trap 'if [[ -f $log ]]; then tail -n 75 "$log"; fi' ERR
wait_for() {
    local end=$((SECONDS + $2))
    until grep -Fq "$1" "$log"; do
        if ! kill -0 "$pid" || (( SECONDS >= end )) || grep -Eqi 'INTEGRATION_FAILED|Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails' "$log"; then
            echo "FAILED waiting for $1"
            return 1
        fi
        sleep 0.05
    done
}
send() { printf '%s\n' "$@" >&3; }
boot() {
    ./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
        +ip 127.0.0.1 -port 27025 +sv_lan 1 +maxplayers 32 +map "$level" <&3 > "$log" 2>&1 &
    pid=$!
    wait_for 'Executing AMX Mod X Configuration File' 16
    if [[ $mode != baseline && ($level == de_train || $level == de_dust2) ]]; then
        wait_for 'PRACTICE_HOST ready=' 6
    fi
    send 'echo CHECK_CONFIG'
    wait_for CHECK_CONFIG 6
}
finish() {
    send quit
    wait "$pid"
    grep -E '^(PRACTICE_|PROBE_|[A-Z_]+_STATUS |\[GoldSrcOps\] enabled=|TEAM_SPAWNS )' "$log"
    if grep -Eqi 'INTEGRATION_FAILED|Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|ML_[A-Z]*NOTFOUND|invalid (player|entity)|errors=[1-9]' "$log" || compgen -G "$amxx/logs/error_*.log" >/dev/null; then
        tail -n 75 "$log"
        exit 1
    fi
}
shopt -s nullglob dotglob
empty_spool() {
    local entries=("$spool"/*)
    if [[ ! -d $spool || ${#entries[@]} != 0 ]]; then
        echo 'FAILED unexpected spool contents'
        return 1
    fi
}
take_event() {
    local records=("$spool"/*)
    [[ ${#records[@]} == 1 && ${records[0]} == *.json && -f ${records[0]} ]]
    [[ $(stat -c %s "${records[0]}") -le 4096 ]]
    printf 'EVENT %s %s %s\n' "$1" "$(basename "${records[0]}")" "$(base64 -w0 "${records[0]}")"
    mv "${records[0]}" "/tmp/$1.json"
}
if [[ $1 == rollback ]]; then
    rehearse_install
fi
boot
send goldsrcops_weapons_status goldsrcops_maps_status goldsrcops_stats_status goldsrcops_events_status
if [[ $mode != baseline ]]; then send goldsrcops_practice_status; fi
send 'echo CHECK_START'
wait_for CHECK_START 4
empty_spool
if [[ $mode == baseline || $mode == private || $mode == ready ]]; then
    if [[ $mode == ready ]]; then
        send 'goldsrcops_practice_enabled 1' goldsrcops_practice_status
        wait_for 'requested=1 phase=waiting reason=admission' 4
        send 'goldsrcops_practice_enabled 0' goldsrcops_practice_status 'echo CHECK_STOP'
        wait_for CHECK_STOP 4
    fi
    finish
    empty_spool
else
    send "test_practice_begin $mode"
    wait_for PROBE_CLEAN 41
    send goldsrcops_events_status 'echo CHECK_CLEAN'
    wait_for CHECK_CLEAN 4
    empty_spool
    send test_practice_round
    outcome=elimination
    if [[ $mode == stop || $mode == handoff || $mode == partial || $mode == fall ]]; then
        wait_for PROBE_ELIMINATION 31
        send goldsrcops_events_status 'echo CHECK_FIRST_ROUND'
        wait_for CHECK_FIRST_ROUND 4
        take_event elimination
        send test_practice_defuse
        outcome=defuse
    fi
    wait_for PROBE_DONE 40
    send goldsrcops_events_status 'echo CHECK_END'
    wait_for CHECK_END 4
    finish
    take_event "$outcome"
fi
for stem in goldsrcops-player-stats-v1 goldsrcops-player-preferences-v1; do
    [[ -s $vault/$stem.vault && ! -s $vault/$stem.journal && $(stat -c %s "$vault/$stem.vault") -le 1536 ]]
    printf 'VAULT %s %s\n' "$stem" "$(base64 -w0 "$vault/$stem.vault")"
done
if [[ $mode != baseline && $mode != private && $mode != ready ]]; then
    log=/tmp/readback.log
    boot
    if [[ $mode == stop || $mode == handoff || $mode == fall ]]; then send 'test_practice_verify choice'; else send 'test_practice_verify original'; fi
    wait_for PROBE_DURABLE 5
    finish
    empty_spool
    echo READBACK_OK
fi
if [[ $1 == rollback ]]; then
    rehearse_rollback
fi
echo INTEGRATION_FINISHED
