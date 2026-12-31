#pragma semicolon 1
#pragma tabsize 4
#include <amxmodx>
#include <fakemeta>
#include <hamsandwich>
#include <reapi>
#include <nvault>

#if defined TEST_VISITS
    native visits_fixture_enter(id);
#endif

// This translation unit is never installed. Only two simulated connections
// get identities. The actual YaPB slot remains a bot, even after reuse.
new fixtureSerial[4], statsWrites, preferenceWrites;
#if defined TEST_INVITATION
    new bool:holdAuthorization;
    new ownerWelcome, guestWelcome, soloInvites, hintClip;
    new helpReader, helpLines, helpLinks;
    #define client_print_color ObserveFirstVisit
    #define is_user_authorized(%1) FixtureAuthorized(%1)
#endif
#define is_user_bot(%1) FixtureBot(%1)
#define get_user_authid(%1,%2,%3) FixtureAuth(%1,%2,%3)
#define nvault_set WriteThrough
#include <goldsrcops_weapon_selection.sma>
#undef nvault_set
#undef get_user_authid
#undef is_user_bot
#if defined TEST_INVITATION
    #undef is_user_authorized
    #undef client_print_color

    // Formatting natives and literals can differ in sign extension for UTF-8 bytes.
    bool:SameChatBytes(const actual[], const expected[])
    {
        for (new i; ; i++)
        {
            if ((actual[i] & 0xff) != (expected[i] & 0xff)) { return false; }
            if (!actual[i]) { return true; }
        }
        return false;
    }

    // Both the automatic hint and line four of a requested /help contain an invitation.
    ProbeHelp(id)
    {
        new writes = preferenceWrites, hints = soloInvites;
        helpReader = id;
        helpLines = helpLinks = 0;
        amxclient_cmd(id, "say", "/help");
        Check(helpLines == 5 && helpLinks == 1, "incomplete help or missing invitation");
        amxclient_cmd(id, "say_team", "/help");
        Check(helpLines == 5 && helpLinks == 1 && hints == soloInvites, "help cooldown or duplicate hint");
        Check(!statsWrites && preferenceWrites == writes, "help wrote player data");
        helpReader = 0;
    }

    // Observe the actual translated chat line without changing the product build.
    ObserveFirstVisit(id, sender, const pattern[], any:...)
    {
        new line[192], plain[192], used;
        vformat(line, charsmax(line), pattern, 4);
        for (new i; line[i]; i++)
        {
            if (line[i] != 1 && line[i] != 4) { plain[used++] = line[i]; }
        }
        plain[used] = 0;
        if (helpReader)
        {
            Check(id == helpReader && !FixtureBot(id), "help sent to another player or bot");
            helpLines++;
            if (contain(plain, "goldsrcops.com/play") >= 0)
            {
                Check(helpLines == 4 && contain(plain, "/maps:") >= 0 && contain(plain, "/rules:") >= 0,
                    "invitation on wrong help line");
                if (id == 1)
                {
                    Check(SameChatBytes(plain, "[GoldSrcOps] /maps: выбор карты | /timeleft: до смены карты | /rules: режим | Позвать друга - goldsrcops.com/play"),
                        "wrong Russian invitation");
                }
                else
                {
                    Check(SameChatBytes(plain, "[GoldSrcOps] /maps: map vote | /timeleft: time left | /rules: gameplay | Invite a friend at goldsrcops.com/play?lang=en"),
                        "wrong English invitation");
                }
                helpLinks++;
            }
        }
        else if (contain(plain, "goldsrcops.com/play") >= 0)
        {
            Check(id == 1 && get_playersnum(1) == 1 && !PracticeBotCount(), "solo hint to a non-solo player");
            new legacy, current;
            player_menu_info(id, legacy, current);
            Check(!legacy && current == -1 && !get_member_game(m_bFreezePeriod)
                && get_gametime() < g_solo_until, "hint during menu, freeze or after expiry");
            // Check the actual weapon independently of the addon's hint selection.
            new item = get_member(id, m_pActiveItem);
            Check(holdAuthorization && item > MaxClients && is_entity(item)
                && get_member(item, m_iId) == WEAPON_MP5N && get_member(id, m_bCanShoot)
                && !get_member(id, m_bIsDefusing) && !get_member(item, m_Weapon_fInReload)
                && Float:get_member(id, m_flNextAttack) <= 0.0 && Float:get_member(item, m_Weapon_flNextPrimaryAttack) <= 0.0,
                "expected a ready MP5 before delayed admission");
            hintClip = get_member(item, m_Weapon_iClip);
            if (hintClip == 6)
            {
                Check(SameChatBytes(plain, "[GoldSrcOps] Пока ждешь, дай две короткие очереди в одну точку. Позвать друга - goldsrcops.com/play"),
                    "missing burst suggestion");
            }
            else
            {
                Check(hintClip == 5 && SameChatBytes(plain, "[GoldSrcOps] Осмотрись на карте. Позвать друга - goldsrcops.com/play"),
                    "unsafe burst suggestion");
            }
            soloInvites++;
        }
        if (contain(plain, "/guns:") >= 0 && contain(plain, "/menu:") >= 0 && contain(plain, "/help:") >= 0)
        {
            if (id == 1)
            {
                Check(SameChatBytes(plain, "[GoldSrcOps] /guns: оружие на следующий спавн | /menu: меню игрока | /help: справка."),
                    "missing Russian next-spawn hint");
                ownerWelcome++;
            }
            else
            {
                Check(id > 1 && !FixtureBot(id) && SameChatBytes(plain,
                    "[GoldSrcOps] /guns: weapons for your next spawn | /menu: player menu | /help: commands."),
                    "missing English next-spawn hint or welcome sent to the bot");
                guestWelcome++;
            }
        }
        return client_print_color(id, sender, "%s", line);
    }
    bool:FixtureAuthorized(id)
    {
        return !holdAuthorization && bool:is_user_authorized(id);
    }
