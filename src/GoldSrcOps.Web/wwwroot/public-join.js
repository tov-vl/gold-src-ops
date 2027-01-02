(() => {
    const playActionsEnabled = document.currentScript?.hasAttribute("data-play-actions");
    const playActions = { guideClick: 1, steamClick: 2, commandCopy: 3, inviteCopy: 4, helpOpen: 5 };

    async function reportPlayAction(code) {
        if (!playActionsEnabled) return;
        try {
            await fetch("/play/action", {
                method: "POST",
                mode: "same-origin",
                credentials: "omit",
                referrerPolicy: "no-referrer",
                redirect: "error",
                cache: "no-store",
                keepalive: true,
                headers: { "Content-Type": "application/octet-stream" },
                body: new Uint8Array([code])
            });
        } catch {
            // Best effort only. Never delay the action or retry an uncertain delivery.
        }
    }

    function openSection() {
        const id = location.hash.slice(1);
        if (!["connection-help", "ranks", "commands", "group"].includes(id)) return;
        const target = document.querySelector(".play-page #" + id);
        const section = target?.closest("details");
        if (!section || section.open) return;
        section.open = true;
        (target === section ? section.querySelector("summary") : target)?.focus({ preventScroll: true });
    }

    window.addEventListener("hashchange", openSection);
    openSection();
    document.addEventListener("click", event => {
        if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.shiftKey || event.altKey || event.metaKey) return;
        const link = event.target.closest(".join-panel__help a, a[data-game-link]");
        if (!link || link.target || link.hasAttribute("download") ||
            link.origin !== location.origin || link.pathname !== location.pathname) return;
        if (link.hash !== "#connection-help" && link.hash !== "#next-game") return;
        const target = document.querySelector(".play-page " + link.hash);
        if (!target) return;
        if (link.hash === "#connection-help") {
            const details = target.closest("details");
            if (!details) return;
            if (!details.open) {
                details.open = true;
                if (event.isTrusted) void reportPlayAction(playActions.helpOpen);
            }
        }
        target.focus({ preventScroll: true });

        // Dropping a referral query would make the browser fetch the guide again.
        if (link.search === location.search) return;
        try {
            history.pushState(history.state, "", link.href);
        } catch {
            return; // Keep native navigation if the browser blocks history updates.
        }
        event.preventDefault();
        target.scrollIntoView();
    });

    if (playActionsEnabled) {
        const opening = new WeakSet();
        document.addEventListener("click", event => {
            if (!event.isTrusted || event.defaultPrevented) return;
            if (event.target.closest("a[data-play-guide]")) void reportPlayAction(playActions.guideClick);
            if (event.target.closest("a[data-play-steam]")) void reportPlayAction(playActions.steamClick);
            const details = event.target.closest("details.connection-help summary")?.parentElement;
            if (details && !details.open) opening.add(details);
        });

        document.addEventListener("toggle", event => {
            if (opening.delete(event.target) && event.target.open) {
                void reportPlayAction(playActions.helpOpen);
            }
        }, true);
    }

    document.addEventListener("click", async event => {
        const button = event.target.closest("[data-copy-connect], [data-copy-invite]");
        if (!button) {
            return;
        }

        const share = button.closest(".play-share");
        if (share?.hidden) return;
        const link = share?.querySelector("[data-share-url]");
        const value = link ? link.href : button.dataset.copyConnect;
        const statusId = button.getAttribute("aria-describedby");
        const status = statusId ? document.getElementById(statusId) : null;
        if (!value || !status) {
            return;
        }

        try {
            await navigator.clipboard.writeText(value);
            if (event.isTrusted && !event.defaultPrevented) void reportPlayAction(link ? playActions.inviteCopy : playActions.commandCopy);
            if (share?.hidden) return;
            if (link) link.hidden = true;
            status.textContent = button.dataset.copySuccess || "Connection command copied.";
        } catch {
            if (share?.hidden) return;
            if (link) {
                link.textContent = value;
                link.hidden = false;
            }
            status.textContent = button.dataset.copyFailure || "Copy failed. Select the command manually.";
        }
    });
})();
