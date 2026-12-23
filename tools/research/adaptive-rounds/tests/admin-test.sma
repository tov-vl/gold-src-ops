#pragma semicolon 1
#include <amxmodx>
#include <fakemeta>
#include <hamsandwich>
#include <reapi>

new serial[MAX_PLAYERS + 1];
#define is_user_bot(%1) (serial[%1] != get_user_userid(%1))
#include "goldsrcops_adaptive_rounds.sma"
#undef is_user_bot

new ct, mate, attacker, extra, step, spawns, resets;
new bool:spawned[MAX_PLAYERS + 1];
new Float:killedAt, Float:wonAt, Float:resetAt, Float:restartAt;
new bool:inRestart;

public plugin_cfg()
{
#if defined GOLDSRCOPS_ROUNDS_PRACTICE
    register_srvcmd("test_round_release", "ReleaseTeams");
#endif
    register_srvcmd("test_round_admin", "Begin");
    RegisterHookChain(RG_RoundEnd, "Verdict", true);
    RegisterHookChain(RG_CSGameRules_RestartRound, "Entering");
    RegisterHookChain(RG_CBasePlayer_Spawn, "Spawned", true);
    RegisterHookChain(RG_CSGameRules_OnRoundFreezeEnd, "Thaw", true);
    register_forward(FM_StartFrame, "Frame");
}

#if defined GOLDSRCOPS_ROUNDS_PRACTICE
new bool:draining;

public ReleaseTeams()
{
    if (step != 5 || resets != 2 || !inRestart || spawns != 2 || get_playersnum(1) != 4)
    {
        set_fail_state("Unexpected final roster");
    }
    for (new id = 1; id <= MaxClients; id++)
    {
        if (!is_user_connected(id)) { continue; }
        if (!is_user_bot(id) || get_user_userid(id) != serial[id]) { set_fail_state("Unknown actor"); }
        server_cmd("kick #%d", serial[id]);
    }
    // Disconnecting the last member of a team can itself issue a new verdict.
    // Close the five completed cases before removing the synthetic roster.
    step = ct = mate = 0;
    draining = true;
    server_exec();
}
#endif

Join(TeamName:side)
{
    new message[128], name[24];
    formatex(name, charsmax(name), "Player%d", get_playersnum(1));
    new id = engfunc(EngFunc_CreateFakeClient, name);
    if (!id) { set_fail_state("No free slot"); }
    dllfunc(DLLFunc_ClientConnect, id, name, "127.0.0.1", message);
    dllfunc(DLLFunc_ClientPutInServer, id);
    serial[id] = get_user_userid(id);
    rg_set_user_team(id, side);
    set_member(id, m_iJoiningState, JOINED);
    set_member(id, m_bJustConnected, false);
    set_member(id, m_bMissionBriefing, false);
    set_member(id, m_iMenu, Menu_OFF);
    rg_round_respawn(id);
    return id;
}

public Begin()
{
    if (ct || get_playersnum(1) || MaxClients != 32 || get_cvar_num("sv_lan") != ROUNDS_LAN
        || get_cvar_num("mp_freezetime") != 5 || get_cvar_num("mp_forcerespawn") != 1)
    {
        set_fail_state("Wrong initial profile");
    }
    ct = Join(TEAM_CT);
    mate = Join(TEAM_CT);
    attacker = Join(TEAM_TERRORIST);
    Join(TEAM_TERRORIST);
    server_cmd("sv_restart 1");
    server_exec();
}

public Frame()
{
#if defined GOLDSRCOPS_ROUNDS_PRACTICE
    if (draining && !get_playersnum(1))
    {
        draining = false;
        server_print("ADAPTIVE_EMPTY players=0");
    }
#endif
    // Fake clients need movement ticks to exercise the normal respawn path.
    new Float:idle[3];
    for (new id = 1; id <= MaxClients; id++)
    {
        if (serial[id] && is_user_connected(id) && serial[id] == get_user_userid(id))
        {
            engfunc(EngFunc_RunPlayerMove, id, idle, 0.0, 0.0, 0.0, 0, 0, 10);
        }
    }
}

public Spawned(id)
{
    if (id != ct && id != mate) { return HC_CONTINUE; }
    if (wonAt)
    {
        if (!inRestart || spawned[id]) { set_fail_state("Interim or duplicate respawn"); }
        spawned[id] = true;
        spawns++;
    }
    else if (killedAt && id == mate)
    {
        new Float:elapsed = get_gametime() - killedAt;
        if (floatabs(elapsed - 1.0) > 0.1 || get_member_game(m_iRoundWinStatus) != WINSTATUS_NONE)
        {
            set_fail_state("Ordinary respawn changed");
        }
        killedAt = 0.0;
        server_print("ADAPTIVE_COMBAT respawn=%.3f", elapsed);
    }
    return HC_CONTINUE;
}

