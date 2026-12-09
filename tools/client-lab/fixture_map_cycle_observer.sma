#include <amxmodx>
#include <reapi>

new g_map[32];
new bool:g_spawned[MAX_PLAYERS + 1], bool:g_moved[MAX_PLAYERS + 1];
new g_origin[MAX_PLAYERS + 1][3];
const SPAWN_ACK_TASK = 4200;

public plugin_init()
{
    register_plugin("Fixture map cycle evidence", "1.0", "");
    get_mapname(g_map, charsmax(g_map));
    register_clcmd("say_team /maps", "ObserveMaps");
    register_clcmd("say_team /timeleft", "ObserveTimeLeft");
    register_srvcmd("gso_fixture_map_clock", "ReportClock");
}

public plugin_cfg()
{
    // Product spawn hooks are installed during plugin_init.
    RegisterHookChain(RG_CBasePlayer_Spawn, "ObserveSpawn", true);
    RegisterHookChain(RG_CBasePlayer_PostThink, "ObserveMovement", true);
    server_print("FIXTURE_MAP_CLOCK map=%s event=loaded t=%.3f", g_map, get_gametime());
}

public ReportClock()
{
    server_print("FIXTURE_MAP_CLOCK map=%s event=sample left=%d", g_map, get_timeleft());
    return PLUGIN_HANDLED;
}

public client_disconnected(id)
{
    g_spawned[id] = false;
    g_moved[id] = false;
    remove_task(id);
    remove_task(SPAWN_ACK_TASK + id);
}

bool:AuthorizedFixturePlayer(id)
{
    if (!is_user_alive(id) || is_user_bot(id) || is_user_hltv(id)) { return false; }
    new auth[32];
    get_user_authid(id, auth, charsmax(auth));
    return equal(auth, "STEAM_0:", 8) || equal(auth, "STEAM_1:", 8);
}

Observe(id, const event[], mask, value)
{
    server_print("FIXTURE_MAP_CYCLE %s %s %08x %d t=%.3f", event, g_map, mask, value, get_gametime());
    client_print(id, print_console, "GSO_MAP_CYCLE %s %s %08x %d", event, g_map, mask, value);
}

public ObserveSpawn(id)
{
    if (g_spawned[id] || !AuthorizedFixturePlayer(id)) { return; }
    g_spawned[id] = true;
    get_user_origin(id, g_origin[id]);
    new guns[32], count, mask;
    get_user_weapons(id, guns, count);
    for (new index; index < count; index++) { mask |= 1 << guns[index]; }
    Observe(id, "spawn", mask, 1);
    set_task(0.35, "AcknowledgeSpawn", SPAWN_ACK_TASK + id);
}

public AcknowledgeSpawn(task)
{
    new id = task - SPAWN_ACK_TASK;
    if (!g_spawned[id] || !AuthorizedFixturePlayer(id)) { return; }
    if (equal(g_map, "de_inferno")) { client_cmd(id, "gso_lab_cycle_first"); }
    if (equal(g_map, "de_dust2")) { client_cmd(id, "gso_lab_cycle_next"); }
}

public ObserveMaps(id)
{
    if (AuthorizedFixturePlayer(id) && equal(g_map, "de_inferno")) { set_task(0.15, "ConfirmMaps", id); }
    return PLUGIN_CONTINUE;
}

public ConfirmMaps(id)
{
    if (!AuthorizedFixturePlayer(id)) { return; }
    new oldMenu, keys, newMenu, page;
    get_user_menu(id, oldMenu, keys);
    if (player_menu_info(id, oldMenu, newMenu, page) && newMenu >= 0 && page == 0 &&
        menu_items(newMenu) == 5 && (keys & 31) == 29)
    {
        // The second row is de_inferno in the validated five-map cycle.
        Observe(id, "maps", 0, 5);
        client_cmd(id, "gso_lab_cycle_maps");
    }
}

public ObserveTimeLeft(id)
{
    if (AuthorizedFixturePlayer(id) && equal(g_map, "de_inferno"))
    {
        new seconds = get_timeleft();
        Observe(id, "timeleft", 0, seconds);
        if (seconds >= 45 && seconds <= 365) { client_cmd(id, "gso_lab_cycle_time"); }
    }
    return PLUGIN_CONTINUE;
}

public ObserveMovement(id)
{
    if (!g_spawned[id] || g_moved[id] || !equal(g_map, "de_dust2") || !AuthorizedFixturePlayer(id) ||
        !(get_entvar(id, var_button) & (IN_FORWARD | IN_BACK | IN_MOVELEFT | IN_MOVERIGHT)))
    {
        return;
    }
    new origin[3];
    get_user_origin(id, origin);
    origin[2] = g_origin[id][2];
    new distance = get_distance(origin, g_origin[id]);
    if (distance >= 16)
    {
        g_moved[id] = true;
        Observe(id, "moved", 0, distance);
        client_cmd(id, "gso_lab_cycle_move");
    }
}
