// Screened starts and approach points from the two accepted lab layouts.
// Both teams use the same human pad. The drill never changes their sides.
new Float:pivot[3], Float:practicePads[2][3], Float:approach[3];
new walls[4];
new bool:laid, bool:practiceFallen;
const bool:compact = true;
#include <practice-visuals>

#if !defined GOLDSRCOPS_TRIAL_PRACTICE
PracticeInitScene()
{
    if (!cvar_exists("gso_lab_readiness")) { register_cvar("gso_lab_readiness", "0"); }
}
#endif

bool:PracticeFile(const path[], const expected[])
{
    new digest[65];
    return file_exists(path) && hash_file(path, Hash_Sha256, digest, charsmax(digest)) > 0
        && equal(digest, expected);
}

new bool:rotatedDust;

bool:PracticeAssets()
{
    new map[32], prefix[32];
    get_mapname(map, charsmax(map));
    get_cvar_string("yb_name_prefix", prefix, charsmax(prefix));
    if (!equal(prefix, "[BOT]") || !PracticeFile("addons/amxmodx/data/lang/goldsrcops-practice.txt",
        "75b918b115114c2680a9684a9152dd2670e9d70cad4f2fe565758b5a2bcf2ba8")) { return false; }
    if (equal(map, "de_train"))
    {
        return PracticeFile("addons/yapb/data/graph/de_train.graph",
            "afec48acabd7f94d63573b46f76e436cb7c0190eb0331d5ad3b82fb2c624db10");
    }
    if (!equal(map, "de_dust2")) { return false; }
    return PracticeFile("addons/yapb/data/graph/de_dust2.graph",
        "215f7fa0a08c55c95ad68a74d4c17f92960960fab4315598db84482e65a49a18");
}

bool:PracticeFree(const Float:point[3], id, tr)
{
    engfunc(EngFunc_TraceHull, point, point, DONT_IGNORE_MONSTERS, HULL_HUMAN, id, tr);
    return !get_tr2(tr, TR_StartSolid) && !get_tr2(tr, TR_AllSolid);
}

bool:PracticeFloor(const Float:point[3], tr)
{
    new Float:below[3], Float:normal[3], Float:fraction;
    below = point;
    below[2] -= 8.0;
    engfunc(EngFunc_TraceHull, point, below, IGNORE_MONSTERS, HULL_HUMAN, 0, tr);
    get_tr2(tr, TR_vecPlaneNormal, normal);
    get_tr2(tr, TR_flFraction, fraction);
    // A trace into the BSP can report -1. Require actual contact and
    // reject floors provided by a movable entity.
    return !get_tr2(tr, TR_StartSolid) && !get_tr2(tr, TR_AllSolid)
        && fraction < 1.0 && get_tr2(tr, TR_pHit) <= 0 && normal[2] >= 0.995;
}

bool:PracticePath(const Float:from[3], const Float:to[3], tr)
{
    new Float:fraction;
    engfunc(EngFunc_TraceHull, from, to, IGNORE_MONSTERS, HULL_HUMAN, 0, tr);
    get_tr2(tr, TR_flFraction, fraction);
    return !get_tr2(tr, TR_StartSolid) && !get_tr2(tr, TR_AllSolid) && fraction == 1.0;
}

bool:PracticeLayout(tr)
{
    if (!PracticeFloor(pivot, tr) || !PracticeFloor(approach, tr)) { return false; }
    for (new i = 0; i < 2; i++)
    {
        if (!PracticeFloor(practicePads[i], tr) || !PracticePath(pivot, practicePads[i], tr)) { return false; }
    }
    return PracticePath(practicePads[1], approach, tr);
}

bool:PracticeLoadScene()
{
    if (!PracticeAssets()) { server_print("PRACTICE_SCENE missing=assets"); return false; }
    // Admission rechecks assets. Only scene setup may assign the world-space target.
    new map[32];
    get_mapname(map, charsmax(map));
    rotatedDust = bool:equal(map, "de_dust2");
    if (rotatedDust)
    {
        pivot = Float:{520.0, 40.0, 38.0};
        approach = Float:{72.0, 176.0, 0.0};
    }
    else
    {
        pivot = Float:{-1566.8, 1342.8, -185.9};
        approach = Float:{-200.0, 0.0, 0.0};
    }
    if (!InitGuidance()) { server_print("PRACTICE_SCENE missing=guidance"); return false; }
    practicePads[0] = pivot;
    practicePads[1] = pivot;
    if (rotatedDust)
    {
        practicePads[0][1] -= 320.000;
        practicePads[1][0] += 160.000;
        practicePads[1][1] += 320.000;
    }
    else
    {
        practicePads[0][0] += 320.0;
        practicePads[1][0] -= 160.0;
        practicePads[1][1] += 277.128;
    }
    for (new i = 0; i < 3; i++) { approach[i] += pivot[i]; }
    new tr = create_tr2();
    new bool:valid = PracticeLayout(tr);
    free_tr2(tr);
    if (!valid) { server_print("PRACTICE_SCENE missing=layout"); return false; }
    return RegisterHookChain(RG_CBasePlayer_Spawn, "PracticeRespawn", true) != INVALID_HOOKCHAIN
        && RegisterHookChain(RG_CBasePlayer_TakeDamage, "PracticeDamage") != INVALID_HOOKCHAIN
        && register_forward(FM_CmdStart, "PracticeBotInput") > 0;
}

