#pragma semicolon 1
#include <amxmodx>
#include <fakemeta>
#include <reapi>

#if defined TEST_VISITS
    native visits_fixture_enter(id);
#endif

public plugin_init()
{
    register_plugin("Visit lab driver", "1", "GoldSrcOps");
    register_srvcmd("test_visit_driver", "Drive");
    register_srvcmd("test_visit_map", "NextMap");
#if defined TEST_VISITS
    register_srvcmd("test_visit_minute", "ObserveMinute");
    register_srvcmd("test_visit_wait", "WaitForTeam");
    register_srvcmd("test_visit_after", "AfterStop");
    register_srvcmd("test_visit_equip", "EquipControl");
    register_srvcmd("test_visit_opponent", "AddOpponent");
    if (RegisterHookChain(RG_CBasePlayer_Spawn, "WitnessSpawn", true) == INVALID_HOOKCHAIN)
    { set_fail_state("Missing independent spawn counter"); }
#endif
}

public NextMap() { engine_changelevel("de_dust2"); }

NewBot(const label[])
{
    new message[128];
    new id = engfunc(EngFunc_CreateFakeClient, label);
    if (!id) { set_fail_state("Missing slot"); }
    if (pev_valid(id) == 2) { engfunc(EngFunc_FreeEntPrivateData, id); }
    dllfunc(DLLFunc_ClientConnect, id, label, "127.0.0.1", message);
    dllfunc(DLLFunc_ClientPutInServer, id);
    if (!is_user_bot(id) || !is_user_connected(id)) { set_fail_state("Not a fixture"); }
    return id;
}

public Drive()
{
    new id = NewBot("Dummy");
#if defined TEST_VISITS
    visits_fixture_enter(id);
    rg_set_user_team(id, TEAM_SPECTATOR);
    set_task(0.35, "RemoveFirst");
#else
    rg_set_user_team(id, TEAM_CT);
    set_member(id, m_iJoiningState, JOINED);
    rg_round_respawn(id);
    set_task(0.35, "FinishBot");
#endif
}

#if defined TEST_VISITS
new prior, weapons, spawns, beforeRespawn, health, frags, deaths, money;

public WitnessSpawn(id)
{
    if (id == 1 && is_user_alive(id)) { spawns++; }
    return HC_CONTINUE;
}

public RemoveFirst()
{
    prior = get_user_userid(1);
    rh_drop_client(1, "synthetic");
    set_task(0.25, "Reuse");
}

public Reuse()
{
    new id = NewBot("Replacement");
    if (id != 1 || get_user_userid(id) == prior) { set_fail_state("No slot reuse"); }
    visits_fixture_enter(id);
    JoinTeam(id);
    set_task(0.35, "Ready");
}

public WaitForTeam()
{
    new id = NewBot("Waiting");
    if (id != 1) { set_fail_state("Expected one waiting connection"); }
    visits_fixture_enter(id);
    set_task(10.17, "JoinLate");
    server_print("DRIVER_WAITING");
}

public JoinLate()
{
    JoinTeam(1);
    set_task(0.35, "FinishLate");
}

public FinishLate()
{
    if (!is_user_alive(1)) { set_fail_state("Missing delayed spawn"); }
    rh_drop_client(1, "synthetic");
    server_print("DRIVER_FINISHED");
}

JoinTeam(id, TeamName:side = TEAM_CT)
{
    rg_set_user_team(id, side);
    set_member(id, m_iJoiningState, JOINED);
    set_member(id, m_bJustConnected, false);
    set_member(id, m_iMenu, Menu_OFF);
    set_member(id, m_bMissionBriefing, false);
    rg_round_respawn(id);
}

public AddOpponent()
{
    new id = NewBot("Opponent");
    if (id != 2) { set_fail_state("Missing second slot"); }
    visits_fixture_enter(id);
    JoinTeam(id, TEAM_TERRORIST);
    server_cmd("sv_restart 1");
    server_exec();
    set_task(0.2, "CheckCombat", 8718, _, _, "b");
}

public CheckCombat()
{
    if (!get_member_game(m_bGameStarted) && !get_member_game(m_bFreezePeriod)
        && Float:get_member_game(m_flRestartRoundTime) == 0.0)
    {
        rg_check_win_conditions();
        return;
    }
    if (!get_member_game(m_bGameStarted) || get_member_game(m_bFreezePeriod)
        || get_member_game(m_iRoundWinStatus) != WINSTATUS_NONE
        || Float:get_member_game(m_flRestartRoundTime) != 0.0
        || !is_user_alive(1) || !is_user_alive(2)
        || get_member(1, m_iTeam) != TEAM_CT || get_member(2, m_iTeam) != TEAM_TERRORIST) { return; }
    remove_task(8718);
    set_task(0.35, "CombatReady");
}

public CombatReady()
{
    server_print("DRIVER_OPPONENT");
}

public Ready()
{
    prior = get_user_userid(1);
    if (!is_user_alive(1)) { set_fail_state("Missing live player"); }
    server_print("DRIVER_READY");
}

// Fake clients can have only the suit bit. Seed a real weapon before stop.
public EquipControl()
{
    if (!user_has_weapon(1, CSW_MP5NAVY) && rg_give_item(1, "weapon_mp5navy") <= 0)
    { set_fail_state("Could not give control weapon"); }
    if (!user_has_weapon(1, CSW_MP5NAVY)) { set_fail_state("Missing control weapon"); }
    weapons = pev(1, pev_weapons);
    health = get_user_health(1);
    frags = get_user_frags(1);
    deaths = get_member(1, m_iDeaths);
    money = get_member(1, m_iAccount);
    server_print("DRIVER_BEFORE weapons=%d mp5=1", weapons);
}

public AfterStop()
{
    if (!is_user_alive(1) || get_user_userid(1) != prior || get_member(1, m_iTeam) != TEAM_CT
        || !user_has_weapon(1, CSW_MP5NAVY) || pev(1, pev_weapons) != weapons
        || get_user_health(1) != health || get_user_frags(1) != frags || get_member(1, m_iDeaths) != deaths
        || get_member(1, m_iAccount) != money)
    { set_fail_state("Player changed during stop"); }
    server_print("DRIVER_UNCHANGED weapons=%d mp5=1", pev(1, pev_weapons));
    beforeRespawn = spawns;
    rg_round_respawn(1);
    set_task(0.35, "AfterSpawn");
}

public AfterSpawn()
{
    server_print("DRIVER_RESPAWN alive=%d same=%d ct=%d spawns=%d weapons=%d mp5=%d",
        is_user_alive(1), get_user_userid(1) == prior, get_member(1, m_iTeam) == TEAM_CT,
        spawns - beforeRespawn, pev(1, pev_weapons), user_has_weapon(1, CSW_MP5NAVY));
    if (!is_user_alive(1) || get_user_userid(1) != prior || get_member(1, m_iTeam) != TEAM_CT
        || spawns != beforeRespawn + 1)
    { set_fail_state("Respawn after stop failed"); }
    rh_drop_client(1, "synthetic");
    server_print("DRIVER_AFTER");
}

public ObserveMinute()
{
    set_task(61.0, "EndMinute");
}

public EndMinute()
{
    if (!is_user_connected(1)) { set_fail_state("Lost long connection"); }
    rh_drop_client(1, "synthetic");
    server_print("DRIVER_MINUTE");
}
#else
public FinishBot()
{
    rh_drop_client(1, "synthetic");
    server_print("DRIVER_READY");
}
#endif
