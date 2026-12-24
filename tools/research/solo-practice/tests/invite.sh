#!/usr/bin/env bash
# Independent selector for seeded synthetic identities in the networkless lab.
invite() {
    local salt digest
    send 'goldsrcops_practice_arm challenge'
    wait_for 'PRACTICE_CHALLENGE ' 4
    salt=$(sed -n 's/^PRACTICE_CHALLENGE //p' "$log")
    [[ $salt =~ ^[0-9a-f]{32}$ ]]
    digest=$(printf '%s:v1:STEAM_0:1:%s' "$salt" "$1" | sha256sum)
    arm="goldsrcops_practice_arm ${digest%% *}"
    if [[ ${2:-} == reject-invalid ]]; then
        send goldsrcops_practice_arm 'goldsrcops_practice_arm short' "${arm}0" \
             "${arm%?}X" "$arm extra" 'echo INVALID_CHECK'
        wait_for INVALID_CHECK 4
        [[ $(grep -c '^PRACTICE_ARM rejected=1' "$log") == 5 ]]
        if grep -q '^PRACTICE_ARM rejected=0' "$log"; then return 1; fi
    fi
    send "$arm"
    wait_for 'PRACTICE_ARM rejected=0' 4
    if grep -Fq "${digest%% *}" "$log"; then return 1; fi
}
