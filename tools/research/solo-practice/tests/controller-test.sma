#pragma semicolon 1
#include <amxmodx>

// Only this plugin supplies simulated occupants, a clock and engine callbacks.
// The controller is the same include as in the private LAN build.
new bool:actor[MAX_PLAYERS + 1], bool:g_welcomed[MAX_PLAYERS + 1];
new sessions[MAX_PLAYERS + 1], teams[MAX_PLAYERS + 1];
new bool:alive[MAX_PLAYERS + 1], bool:admissible, bool:zone, bool:available, bool:layoutReady;
new Float:deadline, Float:clockTime;
new bool:verdict, bool:running, bool:verdictOnRecount;
new quota, tasks, opens, closes, admissions, refunds, matches, recounts, cleanups, signals;
new releases, freshRounds;
new bool:selection, bool:sceneBusy;
new checks, failures;

#define is_user_connected(%1) (sessions[%1] > 0)
#define get_user_userid(%1) sessions[%1]
#define is_user_alive(%1) alive[%1]
#define is_user_bot(%1) (!actor[%1])
#define get_playersnum() Occupants()
#include <practice-controller>
#undef is_user_connected
#undef get_user_userid
#undef is_user_alive
#undef is_user_bot
#undef get_playersnum

#include "feedback-tests.inc"
#include "stop-tests.inc"

public plugin_init()
{
    register_plugin("Solo practice lifecycle checks", "1.0", "GoldSrcOps");
    register_srvcmd("test_practice_controller", "RunControllerTests");
    if (register_dictionary("goldsrcops-practice.txt") == 0) { set_fail_state("Missing practice dictionary"); }
    register_srvcmd("test_practice_feedback", "RunFeedbackTests");
    register_srvcmd("test_practice_stop", "RunStopTests");
}

Check(bool:ok, const why[])
{
    checks++;
    if (ok) { return; }
    failures++;
    server_print("ASSERTION_FAILED practice t=%.3f cycle=%d stage=%d %s", clockTime, cycle, stage, why);
}

Occupants()
{
    new count;
    for (new id = 1; id <= MaxClients; id++) { if (sessions[id]) { count++; } }
    return count;
}

PracticeSide(id) { return teams[id]; }
bool:PracticeHasVerdict() { return verdict; }
bool:PracticeDraw() { return verdict && running; }
bool:PracticeStarted() { return running; }
Float:PracticeDeadline() { return deadline; }
PracticeSetDeadline(Float:value) { deadline = value; }
bool:PracticeReady(id) { return alive[id] && admissible; }
bool:PracticeProfileAvailable() { return available && quota == 0; }
PracticeQuota() { return quota; }
bool:PracticeSelectionClear(id) { return actor[id] && !selection; }
bool:PracticeSceneClean() { return !zone && !sceneBusy; }

PracticeCaptureProfile(id)
{
    Check(Member(id) && practiceGate && !quota && !zone && !deadline, "overlapping admission");
    admissions++;
    quota = 1;
}

PracticeReleaseBot() { releases++; quota = 0; }
PracticeRestoreMenus() { Check(!quota && !zone && practiceGate, "early menu restore"); }
PracticeRestoreProfile() { PracticeRestoreMenus(); }
PracticeCheckTeams()
{
    Check(!quota && !zone && practiceGate && PracticeOpposed(), "invalid native start");
    running = verdict = true;
    deadline = clockTime + 3.0;
    matches++;
}
PracticeRecount()
{
    recounts++;
    running = PracticeOpposed();
    if (verdictOnRecount)
    {
        Check(!PracticeMayScore(), "synchronous verdict escaped inside recount");
        verdictOnRecount = false;
        verdict = true;
        deadline = clockTime + 1.0;
    }
}
PracticeFinishRound(bool:commenced)
{
    Check(practiceGate && stage == PracticeRestoring && !zone && !quota, "early score release");
    if (!commenced) { refunds++; }
}
PracticeStopTasks() { tasks = 0; cleanups++; }
bool:PracticeOpenZone()
{
    Check(PracticePairCurrent() && !PracticeMayScore() && quota == 1, "wrong admission");
    opens++;
    zone = true;
    return layoutReady;
}
PracticeCloseZone()
{
    finalReason = PracticeFinishFeedback(soloActor, false, false);
    if (zone) { closes++; }
    zone = false;
}

