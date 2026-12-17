// Map-local lifecycle. The host supplies the roster, gameplay and round adapters.
// A slot is just an address. Keep the connection serial with every pending action.
enum
{
    PracticeIdle,
    PracticeTraining,
    PracticeRemovingBot,
    PracticeRestartPending,
    PracticeRestoring,
    PracticeOrdinary
};

enum { PairWaiting, PairScheduled, PairPlaying };

enum
{
    PracticeWaiting, PracticePreparing, PracticeAdmitted, PracticePaired, PracticeCancelled,
    PracticeStopping, PracticeWaitingSide, PracticeDrained, PracticeCommencing,
    PracticePromoted, PracticeRecounted, PracticeFresh, PracticeRearmed, PracticeEnded
};

const Float:PRACTICE_WAIT = 3.0;
const Float:PRACTICE_MAX = 24.0;
const Float:PRACTICE_RESTART = 0.30;
const Float:PRACTICE_STALL = 5.0;

new stage, phaseStarted, cycle;
new soloActor, serialFirst, slotBot, serialBot, ownerSide;
new candidateSerial, candidateSide, waitingChoice, deniedSession;
new bool:practiceRequested, bool:practiceGate, bool:normalCommencing, bool:practiceClosed;
new Float:soloSince, Float:issued, Float:practiceDue, Float:releasedAt, Float:restartExpected;

bool:Member(id)
{
    if (id < 1 || id > MaxClients || !is_user_connected(id)) { return false; }
    new uid = get_user_userid(id);
    return uid > 0 && ((actor[id] && id == soloActor && uid == serialFirst)
        || (!actor[id] && id == slotBot && uid == serialBot && is_user_bot(id)));
}

bool:PracticeMayScore()
{
    return !practiceGate && !practiceClosed;
}

PracticeClearWait()
{
    candidateSerial = candidateSide = soloActor = 0;
    soloSince = 0.0;
}

// Forget the completed pair, but keep a timed-out session ineligible.
PracticeSetOff()
{
    PracticeClearWait();
    serialFirst = slotBot = serialBot = ownerSide = waitingChoice = 0;
    issued = 0.0;
    normalCommencing = false;
    stage = PracticeIdle;
}

PracticeBotCount()
{
    new count;
    for (new id = 1; id <= MaxClients; id++)
    {
        if (is_user_connected(id) && is_user_bot(id)) { count++; }
    }
    return count;
}

bool:PracticeEnable(Float:now)
{
    if (practiceClosed || practiceGate || PracticeBotCount() || !PracticeProfileAvailable()
        || PracticeHasVerdict() || PracticeDeadline() > now || !PracticeSceneClean()) { return false; }
    practiceRequested = true;
    return true;
}

bool:PracticeOpposed()
{
    new sides;
    for (new id = 1; id <= MaxClients; id++)
    {
        if (!actor[id] || !is_user_connected(id)) { continue; }
        new side = PracticeSide(id);
        if (side == 1 || side == 2) { sides |= side; }
    }
    return sides == 3;
}

bool:PracticePairCurrent()
{
    return get_playersnum() == 2 && Member(soloActor) && Member(slotBot)
        && PracticeSide(soloActor) == ownerSide && PracticeSide(slotBot) == 3 - ownerSide;
}

// A pending native verdict or a timer replaced by the engine is never ours.
bool:PracticeOwnsRestart()
{
    return practiceDue > 0.0 && !PracticeHasVerdict() && PracticeDeadline() == practiceDue;
}

PracticeCancelRestart()
{
    if (PracticeOwnsRestart()) { PracticeSetDeadline(0.0); }
    practiceDue = 0.0;
}

PracticeDrain(Float:now)
{
    if (phaseStarted == PairScheduled)
    {
        PracticeCancelRestart();
        PracticeSignal(PracticeCancelled, 0);
    }
    PracticeCloseZone();
    phaseStarted = PairWaiting;
    stage = PracticeRemovingBot;
    releasedAt = now;
    PracticeReleaseBot();
    PracticeSignal(PracticeStopping, 0);
}

// Keep the host and the ordinary restart alive. Only the drill is cancelled.
PracticeDisable(Float:now)
{
    practiceRequested = false;
    if (practiceClosed) { return; }
    if (stage == PracticeTraining) { PracticeDrain(now); }
    if (!practiceGate) { PracticeSetOff(); }
}

// A late occupant can appear after the drain tick, even inside RestartRound.
bool:PracticeRecheckHandoff()
{
    if (!PracticeQuota() && !PracticeBotCount() && PracticeSceneClean())
    {
        new bool:choosing;
        for (new id = 1; id <= MaxClients; id++)
        {
            if (actor[id] && is_user_connected(id) && !PracticeSide(id)) { choosing = true; break; }
        }
        if (!choosing || PracticeOpposed()) { return true; }
    }
    PracticeCancelRestart();
    normalCommencing = false;
    stage = PracticeRemovingBot;
    return false;
}

