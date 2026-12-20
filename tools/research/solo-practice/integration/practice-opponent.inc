// The only modified inputs belong to the current YaPB slot and serial.
// Let the participant move and see the opponent continuously before release.
const Float:PRACTICE_REACTION = 2.25;
new Float:liveSince, Float:inViewSince, Float:lastView, Float:movedAt;
new Float:previousSpot[3], Float:travel;
new bool:released;

PracticeBeginOpponent()
{
    liveSince = inViewSince = lastView = movedAt = travel = 0.0;
    released = false;
}

bool:PracticeBotLive()
{
    return laid && serialFirst != deniedSession && PracticePairCurrent()
        && is_user_alive(soloActor) && is_user_alive(slotBot);
}

// Dust2 layout C. The rear cover is along positive world Y.
// Leave strafing across the lane, aim, firing and movement toward the guest to YaPB.
bool:PracticeLimitRetreat(id, cmd)
{
    if (!rotatedDust) { return false; }
    new Float:pos[3], Float:angles[3], Float:longitudinal, Float:side;
    pev(id, pev_origin, pos);
    get_uc(cmd, UC_ViewAngles, angles);
    get_uc(cmd, UC_ForwardMove, longitudinal);
    get_uc(cmd, UC_SideMove, side);
    new Float:c = floatcos(angles[1], degrees), Float:s = floatsin(angles[1], degrees);
    new Float:away = longitudinal * s - side * c;
    new Float:limit = floatmax(0.0, (approach[1] + 14.0 - pos[1]) * 6.0);
    if (away <= limit) { return false; }

    new Float:excess = away - limit;
    set_uc(cmd, UC_ForwardMove, longitudinal - excess * s);
    set_uc(cmd, UC_SideMove, side + excess * c);
    return true;
}

public PracticeBotInput(id, cmd, seed)
{
    #pragma unused seed
    if (!practiceGate || id != slotBot || !Member(id)) { return FMRES_IGNORED; }
    new bool:playing = PracticeBotLive() && !get_member_game(m_bFreezePeriod);
    if (playing && released) { return PracticeLimitRetreat(id, cmd) ? FMRES_HANDLED : FMRES_IGNORED; }

    new Float:forwardSpeed, Float:sideSpeed;
    if (playing)
    {
        new Float:pos[3], Float:angles[3];
        pev(id, pev_origin, pos);
        get_uc(cmd, UC_ViewAngles, angles);
        new Float:x = approach[0] - pos[0], Float:y = approach[1] - pos[1];
        new Float:distance = floatsqroot(x*x + y*y);
        if (distance > 12.0)
        {
            new Float:scale = floatmin(168.0, distance * 4.0) / distance;
            new Float:c = floatcos(angles[1], degrees), Float:s = floatsin(angles[1], degrees);
            forwardSpeed = (x*c + y*s) * scale;
            sideSpeed = (x*s - y*c) * scale;
        }
    }
    set_uc(cmd, UC_Buttons, 0);
    set_uc(cmd, UC_ForwardMove, forwardSpeed);
    set_uc(cmd, UC_SideMove, sideSpeed);
    set_uc(cmd, UC_UpMove, 0.0);
    return FMRES_HANDLED;
}

public PracticeDamage(victim, inflictor, attacker, Float:amount, kind)
{
    #pragma unused inflictor, amount, kind
    if (!practiceGate || attacker != slotBot || !Member(attacker)) { return HC_CONTINUE; }
    if (released && victim == soloActor && PracticeBotLive()) { return HC_CONTINUE; }
    SetHookChainReturn(ATYPE_INTEGER, 0);
    return HC_SUPERCEDE;
}

bool:PracticeVisible(const Float:pos[3], Float:now)
{
    if (Float:get_member(soloActor, m_flSpawnProtectionEndTime) >= now
        || Float:get_member(slotBot, m_flSpawnProtectionEndTime) >= now) { return false; }
    new Float:target[3], Float:eye[3], Float:angle[3];
    pev(slotBot, pev_origin, target);
    pev(soloActor, pev_view_ofs, eye);
    pev(soloActor, pev_v_angle, angle);
    for (new axis = 0; axis < 3; axis++) { eye[axis] += pos[axis]; }
    target[2] += 12.0;
    new Float:distance = get_distance_f(eye, target);
    new Float:dot = (target[0] - eye[0]) * floatcos(angle[1], degrees)
        + (target[1] - eye[1]) * floatsin(angle[1], degrees);
    if (distance < 96.0 || dot < 0.707107 * distance) { return false; }
    new tr = create_tr2();
    engfunc(EngFunc_TraceLine, eye, target, DONT_IGNORE_MONSTERS, soloActor, tr);
    new hit = get_tr2(tr, TR_pHit);
    free_tr2(tr);
    return hit == slotBot;
}

PracticeWatchOpponent(Float:now)
{
    if (released || !PracticeBotLive() || get_member_game(m_bFreezePeriod)) { return; }
    new Float:pos[3];
    pev(soloActor, pev_origin, pos);
    if (!liveSince)
    {
        liveSince = now;
        previousSpot = pos;
    }
    if (now - lastView < 0.05) { return; }
    travel += get_distance_f(pos, previousSpot);
    previousSpot = pos;
    if (!movedAt && travel > 8.0) { movedAt = now; }
    if (!PracticeVisible(pos, now)) { inViewSince = 0.0; }
    else if (!inViewSince || now - lastView > 0.09) { inViewSince = now; }
    lastView = now;
    if (PracticeWaitExpired(now, liveSince, travel, inViewSince)) { deniedSession = serialFirst; }
    else if (movedAt && now - movedAt >= PRACTICE_REACTION && inViewSince
        && now - inViewSince >= PRACTICE_REACTION + 0.25) { released = true; }
}
