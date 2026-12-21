#!/usr/bin/env bash
# Sourced only inside the networkless Engine Smoke container.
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
