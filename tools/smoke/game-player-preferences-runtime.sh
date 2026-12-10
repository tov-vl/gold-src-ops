#!/usr/bin/env bash
set -Eeuo pipefail

# Verified archives are extracted by engine-ci.py. Only synthetic evidence is exported.
# The host enforces no network, no published ports, two CPUs, 1 GiB and a 600s deadline.
mark_engine_timing() {
    local uptime idle
    if [[ -f /inputs/engine-timing ]] && read -r uptime idle < /proc/uptime; then
        printf '%s\t%s\t%s\n' "$1" "$2" "$uptime" >> /evidence/engine-timings.tsv || true
    fi
}

mark_engine_timing setup_begin -
ulimit -c 0
mkdir /server
cp -a /hlds/. /server/
cp -a /inputs/rehlds/bin/linux32/. /server/
cp -a /inputs/regamedll/bin/linux32/cstrike/. /server/cstrike/
cp -a /inputs/amxx/. /server/cstrike/
if [[ -f /inputs/nvault_amxx_i386.so ]]; then
    cp /inputs/nvault_amxx_i386.so /server/cstrike/addons/amxmodx/modules/nvault_amxx_i386.so
fi
cp -a /inputs/cstrike/. /server/cstrike/
cp -a /inputs/metamod/addons/. /server/cstrike/addons/
cp -a /inputs/reapi/addons/. /server/cstrike/addons/
cp /repo/samples/amxmodx-weapon-selection/goldsrcops-player-menu.txt /server/cstrike/addons/amxmodx/data/lang/
printf 'linux addons/amxmodx/dlls/amxmodx_mm_i386.so\n' > /server/cstrike/addons/metamod/plugins.ini
printf 'reapi\nfakemeta\nhamsandwich\n' > /server/cstrike/addons/amxmodx/configs/modules.ini
mkdir -p /server/cstrike/addons/amxmodx/configs/plugins
printf 'goldsrcops_weapons_enabled "1"\n' > /server/cstrike/addons/amxmodx/configs/plugins/goldsrcops-weapon-selection.cfg
sed -i 's|^gamedll_linux .*|gamedll_linux "addons/metamod/metamod_i386.so"|' /server/cstrike/liblist.gam
printf 'sv_lan 1\nsv_password ""\nrcon_password ""\nmp_freezetime 0\nmp_startmoney 0\nmp_autokick 0\nmp_round_infinite 1\n' > /server/cstrike/server.cfg
cp /repo/ops/gameserver/fast-reentry-loadout-v1.cfg /server/cstrike/multiplayer-profile.cfg
bash /repo/tools/smoke/game-map-menu-runtime.sh
useradd --create-home --shell /bin/bash steam
mkdir -p /home/steam/.steam/sdk32
cp /inputs/steamclient.so /server/steamclient.so
cp /inputs/steamclient.so /home/steam/.steam/sdk32/steamclient.so
chown -R steam:steam /home/steam
chmod 0755 /server/hlds_run /server/hlds_linux
ulimit -f 16384
mkfifo /server/preferences-console
chown -R steam:steam /server /server/preferences-console
cd /server
exec 3<> /server/preferences-console
pid=
finish() {
    local status=$?
    trap - EXIT
    if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; fi
    find cstrike/addons/amxmodx/logs -name 'error_*.log' -type f -exec cp {} /evidence/ \;
    exit "$status"
}
trap finish EXIT

wait_for_engine_console() {
    timeout 5s bash -c '
        pid=$1 log=$2 map=$3 probe=$4
        while kill -0 "$pid" 2>/dev/null; do
            if [[ -f "$log" ]] &&
               grep -Fq -- "-------- Mapchange to $map --------" "$log" &&
               grep -Fq -- "Executing AMX Mod X Configuration File" "$log" &&
               grep -Eq -- "^${probe}[[:space:]]*$" "$log"; then
                exit 0
            fi
            sleep .05
        done
        exit 1
    ' bash "$@"
}

