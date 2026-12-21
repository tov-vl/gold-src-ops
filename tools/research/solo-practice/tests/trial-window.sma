#pragma semicolon 1
// Test-only entry point on an empty loopback server. No synthetic connections.
// Model one consumed admission without creating an opponent or a new score.
#include <goldsrcops_weapon_selection.sma>

public plugin_cfg()
{
    register_srvcmd("test_practice_window", "WindowCheck");
}

public WindowCheck()
{
    new Float:now = get_gametime();
    if (!practiceRequested || cycle != 0 || !PracticeLoopback() || get_playersnum(1) || !PracticeMayScore()) { return; }
    if (practiceArmUntil - now < 59.0 || practiceArmUntil - now > 60.1) { return; }
    if (!PracticeWindowOpen(practiceArmUntil - 0.1) || PracticeWindowOpen(practiceArmUntil)) { return; }
    // The eligibility clock closes at the boundary, independently of the drill clock.
    cycle++;
    stage = PracticeTraining;
    if (!PracticeWindowOpen(practiceArmUntil + 1.0)) { return; }
    stage = PracticeRemovingBot;
    if (PracticeWindowOpen(now)) { return; }
    stage = PracticeOrdinary;
    if (PracticeWindowOpen(now)) { return; }
    PracticeRosterTick();
    if (practiceRequested || get_pcvar_num(practiceSwitch) || !PracticeMayScore() || stage != PracticeIdle) { return; }
    server_print("WINDOW_PROOF expiry=60 retained_active=1 reused_admission=0 quota=%d", PracticeQuota());
}
