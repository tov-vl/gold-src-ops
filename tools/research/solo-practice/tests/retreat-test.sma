#pragma semicolon 1
#include <amxmodx>
#include <fakemeta>
#include <reapi>

// Run the complete opponent include. Only the participants, trace result,
// clock input, command ports and hook return are supplied by this fixture.
new const soloActor = 3, slotBot = 4, COMMAND = 625;
new serialFirst = 7, deniedSession, practiceGate, checks, failures;
new bool:rotatedDust, bool:laid, bool:current, bool:pair, bool:frozen, bool:visible;
new Float:approach[3] = {592.0, 216.0, 38.0};
new Float:guest[3], Float:opponent[3], Float:angles[3], Float:protection;
new Float:along, Float:across, Float:up;
new buttons, reads, writes, blocks;

Check(bool:ok, const why[])
{
    checks++;
    if (ok) { return; }
    failures++;
    if (failures <= 5) { server_print("ASSERTION_FAILED practice retreat %s", why); }
}

ReadInput(cmd, UserCmd:field, any:...)
{
    if (cmd != COMMAND) { set_fail_state("Foreign command"); }
    reads++;
    switch (field)
    {
        case UC_ForwardMove: setarg(2, 0, _:along);
        case UC_SideMove: setarg(2, 0, _:across);
        case UC_ViewAngles:
            for (new i = 0; i < 3; i++) { setarg(2, i, _:angles[i]); }
        default: set_fail_state("Unexpected input");
    }
}

WriteInput(cmd, UserCmd:field, any:value)
{
    if (cmd != COMMAND) { set_fail_state("Foreign command"); }
    writes++;
    switch (field)
    {
        case UC_ForwardMove: along = Float:value;
        case UC_SideMove: across = Float:value;
        case UC_Buttons: buttons = value;
        case UC_UpMove: up = Float:value;
        default: set_fail_state("Unexpected output");
    }
}

Location(id, key, Float:result[3])
{
    reads++;
    if (id == slotBot && key == pev_origin) { result = opponent; }
    else if (id == soloActor && key == pev_origin) { result = guest; }
    else if (id == soloActor && key == pev_v_angle) { result = Float:{0.0, 90.0, 0.0}; }
    else if (id == soloActor && key == pev_view_ofs) { result = Float:{0.0, 0.0, 17.0}; }
    else { set_fail_state("Unexpected position"); }
}

Trace(fn, const Float:start[3], const Float:end[3], mode, ignore, tr)
{
    #pragma unused start, end
    if (fn != EngFunc_TraceLine || mode != DONT_IGNORE_MONSTERS || ignore != soloActor)
        { set_fail_state("Unexpected trace"); }
    set_tr2(tr, TR_pHit, visible ? slotBot : 0);
}

#define get_uc ReadInput
#define set_uc WriteInput
#define pev Location
#define engfunc Trace
#define Member(%1) (current && %1 == slotBot)
#define PracticePairCurrent() pair
#define is_user_alive(%1) (%1 == soloActor || %1 == slotBot)
#define get_member_game(%1) frozen
#undef get_member
#define get_member(%1,%2) protection
#define SetHookChainReturn(%1,%2) blocks++
#define PracticeWaitExpired(%1,%2,%3,%4) (%1 - %2 >= 9.0)
#include <practice-opponent>

Input(id)
{
    reads = writes = 0;
    return PracticeBotInput(id, COMMAND, 0);
}

TestProtection(moveTick, blindTick, protectedTicks, expected)
{
    PracticeBeginOpponent();
    guest = Float:{520.0, -280.0, 38.0};
    opponent = approach;
    protection = 1.0 + protectedTicks / 16.0;
    for (new tick = 0; tick <= expected; tick++)
    {
        visible = tick != blindTick;
        if (tick == moveTick) { guest[0] += 9.0; }
        PracticeWatchOpponent(1.0 + tick / 16.0);
        Check(released == (tick == expected), "wrong release frame");
        blocks = 0;
        PracticeDamage(soloActor, 0, slotBot, 10.0, 0);
        Check(blocks == (tick < expected ? 1 : 0), "damage permission");
    }
}

