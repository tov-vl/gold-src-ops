#!/usr/bin/env bash
# Sourced only inside the disposable Engine Smoke container. No host paths.
retain_profile() {
    [[ $PWD == /tmp/server && ! -e cstrike/addons/yapb ]]
    loader=cstrike/addons/metamod/plugins.ini
    dictionary=$amxx/data/lang/goldsrcops-practice.txt
    [[ ! -e $dictionary ]]
    mkdir /tmp/original /tmp/trial
    cp "$loader" cstrike/server.cfg /inputs/goldsrcops_weapon_selection.amxx /tmp/original/
}

switch_files() {
    cp "$1/$player" "$1/$events" "$amxx/plugins/"
    cp "$1/plugins.ini" "$loader"
    cp "$1/server.cfg" cstrike/
}

profile_manifest() {
    sha256sum "$amxx/plugins/$player" "$amxx/plugins/$events" "$loader" cstrike/server.cfg \
        "$amxx/configs/plugins.ini" "$amxx/modules/nvault_amxx_i386.so"
    if [[ -d cstrike/addons/yapb ]]; then
        sha256sum "$dictionary"
        find cstrike/addons/yapb -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
    fi
}

ordinary_boot() {
    local mode=baseline log=/tmp/$1.log
    [[ ! -e cstrike/addons/yapb && ! -e $dictionary ]]
    boot
    send goldsrcops_weapons_status goldsrcops_maps_status goldsrcops_stats_status goldsrcops_events_status
    send 'meta list' 'echo ORDINARY_READY'
    wait_for ORDINARY_READY 5
    finish > "/tmp/$1.status"
    empty_spool
    grep -q '^WEAPON_SELECTION_STATUS version=0.42.0 enabled=1' "$log"
    grep -q '^MAP_MENU_STATUS version=0.2.0 enabled=1' "$log"
    grep -q '^PLAYER_STATS_STATUS .*storage=nvault .*errors=0' "$log"
    grep -q '^\[GoldSrcOps\] enabled=1 pending=0 .*emitted=0 failed=0' "$log"
    if grep -Eiq 'YaPB|PRACTICE_HOST|PRACTICE_STATUS' "$log"; then return 1; fi
    echo "${1}_PROFILE_OK"
}

rehearse_install() {
    cp "$amxx/plugins/$player" "$amxx/plugins/$events" "$loader" cstrike/server.cfg /tmp/trial/
    profile_manifest > /tmp/trial.sha256
    mv cstrike/addons/yapb "$dictionary" /tmp/trial/
    switch_files /tmp/original
    profile_manifest > /tmp/original.sha256
    ordinary_boot ORIGINAL
    sha256sum --check --status /tmp/original.sha256
    switch_files /tmp/trial
    mv /tmp/trial/yapb cstrike/addons/
    mv /tmp/trial/goldsrcops-practice.txt "$dictionary"
    sha256sum --check --status /tmp/trial.sha256
    # A missing graph must break the same baseline that admitted the drill.
    local graph=cstrike/addons/yapb/data/graph/$level.graph
    mv "$graph" /tmp/held.graph
    if sha256sum --check --status /tmp/trial.sha256 2>/dev/null; then return 1; fi
    mv /tmp/held.graph "$graph"
    sha256sum --check --status /tmp/trial.sha256
}

rehearse_rollback() {
    mv cstrike/addons/yapb "$dictionary" /tmp/trial/
    switch_files /tmp/original
    sha256sum --check --status /tmp/original.sha256
    ordinary_boot RESTORED
    sha256sum --check --status /tmp/original.sha256
    local stem
    for stem in goldsrcops-player-stats-v1 goldsrcops-player-preferences-v1; do
        [[ -s $vault/$stem.vault && ! -s $vault/$stem.journal && $(stat -c %s "$vault/$stem.vault") -le 1536 ]]
        printf 'RESTORED %s %s\n' "$stem" "$(base64 -w0 "$vault/$stem.vault")"
    done
}
