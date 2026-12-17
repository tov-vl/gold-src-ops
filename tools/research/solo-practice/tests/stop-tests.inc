// Same-map stops use a real opt-in and the same round callbacks as a guest handoff.
CheckStopped()
{
    Check(!practiceRequested && !practiceGate && !practiceClosed && PracticeMayScore(), "score not restored");
    Check(tasks && !cleanups && !zone && !quota && !practiceDue && !waitingChoice, "stop leaked state");
    Check(!serialFirst && !serialBot && !soloActor && !slotBot && !normalCommencing, "stale pair after stop");
    Check(releases == 1 && freshRounds == 1 && closes == opens, "wrong cleanup count");
    Tick(30.0);
    Check(!quota && !candidateSerial && admissions == 1 && !practiceGate, "implicit re-enable");
}

TestStopAdmission()
{
    ResetMap(false);
    Seat(1, 101, 2);
    Tick(30.0);
    Check(!practiceRequested && !cycle && !candidateSerial && PracticeMayScore(), "admitted by default");
    deadline = clockTime + 1.0;
    Check(!PracticeEnable(clockTime) && deadline > clockTime, "overrode countdown");
    deadline = 0.0;
    verdict = true;
    Check(!PracticeEnable(clockTime), "ignored pending verdict");
    verdict = false;
    Seat(2, 102, 1, false);
    Check(!PracticeEnable(clockTime), "admitted over foreign bot");
    Leave(2);
    Check(PracticeEnable(clockTime), "first opt-in");
    Tick();
    Tick(2.9);
    PracticeDisable(clockTime);
    Check(!soloSince && !candidateSerial && !soloActor && !releases && !freshRounds && tasks, "dirty wait");
    Check(PracticeEnable(clockTime), "second opt-in");
    Tick();
    Tick(0.5);
    Check(!cycle, "resumed old wait");
    Seat(1, 101, 1);
    Tick(3.0);
    Check(!cycle && candidateSide == 1, "inherited a wait from another side");
    selection = true;
    Tick(4.0);
    Check(!cycle, "open menu ignored");
    selection = false;
    sceneBusy = true;
    Tick();
    Check(!cycle, "stale scene admitted");
    sceneBusy = false;
    Tick();
    Check(cycle == 1 && quota && practiceGate, "no admission after selection");
    PracticeDisable(clockTime);
    Check(!quota && !zone && !PracticeMayScore() && !PracticeEnable(clockTime), "early off before bot");
    Tick();
    Restart();
    CheckStopped();
}

TestStopPair(side, bool:replacement)
{
    ResetMap();
    Seat(1, 101, side);
    WaitSolo(1, side, 101);
    Pair(2, side, 102);
    if (replacement) { deadline += 1.0; }
    new Float:expected = replacement ? deadline : 0.0;
    PracticeDisable(clockTime);
    Check(!practiceDue && deadline == expected && !quota && !opens, "wrong deadline on pair cancel");
    // The pair callback may already be on the stack when the switch changes.
    PracticeBeforeRound();
    PracticeAfterRound(clockTime);
    Check(!zone && !opens && !PracticeMayScore(), "opened after cancellation");
    Leave(2);
    Tick();
    if (replacement) { Check(deadline == expected && !PracticeOwnsRestart(), "lost engine timer"); }
    Restart();
    Check(refunds == (replacement ? 0 : 1), "wrong round refunded");
    CheckStopped();
}

TestStopActive(side)
{
    Begin(side);
    PracticeDisable(clockTime);
    PracticeDisable(clockTime);
    Check(!practiceDue && !zone && !quota && !PracticeMayScore() && releases == 1, "duplicate stop");
    Tick(4.98);
    Check(!PracticeStalled(clockTime) && !PracticeEnable(clockTime), "premature stall or rearm");
    Tick(0.03);
    Check(PracticeStalled(clockTime) && !PracticeMayScore() && !deadline, "forced a slow bot out");
    Leave(2);
    sceneBusy = true;
    Tick();
    Check(!deadline && !PracticeMayScore() && PracticeStalled(clockTime), "scene resources ignored");
    sceneBusy = false;
    Tick();
    Check(PracticeOwnsRestart() && !PracticeEnable(clockTime), "missing ordinary restart");
    new Float:restartAt = deadline;
    PracticeDisable(clockTime);
    Check(deadline == restartAt && !PracticeStalled(restartAt + 4.99), "ordinary timer cancelled");
    Check(PracticeStalled(restartAt + 5.01) && !PracticeMayScore(), "overdue restart hidden");
    Restart();
    CheckStopped();
    Check(PracticeEnable(clockTime), "explicit re-enable denied");
    WaitSolo(1, side, 101);
    Pair(2, side, 103);
    Restart();
    Check(zone && opens == 2 && cycle == 2, "fresh cycle unavailable");
}

