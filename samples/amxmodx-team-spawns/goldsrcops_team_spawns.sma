#pragma semicolon 1
#pragma tabsize 4

#include <amxmodx>
#include <fakemeta>
#include <reapi>
#include <xs>

#define TEAM_CAPACITY 24
#define MAX_ADDED 28

new const CLASSES[][] = { "info_player_start", "info_player_deathmatch" };
new Float:g_positions[2][TEAM_CAPACITY][3];
new Float:g_yaw[2][TEAM_CAPACITY];
new g_native[2][TEAM_CAPACITY];
new Float:g_expected_yaw[2][TEAM_CAPACITY];
new g_count[2], g_original, g_target;
new g_created[MAX_ADDED], g_created_count;

#include "team_spawn_points.inc"

public plugin_init()
{
    register_plugin("GoldSrcOps Team Spawns", "0.1.1", "GoldSrcOps");

    new map[32], expected[65], actual[65], path[80];
    get_mapname(map, charsmax(map));
    if (MaxClients != 32 || !is_dedicated_server() || !Profile(map, expected, charsmax(expected)))
    {
        server_print("TEAM_SPAWNS skipped");
        return;
    }

    formatex(path, charsmax(path), "maps/%s.bsp", map);
    if (!file_exists(path) || !hash_file(path, Hash_Sha256, actual, charsmax(actual)) || !equali(expected, actual))
    {
        set_fail_state("Team spawns: unexpected BSP");
        return;
    }
    if (!ReadOriginals() || !Plan(map) || !CheckLayout())
    {
        set_fail_state("Team spawns: unexpected layout");
        return;
    }
    if (!Install())
    {
        for (new i = g_created_count - 1; i >= 0; i--)
        {
            if (pev_valid(g_created[i])) { rg_remove_entity(g_created[i]); }
        }
        set_fail_state("Team spawns: registration failed");
        return;
    }
    server_print("TEAM_SPAWNS map=%s original=%d per_team=%d added=%d", map, g_original, g_target, g_created_count);
}

bool:ReadOriginals()
{
    for (new side = 0; side < 2; side++)
    {
        new entity;
        while ((entity = engfunc(EngFunc_FindEntityByString, entity, "classname", CLASSES[side])) > 0)
        {
            if (g_count[side] >= g_original) { return false; }
            new slot = g_count[side]++;
            g_native[side][slot] = entity;
            g_yaw[side][slot] = -1.0;
            pev(entity, pev_origin, g_positions[side][slot]);
        }
        if (g_count[side] != g_original) { return false; }
    }
    return true;
}

// A one-based BSP slot is only valid for the reviewed coordinates and original yaw.
bool:Turn(side, number, x, y, z, before, after)
{
    new slot = number - 1;
    if (side < 0 || side > 1 || slot < 0 || slot >= g_original || after < 0 || after >= 360
        || g_yaw[side][slot] >= 0.0 || g_positions[side][slot][0] != float(x)
        || g_positions[side][slot][1] != float(y) || g_positions[side][slot][2] != float(z))
    {
        return false;
    }
    g_expected_yaw[side][slot] = float(before);
    g_yaw[side][slot] = float(after);
    return true;
}

bool:Point(side, x, y, z, yaw)
{
    if (side < 0 || side > 1 || g_count[side] >= g_target) { return false; }
    new slot = g_count[side]++;
    g_positions[side][slot][0] = float(x);
    g_positions[side][slot][1] = float(y);
    g_positions[side][slot][2] = float(z);
    g_yaw[side][slot] = float(yaw);
    return true;
}

bool:CheckLayout()
{
    if (g_count[0] != g_target || g_count[1] != g_target) { return false; }
    new tr = create_tr2();
    new bool:valid = true;
    for (new side = 0; side < 2 && valid; side++)
    {
        for (new i = g_original; i < g_target && valid; i++)
        {
            valid = ClearFloor(g_positions[side][i], tr);
            for (new j = 0; j < i && valid; j++)
            {
                new Float:dx = g_positions[side][i][0] - g_positions[side][j][0];
                new Float:dy = g_positions[side][i][1] - g_positions[side][j][1];
                valid = dx * dx + dy * dy >= 88.0 * 88.0;
            }
        }
    }
    free_tr2(tr);
    return valid;
}

bool:ClearFloor(const Float:origin[3], tr)
{
    new Float:below[3], Float:normal[3], Float:fraction;
    below = origin;
    below[2] -= 8.0;
    engfunc(EngFunc_TraceHull, origin, below, IGNORE_MONSTERS, HULL_HUMAN, 0, tr);
    get_tr2(tr, TR_flFraction, fraction);
    get_tr2(tr, TR_vecPlaneNormal, normal);
    return !get_tr2(tr, TR_StartSolid) && !get_tr2(tr, TR_AllSolid)
        && fraction < 1.0 && normal[2] >= 0.995 && get_tr2(tr, TR_pHit) <= 0;
}

bool:Install()
{
    for (new side = 0; side < 2; side++)
    {
        for (new i = g_original; i < g_target; i++)
        {
            // GameDLL resolves these built-in classes through its entity index.
            new entity = rg_create_entity(CLASSES[side], true);
            if (entity <= 0 || !pev_valid(entity)) { return false; }
            g_created[g_created_count++] = entity;
            new Float:angles[3];
            angles[1] = g_yaw[side][i];
            set_pev(entity, pev_angles, angles);
            engfunc(EngFunc_SetOrigin, entity, g_positions[side][i]);
            if (dllfunc(DLLFunc_Spawn, entity) < 0 || !pev_valid(entity)) { return false; }
        }
        new entity, indexed;
        while ((entity = rg_find_ent_by_class(entity, CLASSES[side], true)) > 0)
        {
            if (++indexed > g_target) { return false; }
        }
        if (indexed != g_target) { return false; }
    }

    // Validate both teams before changing any existing entity, including on maps
    // where no additional points were needed. Keep pitch, roll and origin intact.
    for (new side = 0; side < 2; side++)
    {
        for (new i = 0; i < g_original; i++)
        {
            if (g_yaw[side][i] < 0.0) { continue; }
            new entity = g_native[side][i], Float:angles[3], Float:origin[3];
            if (!pev_valid(entity)) { return false; }
            pev(entity, pev_angles, angles);
            pev(entity, pev_origin, origin);
            if (angles[1] != g_expected_yaw[side][i] || !xs_vec_equal(origin, g_positions[side][i])) { return false; }
        }
    }
    for (new side = 0; side < 2; side++)
    {
        for (new i = 0; i < g_original; i++)
        {
            if (g_yaw[side][i] < 0.0) { continue; }
            new Float:angles[3];
            pev(g_native[side][i], pev_angles, angles);
            angles[1] = g_yaw[side][i];
            set_pev(g_native[side][i], pev_angles, angles);
        }
    }
    return true;
}
