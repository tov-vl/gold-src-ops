#pragma semicolon 1
#include <amxmodx>
#include <reapi>

// The driver admits individual fake connections by engine serial. YaPB and
// replacement bots remain excluded even when the same slot gets recycled.
new fixtureOwner[MAX_PLAYERS + 1];
#if !defined VISITS_PRACTICE
new bool:rewindCallback;
Float:FixtureTime()
{
    return get_gametime() - (rewindCallback ? 0.5 : 0.0);
}
#define get_gametime() FixtureTime()
#endif
#define is_user_bot(%1) (fixtureOwner[%1] != get_user_userid(%1))
#include "goldsrcops_visits.sma"
#undef is_user_bot
#if !defined VISITS_PRACTICE
#undef get_gametime
#endif

public plugin_natives()
{
    register_native("visits_fixture_enter", "EnterFixture");
}

#if !defined VISITS_PRACTICE
public plugin_cfg()
{
    register_srvcmd("test_visit_gap", "LoseSample");
    register_srvcmd("test_visit_drift", "LoseClock");
    register_srvcmd("test_visit_owner", "LoseOwner");
    register_srvcmd("test_visit_callback", "EarlierCallback");
    register_srvcmd("test_visit_reversal", "EarlierFrame");
}

// Inject a missing observation into the test plugin only. Never change host time.
public LoseSample() { sampleCs -= 101; VisitSample(); }
public LoseClock() { startedUtc -= 5; VisitSample(); }
public LoseOwner() { seat[1][vOwner]++; VisitSample(); }

// The same earlier value belongs to a player command in one case and
// to an actual frame in the other. Only the latter should seal the window.
public EarlierCallback()
{
    if (!running || !seat[1][vOwner] || !is_user_alive(1))
    {
        set_fail_state("Missing callback fixture");
        return;
    }
    rewindCallback = true;
    VisitSpawn(1);
    rewindCallback = false;
    if (!running || lastCs != frameCs) { set_fail_state("Lost frame clock"); }
    server_print("DRIVER_CALLBACK preserved=1");
}

public EarlierFrame()
{
    rewindCallback = true;
    VisitFrame();
    rewindCallback = false;
}
#endif

public EnterFixture(plugin, argc)
{
    #pragma unused plugin
    // The persistence readback runs in a fresh process without a begin command.
    if (!used) { return; }
    new id = get_param(1);
    if (argc != 1 || !running || !is_user_connected(id) || !is_user_bot(id) || get_user_userid(id) <= 0)
    {
        set_fail_state("Invalid synthetic visit");
    }
    fixtureOwner[id] = get_user_userid(id);
    client_putinserver(id);
}