#endif

new bool:handoff, bool:fall, bool:partial, bool:drill, bool:ownerCT, bool:voteRefused;
new guest, oldBot, ownerSerial, oldBotSerial, deathsSeen, lateEvents, ordinaryEvents;
new firstSide, firstWins, otherWins, ordinaryRestarts, defuses, bomb;
new voteFlags[64], oldObjective, beforePractice, checkCount;
new ScenarioEventEndRound:lastEvent;
new WinStatus:lastWinner;
new const FIRST[] = "STEAM_0:1:989898";
new const SECOND[] = "STEAM_0:1:989899";

Check(bool:ok, const why[])
{
    checkCount++;
    if (!ok)
    {
        server_print("INTEGRATION_FAILED %s", why);
        set_fail_state("Practice integration assertion");
    }
}

bool:FixtureBot(id)
{
    if (id > 0 && id < sizeof fixtureSerial && fixtureSerial[id] > 0
        && get_user_userid(id) == fixtureSerial[id]) { return false; }
    return bool:is_user_bot(id);
}

FixtureAuth(id, buffer[], len)
{
    if (id > 0 && id < sizeof fixtureSerial && !FixtureBot(id))
    {
#if defined GOLDSRCOPS_INVITATION
        if (id == 1 && handoff) { return copy(buffer, len, "STEAM_1:1:989898"); }
#endif
        return copy(buffer, len, id == 1 ? FIRST : SECOND);
    }
    return get_user_authid(id, buffer, len);
}

WriteThrough(vault, const key[], const value[])
{
    if (vault == g_stats_vault) { statsWrites++; }
    else if (vault == g_preferences_vault) { preferenceWrites++; }
    else { Check(false, "unexpected vault"); }
    return nvault_set(vault, key, value);
}

public plugin_cfg()
{
#if defined GOLDSRCOPS_INVITATION
    register_srvcmd("test_practice_invitation", "TestInvitation");
#endif
    register_srvcmd("test_practice_begin", "BeginProbe");
    register_srvcmd("test_practice_round", "StartOrdinary");
    register_srvcmd("test_practice_defuse", "StartDefuse");
    register_srvcmd("test_practice_verify", "CheckDurable");
    RegisterHookChain(RG_RoundEnd, "SeeVerdict", true);
    RegisterHookChain(RG_CSGameRules_RestartRound, "SeeRestart", true);
    RegisterHookChain(RG_CGrenade_DefuseBombEnd, "SeeDefuse", true);
    register_message(get_user_msgid("DeathMsg"), "SeeDeath");
    register_message(get_user_msgid("TextMsg"), "SeeFeedback");
}

public SeeFeedback(msg, dest, id)
{
    if (id == 1 && get_msg_args() >= 2 && get_msg_arg_int(1) == 2)
    {
        new key[64];
        get_msg_arg_string(2, key, charsmax(key));
        if (equal(key, "#Cannot_Vote_Need_More_People")) { voteRefused = true; }
    }
    return PLUGIN_CONTINUE;
}