TestAdmission()
{
    rotatedDust = laid = current = pair = released = true;
    opponent = Float:{592.0, 300.0, 38.0};
    angles = Float:{0.0, 90.0, 0.0};
    along = 250.0;
    across = 63.0;
    up = 43.0;
    buttons = IN_ATTACK;
    practiceGate = 0;
    Check(Input(slotBot) == FMRES_IGNORED && !reads && !writes, "disabled");
    practiceGate = 1;
    Check(Input(soloActor) == FMRES_IGNORED && !reads && !writes, "guest");
    current = false;
    Check(Input(slotBot) == FMRES_IGNORED && !reads && !writes, "stale slot");
    current = true;
    pair = false;
    Check(Input(slotBot) == FMRES_HANDLED && !reads && !buttons && along == 0.0 && across == 0.0 && up == 0.0, "inactive");
    pair = true;
    frozen = true;
    buttons = IN_ATTACK;
    Check(Input(slotBot) == FMRES_HANDLED && !reads && !buttons, "frozen");
    frozen = false;
    PracticeBeginOpponent();
    buttons = IN_ATTACK;
    opponent[1] = 134.0;
    Check(Input(slotBot) == FMRES_HANDLED && !buttons && writes == 4 && floatabs(along - 168.0) < 0.001
        && floatabs(across) < 0.001, "protected approach");
}

TestVector(Float:yaw, Float:c, Float:s, Float:y, Float:dx, Float:dy, Float:expected)
{
    opponent[1] = y;
    angles = Float:{27.0, 0.0, -12.0};
    angles[1] = yaw;
    along = dx*c + dy*s;
    across = dx*s - dy*c;
    up = 7.25;
    buttons = IN_ATTACK | IN_DUCK | IN_BACK;
    new result = Input(slotBot);
    Check(floatabs(along*c + across*s - dx) < 0.001, "lateral drift");
    Check(floatabs(along*s - across*c - expected) < 0.001, "wrong retreat");
    Check(buttons == (IN_ATTACK | IN_DUCK | IN_BACK) && up == 7.25 && angles[0] == 27.0
        && angles[1] == yaw && angles[2] == -12.0, "buttons or aim changed");
    if (expected < dy) { Check(result == FMRES_HANDLED && writes == 2, "missing correction"); }
    else { Check(result == FMRES_IGNORED && !writes, "unnecessary correction"); }
    if (!rotatedDust) { Check(!reads, "intervention on control map"); }
}

public RunRetreatTests()
{
    new const Float:directions[][3] = {
        {0.0, 1.0, 0.0}, {90.0, 0.0, 1.0}, {-90.0, 0.0, -1.0}, {180.0, -1.0, 0.0},
        {36.869898, 0.8, 0.6}, {-36.869898, 0.8, -0.6}, {143.13010, -0.8, 0.6}, {-143.13010, -0.8, -0.6}
    };
    // World Y, requested outward speed, expected outward speed. All lateral inputs are retained.
    new const Float:samples[][3] = {
        {150.0, 250.0, 250.0}, {216.0, 17.0, 17.0}, {216.0, 250.0, 84.0},
        {224.0, 250.0, 36.0}, {227.0, 250.0, 18.0}, {229.5, 250.0, 3.0},
        {230.0, 250.0, 0.0}, {268.0, 5.0, 0.0}, {268.0, -250.0, -250.0}
    };
    checks = failures = deniedSession = 0;
    TestAdmission();
    TestProtection(4, -1, -1, 40);
    TestProtection(8, -1, -1, 44);
    TestProtection(4, 20, -1, 61);
    TestProtection(4, -1, 8, 49);
    for (new layout = 0; layout < 2; layout++)
    {
        rotatedDust = bool:layout;
        for (new i = 0; i < sizeof(directions); i++)
        for (new j = 0; j < sizeof(samples); j++)
        for (new step = -1; step <= 1; step++)
        {
            TestVector(directions[i][0], directions[i][1], directions[i][2], samples[j][0],
                130.0 * step, samples[j][1], samples[j][rotatedDust ? 2 : 1]);
        }
    }
    server_print("PRACTICE_RETREAT=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
}

public plugin_init()
{
    register_plugin("Solo practice retreat checks", "1.0", "GoldSrcOps");
    register_srvcmd("test_practice_retreat", "RunRetreatTests");
}