// Diagnostics never authorize a restart, a kick or a score.
bool:PracticeStalled(Float:now)
{
    if (stage == PracticeRemovingBot)
    {
        return now - releasedAt >= PRACTICE_STALL
            && (PracticeBotCount() > 0 || PracticeQuota() != 0 || !PracticeSceneClean());
    }
    return (stage == PracticeRestartPending || stage == PracticeRestoring)
        && now - floatmax(restartExpected, PracticeDeadline()) >= PRACTICE_STALL;
}

PracticeSchedule(Float:now)
{
    if (PracticeHasVerdict() || PracticeDeadline() > now) { return; }
    practiceDue = now + PRACTICE_RESTART;
    PracticeSetDeadline(practiceDue);
}

bool:PracticeCommence(Float:now)
{
    if (PracticeStarted() || PracticeHasVerdict() || !PracticeOpposed()
        || (PracticeDeadline() > now && !PracticeOwnsRestart())) { return false; }
    PracticeCheckTeams();
    normalCommencing = PracticeStarted() && PracticeDraw() && PracticeDeadline() > now;
    PracticeSignal(PracticeCommencing, 0);
    return normalCommencing;
}

// Review on frames as well as on roster ticks. A third arrival can invalidate
// the pair inside the short window between assignment and the round hook.
PracticeReview(Float:now)
{
    if (practiceClosed || !practiceDue) { return; }
    if (stage == PracticeRestartPending && !PracticeRecheckHandoff()) { return; }
    new bool:owned = PracticeOwnsRestart();
    if (stage == PracticeTraining && phaseStarted == PairScheduled && (!owned || !PracticePairCurrent()))
    {
        if (owned) { PracticeSetDeadline(0.0); }
        practiceDue = 0.0;
        phaseStarted = PairWaiting;
        PracticeSignal(PracticeCancelled, 0);
    }
    else if (!owned) { practiceDue = 0.0; }
    else if (stage == PracticeRestartPending && !normalCommencing && PracticeCommence(now))
    {
        practiceDue = 0.0;
        restartExpected = PracticeDeadline();
        PracticeSignal(PracticePromoted, 0);
    }
}

PracticeAlign(Float:now)
{
    if (!cycle || (practiceGate && stage != PracticeRestoring)
        || PracticeHasVerdict() || PracticeDeadline() > now) { return; }
    new bool:started = PracticeStarted();
    if (started != PracticeOpposed())
    {
        PracticeRecount();
        PracticeSignal(PracticeRecounted, _:started);
    }
}

PracticeBeforeRound()
{
    if (practiceClosed) { return; }
    if (stage == PracticeRestartPending && !PracticeRecheckHandoff()) { return; }
    // The engine can clear its timer just before the hook. A different
    // positive deadline or a verdict belongs to the engine, even mid-frame.
    new Float:observed = PracticeDeadline();
    new bool:replaced = !practiceDue || PracticeHasVerdict() || (observed > 0.0 && observed != practiceDue);
    if (replaced && stage == PracticeTraining && phaseStarted == PairScheduled)
    {
        phaseStarted = PairWaiting;
        PracticeSignal(PracticeCancelled, 0);
    }
    if (replaced && stage == PracticeRestartPending) { normalCommencing = true; }
    practiceDue = 0.0;
    if (stage != PracticeRestartPending) { return; }
    PracticeRestoreProfile();
    stage = PracticeRestoring;
}

PracticeAfterRound(Float:now)
{
    if (practiceClosed) { return; }
    if (stage == PracticeTraining && phaseStarted == PairScheduled)
    {
        if (!PracticePairCurrent())
        {
            phaseStarted = PairWaiting;
            PracticeSignal(PracticeCancelled, 0);
            return;
        }
        phaseStarted = PairPlaying;
        if (!PracticeOpenZone()) { deniedSession = serialFirst; }
    }
    else if (stage == PracticeRestoring)
    {
        if (!PracticeRecheckHandoff()) { return; }
        // A recount can synchronously produce another verdict. Both consumers
        // stay closed through that callback, regardless of plugin load order.
        PracticeAlign(now);
        if (PracticeHasVerdict() || PracticeDeadline() > now)
        {
            stage = PracticeRestartPending;
            restartExpected = floatmax(now, PracticeDeadline());
            return;
        }
        // A genuine match start resets the round count. Undo only a drill restart.
        PracticeFinishRound(normalCommencing);
        restartExpected = releasedAt = 0.0;
        stage = PracticeOrdinary;
        practiceGate = false;
        PracticeSignal(PracticeFresh, 0);
        if (!practiceRequested) { PracticeSetOff(); }
    }
}

