// Include once in a private scene plugin. Never load it alongside the stock
// addon. The stock source stays untouched, including bot and identity checks.
#include <amxmodx>
#include <fakemeta>
#include <reapi>

#define plugin_init PracticeStorageInit
#define plugin_end PracticeStorageEnd
#define register_event PracticeStorageEvent
#include <goldsrcops_weapon_selection.sma>
#undef register_event
#undef plugin_end
#undef plugin_init

new bool:actor[MAX_PLAYERS + 1];
#include <practice-controller>
#include <practice-round>

const PRACTICE_SETUP = 41770;
const PRACTICE_ROSTER = 41771;
// Host readiness survives an operator stop. Admission is separately opt-in.
new bool:practiceEnabled, bool:practiceBound;
new practiceSwitch, cvarhook:practiceSwitchHook;
new practiceSuppressed;

// Bind the single DeathMsg registration of player storage 0.42.0. Refuse a
// changed registration instead of accidentally admitting a second score path.
PracticeStorageEvent(const event[], const callback[], const flags[])
{
    if (practiceBound || !equal(event, "DeathMsg") || !equal(callback, "OnMapStatsDeath") || !equal(flags, "a"))
    {
        set_fail_state("Unexpected player storage event contract");
        return 0;
    }
    new handle = register_event(event, "PracticeDeath", flags);
    practiceBound = handle != 0;
    return handle;
}

public PracticeDeath()
{
    if (PracticeMayScore()) { OnMapStatsDeath(); }
    else
    {
        practiceSuppressed++;
        HidePlayerHud(read_data(2));
    }
}

bool:PracticeLoopback()
{
    new address[48];
    get_cvar_string("ip", address, charsmax(address));
    return MaxClients == 32 && equal(address, "127.0.0.1") && get_cvar_num("sv_lan") == 1;
}

public plugin_init()
{
    if (!PracticeLoopback())
    {
        set_fail_state("Solo practice requires the private loopback lab");
        return;
    }
    PracticeStorageInit();
    if (!practiceBound)
    {
        set_fail_state("Missing player storage event");
        return;
    }
    RegisterHookChain(RG_CSGameRules_GoToIntermission, "PracticeShutdown");
    RegisterHookChain(RG_CSGameRules_ChangeLevel, "PracticeShutdown");
    practiceSwitch = register_cvar("goldsrcops_practice_enabled", "0");
    // Engine cvars can outlive a plugin instance across a map change.
    set_pcvar_string(practiceSwitch, "0");
    practiceSwitchHook = hook_cvar_change(practiceSwitch, "PracticeSwitchChanged");
    register_srvcmd("goldsrcops_practice_status", "PracticeStatus");
    new map[32];
    get_mapname(map, charsmax(map));
    if (!equal(map, "de_dust2") && !equal(map, "de_train")) { return; }
    PracticeInitScene();
    RegisterHookChain(RG_CSGameRules_GiveC4, "PracticeGiveObjective");
    RegisterHookChain(RG_CSGameRules_RestartRound, "PracticePreRestart");
    RegisterHookChain(RG_CSGameRules_RestartRound, "PracticePostRestart", true);
    register_forward(FM_StartFrame, "PracticeFrame");
    register_forward(FM_ClientDisconnect, "PracticeDepart");
    set_task(1.0, "PracticeSetup", PRACTICE_SETUP);
}

bool:PracticePrivate()
{
    return PracticeLoopback() && !get_cvar_num("sv_allowdownload") && !get_cvar_num("sv_allowupload")
        && get_cvar_num("gso_lab_readiness") == 1 && cvar_exists("yb_quota")
        && cvar_exists("yb_join_team") && cvar_exists("goldsrcops_maps_enabled");
}

public PracticeSwitchChanged(pcvar, const previous[], const value[])
{
    #pragma unused previous
    new Float:now = get_gametime();
    if (equal(value, "1") && practiceEnabled && PracticePrivate() && PracticeEnable(now)) { return; }
    PracticeDisable(now);
    if (!equal(value, "0"))
    {
        // A rejected enable must not take effect when the drain finishes.
        disable_cvar_hook(practiceSwitchHook);
        set_pcvar_string(pcvar, "0");
        enable_cvar_hook(practiceSwitchHook);
        server_print("PRACTICE_ENABLE rejected=1");
    }
}