PracticeSignal(kind, id)
{
    #pragma unused id
    signals++;
    if (kind == PracticeFresh) { freshRounds++; Check(PracticeMayScore(), "score still blocked after restart"); }
    if (kind == PracticeEnded) { Check(!PracticeMayScore(), "scoring during intermission"); }
}

Seat(slot, serial, side, bool:human = true)
{
    sessions[slot] = serial;
    teams[slot] = side;
    actor[slot] = human && serial > 0;
    alive[slot] = serial > 0 && (side == 1 || side == 2);
    g_welcomed[slot] = actor[slot];
}
Leave(slot) { Seat(slot, 0, 0); }

ResetMap(bool:enable = true)
{
    PracticeEndMap();
    Check(!tasks && !quota && !zone && !practiceDue, "previous map not closed");
    for (new id = 1; id <= MaxClients; id++) { Leave(id); }
    // A real map load starts a new plugin instance.
    practiceClosed = running = verdict = verdictOnRecount = false;
    deadline = clockTime = 0.0;
    cycle = signals = admissions = opens = closes = matches = refunds = recounts = cleanups = 0;
    layoutReady = admissible = available = true;
    selection = sceneBusy = false;
    releases = freshRounds = 0;
    tasks = 1;
    if (enable) { Check(PracticeEnable(clockTime), "failed to opt in on a clean map"); }
}
Tick(Float:delta = 0.1)
{
    clockTime += delta;
    PracticeReview(clockTime);
    PracticeTick(clockTime);
}
Restart()
{
    Check(deadline > clockTime, "missing or expired restart");
    clockTime = deadline;
    PracticeBeforeRound();
    if (stage == PracticeRestoring) { Check(!PracticeMayScore(), "score during restart"); }
    deadline = 0.0;
    verdict = false;
    PracticeAfterRound(clockTime);
}

WaitSolo(slot, side, serial)
{
    Tick();
    Tick(2.99);
    Check(stage == PracticeIdle && quota == 0 && !practiceGate, "admitted before wait");
    Tick(0.02);
    Check(stage == PracticeTraining && phaseStarted == PairWaiting && quota == 1
        && serialFirst == serial && ownerSide == side && Member(slot) && !PracticeMayScore(), "wrong owner");
}
Pair(slot, side, serial)
{
    Seat(slot, serial, 3 - side, false);
    Tick();
    Check(phaseStarted == PairScheduled && PracticeOwnsRestart() && !zone, "pair not scheduled");
}
Begin(side = 1)
{
    ResetMap();
    Seat(1, 101, side);
    WaitSolo(1, side, 101);
    Pair(2, side, 102);
    Restart();
    Check(zone && opens == 1 && phaseStarted == PairPlaying, "pair never opened");
}

TestAdmission()
{
    ResetMap();
    Seat(1, 1, 3);
    Tick(30.0);
    Seat(1, 1, 1);
    Tick();
    Seat(1, 2, 1);
    Tick(4.0);
    Check(!cycle && candidateSerial == 2, "stale wait on reused slot");
    g_welcomed[1] = false;
    Tick(4.0);
    g_welcomed[1] = true;
    admissible = false;
    Tick();
    admissible = true;
    available = false;
    Tick();
    Check(!cycle, "unready admission");
    available = true;
    deadline = clockTime + 5.0;
    Tick();
    Check(!cycle && deadline > clockTime, "overrode native restart on admission");
    Restart();
    Tick();
    Seat(2, 3, 1, false);
    Tick();
    Check(!deadline && !zone && phaseStarted == PairWaiting, "same-side bot");
    Tick(24.1);
    Check(deniedSession == 2 && !quota && !PracticeMayScore(), "trial did not expire");
    Leave(2);
    Tick();
    Restart();
    Tick(30.0);
    Check(cycle == 1 && !quota, "same expired session restarted");
    Seat(1, 4, 1);
    WaitSolo(1, 1, 4);
}

