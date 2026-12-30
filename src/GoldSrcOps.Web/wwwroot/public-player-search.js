(() => {
    const search = document.querySelector("#player-search");
    const form = search?.querySelector("form");
    const button = form?.querySelector('button[type="submit"]');
    const message = search?.querySelector("#player-search-message");
    const announcement = search?.querySelector("[data-search-announcement]");
    const toggle = search?.querySelector(".search-toggle");
    const body = search?.querySelector("#player-search-body");
    const input = form?.querySelector("#player-search-name");

    if (toggle && body && input && message) {
        const mobile = window.matchMedia("(max-width: 52rem)");
        let expanded = message.dataset.searchState !== "idle" || location.hash === "#player-search";

        function layout() {
            if (mobile.matches && body.contains(document.activeElement)) expanded = true;
            const moveFocus = !mobile.matches && document.activeElement === toggle;
            toggle.hidden = !mobile.matches;
            body.hidden = mobile.matches && !expanded;
            toggle.setAttribute("aria-expanded", String(!body.hidden));
            if (moveFocus) input.focus();
        }

        function open() {
            expanded = true;
            layout();
            input.focus();
        }

        function close() {
            toggle.focus();
            expanded = false;
            layout();
        }

        toggle.addEventListener("click", () => body.hidden ? open() : close());
        search.addEventListener("keydown", event => {
            if (event.key === "Escape" && mobile.matches && !body.hidden && !event.defaultPrevented) {
                event.preventDefault();
                close();
            }
        });
        mobile.addEventListener("change", layout);
        window.addEventListener("hashchange", () => {
            if (location.hash === "#player-search" && body.hidden) open();
        });
        layout();
    }

    const seconds = Number(search?.dataset.searchRetrySeconds);
    if (!form || !button || !message || !announcement || message.dataset.searchState !== "busy" ||
        !Number.isInteger(seconds) || seconds < 1 || seconds > 10 ||
        !search.dataset.searchBusy?.includes("{0}") || !search.dataset.searchReady) return;

    // A deadline catches up after throttled timers or a restored page.
    const deadline = Date.now() + seconds * 1000;
    let timer;
    let finished = false;
    message.setAttribute("role", "timer");
    message.setAttribute("aria-live", "off");

    function update() {
        const remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
        button.disabled = remaining > 0;
        const text = remaining > 0
            ? search.dataset.searchBusy.replace("{0}", remaining)
            : search.dataset.searchReady;
        if (message.textContent !== text) message.textContent = text;
        if (remaining === 0) {
            clearInterval(timer);
            if (!finished) announcement.textContent = text;
            finished = true;
        }
        return remaining;
    }

    function resume() {
        clearInterval(timer);
        if (update() > 0) timer = setInterval(update, 1000);
    }

    form.addEventListener("submit", event => {
        if (update() > 0) event.preventDefault();
    });
    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) update();
    });
    window.addEventListener("pagehide", () => clearInterval(timer));
    window.addEventListener("pageshow", resume);
    resume();
})();
