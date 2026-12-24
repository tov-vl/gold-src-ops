#!/usr/bin/env bash
# No clients, outbound network, console listener or persistent player data.
set -Eeuo pipefail
ulimit -c 0
mode=$1
shift
source /inputs/invite.sh
source /inputs/stage.sh
if [[ $mode == dedicated && -f /inputs/goldsrcops_adaptive_rounds.amxx ]]; then
    cp /inputs/goldsrcops_adaptive_rounds.amxx "$amxx/plugins/"
    cp /inputs/plugins-goldsrcops-rounds.ini "$amxx/configs/"
fi
cp -R /preview/cstrike/. cstrike/
cp /reference/menu.amxx "$amxx/plugins/goldsrcops_map_menu.amxx"
player=goldsrcops_weapon_selection.amxx
events=goldsrcops_game_events.amxx
{
    if [[ $mode == cycle ]]; then printf '%s\n' "$events" "$player"; else printf '%s\n' "$player" "$events"; fi
    printf 'goldsrcops_map_menu.amxx\ngoldsrcops_team_spawns.amxx\n'
} > "$amxx/configs/plugins.ini"
bot=cstrike/addons/yapb
lan=1
case $mode in
    cold|cycle|policy-loss|expiry) ;;
    window)
        # A separate process replaces only its local plugin with the admission fixture.
        (
            cd "$amxx/scripting"
            export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
            chmod +x amxxpc
            cp /inputs/*.inc /inputs/goldsrcops_weapon_selection.sma include/
            cp /inputs/trial-window.sma .
            ./amxxpc trial-window.sma -iinclude "-o../plugins/$player" -E -d1 GOLDSRCOPS_TRIAL_PRACTICE=1
        )
        ;;
    dedicated) lan=0; sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg ;;
    no-graph) mv "$bot/data/graph/$1.graph" /tmp/absent.graph ;;
    no-dictionary) mv "$amxx/data/lang/goldsrcops-practice.txt" /tmp/absent.txt ;;
    no-names) mv "$bot/conf/lang/en_names.cfg" /tmp/absent-names.cfg ;;
    no-config) mv "$bot/conf/yapb.cfg" /tmp/absent.cfg ;;
    no-module) cp /reference/baseline.loader cstrike/addons/metamod/plugins.ini ;;
    old-producer) cp /reference/baseline.amxx "$amxx/plugins/$events" ;;
    startup) printf 'goldsrcops_practice_arm\ngoldsrcops_practice_enabled 1\nyb_quota 1\n' >> cstrike/server.cfg ;;
    *) exit 2 ;;
esac
# The paired guard refuses untracked files. The engine uid cannot write derived caches here.
chmod -R a-w "$bot"
check_tree() {
    [[ ! -w $bot && -z $(find "$bot" ! -type f ! -type d -print -quit) ]]
    find "$bot" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
}
check_tree > /tmp/initial.sha
source /inputs/console.sh
./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
    +ip 127.0.0.1 -port 27025 +sv_lan "$lan" +maxplayers 32 +map "$1" <&3 >> "$log" 2>&1 &
pid=$!
index=0
for level in "$@"; do
    if (( index )); then
        : > "$log"
        send "changelevel $level"
    fi
    index=$((index+1))
    wait_for 'Executing AMX Mod X Configuration File' 16
    if [[ $level == de_train || $level == de_dust2 ]]; then
        wait_for 'PRACTICE_HOST ready=' 6
    fi
    # Observe past YaPB's default five-second join delay, including cold failure cases.
    sleep 5.3
    if [[ -f "$amxx/configs/plugins-goldsrcops-rounds.ini" ]]; then
        send goldsrcops_rounds_status
        wait_for 'ADAPTIVE_GATE version=1 blocked=0' 5
    fi
    send status 'meta list' sv_lan goldsrcops_weapons_status goldsrcops_stats_status goldsrcops_maps_status \
        goldsrcops_events_status goldsrcops_practice_status 'echo COLD_CHECK'
    wait_for COLD_CHECK 5
    send 'goldsrcops_practice_enabled 1'
    if [[ $mode != no-module ]]; then send 'yb_quota 1' 'yb_quota_mode match' yb_quota_mode; fi
    send goldsrcops_practice_status 'echo STALE_CHECK'
    wait_for STALE_CHECK 5
    if [[ $mode == window ]]; then send test_practice_layout; fi
    arm=''
    if [[ ($level == de_train || $level == de_dust2) && $mode != no-* && $mode != old-producer ]]; then
        if [[ $mode == dedicated ]]; then invite 989898 reject-invalid; else invite 989898; fi
    else
        # A broken or unsupported host must refuse even a fresh challenge.
        send 'goldsrcops_practice_arm challenge'
    fi
    send goldsrcops_practice_status 'echo ARM_CHECK'
    wait_for ARM_CHECK 5
    if [[ $mode == window ]]; then
        send test_practice_layout test_practice_window test_practice_layout 'echo REARMED'
        wait_for REARMED 4
    fi
    if [[ $mode == expiry ]]; then
        sleep 61
    elif [[ $mode == policy-loss ]]; then
        send 'yb_join_after_player 0'
        send 'echo POLICY_CHANGED'
        wait_for POLICY_CHANGED 4
        sleep 0.4
    elif [[ $mode != cycle ]]; then
        send 'goldsrcops_practice_enabled 0'
    fi
    if [[ -n $arm && $mode != cycle ]]; then
        send "$arm" 'echo REPLAY_CHECK'
        wait_for REPLAY_CHECK 4
        [[ $(sed -n '/^ARM_CHECK/,$p' "$log" | grep -c '^PRACTICE_ARM rejected=1') == 1 ]]
    fi
    send goldsrcops_practice_status 'echo END_CHECK'
    wait_for END_CHECK 5
    printf 'OBSERVED %s %s\n' "$index" "$level"
    if [[ -f "$amxx/configs/plugins-goldsrcops-rounds.ini" ]]; then grep -E '^ADAPTIVE_(GATE|READY) ' "$log"; fi
    if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|ML_[A-Z]*NOTFOUND|invalid (player|entity)|errors=[1-9]' "$log"; then
        tail -n 40 "$log"
        exit 1
    fi
    grep -v '^PRACTICE_CHALLENGE ' "$log" | grep -Ei '^(PRACTICE_|[A-Z_]+_STATUS |\[GoldSrcOps\] enabled=|TEAM_SPAWNS |map |players |COLD_CHECK|STALE_CHECK|ARM_CHECK|END_CHECK)|"sv_lan"|"yb_quota_mode"|WINDOW_PROOF|YaPB|^.*unknown command'
done
send quit
wait "$pid"
shopt -s dotglob nullglob
pending=("$spool"/* "$amxx"/logs/error_*.log)
[[ -d $spool && ${#pending[@]} == 0 ]]
for path in "$vault"/*.vault; do
    stem=$(basename "$path" .vault)
    [[ -s $path && ! -s $vault/$stem.journal && $(stat -c %s "$path") -le 1536 ]]
    printf 'VAULT %s %s\n' "$stem" "$(base64 -w0 "$path")"
done
check_tree > /tmp/final.sha
cmp /tmp/initial.sha /tmp/final.sha
echo TRIAL_FINISHED