PracticeBegin(id, Float:now)
{
    PracticeSignal(PracticePreparing, id);
    soloActor = id;
    serialFirst = get_user_userid(id);
    ownerSide = PracticeSide(id);
    waitingChoice = slotBot = serialBot = 0;
    normalCommencing = false;
    phaseStarted = PairWaiting;
    issued = now;
    cycle++;
    stage = PracticeTraining;
    practiceGate = true;
    PracticeCaptureProfile(id);
    PracticeSignal(PracticeAdmitted, id);
}

PracticeAssign(bot, Float:now)
{
    if (!bot || !is_user_bot(bot) || !is_user_alive(bot) || PracticeSide(bot) != 3 - ownerSide
        || PracticeHasVerdict() || PracticeDeadline() > now) { return; }
    new uid = get_user_userid(bot);
    if (uid <= 0 || uid == serialFirst) { return; }
    slotBot = bot;
    serialBot = uid;
    phaseStarted = PairScheduled;
    PracticeSchedule(now);
    PracticeSignal(PracticePaired, bot);
}

PracticeTick(Float:now)
{
    if (practiceClosed || (!practiceRequested && !practiceGate)
        || stage == PracticeRestartPending || stage == PracticeRestoring) { return; }
    // The roster callback can observe a join before the next frame hook.
    if (practiceDue) { PracticeReview(now); }
    new humans, playing, player, undecided, others, bot;
    for (new id = 1; id <= MaxClients; id++)
    {
        if (!is_user_connected(id)) { continue; }
        if (!actor[id])
        {
            others++;
            bot = id;
            continue;
        }
        humans++;
        new side = PracticeSide(id);
        if (side == 1 || side == 2)
        {
            playing++;
            player = id;
        }
        else if (!side && !undecided) { undecided = id; }
    }

    if (!others && (stage == PracticeOrdinary || stage == PracticeIdle)) { PracticeAlign(now); }
    if (stage == PracticeOrdinary)
    {
        if (humans >= 2) { return; }
        PracticeSignal(PracticeRearmed, humans);
        PracticeClearWait();
        stage = PracticeIdle;
    }
    if (stage == PracticeTraining)
    {
        if (now - issued >= PRACTICE_MAX) { deniedSession = serialFirst; }
        if (serialFirst == deniedSession || humans != 1 || playing != 1 || !Member(player)
            || PracticeSide(player) != ownerSide || others > 1
            || (phaseStarted != PairWaiting && !PracticePairCurrent()))
        {
            PracticeDrain(now);
        }
        else if (phaseStarted == PairWaiting) { PracticeAssign(bot, now); }
        return;
    }
    if (stage == PracticeRemovingBot)
    {
        if (others || PracticeQuota() || !PracticeSceneClean()) { return; }
        if (undecided && !PracticeOpposed())
        {
            new session = get_user_userid(undecided);
            if (session > 0 && waitingChoice != session)
            {
                waitingChoice = session;
                PracticeRestoreMenus();
                PracticeSignal(PracticeWaitingSide, undecided);
            }
            return;
        }
        stage = PracticeRestartPending;
        waitingChoice = 0;
        PracticeSignal(PracticeDrained, humans);
        if (!PracticeCommence(now)) { PracticeSchedule(now); }
        restartExpected = floatmax(now, PracticeDeadline());
        return;
    }
    if (humans != 1 || playing != 1 || others)
    {
        PracticeClearWait();
        return;
    }

    new session = get_user_userid(player);
    if (session <= 0 || session == deniedSession) { return; }
    new side = PracticeSide(player);
    if (player != soloActor || session != candidateSerial || side != candidateSide)
    {
        candidateSide = side;
        candidateSerial = session;
        soloActor = player;
        soloSince = now;
        PracticeSignal(PracticeWaiting, player);
    }
    if (PracticeHasVerdict() || PracticeDeadline() > now) { return; }
    if (PracticeReady(player) && now - soloSince >= PRACTICE_WAIT && g_welcomed[player]
        && PracticeSelectionClear(player) && PracticeProfileAvailable() && PracticeSceneClean() && practiceRequested)
    {
        PracticeBegin(player, now);
    }
}

PracticeEndMap()
{
    if (practiceClosed) { return; }
    practiceClosed = true;
    practiceRequested = false;
    PracticeCancelRestart();
    PracticeStopTasks();
    if (practiceGate)
    {
        if (stage == PracticeTraining)
        {
            PracticeCloseZone();
            PracticeReleaseBot();
        }
        PracticeRestoreProfile();
    }
    PracticeSetOff();
    phaseStarted = PairWaiting;
    deniedSession = 0;
    practiceGate = false;
    releasedAt = restartExpected = 0.0;
    PracticeSignal(PracticeEnded, 0);
}
