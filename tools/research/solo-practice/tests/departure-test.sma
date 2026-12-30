#pragma semicolon 1
#include <amxmodx>

// No live players, client commands or changes to server cvars.
new actor = 2, serial = 11, extraSlot, extraSerial, extraMode;
new moved[2], Float:normal, Float:play;
new occupants = 1, userid = 11, authorized = 1, alive = 1, team = 2;
new lan, quota, gate, walls, bot, proxy, pending, commands, recipient, checks, failures;
new bool:owner = true;

#define get_cvar_num(%1) (equal(%1, "sv_lan") ? lan : quota)
#define get_playersnum(%1) occupants
#define goldsrcops_practice_gate_v1() gate
#define Walls() walls
#define task_exists(%1) (pending == %1)
#define Owner() owner
#define is_user_connected(%1) (userid > 0)
#define is_user_authorized(%1) authorized
#define is_user_alive(%1) alive
#define is_user_bot(%1) bot
#define is_user_hltv(%1) proxy
#define get_user_userid(%1) userid
#define get_member(%1,%2) team
#define TEAM_CT 2
#define client_cmd(%1,%2) RecordCommand(%1, %2)
#include <practice-departure>

RecordCommand(id, const command[])
{
    commands++;
    recipient = id;
    if (!equal(command, "g6_dr_leave")) { failures++; }
}

CheckExit(expected)
{
    ConfirmedExit();
    checks++;
    if (commands != expected || sentExit != expected) { failures++; }
}

public plugin_init()
{
    register_plugin("Solo practice departure checks", "1.0", "GoldSrcOps");
    register_srvcmd("test_practice_departure", "RunDepartureTests");
}

public RunDepartureTests()
{
    normal = play = 1.0;
    CheckExit(0);
    moved[1] = 1;
    pending = 19915; CheckExit(0);
    pending = 19916; CheckExit(0); pending = 0;
    occupants = 2; CheckExit(0); occupants = 1;
    gate = 1; CheckExit(0); gate = 0;
    walls = 4; CheckExit(0); walls = 0;
    quota = 1; CheckExit(0); quota = 0;
    lan = 1; CheckExit(0); lan = 0;
    bot = 1; CheckExit(0); bot = 0;
    proxy = 1; CheckExit(0); proxy = 0;
    team = 1; CheckExit(0); team = TEAM_CT;
    authorized = 0; CheckExit(0); authorized = 1;
    alive = 0; CheckExit(0); alive = 1;
    userid = 12; CheckExit(0); userid = serial;
    owner = false; CheckExit(0); owner = true;
    CheckExit(1);
    if (recipient != actor) { failures++; }
    CheckExit(1);
    owner = false;
    extraSlot = actor;
    extraMode = 4;
    extraSerial = 12;
    userid = 13;
    PracticeClientLeft(actor);
    userid = extraSerial;
    CheckExit(1); // No callback for the original connection.
    userid = serial;
    PracticeClientLeft(actor);
    extraSerial = serial;
    CheckExit(1); // A reused slot requires a new user ID.
    extraSerial = userid = 12;
    extraMode = 1; CheckExit(1); extraMode = 4;
    CheckExit(2);
    if (recipient != extraSlot) { failures++; }
    PracticeClientLeft(extraSlot);
    CheckExit(2);
    if (receivedExit != 2) { failures++; }
    server_print("PRACTICE_DEPARTURE=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
    return PLUGIN_HANDLED;
}
