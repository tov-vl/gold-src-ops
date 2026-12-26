#!/usr/bin/env bash
# Pinned compiler and headers only. No driver, receiver or engine startup.
set -Eeuo pipefail
ulimit -c 0
[[ $(ls /sys/class/net) == lo ]]
cd /tmp
tar -xzf /inputs/amxx.tar.gz
cd addons/amxmodx/scripting
chmod +x amxxpc
export LD_LIBRARY_PATH="$PWD:/hlds"
cp -R /inputs/reapi/addons/amxmodx/scripting/include/. include/
cp /inputs/visit-{counters,pilot}.inc include/
cp /inputs/goldsrcops_visits.sma .
./amxxpc goldsrcops_visits.sma -d1 -iinclude -E -oobserver.amxx VISITS_PILOT=1
printf 'HOST_BINARY %s\n' "$(base64 -w0 observer.amxx)"
