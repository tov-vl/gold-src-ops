#pragma semicolon 1
#include <amxmodx>
#include <fakemeta>

// Supply the controller contract. Only the clock, participants and HUD sinks
// are simulated. The plugin uses AMXX's real dictionary and formatters.
new const PLAYER_LANGUAGES[][] = { "ru", "en" };
new const EXPECTED[][] = {
    "Без рейтинга^nГолубые линии - граница",
    "Unranked practice^nBlue boundary lines"
};
new const EDGE[][] = { "Граница зоны. Вернитесь к центру.", "Zone boundary. Move back toward the center." };
new const soloActor = 3, slotBot = 4;
new bool:actor[MAX_PLAYERS + 1], bool:g_hud_disabled[MAX_PLAYERS + 1];
new stage, phaseStarted, practiceGate, bool:laid, bool:compact, cycle, serialFirst, deniedSession;
new Float:pivot[3], Float:position[3], Float:clockTime;
new language, walls, occupants, userId, originalId, bool:connected, bool:alive, bool:botPresent;
new checks, failures, chats, hints, warnings, clears;
new bool:styled, bool:checkCadence;
new Float:lifetime, Float:lastSend;

#define get_gametime() clockTime
#define get_playersnum() occupants
#define is_user_alive(%1) (%1 == soloActor && alive)
#define is_user_bot(%1) (%1 == soloActor || %1 == slotBot)
#define is_user_connected(%1) (%1 == soloActor && connected)
#define get_user_userid(%1) (%1 == soloActor ? userId : 0)
#define pev FixturePosition
#define set_dhudmessage CaptureStyle
#define show_dhudmessage CaptureHint
#define ShowSyncHudMsg CaptureEdge
#define ClearSyncHud CaptureClear
#include <practice-visuals>
#undef get_gametime
#undef get_playersnum
#undef is_user_alive
#undef is_user_bot
#undef is_user_connected
#undef get_user_userid
#undef pev
#undef set_dhudmessage
#undef show_dhudmessage
#undef ShowSyncHudMsg
#undef ClearSyncHud

public plugin_init()
{
    register_plugin("Solo practice guidance checks", "1.0", "GoldSrcOps");
    if (!InitGuidance()) { set_fail_state("Practice guidance unavailable"); }
    register_srvcmd("test_practice_guidance", "RunTests");
}

Check(bool:ok, const reason[])
{
    checks++;
    if (ok) { return; }
    failures++;
    server_print("ASSERTION_FAILED cycle=%d t=%.3f %s", cycle, clockTime, reason);
}

WallCount() { return walls; }
bool:Member(id)
{
    if (id == slotBot) { return botPresent; }
    return id == soloActor && actor[id] && connected && serialFirst == userId;
}
PlayerLanguage(id)
{
    Check(id == soloActor, "language lookup for another slot");
    return language;
}
FixturePosition(id, field, Float:result[3])
{
    Check(id == soloActor && field == pev_origin, "wrong origin query");
    result = position;
}
PlayerChat(id, const fmt[], any:...)
{
    new text[256];
    vformat(text, charsmax(text), fmt, 3);
    Check(id == soloActor && contain(text, "[GoldSrcOps] ") == 0, "private introduction");
    chats++;
}

CaptureStyle(r, g, b, Float:x, Float:y, effect, Float:fx, Float:hold, Float:fadeIn, Float:fadeOut)
{
    Check(r == 210 && g == 225 && b == 210 && x == 0.08 && y == 0.63, "hint color or position");
    Check(!effect && fx == 0.0 && fadeIn == 0.0 && hold == 0.94 && fadeOut == 0.04, "hint effect or time");
    lifetime = fadeIn + hold + fadeOut;
    styled = true;
}

CaptureHint(id, const fmt[], any:...)
{
    new text[256];
    vformat(text, charsmax(text), fmt, 3);
    Check(styled && id == soloActor && originalId == userId, "missing style or wrong target");
    // Formatted UTF-8 bytes can be sign-extended in Pawn cells. Compare the strings.
    Check(strcmp(text, EXPECTED[language]) == 0, "expected the two compact localized lines");
    if (checkCadence && hints)
    {
        Check(clockTime - lastSend >= 0.899 && clockTime <= lastSend + lifetime, "refresh burst or gap");
    }
    styled = false;
    lastSend = clockTime;
    hints++;
}

CaptureEdge(id, sync, const fmt[], any:...)
{
    new text[128];
    vformat(text, charsmax(text), fmt, 4);
    Check(id == soloActor && sync == fxSync && strcmp(text, EDGE[language]) == 0, "edge warning");
    warnings++;
}
CaptureClear(id, sync)
{
    Check(id == soloActor && sync == fxSync && connected && originalId == userId, "unsafe warning clear");
    clears++;
}

Prepare(lang)
{
    cycle++;
    stage = practiceGate = 1;
    phaseStarted = occupants = 2;
    walls = 4;
    serialFirst = userId = originalId = 100 + cycle;
    deniedSession = 0;
    connected = alive = botPresent = laid = compact = actor[soloActor] = true;
    g_hud_disabled[soloActor] = false;
    language = lang;
    clockTime = 0.0;
    position[0] = position[1] = 0.0;
    chats = hints = warnings = clears = 0;
    styled = false;
}

