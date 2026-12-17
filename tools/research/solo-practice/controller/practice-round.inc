// ReGameDLL and YaPB adapter for a private server with no pre-existing bots.
new baseDeaths, baseRounds, oldMenu, oldVote[64], oldBotSide[24], oldGive;
new practiceCtWins, practiceTWins;
new Float:baseFrags;
new bool:hasGive;

PracticeSide(id)
{
    return _:get_member(id, m_iTeam);
}

bool:PracticeHasVerdict() { return get_member_game(m_iRoundWinStatus) != WINSTATUS_NONE; }
bool:PracticeDraw() { return get_member_game(m_iRoundWinStatus) == WINSTATUS_DRAW; }
bool:PracticeStarted() { return bool:get_member_game(m_bGameStarted); }
Float:PracticeDeadline() { return Float:get_member_game(m_flRestartRoundTime); }
PracticeSetDeadline(Float:deadline) { set_member_game(m_flRestartRoundTime, deadline); }
PracticeQuota() { return cvar_exists("yb_quota") ? get_cvar_num("yb_quota") : 0; }

bool:PracticeSelectionClear(id)
{
    new legacy, current;
    player_menu_info(id, legacy, current);
    return legacy == 0 && current == -1 && get_member(id, m_iMenu) == Menu_OFF;
}

bool:PracticeProfileAvailable()
{
    return !get_cvar_num("mp_round_infinite") && !PracticeQuota();
}

PracticeCaptureProfile(id)
{
    pev(id, pev_frags, baseFrags);
    baseDeaths = get_member(id, m_iDeaths);
    baseRounds = get_member_game(m_iTotalRoundsPlayed);
    practiceCtWins = get_member_game(m_iNumCTWins);
    practiceTWins = get_member_game(m_iNumTerroristWins);
    oldMenu = get_cvar_num("goldsrcops_maps_enabled");
    get_cvar_string("mp_vote_flags", oldVote, charsmax(oldVote));
    get_cvar_string("yb_join_team", oldBotSide, charsmax(oldBotSide));
    hasGive = bool:cvar_exists("mp_give_player_c4");
    if (hasGive)
    {
        oldGive = get_cvar_num("mp_give_player_c4");
        set_cvar_num("mp_give_player_c4", 0);
    }
    set_cvar_num("mp_round_infinite", 1);
    set_cvar_string("mp_vote_flags", "");
    set_cvar_num("goldsrcops_maps_enabled", 0);
    set_cvar_string("yb_join_team", ownerSide == _:TEAM_CT ? "t" : "ct");
    set_cvar_num("yb_quota", 1);
}

PracticeReleaseBot()
{
    // Quota removal is asynchronous. Never kick a recycled slot.
    set_cvar_num("yb_quota", 0);
}

PracticeRestoreScore()
{
    if (!Member(soloActor)) { return; }
    set_pev(soloActor, pev_frags, baseFrags);
    set_member(soloActor, m_iDeaths, baseDeaths);
}

PracticeRestoreMenus()
{
    PracticeRestoreScore();
    set_cvar_string("mp_vote_flags", oldVote);
    set_cvar_num("goldsrcops_maps_enabled", oldMenu);
}

PracticeRestoreProfile()
{
    // A delayed objective can finish while the bot is departing. Never
    // carry that point into the ordinary match or an ordinary scoreboard.
    if (get_member_game(m_iNumCTWins) != practiceCtWins || get_member_game(m_iNumTerroristWins) != practiceTWins)
    {
        rg_update_teamscores(practiceCtWins, practiceTWins, false);
    }
    set_cvar_num("mp_round_infinite", 0);
    if (hasGive) { set_cvar_num("mp_give_player_c4", oldGive); }
    set_cvar_string("yb_join_team", oldBotSide);
    PracticeRestoreMenus();
}

PracticeCheckTeams()
{
    // Let the game decide if it should start a match. Keep scoring blocked
    // through the countdown, including a late departure by either player.
    set_cvar_num("mp_round_infinite", 0);
    rg_check_win_conditions();
    set_cvar_num("mp_round_infinite", 1);
}

PracticeRecount()
{
    if (!get_cvar_num("mp_round_infinite")) { rg_check_win_conditions(); }
}

PracticeFinishRound(bool:commenced)
{
    if (commenced) { PracticeRestoreScore(); }
    else { set_member_game(m_iTotalRoundsPlayed, baseRounds); }
}