PracticeReport(const phase[], const reason[])
{
    server_print("PRACTICE_STATUS requested=%d phase=%s reason=%s quota=%d bots=%d owned_restart=%d scoring=%d",
        practiceRequested, phase, reason, PracticeQuota(), PracticeBotCount(), PracticeOwnsRestart(), PracticeMayScore());
}

public PracticeStatus()
{
    if (practiceClosed) { PracticeReport("blocked", "map_end"); }
    else if (!practiceEnabled) { PracticeReport("off", "unavailable"); }
    else if (stage == PracticeTraining)
    {
        if (phaseStarted == PairPlaying) { PracticeReport("active", "practice"); }
        else { PracticeReport("waiting", phaseStarted == PairScheduled ? "pair_restart" : "opponent"); }
    }
    else if (practiceGate)
    {
        new bool:stalled = PracticeStalled(get_gametime());
        if (stage != PracticeRemovingBot) { PracticeReport(stalled ? "blocked" : "draining", "round"); }
        else if (PracticeQuota() || PracticeBotCount()) { PracticeReport(stalled ? "blocked" : "draining", "bot"); }
        else if (!PracticeSceneClean()) { PracticeReport(stalled ? "blocked" : "draining", "scene"); }
        else { PracticeReport("draining", waitingChoice ? "team_choice" : "roster"); }
    }
    else if (practiceRequested) { PracticeReport("waiting", "admission"); }
    else { PracticeReport("off", "disabled"); }
    return PLUGIN_HANDLED;
}

public PracticeSetup()
{
    if (practiceClosed) { return; }
    if (!PracticePrivate() || !PracticeProfileAvailable() || !PracticeLoadScene())
    {
        set_fail_state("Private practice profile unavailable");
        return;
    }
    practiceEnabled = true;
    set_task(0.1, "PracticeRosterTick", PRACTICE_ROSTER, _, _, "b");
    server_print("PRACTICE_HOST ready=1 quota=0 cycle=%d bound=%d", cycle, practiceBound);
}

PracticeReadRoster()
{
    for (new id = 1; id <= MaxClients; id++) { actor[id] = IsStatsClient(id); }
}

public PracticeDepart(id)
{
    if (id > 0 && id <= MaxClients) { actor[id] = false; }
}

public PracticeRosterTick()
{
    if (practiceClosed || !practiceEnabled) { return; }
    if (!PracticePrivate())
    {
        PracticeEndMap();
        set_fail_state("Lost private practice profile");
        return;
    }
    if (!practiceRequested && !practiceGate) { return; }
    PracticeReadRoster();
    PracticeTick(get_gametime());
}

public PracticeFrame()
{
    if (practiceClosed || !practiceEnabled) { return; }
    new Float:now = get_gametime();
    if (practiceDue)
    {
        PracticeReadRoster();
        PracticeReview(now);
    }
    if (practiceRequested) { PracticeSceneFrame(now); }
}

public PracticeGiveObjective()
{
    if (stage == PracticeTraining || stage == PracticeRemovingBot || stage == PracticeRestartPending)
    {
        SetHookChainReturn(ATYPE_INTEGER, 0);
        return HC_SUPERCEDE;
    }
    return HC_CONTINUE;
}

public PracticePreRestart()
{
    if (practiceGate) { PracticeReadRoster(); }
    PracticeBeforeRound();
    return HC_CONTINUE;
}

public PracticePostRestart()
{
    if (practiceEnabled)
    {
        PracticeReadRoster();
        PracticeAfterRound(get_gametime());
    }
    return HC_CONTINUE;
}

PracticeStopTasks()
{
    practiceEnabled = false;
    remove_task(PRACTICE_SETUP);
    remove_task(PRACTICE_ROSTER);
    remove_task(HUD_TASK_ID);
    for (new id = 1; id <= MaxClients; id++) { remove_task(WELCOME_TASK_BASE + id); }
}

public PracticeShutdown()
{
    PracticeEndMap();
    return HC_CONTINUE;
}

public plugin_end()
{
    PracticeEndMap();
    PracticeStorageEnd();
}