public SeeDeath()
{
    deathsSeen++;
    return PLUGIN_CONTINUE;
}

public SeeVerdict(const WinStatus:status, const ScenarioEventEndRound:event, Float:delay)
{
    #pragma unused delay
    if (event == ROUND_NONE || event == ROUND_GAME_COMMENCE || event == ROUND_GAME_RESTART)
    {
        return HC_CONTINUE;
    }
    if (PracticeMayScore())
    {
        ordinaryEvents++;
        lastEvent = event;
        lastWinner = status;
    }
    else { lateEvents++; }
    server_print("PROBE_VERDICT eligible=%d bots=%d event=%d", PracticeMayScore(), PracticeBotCount(), _:event);
    return HC_CONTINUE;
}

public SeeRestart()
{
    if (ordinaryEvents) { ordinaryRestarts++; }
    return HC_CONTINUE;
}

public SeeDefuse(ent, id, bool:ok)
{
    if (ent == bomb && id == (ownerCT ? 1 : guest) && ok) { defuses++; }
    return HC_CONTINUE;
}

SyntheticConnection(const name[])
{
    new error[128];
    new id = engfunc(EngFunc_CreateFakeClient, name);
    Check(id > 0, "missing fixture slot");
    if (pev_valid(id) == 2) { engfunc(EngFunc_FreeEntPrivateData, id); }
    dllfunc(DLLFunc_ClientConnect, id, name, "127.0.0.1", error);
    dllfunc(DLLFunc_ClientPutInServer, id);
    Check(pev_valid(id) == 2 && is_user_bot(id), "synthetic player");
    return id;
}

JoinProbe(bool:first, TeamName:side)
{
    new id = SyntheticConnection(first ? "Alpha" : "Bravo");
    Check(id == (first ? 1 : (handoff && !PracticeMayScore() ? 3 : 2)), "expected fixture slot");
    fixtureSerial[id] = get_user_userid(id);
    Check(fixtureSerial[id] > 0, "missing connection serial");
#if defined TEST_VISITS
    visits_fixture_enter(id);
#endif
    rg_set_user_team(id, side);
    set_member(id, m_iJoiningState, JOINED);
    set_member(id, m_bJustConnected, false);
    set_member(id, m_iMenu, Menu_OFF);
    set_member(id, m_bMissionBriefing, false);
    client_putinserver(id);
    client_authorized(id, first ? FIRST : SECOND);
    Check(g_saved_ready[id] && g_preferences_ready[id] && g_streak_ready[id], "durable identity");
    if (side != TEAM_UNASSIGNED) { rg_round_respawn(id); }
    return id;
}

CloseMenus(id)
{
    new old, menu;
    player_menu_info(id, old, menu);
    if (menu >= 0) { menu_cancel(id); }
    show_menu(id, 0, "^n", 1);
}

VerifySeed(bool:changed)
{
    Check(g_map_kills[1] == 7 && g_map_deaths[1] == 3 && g_kill_streak[1] == 2
        && g_best_streak[1] == 2 && g_record_streak[1] == 2, "map counters or streak changed");
    Check(g_saved_kills[1] == 24 && g_saved_deaths[1] == 6 && g_saved_streak[1] == 2
        && RankForKills(g_saved_kills[1]) == 0, "durable counters or rank changed");
    Check(SavedPlayerPosition(1) == 2 && g_leader_total == 2 && g_leader_count == 2
        && equal(g_leader_names[0], "Bravo") && equal(g_leader_names[1], "Alpha")
        && g_leader_scores[1][0] == 24 && g_leader_scores[1][1] == 6, "leaderboard changed");
    Check(!statsWrites && preferenceWrites == _:changed && g_choice[1] == _:changed, "unexpected vault writes");
    Check(get_user_userid(1) == ownerSerial && PracticeSide(1) == firstSide, "original player or team changed");
}

SendDeath(killer, victim)
{
    emessage_begin(MSG_BROADCAST, get_user_msgid("DeathMsg"));
    ewrite_byte(killer);
    ewrite_byte(victim);
    ewrite_byte(0);
    ewrite_string("world");
    emessage_end();
}

