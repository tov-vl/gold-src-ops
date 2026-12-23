#pragma semicolon 1
#include <amxmodx>
#include <fakemeta>
#include <reapi>

// Only the private fixture can simulate two real team members. YaPB is still a bot.
bool:FixtureBot(id)
{
    new name[32];
    get_user_name(id, name, charsmax(name));
    return is_user_bot(id) && !equal(name, "Alpha") && !equal(name, "Bravo");
}

#define is_user_bot(%1) FixtureBot(%1)
#include "goldsrcops_adaptive_rounds.sma"
#undef is_user_bot

new Float:verdictAt, Float:restartedAt;
new bool:practiceObserved;

public plugin_cfg()
{
    RegisterHookChain(RG_RoundEnd, "SeeEnd", true);
    RegisterHookChain(RG_CSGameRules_RestartRound, "SeeRestart", true);
    RegisterHookChain(RG_CSGameRules_OnRoundFreezeEnd, "SeeThaw", true);
    register_forward(FM_StartFrame, "WatchPractice");
}

public WatchPractice()
{
    if (!goldsrcops_practice_gate_v1()) { return FMRES_IGNORED; }
    if (boundary || borrowed || shortFreeze || get_cvar_num("mp_freezetime") != 5)
    {
        set_fail_state("Practice lost timer ownership");
    }
    if (!practiceObserved)
    {
        server_print("ADAPTIVE_GATE observed=1");
        practiceObserved = true;
    }
    return FMRES_IGNORED;
}

public SeeEnd(const WinStatus:status, const ScenarioEventEndRound:event, const Float:delay)
{
    if (!Scored(status, event)) { return HC_CONTINUE; }
    if (goldsrcops_practice_gate_v1())
    {
        if (boundary || shortFreeze) { set_fail_state("Practice verdict captured"); }
        server_print("ADAPTIVE_SKIP event=%d delay=%.4f", event, delay);
        return HC_CONTINUE;
    }
    if (verdictAt || !shortFreeze || !boundary || floatabs(delay - 0.8) > 0.001)
    {
        set_fail_state("Ordinary 1v1 did not resume");
    }
    verdictAt = get_gametime();
    server_print("ADAPTIVE_WIN event=%d", event);
    return HC_CONTINUE;
}

public SeeRestart()
{
    if (verdictAt)
    {
        restartedAt = get_gametime();
        if (floatabs(restartedAt - verdictAt - 0.8) > 0.09 || get_cvar_num("mp_freezetime") != 5)
        {
            set_fail_state("Incorrect ordinary restart");
        }
    }
    return HC_CONTINUE;
}

public SeeThaw()
{
    if (verdictAt)
    {
        if (!restartedAt || floatabs(get_gametime() - restartedAt - 2.0) > 0.09 || boundary || borrowed)
        {
            set_fail_state("Incorrect ordinary freeze");
        }
        server_print("ADAPTIVE_RESUME delay=%.3f freeze=%.3f", restartedAt - verdictAt, get_gametime() - restartedAt);
        verdictAt = restartedAt = 0.0;
    }
    return HC_CONTINUE;
}
