// Standalone adapter for the empty-host regression only. Never load alongside the addon.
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

#include <practice-runtime>

new bool:practiceBound;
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

bool:PracticePeerReady() { return practiceBound; }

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
    PracticeInit();
}

public plugin_end()
{
    PracticeEndMap();
    PracticeStorageEnd();
}