ProbeIdle()
{
    Check(PracticeMayScore() && PracticeSceneClean() && !PracticeQuota() && !PracticeBotCount()
        && !PracticeOwnsRestart() && !get_cvar_num("mp_round_infinite"), "unclean ordinary profile");
    new flags[64];
    get_cvar_string("mp_vote_flags", flags, charsmax(flags));
    Check(equal(flags, voteFlags) && contain(flags, "m") >= 0 && get_cvar_num("goldsrcops_maps_enabled")
        && get_cvar_num("mp_give_player_c4") == oldObjective, "objective or voting state");
    Check(!ordinaryEvents && get_cvar_num("goldsrcops_events_enabled") == 1, "premature ordinary event");
    Check(task_exists(HUD_TASK_ID) && g_process_storage_capable && !g_storage_errors && !g_preferences_errors
        && !g_streak_errors && !g_leader_errors, "player addon unavailable");
}

public BeginProbe()
{
    new mode[16], map[32];
    read_argv(1, mode, charsmax(mode));
    get_mapname(map, charsmax(map));
    handoff = bool:equal(mode, "handoff");
    fall = bool:equal(mode, "fall");
    partial = bool:equal(mode, "partial");
    drill = handoff || fall || bool:equal(mode, "stop");
    ownerCT = bool:equal(map, "de_train");
#if defined GOLDSRCOPS_TRIAL_PRACTICE
    new address[48];
    get_cvar_string("ip", address, charsmax(address));
    Check(equal(address, "127.0.0.1") && !get_cvar_num("sv_lan") && PracticeTrialHost()
        && drill && practiceRequested && PracticeWindowOpen(get_gametime()), "missing isolated admission");
#else
    Check(PracticeLoopback() && !practiceRequested, "bad private fixture start");
#endif
    Check(!get_playersnum() && !get_cvar_num("sv_allowdownload")
        && !get_cvar_num("sv_allowupload") && !cycle, "bad fixture start");
    // Let the two vote attempts test the practice policy in isolation.
    set_cvar_num("mp_votemap_min_time", 0);
    get_cvar_string("mp_vote_flags", voteFlags, charsmax(voteFlags));
    oldObjective = get_cvar_num("mp_give_player_c4");
    ProbeIdle();
    if (drill || partial)
    {
        Check(practiceEnabled && PracticePeerReady(), "admission unavailable");
#if !defined GOLDSRCOPS_TRIAL_PRACTICE
        set_pcvar_string(practiceSwitch, "1");
#endif
        Check(practiceRequested, "admission rejected");
    }
    else if (!equal(mode, "off"))
    {
        Check(PracticePeerReady() != bool:equal(mode, "old-producer") && !practiceEnabled, "wrong refusal");
        set_pcvar_string(practiceSwitch, "1");
        Check(!practiceRequested && !get_pcvar_num(practiceSwitch), "accepted missing dependency");
    }
    JoinProbe(true, ownerCT ? TEAM_CT : TEAM_TERRORIST);
#if defined GOLDSRCOPS_INVITATION
    if (handoff) { holdAuthorization = true; }
#endif
    ownerSerial = get_user_userid(1);
    firstSide = PracticeSide(1);
    g_map_kills[1] = 7;
    g_map_deaths[1] = 3;
    g_best_streak[1] = g_kill_streak[1] = g_record_streak[1] = 2;
    VerifySeed(false);
    set_task(0.1, "AwaitWelcome");
}

public AwaitWelcome()
{
    if (!g_welcomed[1]) { set_task(0.1, "AwaitWelcome"); return; }
#if defined TEST_INVITATION
    Check(ownerWelcome == 1 && !guestWelcome && !soloInvites && g_solo_guest == 1,
        "first-visit hint not pending behind the weapon menu");
#endif
    CloseMenus(1);
#if defined GOLDSRCOPS_INVITATION
    if (holdAuthorization)
    {
        PrepareHintWeapon();
        set_task(4.0, "ReleaseAuthorization");
        return;
    }
#endif
    if (!drill && !partial)
    {
        Check(!practiceRequested && !cycle, "unexpected drill");
        set_task(3.2, "AwaitClean");
        return;
    }
    if (partial)
    {
        // Invalidate only the second placement after geometry admission. The
        // four allocated walls and the first placement must unwind normally.
        practicePads[0][2] = -8192.0;
    }
    set_task(0.1, "AwaitPractice");
}

