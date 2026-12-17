// theme.js - Persistent Dark / Light Theme Controller with Radial View Transition
(function () {
    const STORAGE_KEY = "skyscrapers-theme";
    const root = document.documentElement;
    let transitionRunning = false;

    function getCurrentTheme() {
        return root.getAttribute("data-theme") === "light" ? "light" : "dark";
    }

    function saveTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (err) {
            // Storage may be blocked in strict privacy contexts
        }
    }

    function syncToggleButtons(theme) {
        const isLight = theme === "light";
        document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
            btn.setAttribute("aria-pressed", String(isLight));
            btn.setAttribute(
                "aria-label",
                isLight ? "Switch to dark mode" : "Switch to light mode"
            );
            btn.setAttribute(
                "title",
                isLight ? "Switch to Dark Mode" : "Switch to Light Mode"
            );
            const label = btn.querySelector("[data-theme-label]");
            if (label) {
                label.textContent = isLight ? "LIGHT" : "DARK";
            }
        });
    }

    function applyTheme(theme, persist) {
        const normalized = theme === "light" ? "light" : "dark";
        root.setAttribute("data-theme", normalized);
        if (persist) saveTheme(normalized);
        syncToggleButtons(normalized);
    }

    function pulseButton(btn) {
        if (!btn) return;
        btn.classList.remove("theme-pulse");
        void btn.offsetWidth;
        btn.classList.add("theme-pulse");
    }

    function toggleTheme(event, btn) {
        const current = getCurrentTheme();
        const next = current === "dark" ? "light" : "dark";
        const prefersReduced =
            window.matchMedia &&
            window.matchMedia("(prefers-reduced-motion: reduce)").matches;

        pulseButton(btn);

        if (prefersReduced) {
            applyTheme(next, true);
            return;
        }

        if (typeof document.startViewTransition === "function") {
            if (transitionRunning) return;
            transitionRunning = true;

            const rect = btn ? btn.getBoundingClientRect() : null;
            const originX = rect
                ? rect.left + rect.width / 2
                : event && event.clientX
                ? event.clientX
                : window.innerWidth - 40;
            const originY = rect
                ? rect.top + rect.height / 2
                : event && event.clientY
                ? event.clientY
                : 32;

            const endRadius = Math.hypot(
                Math.max(originX, window.innerWidth - originX),
                Math.max(originY, window.innerHeight - originY)
            );

            root.classList.add("theme-vt-active");

            try {
                const transition = document.startViewTransition(() => {
                    applyTheme(next, true);
                });

                transition.ready
                    .then(() => {
                        const brightnessFrom =
                            next === "light" ? "brightness(1.08)" : "brightness(0.9)";
                        document.documentElement.animate(
                            {
                                clipPath: [
                                    `circle(0px at ${originX}px ${originY}px)`,
                                    `circle(${endRadius}px at ${originX}px ${originY}px)`,
                                ],
                                filter: [brightnessFrom, "brightness(1)"],
                            },
                            {
                                duration: 640,
                                easing: "cubic-bezier(0.22, 1, 0.36, 1)",
                                pseudoElement: "::view-transition-new(root)",
                            }
                        );
                    })
                    .catch(() => {});

                transition.finished
                    .catch(() => {})
                    .finally(() => {
                        root.classList.remove("theme-vt-active");
                        transitionRunning = false;
                    });
            } catch (err) {
                root.classList.remove("theme-vt-active");
                transitionRunning = false;
                applyTheme(next, true);
            }
            return;
        }

        // Fallback for browsers without View Transitions API
        root.classList.add("theme-smooth-fallback");
        applyTheme(next, true);
        window.setTimeout(() => {
            root.classList.remove("theme-smooth-fallback");
        }, 460);
    }

    function initTheme() {
        syncToggleButtons(getCurrentTheme());

        document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
            btn.addEventListener("click", (e) => toggleTheme(e, btn));
        });

        window.addEventListener("storage", (e) => {
            if (e.key === STORAGE_KEY && (e.newValue === "light" || e.newValue === "dark")) {
                applyTheme(e.newValue, false);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initTheme);
    } else {
        initTheme();
    }
})();