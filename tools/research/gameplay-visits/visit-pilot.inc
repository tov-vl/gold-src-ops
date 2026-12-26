// Separate research build. No endpoint, duration or input from a game client.
#if defined VISITS_STEAM_LAB || defined VISITS_PRACTICE
    #error The single-window profile requires the ordinary server.
#endif
#include <sockets>

const PILOT_SECONDS = 900;
const PILOT_PORT = 39743;
const PILOT_WAIT = 8724;
new pilotSocket = -1, pilotArmUtc, pilotRows[768];
new bool:pilotWaiting;

public PilotStatus()
{
    server_print("VISITS_PILOT active=%d waiting=%d consumed=%d", running, pilotWaiting, used);
}

public PilotArm()
{
    if (used || read_argc() != 1 || !VisitProfile() || get_playersnum(1))
    {
        server_print("VISITS_REFUSED");
        return;
    }

    // One attempt per map. A missing receiver must not admit a later connection.
    used = pilotWaiting = true;
    pilotArmUtc = get_systime();
    new error;
    pilotSocket = socket_open("127.0.0.1", PILOT_PORT, SOCKET_TCP, error, SOCK_NON_BLOCKING);
    if (pilotSocket < 0)
    {
        PilotCancel();
        return;
    }
    set_task(0.1, "PilotAwait", PILOT_WAIT, _, _, "b");
}

public PilotAwait()
{
    if (!pilotWaiting) { return; }
    new elapsed = get_systime() - pilotArmUtc;
    if (elapsed < 0 || elapsed >= 3 || !VisitProfile() || get_playersnum(1))
    {
        PilotCancel();
        return;
    }
    if (!socket_is_readable(pilotSocket, 0)) { return; }
    // The local receiver grants one window. EOF or further input cancels it.
    new grant[4];
    if (socket_recv(pilotSocket, grant, sizeof grant) != 1 || grant[0] != 'A')
    {
        PilotCancel();
        return;
    }
    pilotWaiting = false;
    remove_task(PILOT_WAIT);
    VisitStartWindow();
}

PilotForget()
{
    running = pilotWaiting = false;
    used = true;
    remove_task(PILOT_WAIT);
    remove_task(VISIT_SAMPLE);
    if (pilotSocket >= 0) { socket_close(pilotSocket); }
    pilotSocket = -1;
    pilotArmUtc = startedUtc = startedCs = lastCs = sampleCs = frameCs = 0;
    entries = spawned = met = spectated = sawGate = resumed = 0;
    observedCs = teamCs = gatedCs = untilSpawnCs = untilPeerCs = dropCs = 0;
    arrayset(ends, 0, sizeof ends);
    arrayset(dropped, 0, sizeof dropped);
    arrayset(shortDrops, 0, sizeof shortDrops);
    arrayset(bins, 0, sizeof bins);
    arrayset(pilotRows, 0, sizeof pilotRows);
    new cleared[VisitSlot];
    for (new id = 1; id <= MAX_PLAYERS; id++) { seat[id] = cleared; }
}

public PilotCancel()
{
    if (used && !running && !pilotWaiting && pilotSocket < 0) { return; }
    PilotForget();
    server_print("VISITS_DISCARDED");
}

PilotFinish()
{
    // One nonblocking send. No retry, spool, per-event writes or console fallback.
    new length = strlen(pilotRows);
    new bool:sent = socket_is_writable(pilotSocket, 0)
        && socket_send(pilotSocket, pilotRows, length) == length;
    PilotForget();
    if (sent) { server_print("VISITS_SENT"); }
    else { server_print("VISITS_DISCARDED"); }
}
