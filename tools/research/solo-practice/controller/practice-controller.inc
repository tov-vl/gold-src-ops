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

new stage, phaseStarted, cycle;
new soloActor, serialFirst, slotBot, serialBot, ownerSide;
new candidateSerial, waitingChoice, deniedSession;
new bool:practiceGate, bool:normalCommencing, bool:practiceClosed;
new Float:soloSince, Float:issued, Float:practiceDue;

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
        PracticeSignal(PracticePromoted, 0);
    }
}

PracticeAlign(Float:now)
{
    if (!cycle || practiceGate || PracticeHasVerdict() || PracticeDeadline() > now) { return; }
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
        // A genuine match start resets the round count. Undo only a drill restart.
        PracticeFinishRound(normalCommencing);
        stage = PracticeOrdinary;
        practiceGate = false;
        PracticeAlign(now);
        PracticeSignal(PracticeFresh, 0);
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
    if (practiceClosed || stage == PracticeRestartPending || stage == PracticeRestoring) { return; }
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
        soloActor = candidateSerial = 0;
        stage = PracticeIdle;
    }
    if (stage == PracticeTraining)
    {
        if (now - issued >= PRACTICE_MAX) { deniedSession = serialFirst; }
        if (serialFirst == deniedSession || humans != 1 || playing != 1 || !Member(player)
            || PracticeSide(player) != ownerSide || others > 1
            || (phaseStarted != PairWaiting && !PracticePairCurrent()))
        {
            PracticeCloseZone();
            stage = PracticeRemovingBot;
            PracticeReleaseBot();
            PracticeSignal(PracticeStopping, 0);
        }
        else if (phaseStarted == PairWaiting) { PracticeAssign(bot, now); }
        return;
    }
    if (stage == PracticeRemovingBot)
    {
        if (others) { return; }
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
        PracticeSignal(PracticeDrained, humans);
        if (!PracticeCommence(now)) { PracticeSchedule(now); }
        return;
    }
    if (humans != 1 || playing != 1 || others)
    {
        soloActor = candidateSerial = 0;
        return;
    }

    new session = get_user_userid(player);
    if (session <= 0 || session == deniedSession) { return; }
    if (player != soloActor || session != candidateSerial)
    {
        candidateSerial = session;
        soloActor = player;
        soloSince = now;
        PracticeSignal(PracticeWaiting, player);
    }
    if (PracticeHasVerdict() || PracticeDeadline() > now) { return; }
    if (PracticeReady(player) && now - soloSince >= PRACTICE_WAIT && g_welcomed[player]
        && PracticeProfileAvailable()) { PracticeBegin(player, now); }
}

PracticeEndMap()
{
    if (practiceClosed) { return; }
    practiceClosed = true;
    if (PracticeOwnsRestart()) { PracticeSetDeadline(0.0); }
    practiceDue = 0.0;
    PracticeStopTasks();
    if (practiceGate)
    {
        PracticeCloseZone();
        PracticeReleaseBot();
        PracticeRestoreProfile();
    }
    stage = PracticeIdle;
    phaseStarted = PairWaiting;
    soloActor = serialFirst = slotBot = serialBot = ownerSide = 0;
    candidateSerial = waitingChoice = deniedSession = 0;
    normalCommencing = practiceGate = false;
    soloSince = issued = 0.0;
    PracticeSignal(PracticeEnded, 0);
}