TestStopHandoff(side)
{
    Begin(side);
    Seat(3, 103, 0);
    Tick();
    PracticeDisable(clockTime);
    Leave(2);
    Tick(21.0);
    Check(!PracticeStalled(clockTime) && waitingChoice == 103 && !deadline, "timed out a team menu");
    PracticeDisable(clockTime);
    Seat(3, 103, 3 - side);
    Tick();
    new Float:gameStart = deadline;
    PracticeDisable(clockTime);
    Check(normalCommencing && gameStart > clockTime && gameStart == deadline, "lost native countdown");
    // The old bot slot belongs to a late third participant.
    Seat(2, 104, side);
    clockTime = deadline;
    PracticeBeforeRound();
    PracticeDisable(clockTime);
    Check(stage == PracticeRestoring && !PracticeMayScore(), "unblocked inside restart");
    deadline = 0.0;
    verdict = false;
    PracticeAfterRound(clockTime);
    Check(teams[3] == 3 - side && teams[2] == side && matches == 1 && !refunds, "team or round drift");
    CheckStopped();
}

TestInterruptedRestart()
{
    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    Pair(2, 2, 102);
    PracticeBeforeRound();
    deadline = 0.0;
    PracticeDisable(clockTime);
    PracticeAfterRound(clockTime);
    Check(!opens && !PracticeMayScore() && stage == PracticeRemovingBot, "opened in cancelled post hook");
    Leave(2);
    Tick();
    Check(PracticeOwnsRestart(), "handoff not scheduled");
    Seat(2, 103, 0);
    PracticeReview(clockTime);
    Tick(30.0);
    Check(waitingChoice == 103 && !deadline && !PracticeMayScore() && !PracticeStalled(clockTime),
        "late guest lost the team menu");
    Seat(2, 103, 1);
    Tick();
    Restart();
    Check(matches == 1 && !refunds && teams[2] == 1, "late guest lost the match start");
    CheckStopped();
}

TestLateBot(bool:duringRestart)
{
    ResetMap();
    Seat(1, 101, 2);
    WaitSolo(1, 2, 101);
    PracticeDisable(clockTime);
    Tick();
    Check(PracticeOwnsRestart(), "missing handoff");
    if (duringRestart) { PracticeBeforeRound(); deadline = 0.0; }
    Seat(2, 102, 1, false);
    if (!duringRestart) { PracticeBeforeRound(); }
    PracticeAfterRound(clockTime);
    Check(stage == PracticeRemovingBot && !PracticeMayScore() && !freshRounds && !deadline, "late bot scored");
    Leave(2);
    Tick();
    Restart();
    CheckStopped();
}

TestRecountVerdict()
{
    Begin();
    Seat(3, 103, 2);
    PracticeDisable(clockTime);
    Leave(2);
    Tick();
    Check(normalCommencing && running && !PracticeMayScore(), "native countdown not protected");
    // The guest leaves during the native countdown. A new verdict in
    // the restart callback must close both consumers until the next round.
    Leave(3);
    verdictOnRecount = true;
    Restart();
    Check(verdict && stage == PracticeRestartPending && !PracticeMayScore()
        && !freshRounds && !PracticeOwnsRestart(), "reopened before the new verdict settled");
    Restart();
    CheckStopped();
}

TestStopFeedback(lang)
{
    BeginFeedbackTrial(lang);
    Check(PracticeWaitExpired(19.0, 10.0, 0.0, 0.0), "idle not pending");
    PracticeDisable(clockTime);
    Check(!feedbackPending && finalReason == FeedbackDisabled && !messages
        && equal(PRACTICE_END_TAGS[finalReason], "disabled"), "idle won over stop");
    PracticeEndMap();
    Check(releases == 1 && closes == 1 && !messages && !PracticeMayScore(), "duplicate shutdown");

    BeginFeedbackTrial(lang);
    PracticeDisable(clockTime);
    Check(!PracticeWaitExpired(19.0, 10.0, 0.0, 0.0) && !messages, "late idle message");
    Leave(2);
    Tick();
    Restart();
    CheckStopped();

    BeginFeedbackTrial(lang);
    deniedSession = serialFirst;
    Tick();
    PracticeDisable(clockTime);
    Leave(2);
    Tick();
    Restart();
    CheckStopped();
    Check(PracticeEnable(clockTime), "clean map refused");
    Tick();
    Tick(5.0);
    Check(!quota && deniedSession == 101 && messages == 1, "veto or delivered result lost");
}

public RunStopTests()
{
    checks = failures = 0;
    TestStopAdmission();
    for (new side = 1; side <= 2; side++)
    {
        TestStopPair(side, false);
        TestStopPair(side, true);
        TestStopActive(side);
        TestStopHandoff(side);
        TestStopFeedback(side - 1);
    }
    TestLateBot(false);
    TestLateBot(true);
    TestInterruptedRestart();
    TestRecountVerdict();
    PracticeEndMap();
    server_print("PRACTICE_STOP=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
}
