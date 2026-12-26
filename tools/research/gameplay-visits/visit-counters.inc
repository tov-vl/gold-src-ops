// One map, one window. Times are integer centiseconds relative to this map.
// Only a live slot holds the engine's transient connection number. Never export it.
const VISIT_LIMIT_CS = 8640000;
const VISIT_LIMIT_ENTRIES = 65535;
enum { VISIT_DROP, VISIT_MAP, VISIT_STOP, VISIT_UNKNOWN, VISIT_ENDS };
enum { VISIT_MENU, VISIT_SOLO, VISIT_PEER, VISIT_STAGES };

// Only a failing window emits a diagnostic. Codes are stable and never identify a slot.
enum
{
    VISIT_OK = 0, VISIT_CLOCK_BACK = 1, VISIT_SAMPLE_GAP = 2,
    VISIT_DURATION = 3, VISIT_CLOCK_DRIFT = 4, VISIT_PROFILE = 5,
    VISIT_CAPACITY = 6, VISIT_OWNER = 7, VISIT_INELIGIBLE = 8,
    VISIT_PAUSE = 9, VISIT_UNLOAD = 10
};

VisitClockFault(now, last, sample, start, wallSeconds)
{
    if (now < last) { return VISIT_CLOCK_BACK; }
    if (now - sample > 100) { return VISIT_SAMPLE_GAP; }
    if (now - start > VISIT_LIMIT_CS) { return VISIT_DURATION; }
    if (abs(wallSeconds - (now - start) / 100) > 2) { return VISIT_CLOCK_DRIFT; }
    return VISIT_OK;
}

enum VisitSlot
{
    vOwner, vStart, vLast, vTeam, vSpawnTeam,
    bool:vGated, bool:vSawGate, bool:vResumed,
    bool:vSpectated, bool:vSpawned, bool:vMet
};

new seat[MAX_PLAYERS + 1][VisitSlot];
new entries, spawned, met, spectated, sawGate, resumed;
new observedCs, teamCs, gatedCs, untilSpawnCs, untilPeerCs;
new ends[VISIT_ENDS], dropped[VISIT_STAGES], shortDrops[VISIT_STAGES], bins[5], dropCs;

bool:VisitOpen(id, owner, now)
{
    if (owner <= 0) { return false; }
    if (seat[id][vOwner]) { return seat[id][vOwner] == owner; }
    if (entries >= VISIT_LIMIT_ENTRIES) { return false; }
    seat[id][vOwner] = owner;
    seat[id][vLast] = seat[id][vStart] = now;
    entries++;
    return true;
}

VisitAdvance(id, now)
{
    new elapsed = now - seat[id][vLast];
    observedCs += elapsed;
    if (seat[id][vGated]) { gatedCs += elapsed; }
    else if (seat[id][vTeam]) { teamCs += elapsed; }
    seat[id][vLast] = now;
}

// A blocked scoring gate also covers removal and restart. It cannot prove
// that this particular connection participated in the drill.
VisitUpdate(id, now, side, bool:spectator, bool:blocked, bool:spawn)
{
    VisitAdvance(id, now);
    if (spectator && !seat[id][vSpectated])
    {
        seat[id][vSpectated] = true;
        spectated++;
    }
    if (blocked && !seat[id][vSawGate])
    {
        seat[id][vSawGate] = true;
        sawGate++;
    }
    seat[id][vGated] = blocked;
    seat[id][vTeam] = side;
    if (blocked || side != seat[id][vSpawnTeam]) { seat[id][vSpawnTeam] = 0; }
    if (!spawn || !side || blocked) { return; }
    seat[id][vSpawnTeam] = side;
    if (!seat[id][vSpawned])
    {
        seat[id][vSpawned] = true;
        spawned++;
        untilSpawnCs += now - seat[id][vStart];
    }
    if (seat[id][vSawGate] && !seat[id][vResumed])
    {
        seat[id][vResumed] = true;
        resumed++;
    }
}

// Use one roster snapshot for both sides. A team change requires a fresh spawn.
VisitOpponents(now, const alive[], bool:combat)
{
    if (!combat) { return; }
    new present[3];
    for (new id = 1; id <= MAX_PLAYERS; id++)
    {
        if (alive[id]) { present[seat[id][vSpawnTeam]]++; }
    }
    if (!present[1] || !present[2]) { return; }
    for (new id = 1; id <= MAX_PLAYERS; id++)
    {
        if (alive[id] && seat[id][vSpawnTeam] && !seat[id][vMet])
        {
            seat[id][vMet] = true;
            met++;
            untilPeerCs += now - seat[id][vStart];
        }
    }
}

VisitClose(id, now, reason)
{
    if (!seat[id][vOwner]) { return; }
    VisitAdvance(id, now);
    ends[reason]++;
    if (reason == VISIT_DROP)
    {
        // Only a server-side observation. A drop can include a kick or a timeout.
        new duration = now - seat[id][vStart];
        new step = seat[id][vMet] ? VISIT_PEER : (seat[id][vSpawned] ? VISIT_SOLO : VISIT_MENU);
        dropped[step]++;
        dropCs += duration;
        if (duration < 6000) { shortDrops[step]++; }
        new band = duration < 6000 ? 0 : duration < 18000 ? 1 : duration < 60000 ? 2 : duration < 180000 ? 3 : 4;
        bins[band]++;
    }
    new cleared[VisitSlot];
    seat[id] = cleared;
}

VisitFinish(now, reason)
{
    for (new id = 1; id <= MAX_PLAYERS; id++) { VisitClose(id, now, reason); }
}
