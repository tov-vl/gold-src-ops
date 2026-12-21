#!/usr/bin/env bash
# Sourced only inside the networkless Engine Smoke container.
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
export LD_LIBRARY_PATH="$PWD"
amxx=cstrike/addons/amxmodx
spool=$amxx/data/goldsrcops-spool/incoming
vault=$amxx/data/vault
mkdir -p "$vault" "$spool" "$amxx/configs/plugins"
cp /inputs/*.vault "$vault/"
cp -R /inputs/reapi/addons/amxmodx/scripting/include/. "$amxx/scripting/include/"
cp /inputs/nvault_amxx_i386.so /inputs/reapi/addons/amxmodx/modules/reapi_amxx_i386.so "$amxx/modules/"
cp /inputs/goldsrcops-{map-menu,player-menu}.txt "$amxx/data/lang/"
cp /inputs/goldsrcops-weapon-selection.cfg "$amxx/configs/plugins/"
printf 'goldsrcops_maps_enabled 1\n' > "$amxx/configs/plugins/goldsrcops-map-menu.cfg"
cp /inputs/goldsrcops_team_spawns.amxx "$amxx/plugins/"
printf 'linux addons/amxmodx/dlls/amxmodx_mm_i386.so\n' > cstrike/addons/metamod/plugins.ini
printf 'fakemeta\nreapi\nhamsandwich\nnvault\n' > "$amxx/configs/modules.ini"
sed -i 's|^gamedll_linux .*|gamedll_linux "addons/metamod/metamod_i386.so"|' cstrike/liblist.gam
printf '%s\n' de_dust2 de_inferno de_nuke de_train cs_office > cstrike/goldsrcops-mapcycle.txt
cp /inputs/fast-reentry-loadout-v1.cfg cstrike/goldsrcops-fast-reentry-v1.cfg
printf 'sv_lan 1\nsv_allowdownload 0\nsv_allowupload 0\nexec goldsrcops-fast-reentry-v1.cfg\ngoldsrcops_events_enabled 1\n' > cstrike/server.cfg
