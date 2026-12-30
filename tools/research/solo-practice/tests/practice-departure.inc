// Private two-visit observer only. The host supplies the admitted slots, user
// IDs, motion and panel state. Register as a server command, never a client one.
new sentExit, receivedExit;

public ConfirmedExit()
{
    if (read_argc() != 1 || sentExit >= 2 || sentExit != receivedExit ||
        get_cvar_num("sv_lan") || get_playersnum(1) != 1 || goldsrcops_practice_gate_v1() ||
        get_cvar_num("yb_quota") || Walls() || !moved[1] || !normal || !play ||
        task_exists(19915) || task_exists(19916)) { return PLUGIN_HANDLED; }

    new id = sentExit ? extraSlot : actor;
    new uid = sentExit ? extraSerial : serial;
    if ((!sentExit && (!Owner() || extraSlot)) ||
        (sentExit && (Owner() || extraMode != 4 || extraSerial == serial)) ||
        id < 1 || id > MaxClients || uid <= 0 || !is_user_connected(id) ||
        !is_user_authorized(id) || is_user_bot(id) || is_user_hltv(id) ||
        !is_user_alive(id) || get_user_userid(id) != uid ||
        get_member(id, m_iTeam) != TEAM_CT) { return PLUGIN_HANDLED; }

    // Consume this request before handing it to the client. Never retry.
    sentExit++;
    server_print("B77_SENT visit=%d", sentExit);
    client_cmd(id, "g6_dr_leave");
    return PLUGIN_HANDLED;
}

public client_disconnected(id)
{
    PracticeClientLeft(id);
}

PracticeClientLeft(id)
{
    if ((id == actor && get_user_userid(id) == serial) ||
        (id == extraSlot && get_user_userid(id) == extraSerial))
    {
        receivedExit++;
        server_print("B63_DEPART");
    }
}
