// Visual layer of the isolated solo controller. No tasks survive a practice cycle.
#define ZONE_LIMIT 416.0
#define RAIL_INSET 2.0
#define ZONE_PERIOD 0.30
#define HINT_PERIOD 0.90
#define HINT_HOLD 0.94
#define HINT_FADE 0.04
#define BEAM_TENTHS 5

new fxSprite, fxSync, fxOwner, fxSerial, fxCycle, fxFrames, fxLines, fxStarts, fxStops;
new Float:fxNext, Float:fxHint, Float:fxWarn, Float:fxExpires;
new bool:fxNear, bool:fxRetired;

public plugin_precache()
{
    if (file_exists("sprites/laserbeam.spr", true))
    {
        fxSprite = precache_model("sprites/laserbeam.spr");
    }
}

bool:InitGuidance()
{
    if (!fxSprite || !file_exists("addons/amxmodx/data/lang/goldsrcops-practice.txt")
        || register_dictionary("goldsrcops-practice.txt") == 0)
    {
        return false;
    }
    fxSync = CreateHudSyncObj();
    return fxSync != 0;
}

BeamSegment(id, const Float:p[3], const Float:q[3], width, brightness)
{
    fxLines++;
    if (is_user_bot(id)) { return; } // Synthetic participants have no renderer.

    message_begin(MSG_ONE_UNRELIABLE, SVC_TEMPENTITY, _, id);
    write_byte(TE_BEAMPOINTS);
    for (new k = 0; k < 3; k++) { engfunc(EngFunc_WriteCoord, p[k]); }
    for (new k = 0; k < 3; k++) { engfunc(EngFunc_WriteCoord, q[k]); }
    write_short(fxSprite);
    write_byte(0);
    write_byte(0);
    write_byte(BEAM_TENTHS);
    write_byte(width);
    write_byte(0);
    write_byte(38);
    write_byte(207);
    write_byte(255);
    write_byte(brightness);
    write_byte(0);
    message_end();
}

DrawPerimeter(id)
{
    new Float:a[3], Float:b[3];
    for (new j = 0; j < 4; j++)
    {
        new axis = j % 2, other = 1 - axis;
        a = pivot;
        a[axis] += j < 2 ? ZONE_LIMIT - RAIL_INSET : RAIL_INSET - ZONE_LIMIT;
        a[other] -= ZONE_LIMIT - RAIL_INSET;
        a[2] -= 27.0;
        b = a;
        b[other] += (ZONE_LIMIT - RAIL_INSET) * 2.0;
        BeamSegment(id, a, b, 28, 245);
        a[2] += 34.0;
        b[2] = a[2];
        BeamSegment(id, a, b, 13, 195);

        // Each side owns a different corner. Short posts also mark openings in scenery.
        for (new k = 0; k < 4; k++)
        {
            a[other] = pivot[other] + float(j < 2 ? 1 : -1) * float(axis ? 1 : -1)
                * (ZONE_LIMIT - RAIL_INSET) * (1.0 - float(k) * 0.5);
            a[2] = pivot[2] - 32.0;
            b = a;
            b[2] = pivot[2] + (k ? 10.0 : 25.0);
            BeamSegment(id, a, b, k ? 10 : 17, 206);
        }
    }
    fxFrames++;
}

bool:GuideAllowed(id)
{
    return stage == 1 && phaseStarted == 2 && practiceGate && laid && compact
        && serialFirst != deniedSession && id == soloActor && Member(id) && Member(slotBot)
        && get_playersnum() == 2 && is_user_alive(id);
}

StartGuidance()
{
    if (fxOwner || fxCycle == cycle || !GuideAllowed(soloActor) || WallCount() != 4) { return; }

    fxOwner = soloActor;
    fxSerial = serialFirst;
    fxCycle = cycle;
    fxNext = fxHint = fxWarn = fxExpires = 0.0;
    fxNear = fxRetired = false;
    fxStarts++;
    fxFrames = fxLines = 0;
    new lang = PlayerLanguage(fxOwner), Float:now = get_gametime();
    PlayerChat(fxOwner, "[GoldSrcOps] %L", PLAYER_LANGUAGES[lang], "PR_HELP");
    server_print("B4_START t=%.3f cycle=%d lang=%s walls=%d span=%.1f", now, cycle,
        PLAYER_LANGUAGES[lang], WallCount(), 2.0 * (ZONE_LIMIT - RAIL_INSET));
    GuidanceTick(now);
}