TestChoice(side, selection)
{
    Begin(side);
    Seat(3, 103, 0);
    Tick();
    Check(!zone && !quota && !PracticeMayScore() && stage == PracticeRemovingBot, "arrival");
    Tick(1.0);
    Check(!deadline && !waitingChoice, "restarted before bot exit");
    Leave(2);
    Tick();
    Tick(12.0);
    Check(waitingChoice == 103 && !deadline && !PracticeMayScore(), "menu not protected");
    if (!selection) { Leave(3); }
    else { Seat(3, 103, selection); }
    Tick();
    new bool:opposed = selection == 3 - side;
    Check(matches == _:opposed && normalCommencing == opposed, "unexpected commencement");
    Restart();
    Check(PracticeMayScore() && !quota && !zone && teams[1] == side && teams[3] == selection,
        "changed team or leaked practice");
    Check(refunds == (opposed ? 0 : 1) && admissions == 1 && closes == 1, "unexpected round accounting");
    Tick();
    Check((stage == PracticeIdle) == !selection, "bad rearm");
}

TestCycles()
{
    Begin();
    for (new n = 1; n <= 8; n++)
    {
        Seat(3, 200 + n, 2);
        Tick();
        Leave(2);
        Tick();
        Restart();
        Check(matches == n && PracticeMayScore(), "repeated round not restored");
        Leave(3);
        WaitSolo(1, 1, 101);
        Pair(2, 1, 300 + n);
        Restart();
        Check(cycle == n + 1 && serialBot == 300 + n && opens == n + 1 && closes == n, "cycle leak");
    }
}

TestTransfer()
{
    Begin();
    Leave(1);
    Seat(3, 103, 2);
    Tick();
    Leave(2);
    Tick();
    Restart();
    WaitSolo(3, 2, 103);
    Pair(1, 2, 104);
    Seat(2, 105, 1);
    PracticeReview(clockTime);
    Check(deadline == 0.0 && !zone && !practiceDue && phaseStarted == PairWaiting, "third join");
    Tick();
    Leave(1);
    Tick();
    Check(matches == 1 && !PracticeMayScore(), "failed promotion");
    Leave(2);
    Restart();
    Check(!running && recounts == 1 && PracticeMayScore(), "stale opponent at restart");
    WaitSolo(3, 2, 103);
    Pair(1, 2, 106);
    Seat(3, 107, 2);
    Tick();
    Check(!Member(3) && !quota && !deadline && !zone, "owner slot reused");
}

TestDeadlines()
{
    Begin();
    Leave(1);
    Tick();
    Leave(2);
    Tick();
    Check(PracticeOwnsRestart(), "missing handoff timer");
    Seat(1, 103, 1);
    Seat(2, 104, 2);
    PracticeReview(clockTime);
    Check(matches == 1 && normalCommencing && !practiceDue && deadline > clockTime + 2.9,
        "late opponent did not promote handoff");
    Restart();
    Check(!refunds && PracticeMayScore(), "refunded a match start");

    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    Pair(2, 2, 102);
    deadline += 1.0;
    new Float:nativeDue = deadline;
    PracticeReview(clockTime);
    Check(!practiceDue && deadline == nativeDue && phaseStarted == PairWaiting, "native timer hijacked");
    Restart();
    Check(!zone && !opens, "opened on an unrelated restart");
    Tick();
    Restart();
    Check(zone && opens == 1, "did not recheck after native restart");

    Leave(1);
    Tick();
    Leave(2);
    Tick();
    verdict = true;
    PracticeReview(clockTime);
    Check(!practiceDue && deadline > clockTime, "native verdict overruled");
    Restart();
    Check(!refunds && PracticeMayScore(), "rolled back a native round");
}

TestCallbackOrder()
{
    // A client can join between the frame hook and the next roster sample.
    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    Pair(2, 2, 102);
    Seat(3, 103, 1);
    PracticeTick(clockTime);
    Check(stage == PracticeRemovingBot && !practiceDue && !deadline && !quota && !zone,
        "roster callback left a drill restart armed");

    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    Pair(2, 2, 102);
    deadline += 1.0;
    Restart();
    Check(!zone && !opens && phaseStarted == PairWaiting, "opened from a replacement timer");

    // A pending engine timer must survive the transition, even with opposition.
    Begin();
    Seat(3, 103, 2);
    Tick();
    Leave(2);
    deadline = clockTime + 5.0;
    new Float:foreign = deadline;
    Tick();
    Check(!matches && deadline == foreign && !practiceDue && !PracticeMayScore(),
        "native timer replaced while draining");
    Restart();
    Check(PracticeMayScore() && !refunds, "native round was undone");

    // A timer may be replaced immediately before the pre-restart hook.
    Begin();
    Leave(1);
    Tick();
    Leave(2);
    Tick();
    deadline += 1.0;
    Restart();
    Check(!refunds, "refunded a replacement timer without a frame callback");
}

