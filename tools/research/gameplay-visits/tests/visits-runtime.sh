#!/usr/bin/env bash
# Synthetic data in a disposable, networkless Engine Smoke instance only.
set -Eeuo pipefail
ulimit -c 0
mode=$1
level=$2
source /inputs/stage.sh
(
    cd "$amxx/scripting"
    chmod +x amxxpc
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    cp /inputs/visit-counters.inc /inputs/visit-pilot.inc include/
    cp /inputs/visit-*.sma /inputs/goldsrcops_{visits,adaptive_rounds,game_events}.sma .
    compile() {
        ./amxxpc "$1.sma" -iinclude -E -o"../plugins/$1.amxx" "${@:2}"
    }
    if [[ $mode == pilot-* ]]; then
        compile goldsrcops_visits VISITS_PILOT=1
    elif [[ $mode == steam-* ]]; then
        compile goldsrcops_visits VISITS_STEAM_LAB=1
    else
        compile goldsrcops_visits
    fi
    if [[ $mode == pilot-* ]]; then
        cp /inputs/goldsrcops_adaptive_rounds.amxx ../plugins/
        echo '7753952a2c4ab89adfdb990599317b7ef30f705973ab7f661c6c9e712352215b  ../plugins/goldsrcops_adaptive_rounds.amxx' | sha256sum -c
    else
        compile goldsrcops_adaptive_rounds
    fi
    compile goldsrcops_game_events
    if [[ $mode == unit ]]; then
        printf 'OBSERVER_STOCK %s\n' "$(base64 -w0 ../plugins/goldsrcops_visits.amxx)"
        ./amxxpc goldsrcops_visits.sma VISITS_PRACTICE=1 -iinclude -E -opractice-observer.amxx
        printf 'OBSERVER_PRACTICE %s\n' "$(base64 -w0 practice-observer.amxx)"
        ./amxxpc goldsrcops_visits.sma VISITS_STEAM_LAB=1 -iinclude -E -osteam-observer.amxx
        printf 'OBSERVER_STEAM %s\n' "$(base64 -w0 steam-observer.amxx)"
        ./amxxpc goldsrcops_visits.sma VISITS_PILOT=1 -iinclude -E -opilot-observer.amxx
        printf 'OBSERVER_PILOT %s\n' "$(base64 -w0 pilot-observer.amxx)"
        compile visit-unit
        compile visit-lan-witness
    elif [[ $mode == steam-* ]]; then
        cp /inputs/steam-witness.sma .
        compile steam-witness
    elif [[ $mode =~ ^pilot-(stock|refuse|absent|grant|silent|wait-stop|wait-slot)$ ]]; then
        compile visit-driver
    elif [[ $mode == pilot-* ]]; then
        compile visit-fixture VISITS_PILOT=1
        compile visit-driver TEST_VISITS=1
    elif [[ $mode == stock || $mode == refuse || $mode == disabled ]]; then
        compile visit-driver
    else
        compile visit-fixture
        compile visit-driver TEST_VISITS=1
    fi
)
cp /inputs/goldsrcops_weapon_selection.amxx "$amxx/plugins/"
{
    printf '%s\n' goldsrcops_weapon_selection.amxx goldsrcops_team_spawns.amxx \
        goldsrcops_adaptive_rounds.amxx goldsrcops_game_events.amxx
    case $mode in
        unit) echo visit-unit.amxx ;;
        steam-refuse) echo goldsrcops_visits.amxx ;;
        steam-seal) printf '%s\n' goldsrcops_visits.amxx steam-witness.amxx ;;
        stock|refuse|disabled|pilot-stock|pilot-refuse|pilot-absent|pilot-grant|pilot-silent|pilot-wait-*)
            printf '%s\n' goldsrcops_visits.amxx visit-driver.amxx ;;
        *) printf '%s\n' visit-fixture.amxx visit-driver.amxx ;;
    esac
} > "$amxx/configs/plugins.ini"
source /inputs/console.sh
lan=1
bind=(+ip 127.0.0.1)
if [[ $mode == pilot-* ]]; then
    # Production-shaped binding only inside an isolated loopback namespace.
    [[ $(ls /sys/class/net) == lo ]]
    bind=(-ip 0.0.0.0)
fi
if [[ $mode == steam-* || $mode == pilot-* ]]; then
    lan=0
    sed -i 's/^sv_lan 1$/sv_lan 0/' cstrike/server.cfg
fi
./hlds_linux -norestart -nobreakpad -insecure -nomaster -game cstrike -console -strictportbind \
    "${bind[@]}" -port 27025 +sv_lan "$lan" +maxplayers 32 +map "$level" <&3 > "$log" 2>&1 &
