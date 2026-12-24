// Compiled only in the invitation fixture. Never change authentication in the player addon.
new expectedCycles, previousSerial;

public ReleaseAuthorization()
{
    Check(practiceRequested && !cycle && !practiceGate && !PracticeQuota() && !PracticeBotCount()
        && inviteSerial == ownerSerial && !PracticeReady(1), "pending authorization passed");
    holdAuthorization = false;
    Check(PracticeReady(1) && InvitationMatches(1), "authorized alias rejected");
    server_print("PROBE_AUTH pending=blocked alias=matched");
    set_task(0.1, "AwaitPractice");
}

public TestInvitation()
{
    new reason[16];
    read_argv(1, reason, charsmax(reason));
    if (equal(reason, "rejoin"))
    {
        Check(cycle == 1 && !practiceRequested && PracticeMayScore(), "drill not finished");
        expectedCycles = 1;
    }
    else
    {
        Check(!cycle && practiceRequested && !get_playersnum(1), "invitation missing");
        JoinProbe(true, TEAM_CT);
        if (equal(reason, "wrong"))
        {
            Check(!InvitationMatches(1), "wrong account matched");
        }
        else
        {
            Check(InvitationMatches(1), "expected invitee");
            if (equal(reason, "storage")) { copy(g_saved_key[1], charsmax(g_saved_key[]), "v1:STEAM_0:1:989899"); }
            else if (equal(reason, "second")) { JoinProbe(false, TEAM_UNASSIGNED); }
            else if (equal(reason, "leave")) { Check(PracticeWindowOpen(get_gametime()), "premature stop"); }
            else if (equal(reason, "deadline"))
            {
                Check(PracticeWindowOpen(practiceArmUntil - 0.1) && !PracticeWindowOpen(practiceArmUntil),
                    "wrong admission boundary");
                inviteDeadline = get_systime();
            }
            else { Check(false, "unknown refusal"); }
        }
        PracticeRosterTick();
    }
    if (equal(reason, "leave") || expectedCycles)
    {
        previousSerial = get_user_userid(1);
        server_cmd("kick #%d", previousSerial);
        set_task(0.3, "RejoinInvitee");
    }
    else { set_task(4.0, "CheckInvitationClosed"); }
}

public RejoinInvitee()
{
    Check(!get_playersnum(1) && !practiceRequested, "disconnect did not revoke");
    JoinProbe(true, TEAM_CT);
    Check(get_user_userid(1) != previousSerial, "connection serial reused");
    CloseMenus(1);
    set_task(4.0, "CheckInvitationClosed");
}

public CheckInvitationClosed()
{
    CloseMenus(1);
    Check(!practiceRequested && !get_pcvar_num(practiceSwitch) && cycle == expectedCycles
        && !inviteSelector[0] && !inviteSalt[0] && !inviteSerial && !inviteDeadline
        && inviteSpent && !practiceGate && !PracticeBotCount() && !PracticeQuota() && PracticeMayScore()
        && !statsWrites && is_user_connected(1), "stale or reused invitation");
    server_print("PROBE_REFUSED cycles=%d reconnected=%d scoring=1 quota=0", cycle, previousSerial > 0);
}
