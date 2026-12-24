// Restricted replacement for the trial admission policy only.
#define GOLDSRCOPS_INVITATION
new inviteSalt[33], inviteSelector[65], inviteSerial, inviteDeadline;
new bool:inviteSpent;

ForgetInvitation()
{
    arrayset(inviteSalt, 0, sizeof inviteSalt);
    arrayset(inviteSelector, 0, sizeof inviteSelector);
    inviteDeadline = inviteSerial = 0;
    practiceArmUntil = 0.0;
}

public InvitationStopped(pcvar, const previous[], const value[])
{
    #pragma unused pcvar, previous
    if (!equal(value, "1")) { ForgetInvitation(); }
}

public InvitationDeparture(id)
{
    #pragma unused id
    // Also catch a connect/disconnect between roster samples. An active drill
    // already belongs to serialFirst and uses the normal controller drain.
    if (practiceRequested && stage != PracticeTraining && cycle == practiceArmCycle)
    {
        set_pcvar_string(practiceSwitch, "0");
    }
    return FMRES_IGNORED;
}

bool:InvitationMatches(id)
{
    new auth[32], key[40], input[80], digest[65];
    get_user_authid(id, auth, charsmax(auth));
    if (!BuildStatsKey(auth, key, charsmax(key)) || (g_saved_ready[id] && !equal(key, g_saved_key[id])))
    {
        return false;
    }
    formatex(input, charsmax(input), "%s:%s", inviteSalt, key);
    return hash_string(input, Hash_Sha256, digest, charsmax(digest)) > 0 && equal(digest, inviteSelector);
}

bool:PracticeWindowOpen(Float:now)
{
    if (stage == PracticeTraining)
    {
        if (inviteSelector[0]) { ForgetInvitation(); }
        return true;
    }
    if (!inviteSelector[0] || cycle != practiceArmCycle || now >= practiceArmUntil
        || get_systime() >= inviteDeadline || get_playersnum(1) > 1) { return false; }

    for (new id = 1; id <= MaxClients; id++)
    {
        if (!is_user_connected(id)) { continue; }
        new serial = get_user_userid(id);
        if (!IsStatsClient(id) || serial <= 0 || (inviteSerial && serial != inviteSerial)) { return false; }
        inviteSerial = serial;
        // Pending auth cannot pass PracticeReady. Do not extend the window.
        return !is_user_authorized(id) || InvitationMatches(id);
    }
    return !inviteSerial;
}

bool:ValidSelector(const value[])
{
    if (strlen(value) != 64) { return false; }
    for (new i = 0; i < 64; i++)
    {
        if (!(('0' <= value[i] <= '9') || ('a' <= value[i] <= 'f'))) { return false; }
    }
    return true;
}

public PracticeArm()
{
    if (read_argc() != 2 || !practiceEnabled || practiceClosed || practiceRequested || practiceGate
        || inviteSpent || get_playersnum(1) || !get_cvar_num("goldsrcops_maps_enabled")
        || !PracticeHostAllowed() || !PracticeTrialFiles() || !PracticeAssets())
    {
        server_print("PRACTICE_ARM rejected=1");
        return PLUGIN_HANDLED;
    }
    new value[66];
    read_argv(1, value, charsmax(value));
    if (equal(value, "challenge"))
    {
        // Public salt, not a credential. Bind the comparison to this map instance.
        new const hex[] = "0123456789abcdef";
        for (new i = 0; i < charsmax(inviteSalt); i++) { inviteSalt[i] = hex[random_num(0, 15)]; }
        inviteDeadline = get_systime() + floatround(PRACTICE_ARM_SECONDS);
        server_print("PRACTICE_CHALLENGE %s", inviteSalt);
        return PLUGIN_HANDLED;
    }
    if (!ValidSelector(value) || !inviteSalt[0] || get_systime() >= inviteDeadline)
    {
        server_print("PRACTICE_ARM rejected=1");
        return PLUGIN_HANDLED;
    }

    // One activation per map, including cancellation, mismatch and timeout.
    inviteSpent = true;
    if (register_forward(FM_ClientDisconnect, "InvitationDeparture") <= 0
        || !hook_cvar_change(practiceSwitch, "InvitationStopped"))
    {
        ForgetInvitation();
        server_print("PRACTICE_ARM rejected=1");
        return PLUGIN_HANDLED;
    }
    copy(inviteSelector, charsmax(inviteSelector), value);
    practiceArmCycle = cycle;
    practiceArmUntil = get_gametime() + PRACTICE_ARM_SECONDS;
    inviteDeadline = get_systime() + floatround(PRACTICE_ARM_SECONDS);
    practiceArming = true;
    set_pcvar_string(practiceSwitch, "1");
    practiceArming = false;
    if (!practiceRequested) { ForgetInvitation(); }
    server_print("PRACTICE_ARM rejected=%d", !practiceRequested);
    return PLUGIN_HANDLED;
}
