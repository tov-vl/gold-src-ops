#!/usr/bin/env bash
# Export the host pair separately from the stock rollback references.
set -Eeuo pipefail
if (( $# )); then echo 'This build takes no compiler overrides.' >&2; exit 64; fi
ulimit -c 0
source /inputs/stage.sh
cp cstrike/addons/metamod/plugins.ini /export/baseline.loader
cd "$amxx/scripting"
export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD"
chmod +x amxxpc
cp /inputs/{goldsrcops-process-storage,practice-addon,practice-controller,practice-feedback,practice-opponent,practice-round,practice-runtime,practice-scene,practice-trial,practice-visuals}.inc include/
cp /inputs/{goldsrcops_game_events,goldsrcops_weapon_selection,goldsrcops_map_menu}.sma .
compile() {
    ./amxxpc "$1.sma" -iinclude "-o$2" -E -d1 "${@:3}"
}
compile goldsrcops_map_menu /export/menu.amxx
compile goldsrcops_game_events /export/baseline.amxx
compile goldsrcops_game_events /export/producer.amxx GOLDSRCOPS_TRIAL_PRACTICE=1
compile goldsrcops_weapon_selection /export/player.amxx GOLDSRCOPS_TRIAL_PRACTICE=1
