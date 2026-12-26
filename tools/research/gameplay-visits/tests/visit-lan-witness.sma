// Numeric cross-check for one isolated LAN visit. No names or slot identifiers in output.
#pragma semicolon 1
#pragma tabsize 4
#include <amxmodx>
#include <fakemeta>
#include <reapi>

enum { START = 1, SAMPLE, ENTER, SPAWN, LEAVE, STOP };
new slot, bool:seen, bool:spawned, bool:watching;
new utcStart, gameStart, lastTime, worstGap, lagSeconds, leadSeconds, samples;
new rawTime, rawKind, backCs, priorKind, nextKind;
new Float:frameTime;

public plugin_init()
{
    register_plugin("Private LAN visit witness", "1", "GoldSrcOps");
    new ip[48], level[32];
    get_cvar_string("ip", ip, charsmax(ip));
    get_mapname(level, charsmax(level));
    if (!equal(ip, "127.0.0.1") || MaxClients != 32 || get_cvar_num("sv_lan") != 1
        || !equal(level, "de_dust2") || cvar_exists("goldsrcops_practice_enabled"))
    {
        set_fail_state("Not a private visit fixture");
        return;
    }
    register_srvcmd("visit_fixture_read", "Read");
    register_srvcmd("clock_start", "BeginClock");
    register_srvcmd("clock_read", "ReadClock");
    if (!register_forward(FM_StartFrame, "FrameMarker")
        || RegisterHookChain(RG_CBasePlayer_Spawn, "Spawned", true) == INVALID_HOOKCHAIN)
    {
        set_fail_state("Missing witness hook");
        return;
    }
    server_print("WITNESS_BOOT train=0");
}

public Read()
{
    server_print("WITNESS_ROSTER train=0 connected=%d active=%d timeout=%d", get_playersnum(1),
        get_playersnum(), get_cvar_num("sv_timeout"));
}

// An engine forward independent of the observer's game rules hook.
public FrameMarker()
{
    frameTime = get_gametime();
    return FMRES_IGNORED;
}

// Model the old clock in parallel, including non-playing spawn callbacks.
TraceClock(kind)
{
    new now = floatround(get_gametime() * 100.0);
    if (!backCs && now < rawTime)
    {
        backCs = rawTime - now;
        priorKind = rawKind;
        nextKind = kind;
    }
    rawTime = now;
    rawKind = kind;
}

public client_putinserver(id)
{
    if (!watching || seen || is_user_bot(id) || is_user_hltv(id))
    {
        set_fail_state("Unexpected roster");
        return;
    }
    slot = id;
    seen = true;
    TraceClock(ENTER);
    server_print("WITNESS_IN t=%.4f train=0", frameTime);
}

public Spawned(id)
{
    if (id != slot || !watching) { return HC_CONTINUE; }
    TraceClock(SPAWN);
    if (!spawned && is_user_alive(id) && get_member(id, m_iJoiningState) == JOINED
        && (get_member(id, m_iTeam) == TEAM_TERRORIST || get_member(id, m_iTeam) == TEAM_CT))
    {
        spawned = true;
        server_print("WITNESS_SPAWN t=%.4f train=0", frameTime);
    }
    return HC_CONTINUE;
}

public client_disconnected(id, bool:drop, message[], maxlen)
{
    #pragma unused message, maxlen
    if (id != slot || !watching) { return; }
    TraceClock(LEAVE);
    server_print("WITNESS_OUT t=%.4f drop=%d", frameTime, drop);
    slot = 0;
}

public BeginClock()
{
    if (utcStart || get_playersnum(1)) { set_fail_state("Invalid witness start"); return; }
    watching = true;
    utcStart = get_systime();
    TraceClock(START);
    lastTime = gameStart = rawTime;
    set_task(0.1, "Heartbeat", 7123, _, _, "b");
    server_print("WITNESS_START t=%.4f", get_gametime());
}

public Heartbeat()
{
    TraceClock(SAMPLE);
    new now = floatround(frameTime * 100.0);
    new drift = get_systime() - utcStart - (now - gameStart) / 100;
    if (now < lastTime) { set_fail_state("Witness frame reversed"); return; }
    worstGap = max(worstGap, now - lastTime);
    lagSeconds = max(lagSeconds, drift);
    leadSeconds = max(leadSeconds, -drift);
    samples++;
    lastTime = now;
}

public ReadClock()
{
    if (!watching || slot) { set_fail_state("Invalid witness end"); return; }
    watching = false;
    remove_task(7123);
    TraceClock(STOP);
    server_print("WITNESS_RAW back_cs=%d previous=%d current=%d", backCs, priorKind, nextKind);
    server_print("WITNESS_CLOCK t=%.4f samples=%d max_cs=%d lag=%d lead=%d",
        frameTime, samples, worstGap, lagSeconds, leadSeconds);
}
