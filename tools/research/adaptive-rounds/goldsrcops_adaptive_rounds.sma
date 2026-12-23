#pragma semicolon 1
#pragma tabsize 4
#include <amxmodx>
#include <fakemeta>
#include <reapi>

#if defined GOLDSRCOPS_ROUNDS_PRACTICE
    #if !defined GOLDSRCOPS_ROUNDS_HOST
        #error Practice host requires the dedicated server profile
    #endif
#endif

#if defined GOLDSRCOPS_PRIVATE_PRACTICE || defined GOLDSRCOPS_ROUNDS_PRACTICE
    native goldsrcops_practice_gate_v1();
#endif

#if defined GOLDSRCOPS_ROUNDS_HOST
    #if defined GOLDSRCOPS_PRIVATE_PRACTICE
        #error Private fixtures cannot be used on a dedicated host
    #endif
    #define ROUNDS_LAN 0
#else
    #define ROUNDS_LAN 1
#endif

const Float:SHORT_PAUSE = 0.8;
const SHORT_FREEZE = 2;
const Float:DEFAULT_TIME = 5.0;

new bool:candidate, bool:shortCandidate, bool:shortFreeze, bool:borrowed;
new Float:boundary;
new owner[MAX_PLAYERS + 1];
new Float:original[MAX_PLAYERS + 1], Float:deferred[MAX_PLAYERS + 1];

public plugin_init()
{
    register_plugin("GoldSrcOps adaptive rounds", "0.1.0", "GoldSrcOps");
    if (MaxClients != 32) { return; }
    // The host installer checks -ip in the unit. Only the lab sets +ip.
    #if !defined GOLDSRCOPS_ROUNDS_HOST
        new address[48];
        get_cvar_string("ip", address, charsmax(address));
        if (!equal(address, "127.0.0.1")) { return; }
    #endif
    if (RegisterHookChain(RG_RoundEnd, "ChooseTimers") == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_RoundEnd, "LatchTimers", true) == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_CSGameRules_RestartRound, "BeforeRestart") == INVALID_HOOKCHAIN
        || RegisterHookChain(RG_CSGameRules_RestartRound, "AfterRestart", true) == INVALID_HOOKCHAIN
        || register_forward(FM_PlayerPreThink, "CheckRespawn") <= 0)
    {
        set_fail_state("Missing adaptive round hooks");
    }
    #if defined GOLDSRCOPS_ROUNDS_HOST
        register_srvcmd("goldsrcops_rounds_status", "RoundsStatus");
    #endif
    server_print("ADAPTIVE_READY hooks=5");
}

#if defined GOLDSRCOPS_ROUNDS_HOST
public RoundsStatus()
{
#if defined GOLDSRCOPS_ROUNDS_PRACTICE
    server_print("ADAPTIVE_GATE version=1 blocked=%d", goldsrcops_practice_gate_v1() != 0);
#endif
    server_print("ADAPTIVE_STATUS version=0.1.0 slots=%d lan=%d practice=%d bomb=%d", MaxClients,
        get_cvar_num("sv_lan"), cvar_exists("goldsrcops_practice_enabled"), get_member_game(m_bMapHasBombTarget));
}
#endif

bool:Eligible()
{
    // server.cfg can set sv_lan after plugin_init.
    if (get_cvar_num("sv_lan") != ROUNDS_LAN || get_cvar_num("mp_round_infinite")
        || !get_member_game(m_bGameStarted) || get_member_game(m_bFreezePeriod)
        || !get_member_game(m_bMapHasBombTarget)) { return false; }
#if defined GOLDSRCOPS_PRIVATE_PRACTICE || defined GOLDSRCOPS_ROUNDS_PRACTICE
    // The host keeps the controller loaded even when the drill is disarmed.
    return cvar_exists("goldsrcops_practice_enabled") && goldsrcops_practice_gate_v1() == 0;
#else
    // A practice host requires the build with the mandatory scoring gate.
    return !cvar_exists("goldsrcops_practice_enabled");
#endif
}

bool:SmallMatch()
{
    new t, ct;
    for (new id = 1; id <= MaxClients; id++)
    {
        // Count the eliminated side too. Ignore spectators and incomplete joins.
        if (!is_user_connected(id) || is_user_hltv(id) || is_user_bot(id)
            || get_member(id, m_iJoiningState) != JOINED) { continue; }
        switch (TeamName:get_member(id, m_iTeam))
        {
            case TEAM_CT: ct++;
            case TEAM_TERRORIST: t++;
        }
    }
    return t > 0 && ct > 0 && t + ct <= 4;
}

