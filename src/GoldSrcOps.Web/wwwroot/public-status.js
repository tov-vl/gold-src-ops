(() => {
    const page = document.querySelector(".play-page, .status-page");
    const card = page?.querySelector(".join-panel");
    const button = card?.querySelector(".join-panel__refresh");
    const status = card?.querySelector("[data-refresh-feedback]");
    let panel = card?.querySelector("[data-play-status]");
    if (!button || !status || !panel) return;

    const home = page.classList.contains("status-page");
    const playPath = page.lang === "en" ? "/play?lang=en" : "/play";
    const url = home ? `/?range=${page.dataset.window === "7d" ? "7d" : "24h"}${page.lang === "en" ? "&lang=en" : ""}` : playPath;
    const title = home ? "#public-server-title" : "#join-title";
    const objective = page.querySelector("[data-map-objective]");
    const help = page.querySelector("[data-console-help]");
    let fleet = page.querySelector("[data-status-fleet]");
    let history = page.querySelector("[data-status-history]");
    if (home && (!fleet || !history)) return;

    const refreshInterval = 60_000;
    const requestTimeout = 8_000;
    const maximumBytes = 131_072;
    let observedAt = performance.now();
    let serverObservedAt = observedAt;
    let lastRequest = -Infinity;
    let nextRefresh = observedAt + refreshInterval;
    let controller = null;
    let stopped = false;
    let tickId;

    const game = home ? null : page.querySelector("[data-next-game]");
    const gameNotice = page.querySelector("[data-game-announcement]");
    const gameLink = page.querySelector("[data-game-link]");
    const gameSummary = gameLink?.querySelector("[data-game-summary]");
    let schedule;

    function announceGame(text) {
        if (gameNotice && gameNotice.textContent !== text) gameNotice.textContent = text;
    }

    function clearGame() {
        if (!game) return;
        if (schedule) announceGame(stopped || document.hidden ? "" : gameNotice?.dataset.removed || "");
        schedule = null;
        if (gameLink === document.activeElement || game.contains(document.activeElement)) {
            button.focus({ preventScroll: stopped || document.hidden });
        }
        if (gameLink) gameLink.hidden = true;
        if (gameSummary) gameSummary.textContent = "";
        game.hidden = true;
        delete game.dataset.nextStartMs;
        delete game.dataset.serverNowMs;
        game.querySelector("time")?.removeAttribute("datetime");
        for (const field of game.querySelectorAll("[data-game-title], [data-game-range], [data-game-date], [data-game-message]")) {
            if (field.textContent) field.textContent = "";
        }
    }

    function updateGame() {
        if (!schedule) return;
        const { start, reference, received } = schedule;
        const elapsed = performance.now() - received;
        const now = reference + elapsed;
        if (document.hidden || elapsed < 0 || elapsed >= 70_000 || now >= start + 30 * 60_000) {
            clearGame();
            return;
        }
        const active = now >= start;
        const free = Number(panel.dataset.freeSlots);
        const available = panel.dataset.state === "online" && ["empty", "partial"].includes(panel.dataset.occupancy) &&
            Number.isInteger(free) && free >= 2 && free <= 255;
        const title = active ? game.dataset.active : game.dataset.upcoming;
        const message = !available ? game.dataset.caution : active ? game.dataset.meeting : game.dataset.invitation;
        if (game.hidden || schedule.changed || schedule.title.textContent !== title || schedule.message.textContent !== message) {
            announceGame(`${title}. ${schedule.when}. ${message}`);
            schedule.changed = false;
        }
        if (schedule.title.textContent !== title) schedule.title.textContent = title;
        if (schedule.message.textContent !== message) schedule.message.textContent = message;
        game.hidden = false;
        if (gameSummary) {
            const label = active ? schedule.activeLabel : schedule.upcomingLabel;
            if (gameSummary.textContent !== label) gameSummary.textContent = label;
            gameLink.hidden = false;
        }
    }

    function readGame(root, received) {
        if (!game) return;
        try {
            readSchedule(root, received);
        } catch {
            // A formatting error in the optional time cannot invalidate the connection details.
            clearGame();
        }
    }

    function readSchedule(root, received) {
        // Only accept numeric times. Keep all copy and markup in the original localized page.
        const sources = root.querySelectorAll("[data-next-game]");
        if (sources.length !== 1 || panel.dataset.failed === "true" || panel.dataset.state === "unavailable") return clearGame();
        const { nextStartMs, serverNowMs } = sources[0].dataset;
        if (!/^\d{13}$/.test(nextStartMs) || !/^\d{13}$/.test(serverNowMs)) return clearGame();
        const start = Number(nextStartMs);
        const reference = Number(serverNowMs);
        if (start % 60_000 || start - reference > 7 * 86400_000 || reference - start >= 30 * 60_000) return clearGame();
        const title = game.querySelector("[data-game-title]");
        const message = game.querySelector("[data-game-message]");
        const range = game.querySelector("[data-game-range]");
        const day = game.querySelector("[data-game-date]");
        if (!title || !message || !range || !day) return clearGame();

        const moscow = new Date(start + 3 * 3600_000);
        const end = new Date(moscow.getTime() + 30 * 60_000);
        const clock = value => value.toISOString().slice(11, 16);
        const date = (value, compact = false) => {
            const parts = new Intl.DateTimeFormat(page.lang === "en" ? "en-GB" : "ru-RU",
                { timeZone: "UTC", day: "numeric", month: compact ? "short" : "long", year: compact ? undefined : "numeric" }).formatToParts(value);
            return parts.filter(part => ["day", "month", "year"].includes(part.type)).map(part => part.value).join(" ");
        };
        const days = moscow.getUTCDate() === end.getUTCDate() ? date(moscow) : `${date(moscow)} - ${date(end)}`;
        const hours = `${clock(moscow)} - ${clock(end)}`;
        const upcomingLabel = gameLink?.dataset.upcoming.replace("{0}", date(moscow, true)).replace("{1}", clock(moscow));
        const activeLabel = gameLink?.dataset.active.replace("{0}", clock(end));
        if (day.textContent !== days) day.textContent = days;
        if (range.textContent !== hours) range.textContent = hours;
        const changed = game.dataset.nextStartMs !== nextStartMs;
        if (changed) range.dateTime = new Date(start).toISOString();
        game.dataset.nextStartMs = nextStartMs;
        game.dataset.serverNowMs = serverNowMs;
        schedule = {
            start, reference, received, title, message, changed, upcomingLabel, activeLabel,
            when: `${days}, ${range.parentElement.textContent.trim()}`
        };
        updateGame();
    }

    function suspendGame() {
        if (!schedule) return;
        clearGame();
        nextRefresh = performance.now();
    }

    function setSteamHint(connection, visible) {
        for (const hint of connection.querySelectorAll("[data-steam-hint]")) hint.hidden = !visible;
        const label = connection.querySelector(".join-panel__command-label");
        if (label) label.hidden = visible;
    }

    function prepareConnection(connection) {
        if (!connection) return;
        connection.querySelector("a[data-play-steam]")?.addEventListener("click", event => {
            if (!event.isTrusted || event.defaultPrevented || event.button !== 0 ||
                event.ctrlKey || event.shiftKey || event.altKey || event.metaKey) return;
            // The browser can confirm an attempt, but cannot tell us whether the game opened.
            const actions = connection.querySelector(".play-share:not([hidden]) .play-share__actions");
            const keepActions = actions && actions.getBoundingClientRect().bottom <= window.innerHeight;
            setSteamHint(connection, true);
            const nearest = { block: "nearest", inline: "nearest" };
            if (keepActions) actions.scrollIntoView(nearest);
            connection.querySelector(".steam-launch")?.scrollIntoView(nearest);
        });
        connection.querySelector("[data-copy-connect]").hidden = false;
        const share = connection.querySelector(".play-share");
        if (!share) return;
        share.querySelector("[data-share-url]").hidden = true;
        share.querySelector("[data-copy-invite]").hidden = false;
        const native = share.querySelector("[data-share-invite]");
        if (!native || typeof navigator.share !== "function") return;
        const url = share.querySelector("[data-share-url]").href;
        try {
            if (typeof navigator.canShare === "function" && !navigator.canShare({ url })) return;
        } catch {
            return;
        }
        native.hidden = false;
        native.addEventListener("click", async () => {
            if (share.hidden || native.disabled) return;
            const feedback = share.querySelector("#play-share-status");
            feedback.textContent = "";
            native.disabled = true;
            try {
                await navigator.share({ url });
            } catch (error) {
                if (error?.name !== "AbortError" && !share.hidden && !feedback.textContent) {
                    feedback.textContent = native.dataset.shareFailure;
                }
            } finally {
                native.disabled = false;
            }
        });
    }

    function updateShare() {
        const share = card.querySelector(".play-share");
        if (!share) return;
        const enabled = panel.dataset.state === "online" &&
            ["empty", "partial"].includes(panel.dataset.occupancy);
        if (!enabled) {
            if (share.contains(document.activeElement)) button.focus({ preventScroll: true });
            share.querySelector("#play-share-status").textContent = "";
            share.querySelector("[data-share-url]").hidden = true;
        }
        share.hidden = !enabled;
    }

    function markUnconfirmed(message) {
        if (panel.dataset.state === "unavailable") return;
        panel.dataset.state = "unknown";
        panel.dataset.occupancy = "unknown";
        delete panel.dataset.bots;
        delete panel.dataset.freeSlots;
        panel.querySelector(".join-panel__full")?.remove();
        panel.querySelector("[data-population]")?.remove();
        updateShare();
        card.className = "join-panel join-panel--unknown";
        const label = panel.querySelector(".join-panel__state");
        label.replaceChildren(label.querySelector("span"), page.dataset.unknown);
        panel.querySelectorAll(".join-panel__facts dd").forEach((fact, i) => {
            fact.textContent = i === 0 ? page.dataset.noFreshData : "-";
        });
        const warning = panel.querySelector("[data-play-warning]");
        warning.hidden = false;
        warning.textContent = message;
        card.querySelector(".join-panel__steam").textContent = page.dataset.tryJoin;
        if (objective) objective.textContent = page.dataset.allMaps;
    }

    function unconfirmFleet() {
        if (!fleet || fleet.dataset.state === "unavailable") return;
        fleet.dataset.state = "unknown";
        fleet.dataset.stale = "true";
        const summary = fleet.querySelector(".status-summary");
        summary.className = "status-summary status-summary--unknown";
        summary.querySelector("h2").textContent = page.dataset.unconfirmed;
        fleet.querySelector("[data-status-warning]").hidden = false;
    }

    function updateAge(element, base) {
        if (!element || element.dataset.ageSeconds === "") return;
        const age = Number(element.dataset.ageSeconds) + Math.max(0, performance.now() - base) / 1000;
        const display = element.querySelector("[data-status-age]");
        if (display) {
            const text = age < 5 ? page.dataset.recent : age < 60
                ? page.dataset.age.replace("{0}", Math.floor(age))
                : page.dataset.minutes.replace("{0}", Math.floor(age / 60));
            if (display.textContent !== text) display.textContent = text;
        }
        if (age <= 180) return;
        if (element === fleet && fleet.dataset.stale !== "true") unconfirmFleet();
        if (element === panel && ["online", "offline"].includes(panel.dataset.state)) markUnconfirmed(page.dataset.expiredCheck);
    }

    function updateAges() {
        updateAge(panel, serverObservedAt);
        updateAge(fleet, observedAt);
    }

    async function readPage(response) {
        if (!response.ok || !response.headers.get("content-type")?.includes("text/html")) throw new Error();
        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8", { fatal: true });
        let bytes = 0;
        let html = "";
        try {
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;
                bytes += value.byteLength;
                if (bytes > maximumBytes) throw new Error();
                html += decoder.decode(value, { stream: true });
            }
            return html + decoder.decode();
        } finally {
            await reader.cancel().catch(() => {});
            reader.releaseLock();
        }
    }

    const allowedTags = new Set(["DIV", "SECTION", "P", "SPAN", "STRONG", "H2", "H3", "TIME", "DL", "DT", "DD",
        "CODE", "BUTTON", "A", "I", "DETAILS", "SUMMARY", "OL", "LI"]);
    function validateFragment(fragment, hasControls = false) {
        if (!fragment || (!hasControls && fragment.querySelector("a, button"))) throw new Error();
        for (const element of [fragment, ...fragment.querySelectorAll("*")]) {
            if (!allowedTags.has(element.tagName)) throw new Error();
            for (const attribute of element.attributes) {
                if (!/^(class|id|role|style|hidden|datetime|title|type|href|tabindex|aria-[a-z-]+|data-[a-z-]+|b-[a-z0-9]+)$/.test(attribute.name)) throw new Error();
                if (attribute.name === "href" && element.tagName !== "A") throw new Error();
                if (attribute.name === "style" && !/^(height: \d+(\.\d+)?%;|--history-columns: \d+)$/.test(attribute.value)) throw new Error();
            }
        }
    }

    function validateAge(fragment) {
        const age = fragment.dataset.ageSeconds === "" ? null : Number(fragment.dataset.ageSeconds);
        if ((age !== null && (!Number.isFinite(age) || age < 0)) ||
            (["online", "offline", "operational", "degraded"].includes(fragment.dataset.state) &&
                (age === null || !fragment.querySelector("[data-status-age]")))) throw new Error();
    }

    function validateConnection(connection) {
        validateFragment(connection, true);
        const command = connection.querySelector(".join-panel__command")?.textContent;
        const steam = connection.querySelector(".join-panel__steam");
        const guide = connection.querySelector(home ? ".intro__play" : "[data-share-url]");
        if (!command?.startsWith("connect ") || command.length > 300 ||
            connection.querySelector("[data-copy-connect]")?.dataset.copyConnect !== command ||
            !connection.querySelector(".join-panel__copy-status") ||
            guide?.getAttribute("href") !== playPath ||
            steam?.getAttribute("href") !== "steam://" + command.replace("connect ", "connect/") ||
            connection.querySelectorAll("a").length !== 2 ||
            connection.querySelectorAll("button").length !== (home ? 1 : 3) ||
            (!home && (!connection.querySelector(".play-share [data-copy-invite]") ||
                !connection.querySelector(".play-share #play-share-status")))) throw new Error();
    }

    function validate(nextPage) {
        if (nextPage?.lang !== page.lang) throw new Error();
        const nextCard = nextPage.querySelector(".join-panel");
        const next = nextCard?.querySelector("[data-play-status]");
        const connection = nextCard?.querySelector("[data-play-connection]");
        const name = nextCard?.querySelector(title)?.textContent;
        validateFragment(nextCard, true);
        validateFragment(next);
        validateAge(next);
        if (!name || !["online", "offline", "unknown", "unavailable"].includes(next.dataset.state) ||
            !["true", "false"].includes(next.dataset.failed) ||
            !["empty", "partial", "full", "unknown"].includes(next.dataset.occupancy)) throw new Error();
        if (next.dataset.state === "unavailable") {
            if (connection || !next.querySelector(".join-panel__notice")) throw new Error();
        } else {
            if (!next.querySelector(".join-panel__state span") || !next.querySelector("[data-play-warning]") ||
                next.querySelectorAll(".join-panel__facts dd").length !== 3) throw new Error();
            validateConnection(connection);
        }

        const summary = nextPage.querySelector("[data-status-fleet]");
        const chart = nextPage.querySelector("[data-status-history]");
        if (home) {
            validateFragment(summary);
            validateFragment(chart);
            validateAge(summary);
            if (nextPage.dataset.window !== page.dataset.window ||
                !["operational", "degraded", "unknown", "unavailable"].includes(summary.dataset.state) ||
                !summary.querySelector(".status-summary h2") ||
                (summary.dataset.state !== "unavailable" && (!summary.querySelector("[data-status-warning]") ||
                    !summary.querySelector("[data-status-age]") || summary.querySelectorAll(".metric").length !== 4)) ||
                !["true", "false"].includes(chart.dataset.available) ||
                (chart.dataset.available === "true" ? chart.querySelectorAll(".history-bar").length !==
                    (page.dataset.window === "7d" ? 28 : 24) : !chart.querySelector(".history-unavailable"))) throw new Error();
        }

        const mapObjective = nextPage.querySelector("[data-map-objective]")?.textContent;
        if (objective && !mapObjective) throw new Error();
        return { next, connection, name, summary, chart, mapObjective };
    }

    function updateConnection(next) {
        const current = card.querySelector("[data-play-connection]");
        if (current && next) {
            const steam = current.querySelector(".join-panel__steam");
            const newSteam = next.querySelector(".join-panel__steam");
            steam.setAttribute("href", newSteam.getAttribute("href"));
            steam.textContent = newSteam.textContent;
            const invite = current.querySelector("#invite-title");
            const heading = next.querySelector("#invite-title")?.textContent;
            if (invite && heading && invite.textContent !== heading) invite.textContent = heading;
            const command = next.querySelector(".join-panel__command").textContent;
            current.querySelector(".join-panel__command").textContent = command;
            const copy = current.querySelector("[data-copy-connect]");
            if (copy.dataset.copyConnect !== command) {
                current.querySelector(".join-panel__copy-status").textContent = "";
                setSteamHint(current, false);
            }
            copy.dataset.copyConnect = command;
        } else if (current) {
            if (current.contains(document.activeElement)) button.focus({ preventScroll: true });
            current.remove();
        } else if (next) {
            const restored = document.importNode(next, true);
            card.querySelector(".join-panel__help").before(restored);
            prepareConnection(restored);
        }
    }

    function apply({ next, connection, name, summary, chart, mapObjective }) {
        const { scrollX, scrollY } = window;
        let focus = document.activeElement;
        if (next.dataset.failed === "true") {
            markUnconfirmed(page.dataset.statusFailureWarning);
        } else {
            updateConnection(connection);
            card.querySelector(title).textContent = name;
            card.className = "join-panel join-panel--" + next.dataset.state;
            panel.replaceWith(document.importNode(next, true));
            panel = card.querySelector("[data-play-status]");
            serverObservedAt = lastRequest;
            if (home) card.querySelector(".join-panel__help").hidden = !!connection;
            if (help) help.hidden = !connection;
            if (objective) objective.textContent = mapObjective;
            updateShare();
        }
        if (home) {
            const buckets = history.querySelector(".history-buckets");
            const focusedBuckets = buckets?.contains(focus);
            fleet.replaceWith(document.importNode(summary, true));
            history.replaceWith(document.importNode(chart, true));
            fleet = page.querySelector("[data-status-fleet]");
            history = page.querySelector("[data-status-history]");
            const updated = history.querySelector(".history-buckets");
            if (updated && buckets?.open) updated.open = true;
            if (focusedBuckets) focus = updated?.querySelector("summary") ?? button;
            observedAt = lastRequest;
        }
        updateAges();
        if (focus !== document.body && document.activeElement !== focus) {
            (focus.isConnected && !focus.closest("[hidden]") ? focus : button).focus({ preventScroll: true });
        }
        window.scrollTo(scrollX, scrollY);
        const failed = next.dataset.failed === "true" ||
            (home && (fleet.dataset.state === "unavailable" || history.dataset.available === "false"));
        setFeedback(failed ? page.dataset.statusFailure : page.dataset.statusDone, failed);
    }

    function setFeedback(message, visible = false) {
        status.textContent = message;
        status.classList.toggle("visually-hidden", !visible);
    }

    const announcement = page.querySelector("[data-refresh-announcement]");
    let announcedState;
    function announceState(manual = false) {
        const state = JSON.stringify([panel.dataset.state, panel.dataset.occupancy, fleet?.dataset.state, history?.dataset.available]);
        if (announcement && (manual || (announcedState !== undefined && state !== announcedState))) {
            const description = [panel.querySelector(".join-panel__state, .join-panel__notice"), panel.querySelector(".join-panel__full"),
                fleet?.querySelector("h2"), history?.querySelector(".history-unavailable")]
                .map(item => item?.textContent.trim()).filter(Boolean).join(". ");
            announcement.textContent = manual ? `${status.textContent} ${description}` : description;
        }
        announcedState = state;
    }

    async function refresh(manual = false) {
        if (stopped || document.hidden || controller || performance.now() - lastRequest < 5_000) return;
        if (manual && announcement) announcement.textContent = "";
        lastRequest = performance.now();
        nextRefresh = lastRequest + refreshInterval;
        const active = new AbortController();
        controller = active;
        const timeout = setTimeout(() => active.abort(), requestTimeout);
        button.setAttribute("aria-disabled", "true");
        panel.setAttribute("aria-busy", "true");
        setFeedback(page.dataset.refreshingStatus);
        try {
            const response = await fetch(url, {
                method: "GET", credentials: "omit", cache: "no-store", redirect: "error", signal: active.signal
            });
            const html = await readPage(response);
            if (stopped || document.hidden || active.signal.aborted) return;
            const nextPage = new DOMParser().parseFromString(html, "text/html").querySelector(home ? ".status-page" : ".play-page");
            const validated = validate(nextPage);
            apply(validated);
            if (validated.next.dataset.failed === "true") clearGame();
            else readGame(nextPage, lastRequest);
        } catch {
            if (!stopped && !document.hidden && active.signal.reason !== "hidden") {
                markUnconfirmed(page.dataset.statusFailureWarning);
                unconfirmFleet();
                clearGame();
                setFeedback(page.dataset.statusFailure, true);
                updateAges();
            }
        } finally {
            if (!stopped && !document.hidden && active.signal.reason !== "hidden") announceState(manual);
            clearTimeout(timeout);
            if (controller === active) controller = null;
            button.removeAttribute("aria-disabled");
            panel.removeAttribute("aria-busy");
        }
    }

    function tick() {
        if (stopped || document.hidden) return;
        updateAges();
        updateGame();
        announceState();
        if (performance.now() >= nextRefresh) void refresh();
    }

    button.addEventListener("click", event => { event.preventDefault(); void refresh(true); });
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
            controller?.abort("hidden");
            suspendGame();
            setFeedback(page.dataset.refreshPaused);
        } else {
            setFeedback(page.dataset.refreshActive);
            tick();
        }
    });
    window.addEventListener("pagehide", () => { stopped = true; controller?.abort("hidden"); suspendGame(); clearInterval(tickId); });
    window.addEventListener("pageshow", () => {
        if (!stopped) return;
        stopped = false;
        tickId = setInterval(tick, 1000);
        tick();
    });
    setFeedback(page.dataset.refreshActive);
    prepareConnection(card.querySelector("[data-play-connection]"));
    updateShare();
    updateAges();
    readGame(page, 0);
    announceState();
    tickId = setInterval(tick, 1000);
})();
