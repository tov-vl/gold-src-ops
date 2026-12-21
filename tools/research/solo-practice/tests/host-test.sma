#pragma semicolon 1
// Exercise the exact host and stock score path on an empty loopback server.
// Only this fixture supplies the empty scene and the missing lab cvars.
#include <practice-host>

new checks, failures, sceneLoads;

PracticeInitScene()
{
    register_cvar("gso_lab_readiness", "1");
    register_cvar("goldsrcops_maps_enabled", "1");
    register_cvar("yb_quota", "0");
    register_cvar("yb_join_team", "any");
    register_srvcmd("test_practice_host", "RunHostTests");
}

bool:PracticeLoadScene()
{
    sceneLoads++;
    return true;
}

PracticeSceneFrame(Float:now)
{
    #pragma unused now
}

bool:PracticeReady(id)
{
    #pragma unused id
    return false;
}

bool:PracticeOpenZone() { return false; }
PracticeCloseZone() {}
bool:PracticeSceneClean() { return true; }

PracticeSignal(kind, id)
{
    #pragma unused kind, id
}

Check(bool:ok, const why[])
{
    checks++;
    if (ok) { return; }
    failures++;
    server_print("ASSERTION_FAILED practice host %s", why);
}

// A broadcast death for a vacant victim slot still ends both streaks in the
// stock handler. It needs no artificial Steam identity or database writes.
EmitDeath()
{
    g_kill_streak[1] = 4;
    g_record_streak[1] = 2;
    g_hud_visible[1] = true;
    emessage_begin(MSG_BROADCAST, get_user_msgid("DeathMsg"));
    ewrite_byte(0);
    ewrite_byte(1);
    ewrite_byte(0);
    ewrite_string("world");
    emessage_end();
    Check(!g_hud_visible[1], "HUD cleanup skipped");
}

public RunHostTests()
{
    Check(PracticeHostAllowed() && practiceBound && practiceEnabled && sceneLoads == 1, "lab not ready");
    Check(g_process_storage_capable && get_playersnum() == 0 && !cycle && !get_cvar_num("yb_quota"), "unexpected admission");
    Check(task_exists(PRACTICE_ROSTER) && task_exists(HUD_TASK_ID), "missing initial tasks");
    Check(!practiceRequested && !get_pcvar_num(practiceSwitch) && PracticeMayScore(), "not off at startup");
    set_cvar_num("gso_lab_readiness", 0);
    Check(!PracticeHostAllowed(), "missing private admission");
    set_pcvar_string(practiceSwitch, "1");
    Check(!practiceRequested && !get_pcvar_num(practiceSwitch), "enabled outside private admission");
    set_cvar_num("gso_lab_readiness", 1);
    set_cvar_num("yb_quota", 1);
    Check(!PracticeProfileAvailable(), "admitted on top of a pre-existing quota");
    set_pcvar_string(practiceSwitch, "1");
    Check(!practiceRequested && !get_pcvar_num(practiceSwitch) && PracticeQuota() == 1, "foreign quota changed");
    set_cvar_num("yb_quota", 0);
    Check(PracticeHostAllowed() && PracticeProfileAvailable(), "fixture did not rearm");
    set_task(15.0, "ShowWelcome", WELCOME_TASK_BASE + 1);
    set_pcvar_string(practiceSwitch, "1");
    Check(practiceRequested && PracticeMayScore(), "explicit opt-in failed");
    set_pcvar_string(practiceSwitch, "1bad");
    Check(!practiceRequested && !get_pcvar_num(practiceSwitch), "invalid switch accepted");
    set_pcvar_string(practiceSwitch, "1");
    set_pcvar_string(practiceSwitch, "0");
    Check(!practiceRequested && !practiceClosed && practiceEnabled && PracticeMayScore()
        && task_exists(PRACTICE_ROSTER) && task_exists(HUD_TASK_ID) && task_exists(WELCOME_TASK_BASE + 1),
        "stop removed ordinary tasks");

    EmitDeath();
    Check(!g_kill_streak[1] && !g_record_streak[1] && !practiceSuppressed, "stock handler unavailable");
    practiceGate = true;
    EmitDeath();
    Check(g_kill_streak[1] == 4 && g_record_streak[1] == 2 && practiceSuppressed == 1, "scored during practice");
    practiceGate = false;
    EmitDeath();
    Check(!g_kill_streak[1] && !g_record_streak[1] && practiceSuppressed == 1, "stock handler did not resume");

    // Exercise the real GameDLL timer in a single callback on the empty map.
    new Float:now = get_gametime();
    new Float:original = PracticeDeadline();
    Check(!PracticeHasVerdict() && original <= now, "unexpected pending verdict");
    if (!PracticeHasVerdict() && original <= now)
    {
        PracticeSchedule(now);
        Check(PracticeOwnsRestart() && PracticeDeadline() == now + PRACTICE_RESTART, "timer not installed");
        PracticeSetDeadline(now + 2.0);
        PracticeReview(now);
        Check(!practiceDue && PracticeDeadline() == now + 2.0, "overwrote a replacement timer");
        PracticeSetDeadline(original);
        PracticeSchedule(now);
        Check(PracticeOwnsRestart(), "missing timer at shutdown");
    }
    PracticeShutdown();
    PracticeShutdown();
    Check(!practiceDue && !PracticeDeadline(), "owned restart survived shutdown");
    Check(practiceClosed && !practiceEnabled && !task_exists(PRACTICE_ROSTER) && !task_exists(HUD_TASK_ID)
        && !task_exists(WELCOME_TASK_BASE + 1), "map tasks survived");
    EmitDeath();
    Check(g_kill_streak[1] == 4 && g_record_streak[1] == 2 && practiceSuppressed == 2, "scored during intermission");
    server_print("PRACTICE_HOST_TEST=%s failures=%d checks=%d", failures ? "failed" : "passed", failures, checks);
}
