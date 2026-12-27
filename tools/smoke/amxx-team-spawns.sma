#pragma semicolon 1
#pragma tabsize 4

#include <amxmodx>
#include <fakemeta>
#include <hamsandwich>
#include <reapi>

new bool:g_running, g_tick, g_deaths, g_bad, g_rounds;
new bool:g_moved[33], Float:g_origin[33][3];

public plugin_init()
{
    register_plugin("Team spawn smoke", "1", "GoldSrcOps");
    register_forward(FM_StartFrame, "Frame");
    register_srvcmd("lab_spawn_cycle", "RunCycle");
    RegisterHookChain(RG_CBasePlayer_Spawn, "AfterSpawn", true);
    RegisterHookChain(RG_CBasePlayer_Killed, "AfterDeath", true);
    RegisterHookChain(RG_CSGameRules_RestartRound, "AfterRound", true);
}

public AfterSpawn(id)
{
    if (g_running && is_user_alive(id))
    {
        g_moved[id] = false;
        pev(id, pev_origin, g_origin[id]);
        new tr = create_tr2();
        engfunc(EngFunc_TraceHull, g_origin[id], g_origin[id], IGNORE_MONSTERS, HULL_HUMAN, id, tr);
        if (get_tr2(tr, TR_StartSolid) || get_tr2(tr, TR_AllSolid)) { g_bad++; }
        free_tr2(tr);
    }
    return HC_CONTINUE;
}

public AfterDeath()
{
    if (g_running) { g_deaths++; }
    return HC_CONTINUE;
}

public AfterRound()
{
    if (g_running) { g_rounds++; }
    return HC_CONTINUE;
}

public RunCycle()
{
    new ip[48];
    get_cvar_string("ip", ip, charsmax(ip));
    if (g_running || !get_cvar_num("sv_lan") || !equal(ip, "127.0.0.1")
        || MaxClients != 32 || get_playersnum() || !is_dedicated_server())
    {
        set_fail_state("Requires an empty loopback lab");
        return;
    }
    if (!CheckPositions())
    {
        set_fail_state("Unexpected spawn geometry");
        return;
    }
    g_running = true;
    set_cvar_num("mp_autokick", 0);
    for (new id = 1; id <= 32; id++)
    {
        new name[24], reason[128];
        formatex(name, charsmax(name), "Lab%02d", id);
        if (engfunc(EngFunc_CreateFakeClient, name) != id
            || !dllfunc(DLLFunc_ClientConnect, id, name, "127.0.0.1", reason))
        {
            set_fail_state("Cannot connect fixture");
            return;
        }
        dllfunc(DLLFunc_ClientPutInServer, id);
        ExecuteHamB(Ham_Player_PreThink, id);
        ExecuteHamB(Ham_Player_PreThink, id);
        engclient_cmd(id, "jointeam", id % 2 ? "2" : "1");
        engclient_cmd(id, "joinclass", "5");
    }
}

// The pinned BSP entities precede those registered by the sample.
bool:CheckPositions()
{
    new map[32];
    get_mapname(map, charsmax(map));
    new original, target;
    if (equal(map, "de_inferno")) { original = 16; target = 21; }
    else if (equal(map, "de_nuke")) { original = 10; target = 24; }
    else if (equal(map, "de_train")) { original = 12; target = 21; }
    else if (equal(map, "cs_office")) { original = 10; target = 21; }
    else if (equal(map, "de_dust2")) { original = 20; target = 20; }
    else { return false; }

    new Float:eyes[2][24][3];
    static layout[1536];
    new used;
    for (new side = 0; side < 2; side++)
    {
        new entity, count;
        while ((entity = engfunc(EngFunc_FindEntityByString, entity, "classname",
            side ? "info_player_deathmatch" : "info_player_start")) > 0)
        {
            if (count >= target) { return false; }
            pev(entity, pev_origin, eyes[side][count]);
            new Float:angles[3];
            pev(entity, pev_angles, angles);
            if (used > charsmax(layout) - 32) { return false; }
            used += formatex(layout[used], charsmax(layout) - used, "%d,%d,%d,%d,%d,%d^n",
                side, count + 1, floatround(eyes[side][count][0]), floatround(eyes[side][count][1]),
                floatround(eyes[side][count][2]), floatround(angles[1]));
            eyes[side][count][2] += 18.0;
            count++;
        }
        if (count != target) { return false; }
    }

    new digest[65];
    hash_string(layout, Hash_Sha256, digest, charsmax(digest));
    server_print("SPAWN_LAYOUT map=%s sha256=%s", map, digest);

    new tr = create_tr2(), visible;
    for (new ct = 0; ct < target; ct++)
    {
        for (new t = 0; t < target; t++)
        {
            if (ct < original && t < original) { continue; }
            new Float:fraction;
            engfunc(EngFunc_TraceLine, eyes[0][ct], eyes[1][t], IGNORE_MONSTERS, 0, tr);
            get_tr2(tr, TR_flFraction, fraction);
            if (fraction >= 0.9999) { visible++; }
        }
    }
    free_tr2(tr);
    return visible == 0;
}

public Frame()
{
    static Float:next;
    if (!g_running || get_gametime() < next || g_tick >= 220) { return; }
    next = get_gametime() + 0.049;
    g_tick++;
    for (new id = 1; id <= 32; id++)
    {
        if (!is_user_connected(id) || !is_user_bot(id))
        {
            set_fail_state("Fixture identity changed");
            return;
        }
        ExecuteHamB(Ham_Player_PreThink, id);
        new Float:angle[3], Float:p[3];
        new bool:move = g_rounds > 0 && !get_member_game(m_bFreezePeriod) && is_user_alive(id);
        angle[1] = float((id * 71 + g_tick * 3) % 360);
        engfunc(EngFunc_RunPlayerMove, id, angle, move ? 160.0 : 0.0, 0.0, 0.0, move ? IN_FORWARD : 0, 0, 50);
        if (move)
        {
            pev(id, pev_origin, p);
            p[2] = g_origin[id][2];
            if (get_distance_f(p, g_origin[id]) >= 8.0) { g_moved[id] = true; }
        }
    }
    if (g_tick == 20) { rg_check_win_conditions(); }
    if (g_tick == 220) { Report(); }
}

Report()
{
    new map[32], ct, t, alive, joined, moved;
    get_mapname(map, charsmax(map));
    for (new id = 1; id <= 32; id++)
    {
        if (get_member(id, m_iTeam) == TEAM_CT) { ct++; }
        if (get_member(id, m_iTeam) == TEAM_TERRORIST) { t++; }
        if (is_user_alive(id)) { alive++; }
        if (get_member(id, m_iJoiningState) == JOINED) { joined++; }
        if (g_moved[id]) { moved++; }
    }
    server_print("SPAWN_CYCLE map=%s n=%d ct=%d t=%d alive=%d joined=%d moved=%d deaths=%d solid=%d rounds=%d dllCT=%d dllT=%d freeze=%d",
        map, get_playersnum(), ct, t, alive, joined, moved, g_deaths, g_bad, g_rounds,
        get_member_game(m_iSpawnPointCount_CT), get_member_game(m_iSpawnPointCount_Terrorist), get_cvar_num("mp_freezetime"));
}
