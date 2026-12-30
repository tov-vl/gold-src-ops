#!/usr/bin/env bash
# Run only in the isolated Engine Smoke container created by run.py.
set -Eeuo pipefail
ulimit -c 0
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
amxx=cstrike/addons/amxmodx
export LD_LIBRARY_PATH="$PWD"
cp -R /inputs/reapi/addons/amxmodx/scripting/include/. "$amxx/scripting/include/"
cp /inputs/goldsrcops-practice.txt "$amxx/data/lang/"
(
    cd "$amxx/scripting"
    export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
    chmod +x amxxpc
    cp /inputs/feedback-tests.inc /inputs/stop-tests.inc /inputs/guidance-test.sma /inputs/controller-test.sma /inputs/host-test.sma .
    cp /inputs/retreat-test.sma /inputs/departure-test.sma .
    cp /inputs/practice-*.inc /inputs/goldsrcops-process-storage.inc /inputs/goldsrcops_weapon_selection.sma include/
    ./amxxpc retreat-test.sma -iinclude -o../plugins/retreat-test.amxx -E
    ./amxxpc departure-test.sma -iinclude -o../plugins/departure-test.amxx -E
    ./amxxpc host-test.sma -iinclude -o../plugins/host-test.amxx -E
    ./amxxpc guidance-test.sma -iinclude -o../plugins/guidance-test.amxx -E
    ./amxxpc controller-test.sma -iinclude -o../plugins/controller-test.amxx -E
)
printf 'linux addons/amxmodx/dlls/amxmodx_mm_i386.so\n' > cstrike/addons/metamod/plugins.ini
printf 'fakemeta\n' > "$amxx/configs/modules.ini"
printf 'guidance-test.amxx\ncontroller-test.amxx\ndeparture-test.amxx\n' > "$amxx/configs/plugins.ini"
if [[ -f /inputs/nvault_amxx_i386.so ]]; then
    cp /inputs/reapi/addons/amxmodx/modules/reapi_amxx_i386.so /inputs/nvault_amxx_i386.so "$amxx/modules/"
    cp /inputs/goldsrcops-player-menu.txt "$amxx/data/lang/"
    printf 'reapi\nnvault\n' >> "$amxx/configs/modules.ini"
    printf 'host-test.amxx\nretreat-test.amxx\n' >> "$amxx/configs/plugins.ini"
fi
sed -i 's|^gamedll_linux .*|gamedll_linux "addons/metamod/metamod_i386.so"|' cstrike/liblist.gam
printf 'sv_lan 1\nsv_allowdownload 0\nsv_allowupload 0\n' > cstrike/server.cfg
chmod +x hlds_linux
mkfifo /tmp/practice-console
exec 3<>/tmp/practice-console
log=/tmp/practice.log
trap 'cat "$log"' EXIT
./hlds_linux -norestart -nobreakpad -insecure -game cstrike -console -strictportbind \
    +ip 127.0.0.1 -port 27025 +sv_lan 1 +maxplayers 32 +map de_dust2 <&3 > "$log" 2>&1 &
pid=$!

# +quit at process startup can race AMXX command registration.
wait_for() {
    until grep -Fq "$1" "$log"; do
        kill -0 "$pid"
        sleep 0.05
    done
}
wait_for 'Executing AMX Mod X Configuration File'
printf 'echo PRACTICE_CONSOLE_READY\n' >&3
wait_for 'PRACTICE_CONSOLE_READY'
printf 'test_practice_guidance\n' >&3
wait_for 'PRACTICE_GUIDANCE='
printf 'test_practice_controller\n' >&3
wait_for 'PRACTICE_CONTROLLER='
printf 'test_practice_feedback\n' >&3
wait_for 'PRACTICE_FEEDBACK='
printf 'test_practice_stop\n' >&3
wait_for 'PRACTICE_STOP='
printf 'test_practice_departure\n' >&3
wait_for 'PRACTICE_DEPARTURE='
if [[ -f /inputs/nvault_amxx_i386.so ]]; then
    wait_for 'PRACTICE_HOST ready=1'
    printf 'test_practice_host\n' >&3
    wait_for 'PRACTICE_HOST_TEST='
    printf 'test_practice_retreat\n' >&3
    wait_for 'PRACTICE_RETREAT='
fi
printf 'quit\n' >&3
wait "$pid"
