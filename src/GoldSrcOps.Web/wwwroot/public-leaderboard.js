(() => {
    const page = document.querySelector(".leaderboard-page");
    const button = page?.querySelector("[data-leaderboard-refresh]");
    const status = page?.querySelector("#leaderboard-refresh-status");
    let panel = page?.querySelector("[data-leaderboard-panel]");
    if (!button || !status || !panel) return;

    const refreshInterval = 60_000;
    const requestTimeout = 8_000;
    const maximumBytes = 131_072;
    let observedAt = performance.now();
    let initialAge = Number(panel.dataset.ageSeconds);
    let lastRequest = -Infinity;
    let nextRefresh = observedAt + refreshInterval;
    let controller = null;
    let stopped = false;
    let tickId;

    function changeState(state) {
        panel.dataset.state = state;
        const label = panel.querySelector(".leaderboard-state");
        label.textContent = state === "stale" ? page.dataset.stale : page.dataset.unavailable;
        panel.querySelector("[data-leaderboard-notice]").hidden = state !== "stale";
    }

    function updateAge() {
        const age = initialAge + Math.max(0, performance.now() - observedAt) / 1000;
        const display = panel.querySelector("[data-leaderboard-age]");
        if (display) {
            const text = age < 5 ? page.dataset.recent : age < 60
                ? page.dataset.age.replace("{0}", Math.floor(age))
                : page.dataset.minutes.replace("{0}", Math.floor(age / 60));
            if (display.textContent !== text) display.textContent = text;
        }
        if (panel.dataset.state === "fresh" && age > 180) changeState("stale");
        if (age > 86_400 && panel.dataset.state !== "unavailable") {
            changeState("unavailable");
            panel.querySelector(".leaderboard-table")?.remove();
            panel.querySelector(".compact-key")?.remove();
            panel.querySelector(".leaderboard-updated")?.remove();
            panel.querySelector(".leaderboard-empty")?.remove();
            const notice = document.createElement("p");
            notice.className = "leaderboard-empty";
            notice.textContent = page.dataset.expiredLeaderboard;
            panel.append(notice);
        }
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

    const announcement = page.querySelector("[data-refresh-announcement]");
    let announcedState;
    function announceState(manual = false) {
        const state = JSON.stringify([panel.dataset.state]);
        if (announcement && (manual || (announcedState !== undefined && state !== announcedState))) {
            const description = panel.querySelector(".leaderboard-state").textContent.trim();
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
        status.classList.add("visually-hidden");
        status.textContent = page.dataset.refreshingLeaderboard;
        try {
            const response = await fetch(page.lang === "en" ? "/leaderboard?lang=en" : "/leaderboard", {
                method: "GET", credentials: "omit", cache: "no-store", redirect: "error", signal: active.signal
            });
            const html = await readPage(response);
            if (stopped || document.hidden || active.signal.aborted) return;
            const nextPage = new DOMParser().parseFromString(html, "text/html").querySelector(".leaderboard-page");
            if (nextPage?.lang !== page.lang) throw new Error();
            const next = nextPage.querySelector("[data-leaderboard-panel]");
            const age = Number(next?.dataset.ageSeconds);
            if (!next || !Number.isFinite(age) || age < 0 ||
                !["fresh", "stale", "unavailable"].includes(next.dataset.state) ||
                !next.querySelector(".leaderboard-state") || !next.querySelector("[data-leaderboard-notice]") ||
                next.querySelectorAll(".leaderboard-table tbody tr").length > 10 ||
                next.querySelector("script, iframe, object, embed, a, form, input, button, img, link, style, svg, math") ||
                [next, ...next.querySelectorAll("*")].some(element => [...element.attributes].some(
                    attribute => !/^(?:id|scope|class|datetime|title|hidden|role|aria-[a-z-]+|data-[a-z-]+|b-[a-z0-9]+)$/.test(attribute.name)))) throw new Error();
            panel.replaceWith(document.importNode(next, true));
            panel = page.querySelector("[data-leaderboard-panel]");
            observedAt = performance.now();
            initialAge = age;
            updateAge();
            status.textContent = panel.dataset.state === "fresh"
                ? page.dataset.leaderboardDone
                : page.dataset.leaderboardDoneStale;
        } catch {
            if (!stopped && !document.hidden && active.signal.reason !== "hidden") {
                if (panel.dataset.state === "fresh") changeState("stale");
                status.classList.remove("visually-hidden");
                status.textContent = page.dataset.leaderboardFailure;
                updateAge();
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
        updateAge();
        announceState();
        if (performance.now() >= nextRefresh) void refresh();
    }

    button.addEventListener("click", event => { event.preventDefault(); void refresh(true); });
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) {
            controller?.abort("hidden");
            status.classList.add("visually-hidden");
            status.textContent = page.dataset.refreshPaused;
        } else {
            status.textContent = page.dataset.refreshActive;
            tick();
        }
    });
    window.addEventListener("pagehide", () => { stopped = true; controller?.abort(); clearInterval(tickId); });
    window.addEventListener("pageshow", () => {
        if (!stopped) return;
        stopped = false;
        tickId = setInterval(tick, 1000);
        tick();
    });
    status.textContent = page.dataset.refreshActive;
    updateAge();
    announceState();
    tickId = setInterval(tick, 1000);
})();
