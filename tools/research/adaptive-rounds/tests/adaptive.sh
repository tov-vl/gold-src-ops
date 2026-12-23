#!/usr/bin/env bash
# Sourced only inside the isolated integration test.
(
    cd "$amxx/scripting"
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    cp /inputs/{round-test,goldsrcops_adaptive_rounds}.sma .
    if [[ $profile == combined ]]; then
        set -- round-test.sma GOLDSRCOPS_ROUNDS_HOST=1 GOLDSRCOPS_ROUNDS_PRACTICE=1
    else
        case $mode in
            baseline) set -- goldsrcops_adaptive_rounds.sma ;;
            ready) set -- goldsrcops_adaptive_rounds.sma GOLDSRCOPS_PRIVATE_PRACTICE=1 ;;
            *) set -- round-test.sma GOLDSRCOPS_PRIVATE_PRACTICE=1 ;;
        esac
    fi
    ./amxxpc "$@" -iinclude -E -o../plugins/round-test.amxx
)
if [[ $order == player ]]; then
    echo round-test.amxx >> "$amxx/configs/plugins.ini"
else
    sed -i '1i round-test.amxx' "$amxx/configs/plugins.ini"
fi
