// Opt-in practice builds share the same gate and event peer. The player
// plugin keeps its own storage, DeathMsg registration and lifecycle.
#include <fakemeta>
#include <practice-runtime>
#include <practice-feedback>
#include <practice-scene>
#include <practice-opponent>

public NativePracticeGate(plugin, params)
{
    #pragma unused plugin
    return params == 0 && PracticeMayScore() ? 0 : 1;
}

bool:PracticePeerReady()
{
    if (!LibraryExists("goldsrcops_practice_events_v1", LibType_Library)
        || !get_cvar_num("goldsrcops_events_enabled") || !get_pcvar_num(g_enabled)) { return false; }
    new peer = find_plugin_byfile("goldsrcops_game_events.amxx");
    if (peer < 0) { return false; }
    new status[16];
    get_plugin(peer, .status = status, .len5 = charsmax(status));
    return bool:equal(status, "running");
}

PracticeSignal(kind, id)
{
    #pragma unused id
    switch (kind)
    {
        case PracticeAdmitted: server_print("PRACTICE_START cycle=%d", cycle);
        case PracticeFresh: server_print("PRACTICE_FRESH cycle=%d scoring=%d", cycle, PracticeMayScore());
    }
}

PracticeObserveDeath(victim)
{
    if (stage == PracticeTraining && phaseStarted == PairPlaying && victim == soloActor && Member(victim))
    {
        practiceFallen = true;
        deniedSession = serialFirst;
    }
}