public AwaitPractice()
{
#if defined TEST_INVITATION
    if (!cycle && !handoff)
    {
        Check(get_member_game(m_bFreezePeriod) && g_solo_guest == 1 && !soloInvites,
            "expected the early admission to start with a pending hint during freeze");
    }
#endif
    if (!cycle || (partial && practiceGate) || (drill && (!laid || !liveSince || fxFrames < 2)))
    {
        set_task(0.1, "AwaitPractice");
        return;
    }
    if (partial)
    {
        Check(!fxStarts && deniedSession == ownerSerial && !feedbackPending, "opened broken zone");
        set_pcvar_string(practiceSwitch, "0");
        server_print("PROBE_PARTIAL clean=1");
        AwaitClean();
        return;
    }
    Check(PracticePairCurrent() && !PracticeMayScore() && PracticeBotCount() == 1 && PracticeQuota() == 1
        && WallCount() == 4 && !get_cvar_num("goldsrcops_maps_enabled"), "live pair or walls");
#if defined GOLDSRCOPS_INVITATION
    Check(ownerWelcome == 1 && !guestWelcome && soloInvites == _:handoff && !g_solo_guest,
        "first-visit chat was lost or remained pending after the bot joined");
    ProbeHelp(1);
    Check(inviteSpent && !inviteSelector[0] && !inviteSalt[0] && !inviteDeadline && !inviteSerial
        && PracticeWindowOpen(get_gametime() + 61.0), "consumed window interrupted active drill");
#endif
    new level[32];
    get_mapname(level, charsmax(level));
    Check(PRACTICE_REACTION == 2.25 && !released, "initial protection changed");
    if (equal(level, "de_dust2"))
    {
        Check(rotatedDust && practicePads[0][0] == 520.0 && practicePads[0][1] == -280.0
            && practicePads[1][0] == 680.0 && practicePads[1][1] == 360.0
            && approach[0] == 592.0 && approach[1] == 216.0, "Dust2 layout C changed");
    }
    else
    {
        Check(equal(level, "de_train") && !rotatedDust && floatabs(approach[0] + 1766.8) < 0.01
            && floatabs(approach[1] - 1342.8) < 0.01, "Train control changed");
    }
    oldBot = slotBot;
    oldBotSerial = serialBot;
    new name[40], flags[32];
    get_user_name(oldBot, name, charsmax(name));
    get_cvar_string("mp_vote_flags", flags, charsmax(flags));
    Check(contain(name, "[BOT]") >= 0 && !g_saved_ready[oldBot] && !g_preferences_ready[oldBot], "unlabeled or persistent bot");
    Check(!flags[0] && !get_member(1, m_bHasC4) && !get_member(oldBot, m_bHasC4), "drill votes or C4");
    set_member(1, m_flNextVoteTime, 0.0);
    engclient_cmd(1, "votemap", "2");
    Check(!get_member(1, m_iMapVote), "voted during drill");
    VerifySeed(false);
    set_entvar(1, var_health, 43.0);
    rg_set_user_bpammo(1, WEAPON_MP5N, 9);
    beforePractice = deathsSeen;
    ExecuteHamB(Ham_TakeDamage, oldBot, 1, 1, 1000.0, DMG_BULLET);
    Check(!is_user_alive(oldBot) && deathsSeen > beforePractice, "real YaPB death not observed");
    Check(Float:get_entvar(1, var_health) == 43.0 && rg_get_user_bpammo(1, WEAPON_MP5N) == 9, "practice rewards");
    VerifySeed(false);
    // An explicit choice can still be saved while rank updates are blocked.
    OpenWeapons(1);
    OnWeaponSelected(1, g_menu[EffectivePlayerLanguage(1)][0], 1);
    CloseMenus(1);
    VerifySeed(true);
    server_print("PROBE_ACTIVE labeled=1 scoring=0 practice_writes=0 choices=1");
    set_task(0.05, "AwaitOpponent");
}

