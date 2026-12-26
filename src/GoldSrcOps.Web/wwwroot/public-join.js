(() => {
    document.querySelector(".play-share [data-copy-invite]")?.removeAttribute("hidden");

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

    if (playActionsEnabled) {
        const opening = new WeakSet();
        document.addEventListener("click", event => {
            if (!event.isTrusted || event.defaultPrevented) return;
            if (event.target.closest("a[data-play-guide]")) void reportPlayAction(playActions.guideClick);
            if (event.target.closest("a[data-play-steam]")) void reportPlayAction(playActions.steamClick);
            const details = event.target.closest("#connection-help summary")?.parentElement;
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
        const value = link
            ? new URL(share.closest(".play-page").lang === "en" ? "/play?lang=en" : "/play", window.location.origin).href
            : button.dataset.copyConnect;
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
