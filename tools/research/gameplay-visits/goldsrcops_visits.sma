#pragma semicolon 1
#pragma tabsize 4
#include <amxmodx>
#include <reapi>
#include <visit-counters>

#if defined VISITS_STEAM_LAB && defined VISITS_PRACTICE
    #error The private Steam fixture requires the ordinary game profile.
#endif

#if defined VISITS_PRACTICE
    native goldsrcops_practice_gate_v1();
#endif

const VISIT_SAMPLE = 8723;
new bool:running, bool:used;
new startedCs, lastCs, sampleCs, frameCs, startedUtc;

#if defined VISITS_PILOT
    #include "visit-pilot.inc"
#endif

public plugin_init()
{
#if defined VISITS_PILOT
    register_plugin("GoldSrcOps single visit window", "0.1.0", "GoldSrcOps");
#else
    register_plugin("GoldSrcOps connection observations (lab)", "0.1.0", "GoldSrcOps");
#endif
    if (RegisterHookChain(RG_CSGameRules_Think, "VisitFrame") == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_CBasePlayer_Spawn, "VisitSpawn", true) == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_CSGameRules_GoToIntermission, "VisitMapEnd") == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_CSGameRules_ChangeLevel, "VisitMapEnd") == INVALID_HOOKCHAIN)
    {
        set_fail_state("Missing visit observation hooks");
        return;
    }
#if defined VISITS_PILOT
    register_srvcmd("goldsrcops_visits_pilot", "PilotArm");
    register_srvcmd("goldsrcops_visits_cancel", "PilotCancel");
    register_srvcmd("goldsrcops_visits_status", "PilotStatus");
#else
    register_srvcmd("goldsrcops_visits_begin", "VisitBegin");
#endif
    register_srvcmd("goldsrcops_visits_end", "VisitStop");
}

bool:VisitProfile()
{
    new address[48];
    get_cvar_string("ip", address, charsmax(address));
#if defined VISITS_PILOT
    // The managed launcher uses -ip. The +ip cvar stays at its default.
    // Verify the actual service binding separately before any host rollout.
    return MaxClients == 32 && equal(address, "localhost") && get_cvar_num("sv_lan") == 0
        && !cvar_exists("goldsrcops_practice_enabled") && !cvar_exists("visit_fixture_private");
#else
    if (MaxClients != 32 || !equal(address, "127.0.0.1")) { return false; }
#if defined VISITS_STEAM_LAB
    // Separate test build. Require the fixture on every sample, even after changelevel.
    if (get_cvar_num("sv_lan") != 0 || get_cvar_num("visit_fixture_private") != 1) { return false; }
#else
    if (get_cvar_num("sv_lan") != 1) { return false; }
#endif
#if defined VISITS_PRACTICE
    return bool:cvar_exists("goldsrcops_practice_enabled");
#else
    return !cvar_exists("goldsrcops_practice_enabled");
#endif
#endif
}

bool:VisitBlocked()
{
#if defined VISITS_PRACTICE
    return goldsrcops_practice_gate_v1() != 0;
#else
    return false;
#endif
}

#if !defined VISITS_PILOT
public VisitBegin()
{
    // On changelevel the engine may retain connecting slots. The Steam
    // witness starts before the first put-in-server callback on the new map.
#if defined VISITS_STEAM_LAB
    new occupied = get_playersnum();
#else
    new occupied = get_playersnum(1);
#endif
    if (used || !VisitProfile() || occupied || VisitBlocked())
    {
        server_print("VISITS_REFUSED");
        return;
    }
    VisitStartWindow();
}
#endif

VisitStartWindow()
{
    used = running = true;
    startedUtc = get_systime();
    startedCs = lastCs = sampleCs = frameCs = floatround(get_gametime() * 100.0);
    set_task(0.1, "VisitSample", VISIT_SAMPLE, _, _, "b");
    server_print("VISITS_STARTED");
}

VisitRow(const line[])
{
#if defined VISITS_PILOT
    add(pilotRows, charsmax(pilotRows), line);
    add(pilotRows, charsmax(pilotRows), "^n");
#else
    server_print("%s", line);
#endif
}

// Only the lab builds print aggregates. Never export intermediate or per-client state.
VisitSeal(reason, fault = VISIT_OK)
{
#if defined VISITS_PILOT
    if (pilotWaiting) { PilotCancel(); return; }
#endif
    if (!running) { return; }
    running = false;
    remove_task(VISIT_SAMPLE);
    VisitFinish(lastCs, reason);
#if defined VISITS_PILOT
    if (fault != VISIT_OK || reason == VISIT_UNKNOWN || ends[VISIT_UNKNOWN])
    {
        PilotCancel();
        return;
    }
#else
    if (fault != VISIT_OK) { server_print("VISITS_LOSS cause=%d", fault); }
#endif
    new line[192];
    formatex(line, charsmax(line), "VISITS_V1 start_utc=%d window_cs=%d reason=%d entries=%d dropped=%d map=%d stop=%d unknown=%d",
        startedUtc, lastCs - startedCs, reason, entries, ends[VISIT_DROP], ends[VISIT_MAP], ends[VISIT_STOP], ends[VISIT_UNKNOWN]);
    VisitRow(line);
    formatex(line, charsmax(line), "VISITS_PLAY spawned=%d met=%d spectated=%d saw_gate=%d resumed=%d",
        spawned, met, spectated, sawGate, resumed);
    VisitRow(line);
    formatex(line, charsmax(line), "VISITS_CS observed=%d team=%d gated=%d first_spawn=%d first_peer=%d to_drop=%d",
        observedCs, teamCs, gatedCs, untilSpawnCs, untilPeerCs, dropCs);
    VisitRow(line);
    formatex(line, charsmax(line), "VISITS_DROPS stages=%d,%d,%d short=%d,%d,%d bins=%d,%d,%d,%d,%d",
        dropped[0], dropped[1], dropped[2], shortDrops[0], shortDrops[1], shortDrops[2],
        bins[0], bins[1], bins[2], bins[3], bins[4]);
    VisitRow(line);
#if defined VISITS_PILOT
    PilotFinish();
#endif
}