run_case() {
    local command="$2" marker="$3" map="$4" deadline="$5" log="/evidence/$2.log" plugin slots=8
    local probe="GSO_ENGINE_CONSOLE_READY_$command" readiness_status=0
    if [[ "$command" == goldsrcops_storage_* ]]; then slots=32; fi
    local -a plugins
    IFS=',' read -r -a plugins <<< "$1"
    : > cstrike/addons/amxmodx/configs/plugins.ini
    for plugin in "${plugins[@]}"; do
        cp "/compiled/$plugin.amxx" cstrike/addons/amxmodx/plugins/
        chown steam:steam "cstrike/addons/amxmodx/plugins/$plugin.amxx"
        printf '%s.amxx\n' "$plugin" >> cstrike/addons/amxmodx/configs/plugins.ini
    done
    [[ "$deadline" =~ ^[0-9]+$ && "$deadline" -ge 20 && "$deadline" -le 210 ]]
    if [[ "$command" == goldsrcops_bomb_* || "$command" == goldsrcops_round_timeout ]]; then
        sed -i 's/mp_round_infinite 1/mp_round_infinite 0/' cstrike/server.cfg
    else
        sed -i 's/mp_round_infinite 0/mp_round_infinite 1/' cstrike/server.cfg
    fi
    mark_engine_timing engine_start "$command"
    runuser -u steam -- timeout --signal=TERM --kill-after=3 "$deadline" ./hlds_run -norestart -insecure -game cstrike -strictportbind +ip 127.0.0.1 -port 27025 +map "$map" +servercfgfile server.cfg -maxplayers "$slots" <&3 > "$log" 2>&1 &
    pid=$!
    if [[ "${ENGINE_WITHHOLD_CONSOLE_PROBE:-0}" != 1 ]]; then
        printf 'echo %s\n' "$probe" >&3
    fi
    wait_for_engine_console "$pid" "$log" "$map" "$probe" || readiness_status=$?
    if ((readiness_status != 0)); then
        printf 'ENGINE_CONSOLE_NOT_READY case=%s map=%s status=%d\n' "$command" "$map" "$readiness_status" >&2
        return 1
    fi
    mark_engine_timing console_ready "$command"
    printf 'ENGINE_CASE_DISPATCH case=%s\n' "$command"
    printf '%s\n' "$command" >&3
    for ((attempt=0; attempt<deadline-10; attempt++)); do
        if grep -q "$marker" "$log"; then break; fi
        kill -0 "$pid" 2>/dev/null || break
        sleep 1
    done
    printf 'quit\n' >&3
    wait "$pid"
    pid=
    mark_engine_timing engine_stopped "$command"
    if [[ "$command" == goldsrcops_bomb_* || "$command" == goldsrcops_round_timeout ]]; then
        local record filename original="cstrike/addons/amxmodx/data/round-objectives/$command"
        mkdir -p "/evidence/round-records/$command"
        : > "/evidence/round-records/$command.tsv"
        for record in "$original"/*.json; do
            [[ -e "$record" ]] || continue
            filename="${record##*/}"
            [[ "$filename" =~ ^[0-9a-f-]{36}\.json$ && ! -L "$record" && "$(stat -c %a "$record")" == 600 && "$(stat -c %h "$record")" == 1 ]]
            install -m 0644 "$record" "/evidence/round-records/$command/$filename"
            cmp "$record" "/evidence/round-records/$command/$filename"
            printf '%s\t%s\t%s\n' "$filename" "$(stat -c %s "$record")" "$(sha256sum "$record" | cut -d ' ' -f 1)" >> "/evidence/round-records/$command.tsv"
        done
    fi
    if [[ "$command" == goldsrcops_producer_smoke || "$command" == goldsrcops_producer_disabled ]]; then
        local producer_root=cstrike/addons/amxmodx/data/producer-engine-smoke label filename players bots source
        mkdir /evidence/producer-records
        : > /evidence/producer-records.tsv
        while IFS=$'\t' read -r label filename players bots; do
            [[ "$label" =~ ^[a-z_]+$ && "$filename" =~ ^[0-9a-f-]{36}\.json$ && "$players" =~ ^[0-9]+$ && "$bots" =~ ^[0-9]+$ ]]
            source="$producer_root/$label/$filename"
            [[ -f "$source" && ! -L "$source" && "$(stat -c %a "$source")" == 600 && "$(stat -c %h "$source")" == 1 ]]
            mkdir -p "/evidence/producer-records/$label"
            install -m 0644 "$source" "/evidence/producer-records/$label/$filename"
            [[ "$(stat -c %a "/evidence/producer-records/$label/$filename")" == 644 ]]
            cmp "$source" "/evidence/producer-records/$label/$filename"
            printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$filename" "$players" "$bots" "$(stat -c %s "$source")" "$(sha256sum "$source" | cut -d ' ' -f 1)" >> /evidence/producer-records.tsv
        done < "$producer_root/records.tsv"
    fi
    grep -Eq "^${marker}=passed( [^[:space:]]+)* failures=0( |$)" "$log"
    if grep -Eq 'ASSERTION_FAILED|Run time error|Load fails|bad load|ML_NOTFOUND|failures=[1-9][0-9]*' "$log"; then return 1; fi
    [[ -z "$(find cstrike/addons/amxmodx/logs -name 'error_*.log' -type f -size +0c -print -quit)" ]]
    grep -E 'SMOKE=|SEED=|RELOAD=|PLAYER_LOOKUP_(LOAD|TIMING)[= ]|PROCESS_STORAGE_(BENCHMARK|FAILURE|TIMING)[= ]' "$log"
}

mark_engine_timing setup_complete -
while IFS=$'\t' read -r plugin command marker map deadline; do
    mark_engine_timing case_begin "$command"
    run_case "$plugin" "$command" "$marker" "$map" "$deadline"
    mark_engine_timing case_passed "$command"
done < /inputs/cases.tsv
echo PLAYER_PREFERENCES_RUNTIME=passed