public AwaitOpponent()
{
    Check(PracticePairCurrent() && !PracticeMayScore(), "lost pair before stop");
    if (!is_user_alive(oldBot) || fxExpires < get_gametime() + 0.84)
    {
        set_task(0.05, "AwaitOpponent");
        return;
    }
    if (fall)
    {
        // A world death would save a death and reset the streak even with
        // the stock bot filter. Exercise the real death and exit paths.
        beforePractice = deathsSeen;
        ExecuteHamB(Ham_TakeDamage, 1, 0, 0, 1000.0, DMG_FALL);
        Check(!is_user_alive(1) && practiceFallen && deathsSeen > beforePractice
            && !g_hud_visible[1] && deniedSession == ownerSerial, "practice death");
        VerifySeed(true);
        server_print("PROBE_FALL deaths=0 streak=2");
    }
    else if (handoff)
    {
        // A second human arrives before YaPB leaves. Keep the menu open
        // through a late verdict, then let that same connection choose.
        guest = JoinProbe(false, TEAM_UNASSIGNED);
        Check(!PracticeSide(guest), "guest assigned prematurely");
    }
    else
    {
        // A real observable post hook while YaPB is still alive. The
        // producer stays enabled, including the native restart callback.
        rg_round_end(0.65, WINSTATUS_CTS, ROUND_BOMB_DEFUSED, "default", "default", true);
        Check(lateEvents == 1 && !ordinaryEvents, "missing active verdict");
        set_pcvar_string(practiceSwitch, "0");
    }
    set_task(0.05, "AwaitDeparture");
}

public AwaitDeparture()
{
    if (PracticeBotCount() || PracticeQuota()) { set_task(0.05, "AwaitDeparture"); return; }
    Check(!PracticeMayScore() && !is_user_connected(oldBot), "unprotected departure");
    if (fall)
    {
        Check(feedbackResult == FeedbackDown, "wrong exit after death");
        set_pcvar_string(practiceSwitch, "0");
    }
    if (handoff)
    {
        if (!waitingChoice) { set_task(0.05, "AwaitDeparture"); return; }
        Check(waitingChoice == get_user_userid(guest) && !PracticeSide(guest), "guest choice lost");
        rg_update_teamscores(1, 0, true);
        rg_round_end(0.60, WINSTATUS_CTS, ROUND_BOMB_DEFUSED, "default", "default", true);
        Check(lateEvents == 1 && !ordinaryEvents, "missing late verdict");
        set_pcvar_string(practiceSwitch, "0");
    }
    g_hud_visible[1] = true;
    SendDeath(0, 1);
    Check(!g_hud_visible[1], "HUD cleanup skipped");
    VerifySeed(true);
    server_print("PROBE_AFTER_BOT gated=1 streak=2 hud_cleared=1");
    if (handoff) { set_task(0.1, "GuestSelect"); }
    else { set_task(0.1, "AwaitClean"); }
}

public GuestSelect()
{
    if (PracticeHasVerdict() || PracticeDeadline() > get_gametime()) { set_task(0.1, "GuestSelect"); return; }
    Check(!PracticeMayScore() && !PracticeSide(guest) && waitingChoice == get_user_userid(guest),
        "gate lost while guest was choosing");
    rg_set_user_team(guest, ownerCT ? TEAM_TERRORIST : TEAM_CT);
    set_member(guest, m_iJoiningState, JOINED);
    set_member(guest, m_iMenu, Menu_OFF);
    // Two eligible identities and no verdict. Without the gate this
    // broadcast would generate rewards, two writes and a new record.
    set_entvar(1, var_health, 43.0);
    rg_set_user_bpammo(1, WEAPON_AK47, 9);
    SendDeath(1, guest);
    Check(g_saved_deaths[guest] == 5 && !g_map_deaths[guest] && Float:get_entvar(1, var_health) == 43.0
        && rg_get_user_bpammo(1, WEAPON_AK47) == 9, "credited a handoff kill");
    VerifySeed(true);
    set_task(0.1, "AwaitClean");
}

public AwaitClean()
{
    if (!PracticeMayScore() || !is_user_alive(1) || !g_hud_visible[1])
    {
        set_task(0.1, "AwaitClean");
        return;
    }
    ProbeIdle();
    Check(!practiceRequested && cycle == (drill || partial ? 1 : 0), "unexpected cycle");
    Check(get_member_game(m_iNumCTWins) == 0 && get_member_game(m_iNumTerroristWins) == 0, "training point escaped");
    Check(!drill || (fxStarts == 1 && fxStops == 1 && lateEvents == (fall ? 0 : 1)), "scene or producer not exercised");
    Check(get_member(1, m_iDeaths) == 0 && Float:get_entvar(1, var_frags) == 0.0, "native counters leaked");
    VerifySeed(drill);
    amxclient_cmd(1, "say", "/guns");
    new old, menu;
    player_menu_info(1, old, menu);
    Check(menu >= 0 && menu == g_menu[EffectivePlayerLanguage(1)][g_choice[1]], "weapon menu missing");
    CloseMenus(1);
    server_print("PROBE_CLEAN events=%d ignored=%d stats=%d choice=%d", ordinaryEvents, lateEvents, statsWrites, preferenceWrites);
}

