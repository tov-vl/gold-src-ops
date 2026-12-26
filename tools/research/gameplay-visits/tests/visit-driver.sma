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
new prior;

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

JoinTeam(id)
{
    rg_set_user_team(id, TEAM_CT);
    set_member(id, m_iJoiningState, JOINED);
    set_member(id, m_bJustConnected, false);
    set_member(id, m_iMenu, Menu_OFF);
    set_member(id, m_bMissionBriefing, false);
    rg_round_respawn(id);
}

public Ready()
{
    if (!is_user_alive(1)) { set_fail_state("Missing live player"); }
    server_print("DRIVER_READY");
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
