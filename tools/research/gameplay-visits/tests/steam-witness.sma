// Private Steam fixture only. All markers are fixed. No user text or identifiers.
#pragma semicolon 1
#pragma tabsize 4
#include <amxmodx>
#include <reapi>

new bool:secondMap, bool:admitted, bool:spawned, bool:joined, bool:ready, bool:leaving;
new slot, serial, entries;

public plugin_init()
{
    register_plugin("Private visit witness", "1", "GoldSrcOps");
    new map[32], address[48];
    get_mapname(map, charsmax(map));
    get_cvar_string("ip", address, charsmax(address));
    secondMap = bool:equal(map, "de_train");
    if (!equal(address, "127.0.0.1") || MaxClients != 32 || get_cvar_num("sv_lan")
        || (!secondMap && !equal(map, "de_dust2")) || cvar_exists("goldsrcops_practice_enabled"))
    {
        set_fail_state("Not a private visit fixture");
        return;
    }
    register_cvar("visit_fixture_private", "1", FCVAR_PROTECTED);
    register_srvcmd("visit_fixture_admit", "Admit");
    register_srvcmd("visit_fixture_leave", "Leave");
    register_srvcmd("visit_fixture_map", "Change");
    register_srvcmd("visit_fixture_read", "Read");
    register_message(get_user_msgid("VGUIMenu"), "JoinMenu");
    if (RegisterHookChain(RG_CBasePlayer_Spawn, "Spawned", true) == INVALID_HOOKCHAIN)
    {
        set_fail_state("Missing witness hook");
    }
    server_print("WITNESS_BOOT train=%d", secondMap);
}

public plugin_cfg()
{
    if (secondMap)
    {
        server_cmd("goldsrcops_visits_begin");
        server_exec();
    }
}

public Read()
{
    server_print("WITNESS_ROSTER train=%d connected=%d active=%d timeout=%d", secondMap,
        get_playersnum(1), get_playersnum(), get_cvar_num("sv_timeout"));
}

public Change()
{
    if (read_argc() != 1 || secondMap || (entries && (entries != 2 || !ready || !Owner()))) { return; }
    server_print("WITNESS_CHANGE t=%.4f", get_gametime());
    engine_changelevel("de_train");
}

public JoinMenu(msg, dest, id)
{
    #pragma unused msg, dest
    new kind = get_msg_arg_int(1);
    if (id > 0 && id <= MaxClients && !spawned && (kind == 2 || kind == 26 || kind == 27))
    {
        return PLUGIN_HANDLED;
    }
    return PLUGIN_CONTINUE;
}

bool:Owner()
{
    return slot && is_user_connected(slot) && get_user_userid(slot) == serial
        && is_user_authorized(slot) && !is_user_bot(slot) && !is_user_hltv(slot) && get_playersnum(1) == 1;
}

public client_putinserver(id)
{
    if (slot || is_user_bot(id) || is_user_hltv(id) || ++entries > (secondMap ? 1 : 2))
    {
        set_fail_state("Unexpected roster");
        return;
    }
    slot = id;
    serial = get_user_userid(id);
    server_print("WITNESS_IN t=%.4f train=%d", get_gametime(), secondMap);
}

public Admit()
{
    if (admitted || read_argc() != 1 || !Owner()) { return; }
    admitted = true;
    server_print("WITNESS_ADMITTED train=%d authorized=1", secondMap);
    if (spawned) { set_task(0.35, "Signal", 19101); }
    else if (!joined)
    {
        joined = true;
        client_cmd(slot, secondMap ? "d2_join" : "gso_lab_join");
    }
}

public Spawned(id)
{
    if (id == slot && !spawned && is_user_alive(id) && get_member(id, m_iTeam) == TEAM_CT)
    {
        spawned = true;
        server_print("WITNESS_SPAWN t=%.4f train=%d", get_gametime(), secondMap);
        if (admitted) { set_task(0.35, "Signal", 19101); }
    }
    return HC_CONTINUE;
}

public Signal()
{
    if (!Owner() || !is_user_alive(slot) || !admitted || !spawned) { return; }
    if (secondMap)
    {
        client_cmd(slot, "g6_after");
        server_print("WITNESS_POSTMAP t=%.4f", get_gametime());
        return;
    }
    client_cmd(slot, "gso_lab_spawn");
    set_task(4.0, "Confirm", 19102);
}

public Confirm()
{
    if (!Owner() || !is_user_alive(slot) || !spawned || !admitted || ready) { return; }
    ready = true;
    client_cmd(slot, "gso_b4_preset");
    client_cmd(slot, "g6_before");
    server_print("WITNESS_READY t=%.4f", get_gametime());
}

public Leave()
{
    // The test client's single-use alias acknowledges the command before
    // disconnecting. No kick or local forced shutdown stands in for this.
    if (read_argc() != 1 || secondMap || entries != 1 || !ready || leaving || !Owner())
    {
        return;
    }
    leaving = true;
    server_print("WITNESS_LEAVE t=%.4f", get_gametime());
    client_cmd(slot, "g6_leave");
}

public client_disconnected(id, bool:drop, message[], maxlen)
{
    #pragma unused message, maxlen
    if (slot != id) { return; }
    server_print("WITNESS_OUT t=%.4f drop=%d", get_gametime(), drop);
    remove_task(19101);
    remove_task(19102);
    slot = serial = 0;
    spawned = admitted = joined = ready = leaving = false;
}