public Thaw()
{
    if (!ct) { return HC_CONTINUE; }
    if (!get_member_game(m_bGameStarted)) { rg_check_win_conditions(); return HC_CONTINUE; }
    if (get_member_game(m_iRoundWinStatus) != WINSTATUS_NONE || Float:get_member_game(m_flRestartRoundTime) > 0.0)
    {
        return HC_CONTINUE;
    }
    if (step)
    {
        new Float:freeze = get_gametime() - restartAt;
        new bool:admin = step == 3 || step == 4;
        if (!inRestart || spawns != 2 || floatabs(freeze - (step == 1 || step == 5 ? 2.0 : 5.0)) > 0.1
            || get_cvar_float("mp_freezetime") != 5.0 || get_cvar_num("mp_forcerespawn") != 1
            || get_member_game(m_iNumTerroristWins) != (admin ? 0 : step == 2 ? 2 : 1)
            || boundary || shortFreeze || borrowed || owner[ct] || owner[mate])
        {
            set_fail_state("Restart, score or timer leak");
        }
        server_print("ADAPTIVE_STEP step=%d freeze=%.3f spawns=%d", step, freeze, spawns);
        if (step == 5)
        {
            if (resets != 2) { set_fail_state("Expected both reset commands"); }
            server_print("ADAPTIVE_ADMIN complete=1");
            return HC_CONTINUE;
        }
    }
    inRestart = false;
    wonAt = resetAt = restartAt = 0.0;
    spawns = 0;
    spawned[ct] = spawned[mate] = false;
    step++;
    if (step == 2) { extra = Join(TEAM_TERRORIST); }
    if (step == 4)
    {
        server_cmd("kick #%d", serial[extra]);
        server_exec();
    }
    set_task(2.6, "Combat");
    return HC_CONTINUE;
}

public Combat()
{
    killedAt = get_gametime();
    ExecuteHamB(Ham_TakeDamage, mate, attacker, attacker, 1000.0, DMG_BULLET);
    set_task(3.4, "Eliminate");
}

public Eliminate()
{
    // Send sv_restart just before GameDLL polls it, inside the 800 ms pause.
    if (step == 4 && floatabs(Float:get_member_game(m_tmNextPeriodicThink) - get_gametime() - 0.3) > 0.1)
    {
        set_task(0.05, "Eliminate");
        return;
    }
    if (killedAt || !is_user_alive(mate) || !is_user_alive(ct)) { set_fail_state("Combat did not resume"); }
    ExecuteHamB(Ham_TakeDamage, mate, attacker, attacker, 1000.0, DMG_BULLET);
    ExecuteHamB(Ham_TakeDamage, ct, attacker, attacker, 1000.0, DMG_BULLET);
    if (!wonAt) { set_fail_state("Missing verdict"); }
    if (step == 3) { set_task(1.25, "ReplaceRestart"); }
    if (step == 4) { server_cmd("sv_restart 1"); server_exec(); }
}

public ReplaceRestart()
{
    if (!OwnsDeadline(ct) || !OwnsDeadline(mate)) { set_fail_state("Missing held respawn"); }
    server_cmd("sv_restartround 2");
    server_exec();
}

public Verdict(const WinStatus:status, const ScenarioEventEndRound:event, const Float:delay)
{
    if (!step) { return HC_CONTINUE; }
    if (event == ROUND_GAME_RESTART)
    {
        if (!wonAt || resetAt || !get_member_game(m_bCompleteReset) || shortFreeze
            || (step != 3 && step != 4) || delay != (step == 3 ? 2.0 : 1.0))
        {
            set_fail_state("Invalid administrative restart");
        }
        resetAt = get_gametime();
        resets++;
    }
    else
    {
        new bool:small = step != 2 && step != 3;
        if (wonAt || event != ROUND_TERRORISTS_WIN || status != WINSTATUS_TERRORISTS || !boundary
            || shortFreeze != small || floatabs(delay - (small ? 0.8 : 5.0)) > 0.01)
        {
            set_fail_state("Wrong adaptive choice");
        }
        wonAt = get_gametime();
    }
    return HC_CONTINUE;
}

public Entering()
{
    if (!step) { return HC_CONTINUE; }
    restartAt = get_gametime();
    new Float:waited = restartAt - (resetAt ? resetAt : wonAt);
    new Float:expected = step == 3 ? 2.0 : step == 4 ? 1.0 : step == 2 ? 5.0 : 0.8;
    if (inRestart || !wonAt || is_user_alive(ct) || is_user_alive(mate) || floatabs(waited - expected) > 0.1)
    {
        set_fail_state("Restart deadline or player state");
    }
    server_print("ADAPTIVE_WAIT step=%d wait=%.3f", step, waited);
    inRestart = true;
    return HC_CONTINUE;
}