bool:PracticeWall(ent)
{
    if (!ent || !pev_valid(ent)) { return false; }
    new name[32];
    pev(ent, pev_classname, name, charsmax(name));
    return bool:equal(name, "goldsrcops_practice_wall");
}

WallCount()
{
    new count;
    for (new i = 0; i < sizeof walls; i++) { if (PracticeWall(walls[i])) { count++; } }
    return count;
}

PracticeRemoveWalls()
{
    for (new i = 0; i < sizeof walls; i++)
    {
        if (PracticeWall(walls[i])) { engfunc(EngFunc_RemoveEntity, walls[i]); }
        walls[i] = 0;
    }
}

bool:PracticeWalls()
{
    for (new i = 0; i < sizeof walls; i++)
    {
        new ent = engfunc(EngFunc_CreateNamedEntity, engfunc(EngFunc_AllocString, "info_target"));
        if (!pev_valid(ent)) { PracticeRemoveWalls(); return false; }
        walls[i] = ent;
        new Float:pos[3], Float:mins[3], Float:maxs[3], axis = i % 2;
        pos = pivot;
        pos[axis] += i < 2 ? ZONE_LIMIT + 16.0 : -ZONE_LIMIT - 16.0;
        mins[axis] = -16.0;
        maxs[axis] = 16.0;
        mins[1-axis] = -448.0;
        maxs[1-axis] = 448.0;
        mins[2] = -512.0;
        maxs[2] = 512.0;
        set_pev(ent, pev_classname, "goldsrcops_practice_wall");
        set_pev(ent, pev_movetype, MOVETYPE_NONE);
        set_pev(ent, pev_solid, SOLID_BBOX);
        engfunc(EngFunc_SetSize, ent, mins, maxs);
        engfunc(EngFunc_SetOrigin, ent, pos);
    }
    return WallCount() == sizeof walls;
}

bool:PracticePlace(id)
{
    new pad = id == soloActor ? 0 : 1;
    new tr = create_tr2();
    new bool:free = PracticeFree(practicePads[pad], id, tr);
    free_tr2(tr);
    if (!free) { return false; }
    new Float:angle[3], Float:zero[3];
    angle[1] = rotatedDust ? (pad == 0 ? 90.0 : -150.0) : (pad == 0 ? -180.0 : -60.0);
    engfunc(EngFunc_SetOrigin, id, practicePads[pad]);
    set_pev(id, pev_velocity, zero);
    set_pev(id, pev_angles, angle);
    set_pev(id, pev_v_angle, angle);
    set_pev(id, pev_fixangle, 1);
    return true;
}

public PracticeRespawn(id)
{
    if (laid && PracticePairCurrent() && Member(id) && serialFirst != deniedSession
        && is_user_alive(id) && !PracticePlace(id)) { deniedSession = serialFirst; }
    return HC_CONTINUE;
}

bool:PracticeSceneClean()
{
    return !laid && !feedbackPending && !WallCount() && GuidanceCleared(get_gametime());
}

bool:PracticeReady(id)
{
#if defined GOLDSRCOPS_TRIAL_PRACTICE
    // Storage readiness includes the canonical, unambiguous Steam identity.
    if (!is_user_authorized(id) || !g_saved_ready[id]) { return false; }
#endif
    return is_user_alive(id) && IsPlaying(id) && !get_member(id, m_bHasC4);
}

bool:PracticeOpenZone()
{
    if (!PracticePairCurrent() || !PracticeHostAllowed()) { return false; }
    new name[32];
    get_user_name(slotBot, name, charsmax(name));
    if (contain(name, "[BOT]") != 0 || !is_user_alive(soloActor) || !is_user_alive(slotBot)
        || !PracticeWalls() || !PracticePlace(slotBot) || !PracticePlace(soloActor))
    {
        PracticeRemoveWalls();
        return false;
    }
    practiceFallen = false;
    laid = true;
    PracticeBeginOpponent();
    PracticeBeginFeedback();
    StartGuidance();
    return fxOwner == soloActor;
}

PracticeCloseZone()
{
    laid = false;
    PracticeRemoveWalls();
    StopGuidance();
    if (feedbackPending)
    {
        new reason = PracticeFinishFeedback(soloActor, practiceFallen, get_gametime() - issued >= PRACTICE_MAX);
        server_print("PRACTICE_END cycle=%d reason=%s", cycle, PRACTICE_END_TAGS[reason]);
    }
}

PracticeSceneFrame(Float:now)
{
    if (!laid) { return; }
    if (WallCount() != 4) { deniedSession = serialFirst; }
    if (PracticePairCurrent() && serialFirst != deniedSession)
    {
        PracticeWatchOpponent(now);
    }
    GuidanceTick(now);
}
