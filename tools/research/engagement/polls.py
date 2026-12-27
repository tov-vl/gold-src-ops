"""Read the polling and event aggregates in one read-only database snapshot."""
import json
import subprocess as sp

from sources import container, require, window

FIELDS = (
    "sources", "polls", "minutes", "good", "uncertain", "active", "shared", "peak", "with_bots",
    "rounds", "rounds_occupied", "rounds_unknown", "rounds_nonbot",
)


def query(start, end):
    window(start, end)
    return f"""
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL statement_timeout = '12s';
SET LOCAL lock_timeout = '750ms';
SET LOCAL TIME ZONE 'UTC';
WITH ticks AS (
    SELECT "ServerId", date_trunc('minute', "CheckedAtUtc") AS m, "IsReachable" AS ok,
           CASE WHEN "IsReachable" AND "Players" BETWEEN 0 AND "MaxPlayers"
                          AND "Bots" BETWEEN 0 AND "Players" THEN "Players" - "Bots" END AS n,
           "Bots" AS bots
    FROM goldsrcops.poll_snapshots
    WHERE "CheckedAtUtc" >= to_timestamp({start}) AND "CheckedAtUtc" < to_timestamp({end})
), events AS (
    SELECT "ServerId", "Players" AS players, "Bots" AS bots
    FROM goldsrcops.game_event_inbox
    WHERE "OccurredAtUtc" >= to_timestamp({start}) AND "OccurredAtUtc" < to_timestamp({end})
      AND "Type" = 'RoundEnded'
), origins AS (
    SELECT "ServerId" FROM ticks UNION SELECT "ServerId" FROM events
), samples AS (
    SELECT (SELECT count(*) FROM origins) AS sources,
           count(*) AS polls, count(DISTINCT m) AS minutes, count(*) FILTER (WHERE ok) AS good,
           count(*) FILTER (WHERE ok AND n IS NULL) AS uncertain,
           count(*) FILTER (WHERE n > 0) AS active, count(*) FILTER (WHERE n >= 2) AS shared,
           max(n) AS peak, count(*) FILTER (WHERE n IS NOT NULL AND bots > 0) AS with_bots
    FROM ticks
), matches AS (
    SELECT count(*) AS rounds, count(*) FILTER (WHERE players > 0) AS rounds_occupied,
           count(*) FILTER (WHERE players IS NULL OR bots IS NULL OR bots NOT BETWEEN 0 AND players)
               AS rounds_unknown,
           count(*) FILTER (WHERE players > bots AND bots >= 0) AS rounds_nonbot
    FROM events
)
SELECT row_to_json(t) FROM (SELECT * FROM samples CROSS JOIN matches) AS t;
ROLLBACK;
"""


def collect(start, end):
    # SCRAM uses the existing secret only inside the container. No value crosses SSH.
    cid = container("postgres")
    statement = query(start, end)
    args = ["docker", "exec", "-i", cid, "/bin/sh", "-ec",
            'export PGPASSWORD="$(cat "$POSTGRES_PASSWORD_FILE")"; '
            'exec psql -X -qAt -w -v ON_ERROR_STOP=1 --host=/var/run/postgresql '
            '--username="$POSTGRES_USER" --dbname="$POSTGRES_DB"']
    output = sp.run(args, input=statement, text=True, capture_output=True, check=True, timeout=23).stdout
    require(len(output) < 1024 and cid == container("postgres"))
    result = json.loads(output)
    require(set(result) == set(FIELDS) and result["sources"] <= 1)
    return result