pid=$!
wait_for 'Executing AMX Mod X Configuration File' 16
send goldsrcops_weapons_status
wait_for 'WEAPON_SELECTION_STATUS version=0.43.0 enabled=1' 6
case $mode in
    pilot-*)
        source /inputs/pilot-runtime.sh
        ;;
    unit)
        send test_visit_units
        wait_for VISITS_TEST 5
        ;;
    refuse|steam-refuse)
        send 'sv_lan 0' goldsrcops_visits_begin
        wait_for VISITS_REFUSED 5
        ;;
    steam-seal)
        send goldsrcops_visits_begin
        wait_for VISITS_STARTED 5
        send visit_fixture_admit visit_fixture_leave 'visit_fixture_map extra' visit_fixture_read
        wait_for 'WITNESS_ROSTER train=0 connected=0 active=0' 5
        if grep -Eq '^WITNESS_(ADMITTED|LEAVE|CHANGE)' "$log"; then exit 1; fi
        send 'visit_fixture_private 0'
        wait_for VISITS_DROPS 5
        ;;
    disabled)
        send test_visit_driver goldsrcops_visits_begin
        wait_for VISITS_REFUSED 5
        wait_for DRIVER_READY 5
        send goldsrcops_visits_end
        ;;
    late|interrupted)
        send goldsrcops_visits_begin
        wait_for VISITS_STARTED 5
        # A long idle window and a later spawn straddle the first minute.
        if [[ $mode == late ]]; then sleep 58.7; fi
        send test_visit_wait
        wait_for DRIVER_WAITING 4
        if [[ $mode == interrupted ]]; then
            sleep 1.1
            send test_visit_gap
            wait_for VISITS_DROPS 4
        fi
        wait_for DRIVER_FINISHED 15
        send goldsrcops_visits_end
        wait_for VISITS_DROPS 4
        ;;
    *)
        send goldsrcops_visits_begin
        wait_for VISITS_STARTED 5
        send test_visit_driver
        wait_for DRIVER_READY 6
        case $mode in
            map)
                send test_visit_map
                wait_for VISITS_DROPS 8
                send 'echo CHECK_SECOND_MAP'
                wait_for CHECK_SECOND_MAP 8
                [[ $(grep -c 'ADAPTIVE_READY hooks=5' "$log") == 2 ]]
                ;;
            loss) send 'sv_lan 0' ;;
            gap|drift|owner|reversal) send "test_visit_$mode" goldsrcops_visits_end ;;
            callback)
                send test_visit_callback
                wait_for 'DRIVER_CALLBACK preserved=1' 4
                send goldsrcops_visits_end
                ;;
            minute)
                send test_visit_minute
                wait_for DRIVER_MINUTE 68
                send goldsrcops_visits_end
                ;;
            *) send goldsrcops_visits_end goldsrcops_visits_end goldsrcops_visits_begin ;;
        esac
        wait_for VISITS_DROPS 6
        ;;
esac
if [[ $mode == pilot-reference || $mode == pilot-expiry ]]; then
    send goldsrcops_events_status 'echo PILOT_EVENTS'
    wait_for PILOT_EVENTS 5
    grep -F '[GoldSrcOps] enabled=1 pending=5 max_pending=1000 emitted=5 failed=0 ' "$log"
fi
send quit
wait "$pid"
if [[ $mode == pilot-* ]]; then
    if grep -Eq 'VISITS_(V1|PLAY|CS|DROPS)|window_cs=|first_spawn=|saw_gate=|stages=' "$log"; then
        echo 'Unexpected aggregate on the game console'
        exit 1
    fi
fi
grep -E '^(VISITS_|ADAPTIVE_|DRIVER_)' "$log"
if grep -Eqi 'Run time error|Native error|Host_Error|FATAL ERROR|bad load|load fails|invalid (player|entity)|errors=[1-9]' "$log" ||
    compgen -G "$amxx/logs/error_*.log" >/dev/null; then
    tail -n 50 "$log"
    exit 1
fi
shopt -s nullglob dotglob
records=("$spool"/*)
[[ -d $spool ]]
if [[ $mode == pilot-reference || $mode == pilot-expiry ]]; then
    # Five ordinary timeouts on Dust2 with the pinned 2.5-minute rounds.
    [[ ${#records[@]} == 5 ]]
    for i in "${!records[@]}"; do
        file=${records[i]}
        [[ -f $file && ! -L $file && $file == *.json && $(stat -c %s "$file") -le 4096 ]]
        printf 'EVENT clock%d %s %s\n' "$i" "$(basename "$file")" "$(base64 -w0 "$file")"
    done
else
    [[ ${#records[@]} == 0 ]]
fi
for stem in goldsrcops-player-stats-v1 goldsrcops-player-preferences-v1; do
    [[ -s $vault/$stem.vault && ! -s $vault/$stem.journal && $(stat -c %s "$vault/$stem.vault") -le 1536 ]]
    printf 'VAULT %s %s\n' "$stem" "$(base64 -w0 "$vault/$stem.vault")"
done