Tick(Float:now)
{
    clockTime = now;
    GuidanceTick(now);
}

TestDisplay(lang)
{
    Prepare(lang);
    checkCadence = true;
    StartGuidance();
    StartGuidance();
    Check(chats == 1 && hints == 1 && warnings == 0, "single immediate introduction and hint");
    Tick(0.31);
    Tick(0.62);
    Tick(0.899);
    Check(hints == 1, "premature refresh");
    Tick(0.90); // The next beam update is not due until 0.92.
    Check(hints == 2, "text waited for the perimeter");
    for (new frame = 28; frame <= 128; frame++) { Tick(float(frame) / 30.0); }
    Check(hints == 5 && chats == 1, "30 Hz refresh cadence");

    // The host can run other scene logic between the frame timestamp and
    // the actual send. Stop immediately after that delayed send.
    clockTime = lastSend + 0.912;
    GuidanceTick(lastSend + 0.90);
    Check(hints == 6 && clockTime == lastSend, "final refresh");
    new Float:stopped = clockTime, frames = fxFrames;
    StopGuidance();
    StopGuidance();
    Check(!GuidanceCleared(stopped + lifetime - 0.001), "announced off before the last hint faded");
    Check(GuidanceCleared(stopped + lifetime) && !fxHint && !fxWarn && !fxNext, "late or dirty cleanup");
    StartGuidance();
    Tick(stopped + 0.90);
    Tick(stopped + 1.0);
    Tick(stopped + 5.0);
    Check(hints == 6 && chats == 1 && !fxOwner && !styled, "stale or restarted guidance");
    Check(lastSend + lifetime <= stopped + 1.0 && clears == 0, "late expiry or unrelated HUD clear");
    Check(fxFrames == frames, "perimeter redrawn after stop");
    checkCadence = false;
}

TestEdge()
{
    Prepare(0);
    position[0] = 350.0;
    StartGuidance();
    Check(!warnings, "boundary threshold");
    position[1] = -351.0;
    Tick(0.31);
    Tick(0.62);
    Check(warnings == 1, "edge entry or repeated warning");
    position[1] = 0.0;
    Tick(0.93);
    Check(clears == 1, "return to center");
    position[0] = 351.0;
    Tick(1.24);
    g_hud_disabled[soloActor] = true;
    Tick(1.25);
    Tick(2.5);
    Check(hints == 2 && warnings == 2 && clears == 2, "hide HUD while at edge");
    g_hud_disabled[soloActor] = false;
    Tick(2.81);
    StopGuidance();
    Check(hints == 3 && warnings == 3 && clears == 3, "restore HUD and clear on exit");
}

enum
{
    GateClosed,
    NewParticipant,
    SessionDenied,
    BotLeft,
    ParticipantDied,
    ParticipantLeft,
    SlotReused,
    NewCycle,
    ExitCount
};

TestExit(kind)
{
    Prepare(1);
    position[0] = -351.0;
    StartGuidance();
    switch (kind)
    {
        case GateClosed: practiceGate = 0;
        case NewParticipant: occupants++;
        case SessionDenied: deniedSession = serialFirst;
        case BotLeft: botPresent = false;
        case ParticipantDied: alive = false;
        case ParticipantLeft: connected = false;
        case SlotReused: { userId++; serialFirst = userId; }
        case NewCycle: cycle++;
    }
    Tick(0.01);
    new expectedClears = (kind == ParticipantLeft || kind == SlotReused) ? 0 : 1;
    Check(clears == expectedClears, "edge clear on admission loss");
    // A transiently restored roster cannot revive this cycle.
    practiceGate = 1;
    occupants = 2;
    deniedSession = 0;
    botPresent = alive = connected = true;
    Tick(1.25);
    StopGuidance();
    Tick(3.0);
    Check(hints == 1 && warnings == 1 && !fxOwner, "late send after exit");
    Check(clears == expectedClears && fxFrames == 1, "late warning clear or perimeter redraw");
}

public RunTests()
{
    Prepare(0);
    walls = 3;
    StartGuidance();
    walls = 4;
    phaseStarted = 1;
    StartGuidance();
    Check(!chats && !hints && !fxOwner, "unready practice");
    phaseStarted = 2;
    g_hud_disabled[soloActor] = true;
    StartGuidance();
    clockTime = 1.27;
    GuidanceTick(1.25);
    Check(chats == 1 && !hints && !warnings, "HUD disabled at start");
    StopGuidance();
    Check(!GuidanceCleared(1.769) && GuidanceCleared(1.771), "wrong beam lifetime with hidden text");
    TestDisplay(0);
    TestDisplay(1);
    TestEdge();
    for (new kind = 0; kind < ExitCount; kind++) { TestExit(kind); }
    GuidanceState();
    Check(fxStarts == 4 + ExitCount && fxStops == fxStarts, "one cleanup per active cycle");
    server_print("PRACTICE_GUIDANCE=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
    return PLUGIN_HANDLED;
}