public StartOrdinary()
{
    ProbeIdle();
    if (!guest)
    {
        guest = JoinProbe(false, ownerCT ? TEAM_TERRORIST : TEAM_CT);
        if (drill) { Check(guest == oldBot && fixtureSerial[guest] != oldBotSerial, "bot slot identity"); }
        rg_check_win_conditions();
    }
    Check(PracticeSide(guest) == 3 - firstSide && get_user_userid(guest) == fixtureSerial[guest], "guest side or serial");
    set_task(0.1, "AwaitOrdinary");
}

#if defined GOLDSRCOPS_INVITATION
    #include <invite-tests>
#endif

public AwaitOrdinary()
{
    if (!PracticeStarted() || PracticeHasVerdict() || PracticeDeadline() > get_gametime()
        || get_member_game(m_bFreezePeriod) || !is_user_alive(guest) || !is_user_alive(1)
        || !g_welcomed[guest] || Float:get_member(guest, m_flSpawnProtectionEndTime) > get_gametime())
    {
        set_task(0.1, "AwaitOrdinary");
        return;
    }
    ProbeIdle();
    VerifySeed(drill);
    Check(get_playersnum() == 2 && g_saved_kills[guest] == 24 && g_saved_deaths[guest] == 5
        && get_user_userid(guest) == fixtureSerial[guest] && PracticeSide(guest) == 3 - firstSide, "guest profile");
#if defined TEST_INVITATION
    Check(ownerWelcome == 1 && guestWelcome == 1 && soloInvites == _:handoff && !g_solo_guest,
        "first-visit chat repeated after handoff or reached the wrong player");
    ProbeHelp(guest);
    server_print("PROBE_VISIT owner_ru=%d guest_en=%d solo_before_bot=%d pending=%d help_ru=4/5 help_en=4/5 hint_clip=%d",
        ownerWelcome, guestWelcome, soloInvites, g_solo_guest, hintClip);
#endif
    CloseMenus(guest);
    // One player per side. GameDLL must retain its quorum refusal.
    voteRefused = false;
    set_member(1, m_flNextVoteTime, 0.0);
    engclient_cmd(1, "votemap", ownerCT ? "2" : "4");
    Check(voteRefused && !get_member(1, m_iMapVote), "ordinary quorum");
    new WeaponIdType:weapon = drill ? WEAPON_AK47 : WEAPON_MP5N;
    Check(user_has_weapon(1, _:weapon) != 0, "loadout lost");
    if (drill || partial) { Check(get_member(ownerCT ? guest : 1, m_bHasC4) != 0, "missing ordinary C4"); }
    firstWins = get_member_game(m_iNumCTWins);
    otherWins = get_member_game(m_iNumTerroristWins);
    set_entvar(1, var_health, 43.0);
    rg_set_user_bpammo(1, weapon, 9);
    ExecuteHamB(Ham_Player_PreThink, 1);
    ExecuteHamB(Ham_Player_PreThink, guest);
    ExecuteHamB(Ham_TakeDamage, guest, 1, 1, 1000.0, DMG_BULLET);
    Check(!is_user_alive(guest) && g_map_kills[1] == 8 && g_map_deaths[guest] == 1
        && g_map_deaths[1] == 3 && !g_map_kills[guest], "ordinary map increment");
    Check(g_kill_streak[1] == 3 && g_best_streak[1] == 3 && g_record_streak[1] == 3, "ordinary streak");
    Check(Float:get_entvar(1, var_health) == 58.0 && rg_get_user_bpammo(1, weapon) == (drill ? 90 : 120),
        "ordinary rewards");
    server_print("PROBE_ORDINARY kills=1 deaths=1 streak=3 heal=15");
    set_task(0.1, "AwaitOutcome");
}

