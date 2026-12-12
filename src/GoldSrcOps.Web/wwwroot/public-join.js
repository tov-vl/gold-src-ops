document.querySelector(".play-share [data-copy-invite]")?.removeAttribute("hidden");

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