TestIncompleteSetup()
{
    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    Pair(2, 2, 102);
    layoutReady = false;
    Restart();
    Tick();
    Check(!zone && !quota && closes == 1 && deniedSession == 101 && !PracticeMayScore(), "failed layout leaked");
    Tick(30.0);
    Check(stage == PracticeRemovingBot && !PracticeMayScore() && !deadline, "timed out into a dirty round");
    Leave(2);
    Tick();
    Restart();
    Tick(30.0);
    Check(cycle == 1 && PracticeMayScore(), "failed layout retried on the same connection");

    Begin();
    Seat(2, 105, 2);
    Tick();
    Check(!Member(2) && !zone && !quota, "new player inherited bot membership");
    Tick();
    Restart();
    Check(teams[2] == 2 && matches == 1 && !refunds, "bot replacement lost its side");
}

enum
{
    CloseWhileWaiting, CloseBeforeBot, CloseScheduled, ClosePlaying, CloseDraining,
    CloseChoosing, CloseHandoff, CloseCountdown, CloseOrdinary, CloseInRestart
};

TestMapClose(point)
{
    ResetMap();
    Seat(1, 101, 2);
    if (point == CloseWhileWaiting) { Tick(); }
    else { WaitSolo(1, 2, 101); }
    if (point >= CloseScheduled) { Pair(2, 2, 102); }
    if (point >= ClosePlaying) { Restart(); }
    if (point >= CloseDraining)
    {
        Seat(3, 103, point == CloseChoosing ? 0 : (point == CloseHandoff ? 2 : 1));
        Tick();
    }
    if (point >= CloseChoosing)
    {
        Leave(2);
        Tick();
    }
    if (point == CloseOrdinary) { Restart(); }
    if (point == CloseInRestart) { PracticeBeforeRound(); }
    new const expectedStage[] = {
        PracticeIdle, PracticeTraining, PracticeTraining, PracticeTraining, PracticeRemovingBot,
        PracticeRemovingBot, PracticeRestartPending, PracticeRestartPending, PracticeOrdinary, PracticeRestoring
    };
    Check(stage == expectedStage[point], "missing map boundary");
    if (point == CloseCountdown) { Check(normalCommencing && verdict, "no native countdown"); }
    if (point == CloseChoosing) { Check(waitingChoice == 103, "no open menu"); }
    if (point == CloseScheduled || point == CloseHandoff) { Check(PracticeOwnsRestart(), "no owned timer"); }
    new Float:expected = PracticeOwnsRestart() ? 0.0 : deadline;
    new count = opens;
    PracticeEndMap();
    new previous = signals;
    PracticeEndMap();
    Tick(30.0);
    PracticeBeforeRound();
    PracticeAfterRound(clockTime);
    Check(practiceClosed && cleanups == 1 && signals == previous && !PracticeMayScore(), "late callbacks");
    Check(!tasks && !zone && !quota && !practiceDue && !practiceGate && !Member(1) && !Member(2)
        && deadline == expected && opens == count && closes == count && !waitingChoice, "cross-map leak");
    Begin(1);
    Check(cycle == 1 && opens == 1 && !closes && !deniedSession, "new map did not start clean");
}

public RunControllerTests()
{
    checks = failures = 0;
    TestAdmission();
    for (new side = 1; side <= 2; side++)
    {
        for (new choice = 0; choice <= 3; choice++) { TestChoice(side, choice); }
    }
    TestCycles();
    TestTransfer();
    TestDeadlines();
    TestCallbackOrder();
    TestIncompleteSetup();
    for (new point = CloseWhileWaiting; point <= CloseInRestart; point++) { TestMapClose(point); }
    PracticeEndMap();
    server_print("PRACTICE_CONTROLLER=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
}