// ReHLDS sets global time to the player's command time during player think.
// The game rules run at StartFrame with the server clock. Stamp every callback
// with that same clock and still fail on even a one-centisecond frame reversal.
public VisitFrame()
{
    if (running)
    {
        new now = floatround(get_gametime() * 100.0);
        if (now < frameCs) { VisitSeal(VISIT_UNKNOWN, VISIT_CLOCK_BACK); }
        else { frameCs = now; }
    }
    return HC_CONTINUE;
}

// Bound both the sampling gap and drift against the host clock. Do not count
// unobserved wall time as game time or infer exits across a broken window.
bool:VisitTick()
{
    if (!running) { return false; }
    new fault = VisitClockFault(frameCs, lastCs, sampleCs, startedCs, get_systime() - startedUtc);
    if (fault != VISIT_OK || !VisitProfile())
    {
        VisitSeal(VISIT_UNKNOWN, fault != VISIT_OK ? fault : VISIT_PROFILE);
        return false;
    }
#if defined VISITS_PILOT
    if (socket_is_readable(pilotSocket, 0))
    {
        PilotCancel();
        return false;
    }
    if (get_systime() - startedUtc >= PILOT_SECONDS || frameCs - startedCs >= PILOT_SECONDS * 100)
    {
        VisitSeal(VISIT_STOP);
        return false;
    }
#endif
    lastCs = frameCs;
    return true;
}

bool:VisitEligible(id)
{
    return is_user_connected(id) && !is_user_bot(id) && !is_user_hltv(id);
}

public client_putinserver(id)
{
    if (!VisitTick() || !VisitEligible(id)) { return; }
    new owner = get_user_userid(id);
    if (!VisitOpen(id, owner, lastCs))
    {
        VisitSeal(VISIT_UNKNOWN, owner > 0 && !seat[id][vOwner] ? VISIT_CAPACITY : VISIT_OWNER);
        return;
    }
    VisitPlayer(id, VisitBlocked(), false);
}

VisitPlayer(id, bool:blocked, bool:spawn)
{
    new TeamName:side = get_member(id, m_iTeam);
    new team = side == TEAM_TERRORIST ? 1 : side == TEAM_CT ? 2 : 0;
    VisitUpdate(id, lastCs, team, side == TEAM_SPECTATOR, blocked, spawn);
}

bool:VisitOwned(id)
{
    if (!VisitEligible(id)) { VisitSeal(VISIT_UNKNOWN, VISIT_INELIGIBLE); return false; }
    if (get_user_userid(id) != seat[id][vOwner]) { VisitSeal(VISIT_UNKNOWN, VISIT_OWNER); return false; }
    return true;
}

public VisitSpawn(id)
{
    if (running && seat[id][vOwner] && VisitTick() && VisitOwned(id))
    {
        VisitPlayer(id, VisitBlocked(), bool:is_user_alive(id));
    }
    return HC_CONTINUE;
}

public VisitSample()
{
    if (!VisitTick()) { return; }
    sampleCs = lastCs;
    new bool:blocked = VisitBlocked();
    new alive[MAX_PLAYERS + 1];
    for (new id = 1; id <= MaxClients; id++)
    {
        if (!seat[id][vOwner]) { continue; }
        if (!VisitOwned(id)) { return; }
        VisitPlayer(id, blocked, false);
        alive[id] = is_user_alive(id) && get_member(id, m_iJoiningState) == JOINED;
    }
    VisitOpponents(lastCs, alive, !blocked && get_member_game(m_bGameStarted) && !get_member_game(m_bFreezePeriod)
        && get_member_game(m_iRoundWinStatus) == WINSTATUS_NONE
        && Float:get_member_game(m_flRestartRoundTime) == 0.0);
}

public client_disconnected(id, bool:drop, message[], maxlen)
{
    #pragma unused message, maxlen
    if (!running || !seat[id][vOwner] || !VisitTick()) { return; }
    if (seat[id][vOwner] != get_user_userid(id)) { VisitSeal(VISIT_UNKNOWN, VISIT_OWNER); return; }
    VisitClose(id, lastCs, drop ? VISIT_DROP : VISIT_UNKNOWN);
}

public VisitStop()
{
#if defined VISITS_PILOT
    if (pilotWaiting) { PilotCancel(); return; }
#endif
    if (VisitTick()) { VisitSeal(VISIT_STOP); }
}

public VisitMapEnd()
{
#if defined VISITS_PILOT
    if (pilotWaiting) { PilotCancel(); return HC_CONTINUE; }
#endif
    if (VisitTick()) { VisitSeal(VISIT_MAP); }
    return HC_CONTINUE;
}

public server_changelevel(map[])
{
    #pragma unused map
    VisitMapEnd();
    return PLUGIN_CONTINUE;
}

public plugin_pause() { VisitSeal(VISIT_UNKNOWN, VISIT_PAUSE); }
public plugin_end() { VisitSeal(VISIT_UNKNOWN, VISIT_UNLOAD); }
