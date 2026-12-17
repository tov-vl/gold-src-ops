// End feedback for the private scene. Keep the wait deadline separate from
// general cancellation (failed setup, a changed roster or shutdown).
enum
{
    FeedbackInterrupted, FeedbackDown, FeedbackIdle, FeedbackLostSight,
    FeedbackTime, FeedbackTooClose, FeedbackMapEnd, FeedbackDisabled
};

new const PRACTICE_END_TAGS[][] = { "exit", "down", "idle", "look", "time", "close", "map_end", "disabled" };
new const PRACTICE_END_KEYS[][] = { "B6_ABORT", "B6_FALL", "B6_IDLE", "B6_MISSED", "B6_TIME", "B6_CLOSE", "", "" };
new bool:feedbackPending;
new feedbackResult;

PracticeBeginFeedback()
{
    feedbackPending = true;
    feedbackResult = FeedbackInterrupted;
}

// Called only while the scene is still waiting. Classify on the timer frame,
// before the next roster tick can change the elapsed time or the cause.
bool:PracticeWaitExpired(Float:now, Float:liveSince, Float:travel, Float:inViewSince)
{
    if (!feedbackPending || practiceClosed || !practiceRequested || feedbackResult != FeedbackInterrupted
        || liveSince <= 0.0 || now - liveSince < 9.0) { return false; }

    if (travel <= 8.0) { feedbackResult = FeedbackIdle; }
    else if (inViewSince > 0.0 && now - inViewSince >= 2.50) { feedbackResult = FeedbackTooClose; }
    else { feedbackResult = FeedbackLostSight; }
    return true;
}

PracticeFinishFeedback(id, bool:fallen, bool:limitReached)
{
    if (!feedbackPending) { return feedbackResult; }
    feedbackPending = false;
    // The controller marks shutdown before it closes the zone. It wins even
    // if the wait expired in the gap between the frame and the roster tick.
    if (practiceClosed || !practiceRequested)
    {
        feedbackResult = practiceClosed ? FeedbackMapEnd : FeedbackDisabled;
        return feedbackResult;
    }
    if (fallen) { feedbackResult = FeedbackDown; }
    else if (limitReached && feedbackResult == FeedbackInterrupted) { feedbackResult = FeedbackTime; }

    if (id == soloActor && Member(id))
    {
        PlayerChat(id, "[GoldSrcOps] %L", PLAYER_LANGUAGES[PlayerLanguage(id)], PRACTICE_END_KEYS[feedbackResult]);
    }
    return feedbackResult;
}