ClearEdgeWarning()
{
    if (!fxNear) { return; }
    if (is_user_connected(fxOwner) && get_user_userid(fxOwner) == fxSerial && actor[fxOwner])
    {
        ClearSyncHud(fxOwner, fxSync);
    }
    fxNear = false;
}

StopGuidance()
{
    if (!fxOwner) { return; }
    ClearEdgeWarning();
    fxStops++;
    server_print("B4_END t=%.3f cycle=%d frames=%d segments=%d walls=%d",
        get_gametime(), fxCycle, fxFrames, fxLines, WallCount());
    fxOwner = fxSerial = 0;
    fxNext = fxHint = fxWarn = 0.0;
}

// Keep the last send's nominal expiry. Clearing the entire Director stack
// would also remove unrelated messages from the ordinary HUD.
bool:GuidanceCleared(Float:now)
{
    return !fxOwner && !fxSerial && !fxNear && now >= fxExpires;
}

UpdateEdgeWarning(Float:now)
{
    new Float:pos[3];
    pev(fxOwner, pev_origin, pos);
    if (floatabs(pos[0] - pivot[0]) <= ZONE_LIMIT - 66.0 && floatabs(pos[1] - pivot[1]) <= ZONE_LIMIT - 66.0)
    {
        ClearEdgeWarning();
        return;
    }
    if (fxNear && now < fxWarn) { return; }
    fxNear = true;
    fxWarn = now + HINT_PERIOD;
    set_hudmessage(90, 222, 255, 0.02, 0.425, 0, 0.0, 1.15, 0.0, 0.12, -1);
    ShowSyncHudMsg(fxOwner, fxSync, "%L", PLAYER_LANGUAGES[PlayerLanguage(fxOwner)], "PR_NEAR");
}

GuidanceTick(Float:now)
{
    if (!fxOwner || fxRetired) { return; }
    if (cycle != fxCycle || !GuideAllowed(fxOwner) || get_user_userid(fxOwner) != fxSerial)
    {
        // Admission can close a frame before the controller removes the walls.
        // Latch the exit so this cycle cannot resume or follow a reused slot.
        ClearEdgeWarning();
        fxRetired = true;
        return;
    }

    if (g_hud_disabled[fxOwner]) { ClearEdgeWarning(); }
    if (now >= fxNext)
    {
        fxNext = now + ZONE_PERIOD;
        DrawPerimeter(fxOwner);
        // The scene can advance game time after the host sampled this frame.
        fxExpires = floatmax(fxExpires, get_gametime() + float(BEAM_TENTHS) / 10.0);
        if (!g_hud_disabled[fxOwner]) { UpdateEdgeWarning(now); }
    }

    // The text deadline is independent of the frame-rounded beam refresh.
    if (g_hud_disabled[fxOwner] || now < fxHint) { return; }
    fxHint = now + HINT_PERIOD;
    new lang = PlayerLanguage(fxOwner), header[96], detail[100];
    formatex(header, charsmax(header), "%L", PLAYER_LANGUAGES[lang], "PR_ZONE");
    formatex(detail, charsmax(detail), "%L", PLAYER_LANGUAGES[lang], "PR_RAIL");

    // Director messages share a stack. Let this pair expire within one second
    // of its last send, without overwriting other plugins' messages.
    set_dhudmessage(210, 225, 210, 0.08, 0.63, 0, 0.0, HINT_HOLD, 0.0, HINT_FADE);
    show_dhudmessage(fxOwner, "%s^n%s", header, detail);
    fxExpires = floatmax(fxExpires, get_gametime() + (HINT_HOLD + HINT_FADE));
    if (fxFrames == 1 || fxNear)
    {
        server_print("B4_HUD t=%.3f lang=%s edge=%d %s / %s", now, PLAYER_LANGUAGES[lang], fxNear, header, detail);
    }
}

stock GuidanceState()
{
    server_print("B4_INFO cycle=%d owner=%d starts=%d stops=%d frames=%d segments=%d near=%d",
        fxCycle, fxOwner, fxStarts, fxStops, fxFrames, fxLines, fxNear);
}
