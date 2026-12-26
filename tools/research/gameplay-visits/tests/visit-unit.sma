#pragma semicolon 1
#include <amxmodx>
#include <visit-counters>

new checks;
AssertVisit(bool:ok, const why[])
{
    checks++;
    if (!ok) { set_fail_state(why); }
}

public plugin_init()
{
    register_plugin("Visit counter tests", "1", "GoldSrcOps");
    register_srvcmd("test_visit_units", "Exercise");
}

public Exercise()
{
    AssertVisit(VisitClockFault(10, 11, 0, 0, 0) == VISIT_CLOCK_BACK, "clock reversal");
    AssertVisit(VisitClockFault(100, 80, 0, 0, 3) == VISIT_OK, "exact gap and positive drift limits");
    AssertVisit(VisitClockFault(101, 80, 0, 0, 1) == VISIT_SAMPLE_GAP, "missing sample");
    AssertVisit(VisitClockFault(5990, 5980, 5980, 0, 62) == VISIT_CLOCK_DRIFT, "positive drift");
    AssertVisit(VisitClockFault(6000, 5990, 5990, 0, 58) == VISIT_OK, "negative drift limit");
    AssertVisit(VisitClockFault(6000, 5990, 5990, 0, 57) == VISIT_CLOCK_DRIFT, "negative drift");
    AssertVisit(VisitClockFault(8640000, 8639990, 8639990, 0, 86400) == VISIT_OK, "window limit");
    AssertVisit(VisitClockFault(8640001, 8640000, 8640000, 0, 86400) == VISIT_DURATION, "long window");
    new alive[MAX_PLAYERS + 1];
    AssertVisit(!VisitOpen(1, 0, 0), "unbound slot");
    AssertVisit(VisitOpen(1, 11, 0) && VisitOpen(1, 11, 1) && entries == 1, "duplicate entry");
    AssertVisit(!VisitOpen(1, 12, 1) && seat[1][vOwner] == 11, "recycled active slot");
    VisitUpdate(1, 10, 0, true, false, false);
    VisitUpdate(1, 20, 0, true, false, true);
    AssertVisit(spectated == 1 && !spawned, "spectator");
    VisitUpdate(1, 100, 1, false, true, true);
    VisitUpdate(1, 200, 1, false, true, true);
    AssertVisit(sawGate == 1 && !spawned && !resumed, "blocked spawn");
    VisitUpdate(1, 300, 1, false, false, false);
    AssertVisit(gatedCs == 200 && !spawned && !teamCs, "drain");
    VisitUpdate(1, 400, 1, false, false, true);
    VisitUpdate(1, 410, 1, false, false, true);
    AssertVisit(spawned == 1 && untilSpawnCs == 400 && resumed == 1, "respawn");
    AssertVisit(VisitOpen(32, 12, 420), "last slot");
    VisitUpdate(32, 430, 1, false, false, true);
    alive[1] = alive[32] = 1;
    VisitOpponents(440, alive, true);
    AssertVisit(!met, "same team");
    VisitUpdate(32, 450, 2, false, false, false);
    VisitOpponents(460, alive, true);
    AssertVisit(!met, "team change without spawn");
    VisitUpdate(32, 470, 2, false, false, true);
    VisitOpponents(480, alive, false);
    AssertVisit(!met, "freeze");
    alive[1] = 0;
    VisitOpponents(490, alive, true);
    AssertVisit(!met, "dead opponent");
    alive[1] = 1;
    VisitUpdate(1, 500, 1, false, true, false);
    VisitUpdate(1, 510, 1, false, false, false);
    VisitOpponents(520, alive, true);
    AssertVisit(!met, "stale spawn after gate");
    VisitUpdate(1, 530, 1, false, false, true);
    VisitOpponents(550, alive, true);
    VisitOpponents(560, alive, true);
    AssertVisit(met == 2 && untilPeerCs == 680 && untilSpawnCs == 410, "first opportunity on both sides");
    VisitClose(1, 600, VISIT_DROP);
    VisitClose(1, 601, VISIT_DROP);
    VisitClose(32, 600, VISIT_MAP);
    AssertVisit(ends[VISIT_DROP] == 1 && ends[VISIT_MAP] == 1 && shortDrops[VISIT_PEER] == 1, "duplicate exit");
    AssertVisit(observedCs == 780 && teamCs == 460 && gatedCs == 210, "time partitions");
    AssertVisit(!seat[1][vOwner] && !seat[1][vMet] && !seat[1][vGated] && !seat[1][vSpawned], "forgotten seat");
    new const durations[] = {0, 5999, 6000, 17999, 18000, 59999, 60000, 179999, 180000};
    new now = 610;
    for (new i; i < sizeof durations; i++)
    {
        AssertVisit(VisitOpen(1, 13 + i, now), "slot reuse");
        now += durations[i];
        VisitClose(1, now, VISIT_DROP);
    }
    AssertVisit(bins[0] == 3 && bins[1] == 2 && bins[2] == 2 && bins[3] == 2 && bins[4] == 1, "boundary bins");
    AssertVisit(shortDrops[VISIT_MENU] == 2 && dropped[VISIT_MENU] == 9, "under one minute");
    for (new id = 1; id <= MAX_PLAYERS; id++) { AssertVisit(VisitOpen(id, 50 + id, now), "capacity"); }
    VisitFinish(now + 100, VISIT_UNKNOWN);
    AssertVisit(ends[VISIT_UNKNOWN] == 32 && ends[VISIT_DROP] == 10 && entries == 43, "censoring");
    AssertVisit(observedCs == dropCs + 180 + 3200, "observed versus complete");
    entries = VISIT_LIMIT_ENTRIES;
    AssertVisit(!VisitOpen(1, 99, now + 101), "entry limit");
    server_print("VISITS_TEST checks=%d", checks);
}
