#!/usr/bin/env bash
# Sourced by visits-runtime.sh. The receiving process shares only loopback.
off='VISITS_PILOT active=0 waiting=0 consumed=0'
done_state='VISITS_PILOT active=0 waiting=0 consumed=1'
refusals=1
send goldsrcops_rounds_status goldsrcops_visits_status
wait_for 'ADAPTIVE_STATUS version=0.1.0 slots=32 lan=0 practice=0 bomb=1' 5
wait_for "$off" 5
case $mode in
    pilot-idle|pilot-reference)
        send test_visit_driver
        wait_for DRIVER_READY 6
        if [[ $mode == pilot-reference ]]; then sleep 893; fi
        send test_visit_equip
        wait_for DRIVER_BEFORE 5
        if [[ $mode == pilot-reference ]]; then sleep 6; fi
        send test_visit_after
        wait_for DRIVER_AFTER 5
        send goldsrcops_visits_end goldsrcops_visits_status 'echo PILOT_IDLE'
        wait_for PILOT_IDLE 5
        [[ $(grep -Fc "$off" "$log") == 2 ]]
        return
        ;;
    pilot-refuse)
        send 'goldsrcops_visits_pilot extra' 'sv_lan 1' goldsrcops_visits_pilot 'sv_lan 0'
        send test_visit_driver goldsrcops_visits_pilot
        wait_for DRIVER_READY 5
        [[ $(grep -c '^VISITS_REFUSED' "$log") == 3 ]]
        refusals=4
        send goldsrcops_visits_cancel
        ;;
    pilot-absent|pilot-grant|pilot-silent|pilot-wait-stop|pilot-wait-slot)
        send goldsrcops_visits_pilot
        if [[ $mode == pilot-wait-stop ]]; then send goldsrcops_visits_end; fi
        if [[ $mode == pilot-wait-slot ]]; then send test_visit_driver; fi
        wait_for VISITS_DISCARDED 6
        if [[ $mode != pilot-wait-slot ]]; then send test_visit_driver; fi
        wait_for DRIVER_READY 5
        ;;
    *)
        send goldsrcops_visits_pilot
        wait_for VISITS_STARTED 6
        send test_visit_driver
        wait_for DRIVER_READY 6
        if [[ $mode == pilot-pair ]]; then
            send test_visit_opponent
            wait_for DRIVER_OPPONENT 18
        fi
        # Compare the same player immediately around expiry, after round rewards.
        if [[ $mode == pilot-expiry ]]; then
            sleep 893
            send goldsrcops_visits_status
            wait_for 'VISITS_PILOT active=1 waiting=0 consumed=1' 4
        fi
        if [[ $mode != pilot-stock && $mode != pilot-map ]]; then
            send test_visit_equip
            wait_for DRIVER_BEFORE 5
        fi
        case $mode in
            pilot-map)
                send test_visit_map
                wait_for VISITS_SENT 8
                send goldsrcops_visits_status 'echo PILOT_SECOND'
                wait_for PILOT_SECOND 8
                [[ $(grep -Fc "$off" "$log") == 2 ]]
                return
                ;;
            pilot-cancel) send goldsrcops_visits_cancel ;;
            pilot-gap) send test_visit_gap ;;
            pilot-owner) send test_visit_owner ;;
            pilot-profile) send 'sv_lan 1' ;;
            pilot-loss) wait_for VISITS_DISCARDED 10 ;;
            pilot-expiry) wait_for VISITS_SENT 12 ;;
            *) send goldsrcops_visits_end ;;
        esac
        case $mode in
            pilot-cancel|pilot-gap|pilot-loss|pilot-profile|pilot-owner) wait_for VISITS_DISCARDED 5 ;;
            *) wait_for VISITS_SENT 5 ;;
        esac
        if [[ $mode == pilot-profile ]]; then send 'sv_lan 0'; fi
        if [[ $mode != pilot-stock ]]; then
            send test_visit_after
            wait_for DRIVER_AFTER 5
            send test_visit_cleared
            wait_for DRIVER_CLEARED 5
        fi
        ;;
esac
send goldsrcops_visits_end goldsrcops_visits_cancel goldsrcops_visits_pilot goldsrcops_visits_status
wait_for "$done_state" 5
[[ $(grep -c '^VISITS_REFUSED' "$log") == "$refusals" ]]