bool:Scored(WinStatus:status, ScenarioEventEndRound:event)
{
    switch (event)
    {
        case ROUND_TARGET_BOMB, ROUND_TERRORISTS_WIN: return status == WINSTATUS_TERRORISTS;
        case ROUND_TARGET_SAVED, ROUND_BOMB_DEFUSED, ROUND_CTS_WIN: return status == WINSTATUS_CTS;
    }
    return false;
}

public ChooseTimers(const WinStatus:status, const ScenarioEventEndRound:event, const Float:delay)
{
    candidate = Scored(status, event) && Eligible() && !get_member_game(m_bCompleteReset)
        && get_member_game(m_iRoundWinStatus) == WINSTATUS_NONE
        && Float:get_member_game(m_flRestartRoundTime) == 0.0;
    shortCandidate = candidate && delay == DEFAULT_TIME && get_cvar_float("mp_round_restart_delay") == DEFAULT_TIME
        && get_cvar_float("mp_freezetime") == DEFAULT_TIME && SmallMatch();
    if (shortCandidate) { SetHookChainArg(3, ATYPE_FLOAT, SHORT_PAUSE); }
    return HC_CONTINUE;
}

public LatchTimers(const WinStatus:status, const ScenarioEventEndRound:event, const Float:delay)
{
    new Float:due = Float:get_member_game(m_flRestartRoundTime);
    if (candidate && Scored(status, event) && get_member_game(m_iRoundWinStatus) == status
        && delay > 0.0 && floatabs(due - get_gametime() - delay) < 0.05)
    {
        boundary = due;
        shortFreeze = shortCandidate && floatabs(delay - SHORT_PAUSE) < 0.001;
    }
    else if (event == ROUND_GAME_RESTART && get_member_game(m_bCompleteReset))
    {
        // A reset can replace an already scored round. Never shorten the reset.
        shortFreeze = false;
        if (boundary > 0.0) { boundary = due; }
    }
    candidate = shortCandidate = false;
    return HC_CONTINUE;
}

bool:OwnsDeadline(id)
{
    return owner[id] && is_user_connected(id) && get_user_userid(id) == owner[id]
        && !is_user_alive(id) && get_member(id, m_bGameForcingRespawn)
        && Float:get_member(id, m_flRespawnPending) == deferred[id];
}

ReleaseDeadline(id)
{
    if (OwnsDeadline(id)) { set_member(id, m_flRespawnPending, original[id]); }
    owner[id] = 0;
}

public CheckRespawn(id)
{
    if (!boundary && !owner[id]) { return FMRES_IGNORED; }
    if (!is_user_connected(id) || is_user_alive(id) || !get_member(id, m_bGameForcingRespawn))
    {
        owner[id] = 0;
        return FMRES_IGNORED;
    }
    if (!boundary || Float:get_member_game(m_flRestartRoundTime) != boundary
        || get_member_game(m_iRoundWinStatus) == WINSTATUS_NONE || !Eligible())
    {
        ReleaseDeadline(id);
        return FMRES_IGNORED;
    }

    // Zero makes GameDLL schedule a new respawn. Keep its flag and move only
    // deadlines that could fire before RestartRound, including the boundary tick.
    new Float:pending = Float:get_member(id, m_flRespawnPending);
    if (pending > 0.0 && pending <= boundary + 0.05)
    {
        if (!OwnsDeadline(id))
        {
            owner[id] = get_user_userid(id);
            original[id] = pending;
        }
        deferred[id] = boundary + 1.0;
        set_member(id, m_flRespawnPending, deferred[id]);
    }
    return FMRES_IGNORED;
}

public BeforeRestart()
{
    if (shortFreeze && boundary > 0.0 && Float:get_member_game(m_flRestartRoundTime) == boundary
        && get_member_game(m_iRoundWinStatus) != WINSTATUS_NONE && !get_member_game(m_bCompleteReset)
        && Eligible() && get_cvar_float("mp_freezetime") == DEFAULT_TIME)
    {
        set_cvar_num("mp_freezetime", SHORT_FREEZE);
        borrowed = true;
    }
    shortFreeze = false;
    boundary = 0.0;
    for (new id = 1; id <= MaxClients; id++) { ReleaseDeadline(id); }
    return HC_CONTINUE;
}

RestoreFreeze()
{
    if (borrowed && get_cvar_float("mp_freezetime") == float(SHORT_FREEZE))
    {
        set_cvar_float("mp_freezetime", DEFAULT_TIME);
    }
    borrowed = false;
}

public AfterRestart()
{
    RestoreFreeze();
    return HC_CONTINUE;
}

public plugin_end()
{
    RestoreFreeze();
    for (new id = 1; id <= MaxClients; id++) { ReleaseDeadline(id); }
}
