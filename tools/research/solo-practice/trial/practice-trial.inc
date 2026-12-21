// Opt-in trial build. A remembered cvar cannot authorize a new map.
#if defined GOLDSRCOPS_PRIVATE_PRACTICE
    #error Choose exactly one practice profile
#endif

new bool:practiceArming, bool:practiceQuotaBound;
new cvarhook:practiceQuotaHook, cvarhook:practiceModeHook;
new Float:practiceArmUntil;
new practiceArmCycle;
const Float:PRACTICE_ARM_SECONDS = 60.0;

PracticeInitTrial()
{
    register_srvcmd("goldsrcops_practice_arm", "PracticeArm");
    new quota = get_cvar_pointer("yb_quota");
    new mode = get_cvar_pointer("yb_quota_mode");
    if (quota && mode)
    {
        set_pcvar_string(mode, "normal");
        practiceModeHook = hook_cvar_change(mode, "PracticeModeChanged");
        set_pcvar_string(quota, "0");
        practiceQuotaHook = hook_cvar_change(quota, "PracticeQuotaChanged");
        practiceQuotaBound = true;
    }
}

// Match mode can override zero quota using a separate per-player multiplier.
public PracticeModeChanged(pcvar, const previous[], const value[])
{
    #pragma unused previous
    if (equal(value, "normal")) { return; }
    disable_cvar_hook(practiceModeHook);
    set_pcvar_string(pcvar, "normal");
    enable_cvar_hook(practiceModeHook);
    server_print("PRACTICE_MODE rejected=1");
}

public PracticeQuotaChanged(pcvar, const previous[], const value[])
{
    #pragma unused previous
    if (equal(value, "0")) { return; }
    if (equal(value, "1") && stage == PracticeTraining && practiceGate && practiceRequested
        && !practiceClosed && Member(soloActor)) { return; }
    disable_cvar_hook(practiceQuotaHook);
    set_pcvar_string(pcvar, "0");
    enable_cvar_hook(practiceQuotaHook);
    server_print("PRACTICE_QUOTA rejected=1");
}

bool:PracticeTrialHost()
{
    return is_dedicated_server() && MaxClients == 32 && (PracticeLoopback() || get_cvar_num("sv_lan") == 0);
}

bool:PracticeTrialPolicy()
{
    new prefix[32], mode[16];
    get_cvar_string("yb_name_prefix", prefix, charsmax(prefix));
    get_cvar_string("yb_quota_mode", mode, charsmax(mode));
    return PracticeTrialHost() && practiceQuotaBound
        && equal(prefix, "[BOT]") && equal(mode, "normal")
        && get_cvar_num("yb_join_after_player") == 1
        && cvar_exists("yb_enable_fake_steamids") && !get_cvar_num("yb_enable_fake_steamids")
        && cvar_exists("yb_enable_query_hook") && !get_cvar_num("yb_enable_query_hook")
        && cvar_exists("yb_show_latency") && !get_cvar_num("yb_show_latency")
        && !get_cvar_num("yb_show_avatars") && !get_cvar_num("yb_chat") && !get_cvar_num("yb_radio_mode");
}

bool:PracticeTrialFiles()
{
    return PracticeFile("addons/yapb/conf/yapb.cfg",
        "56864e87b7699d75d081006df486484afeee62c71f236dc3a18e8f2b405d78e1")
        && PracticeFile("addons/yapb/conf/lang/en_names.cfg",
            "df40b52b1279927acaf4e2255964a4baddbdc3c6ba1432c758f011041d8d7040")
        && PracticeFile("addons/yapb/conf/difficulty.cfg",
            "4ebcd4ba470afa81f78bc9e1a08bc8bf930b1579176993445c6b0a2db0394db0")
        && PracticeFile("addons/yapb/conf/weapon.cfg",
            "66067dbfcf17c1be8b61b35725dc6484feea70ca8621fbacefad83c2037b94d6")
        && PracticeFile("addons/yapb/conf/custom.cfg",
            "2ad71d2eb18e1bc146f0869599efe33c6f4c83f0931cc943647c8289598baa93")
        && PracticeFile("addons/yapb/bin/yapb.so",
            "624519512b30bde6ce1d2c9937ae39195fcbdb24458614af21e91ac862dda275");
}

bool:PracticeWindowOpen(Float:now)
{
    // One admission per console request. The drill keeps its own 24 s deadline.
    return stage == PracticeTraining || (cycle == practiceArmCycle && now < practiceArmUntil);
}

public PracticeArm()
{
    // One console action on an empty, already initialized map. No startup autoexec.
    if (read_argc() != 1 || !practiceEnabled || practiceClosed || practiceRequested || practiceGate
        || get_playersnum(1) || !get_cvar_num("goldsrcops_maps_enabled")
        || !PracticeHostAllowed() || !PracticeTrialFiles() || !PracticeAssets())
    {
        server_print("PRACTICE_ARM rejected=1");
        return PLUGIN_HANDLED;
    }
    practiceArmCycle = cycle;
    practiceArmUntil = get_gametime() + PRACTICE_ARM_SECONDS;
    practiceArming = true;
    set_pcvar_string(practiceSwitch, "1");
    practiceArming = false;
    server_print("PRACTICE_ARM rejected=%d", !practiceRequested);
    return PLUGIN_HANDLED;
}
