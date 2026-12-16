// Run the actual map and roster callbacks with a controlled scene clock.
// AMXX resolves the dictionary, and only the final chat sink is simulated.
new const PLAYER_LANGUAGES[][] = { "ru", "en" };
new const EXPECTED_IDLE[][] = {
    "[GoldSrcOps] Тренировка закончилась без движения. В следующий раз сделайте шаг.",
    "[GoldSrcOps] Practice ended because you stood still. Take a step next time."
};
new feedbackLanguage, messages, finalReason;
new lastChat[191];

#include <practice-feedback>

PlayerLanguage(id)
{
    Check(id == 1 && Member(id), "wrong feedback language target");
    return feedbackLanguage;
}

PlayerChat(id, const fmt[], any:...)
{
    Check(id == 1 && Member(id) && !practiceClosed, "chat outside original session");
    vformat(lastChat, charsmax(lastChat), fmt, 3);
    messages++;
}

BeginFeedbackTrial(lang)
{
    Begin();
    PracticeBeginFeedback();
    feedbackLanguage = lang;
    messages = 0;
    lastChat[0] = 0;
    finalReason = -1;
}

TestFeedbackMap(lang)
{
    BeginFeedbackTrial(lang);
    new Float:live = clockTime;
    Check(!PracticeWaitExpired(live + 2.134, live, 0.0, 0.0), "early timeout on Train");
    PracticeEndMap();
    PracticeEndMap();
    Tick(12.0);
    Check(finalReason == FeedbackMapEnd && equal(PRACTICE_END_TAGS[finalReason], "map_end"),
        "missing map shutdown reason");
    Check(!messages && !zone && !quota && closes == 1 && cleanups == 1, "chat or leak on map change");

    // Intermission can arrive after the timer but before the next 100 ms roster tick.
    BeginFeedbackTrial(lang);
    live = clockTime;
    Check(PracticeWaitExpired(live + 9.01, live, 0.0, live), "missing pending timeout");
    deniedSession = serialFirst;
    PracticeEndMap();
    Check(!messages && finalReason == FeedbackMapEnd && !feedbackPending, "shutdown lost to pending idle");
}

TestFeedbackIdle(lang)
{
    BeginFeedbackTrial(lang);
    new Float:live = 10.0;
    Check(!PracticeWaitExpired(live, 0.0, 0.0, 0.0), "unstarted wait");
    Check(!PracticeWaitExpired(18.999, live, 0.0, live) && !messages, "wait below 9 s");
    Check(PracticeWaitExpired(19.0, live, 0.0, live), "missed 9 s deadline");
    Check(!PracticeWaitExpired(19.01, live, 20.0, 0.0), "timer fired twice");
    deniedSession = serialFirst;
    Tick(19.05 - clockTime);
    Check(finalReason == FeedbackIdle && equal(PRACTICE_END_TAGS[finalReason], "idle"), "wrong idle cause");
    Check(messages == 1 && strcmp(lastChat, EXPECTED_IDLE[lang]) == 0, "localized idle message");
    Check(stage == PracticeRemovingBot && !zone && !quota && closes == 1, "idle cleanup");
    PracticeCloseZone();
    PracticeEndMap();
    Tick(12.0);
    Check(messages == 1 && finalReason == FeedbackIdle && !feedbackPending, "duplicate feedback in drain");
}

TestFeedbackOtherExits(lang)
{
    BeginFeedbackTrial(lang);
    Seat(3, 103, 2);
    Tick();
    Check(finalReason == FeedbackInterrupted && messages == 1 && strcmp(lastChat, EXPECTED_IDLE[lang]) != 0,
        "guest arrival classified as idle");

    BeginFeedbackTrial(lang);
    Seat(1, 202, 1);
    Tick();
    Check(!messages && !feedbackPending, "new owner received old feedback");

    BeginFeedbackTrial(lang);
    Check(PracticeWaitExpired(19.0, 10.0, 8.01, 16.51), "lost sight deadline");
    Check(PracticeFinishFeedback(1, false, false) == FeedbackLostSight && messages == 1, "movement ignored");

    BeginFeedbackTrial(lang);
    Check(PracticeWaitExpired(19.0, 10.0, 10.0, 16.50), "tracked deadline");
    Check(PracticeFinishFeedback(1, false, false) == FeedbackTooClose && messages == 1, "tracking ignored");

    BeginFeedbackTrial(lang);
    Check(PracticeFinishFeedback(1, true, true) == FeedbackDown && messages == 1, "death lost to limit");

    BeginFeedbackTrial(lang);
    Check(PracticeFinishFeedback(1, false, true) == FeedbackTime && messages == 1, "time limit lost");
}

public RunFeedbackTests()
{
    checks = failures = 0;
    for (new lang = 0; lang < sizeof PLAYER_LANGUAGES; lang++)
    {
        TestFeedbackMap(lang);
        TestFeedbackIdle(lang);
        TestFeedbackOtherExits(lang);
    }
    PracticeEndMap();
    server_print("PRACTICE_FEEDBACK=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
}