public StartDefuse()
{
    Check(ordinaryEvents == 1 && ordinaryRestarts == 1 && !bomb && !defuses
        && PracticeMayScore() && is_user_alive(1) && is_user_alive(guest), "defuse precondition");
    // Only planting and using the bomb are stimuli. GameDLL determines
    // the winner, the point and the start of the following round.
    new ct = ownerCT ? 1 : guest, Float:where[3];
    get_entvar(ct, var_origin, where);
    bomb = rg_plant_bomb(ownerCT ? guest : 1, where);
    Check(is_entity(bomb) && floatabs(Float:get_member(bomb, m_Grenade_flC4Blow) - get_gametime() - 35.0) < 0.2,
        "native C4 timer");
    rg_give_defusekit(ct, true);
    set_task(0.1, "AwaitOutcome");
}

public AwaitOutcome()
{
    if (bomb && !defuses && is_entity(bomb))
    {
        new ct = ownerCT ? 1 : guest;
        set_entvar(ct, var_flags, get_entvar(ct, var_flags) | FL_ONGROUND);
        ExecuteHamB(Ham_Use, bomb, ct, ct, 2, 1.0);
    }
    new target = bomb ? 2 : 1;
    if (ordinaryRestarts < target || get_member_game(m_bFreezePeriod))
    {
        set_task(0.1, "AwaitOutcome");
        return;
    }
    Check(ordinaryEvents == target && ordinaryRestarts == target && !PracticeHasVerdict() && PracticeStarted(),
        "ordinary verdict or restart count");
    Check(get_member_game(m_iNumCTWins) == firstWins + _:ownerCT + target - 1
        && get_member_game(m_iNumTerroristWins) == otherWins + _:(!ownerCT), "ordinary point count");
    Check(statsWrites == 2 && preferenceWrites == 1 + _:drill, "incorrect writes after normal kill");
    Check(g_map_kills[1] == 8 && g_map_deaths[guest] == 1 && PracticeMayScore(), "next round drift");
    if (!bomb)
    {
        Check(lastWinner == (ownerCT ? WINSTATUS_CTS : WINSTATUS_TERRORISTS)
            && lastEvent == (ownerCT ? ROUND_CTS_WIN : ROUND_TERRORISTS_WIN), "wrong elimination");
        server_print("PROBE_ELIMINATION score=1 restarts=1");
        if (drill || partial) { return; }
    }
    else
    {
        Check(defuses == 1 && lastEvent == ROUND_BOMB_DEFUSED && lastWinner == WINSTATUS_CTS, "wrong objective");
    }
    CheckDurable();
    // Only after the verified two-player result, supply a teammate for
    // the native vote. Neither of the two participants changes side.
    new mate = SyntheticConnection("Teammate");
    rg_set_user_team(mate, TeamName:firstSide);
    set_member(mate, m_iJoiningState, JOINED);
    set_member(1, m_flNextVoteTime, 0.0);
    engclient_cmd(1, "votemap", ownerCT ? "2" : "4");
    Check(get_member(1, m_iMapVote) == (ownerCT ? 2 : 4)
        && get_member_game(m_iMapVotes, ownerCT ? 1 : 3) == 1, "ordinary native vote");
    server_print("PROBE_VOTE quorum=1 tally=1");
    server_print("PROBE_DONE checks=%d defuses=%d restarts=%d", checkCount, defuses, ordinaryRestarts);
}

public CheckDurable()
{
    if (!guest)
    {
        // A new server process opens the same closed vaults.
        new mode[16];
        read_argv(1, mode, charsmax(mode));
        drill = bool:equal(mode, "choice");
        JoinProbe(true, TEAM_CT);
        guest = JoinProbe(false, TEAM_TERRORIST);
        Check(!statsWrites && !preferenceWrites && !cycle, "readback rewrote vaults");
    }
    Check(g_saved_kills[1] == 25 && g_saved_deaths[1] == 6 && g_saved_streak[1] == 3
        && RankForKills(g_saved_kills[1]) == 1 && g_choice[1] == _:drill, "saved owner state");
    Check(g_saved_kills[guest] == 24 && g_saved_deaths[guest] == 6 && g_saved_streak[guest] == 1,
        "saved second player");
    Check(SavedPlayerPosition(1) == 1 && SavedPlayerPosition(guest) == 2 && g_leader_total == 2
        && g_leader_scores[0][0] == 25 && equal(g_leader_names[0], "Alpha"), "leaderboard not updated");
    Check(!g_storage_errors && !g_preferences_errors && !g_streak_errors && !g_leader_errors, "storage errors");
    server_print("PROBE_DURABLE kills=25 deaths=6 best=3 rank=1 position=1 guest_deaths=6 primary=%d", g_choice[1]);
}
