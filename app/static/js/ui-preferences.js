
document.addEventListener("DOMContentLoaded", () => {
    const root = document.documentElement;

    const themeButton = document.getElementById("themeToggle");
    const themeIcon = document.getElementById("themeToggleIcon");
    const languageLabel = document.getElementById("currentLanguageLabel");

    /* =====================================
       THEME MANAGEMENT
    ===================================== */

    function applyTheme(theme) {
        const selected = theme === "dark" ? "dark" : "light";

        // Apply theme to custom CSS and Bootstrap
        root.setAttribute("data-theme", selected);
        root.setAttribute("data-bs-theme", selected);

        // Save theme preference
        try {
            localStorage.setItem("room-rental-theme", selected);
        } catch (error) {
            console.warn("Unable to save theme preference:", error);
        }

        // Update theme icon
        if (themeIcon) {
            themeIcon.className = selected === "dark"
                ? "bi bi-sun-fill"
                : "bi bi-moon-stars-fill";
        }

        // Update theme button accessibility
        if (themeButton) {
            const label = selected === "dark"
                ? "Switch to light mode"
                : "Switch to dark mode";

            themeButton.setAttribute("aria-label", label);
            themeButton.setAttribute("title", label);
            themeButton.setAttribute(
                "aria-pressed",
                selected === "dark" ? "true" : "false"
            );
        }

        // Notify other scripts
        document.dispatchEvent(
            new CustomEvent("room-rental:theme-changed", {
                detail: {
                    theme: selected
                }
            })
        );
    }

    /* =====================================
       LANGUAGE MANAGEMENT
    ===================================== */

    function applyLanguage(language) {
        const selected = language === "km" ? "km" : "en";

        // Update document language
        root.setAttribute("lang", selected);

        // Save language preference
        try {
            localStorage.setItem("room-rental-language", selected);
        } catch (error) {
            console.warn("Unable to save language preference:", error);
        }

        // Update language label
        if (languageLabel) {
            languageLabel.textContent = selected.toUpperCase();
        }

        // Update selected language option
        document.querySelectorAll(".language-choice").forEach(button => {
            const isActive = button.dataset.language === selected;

            button.classList.toggle("active", isActive);

            button.setAttribute(
                "aria-checked",
                isActive ? "true" : "false"
            );
        });

        // Notify other scripts
        document.dispatchEvent(
            new CustomEvent("room-rental:language-changed", {
                detail: {
                    language: selected
                }
            })
        );
    }

    /* =====================================
       INITIAL SETTINGS
    ===================================== */

    let savedTheme = "light";
    let savedLanguage = "en";

    try {
        savedTheme =
            localStorage.getItem("room-rental-theme") ||
            localStorage.getItem("roomRentalTheme") ||
            "light";

        savedLanguage =
            localStorage.getItem("room-rental-language") || "en";
    } catch (error) {
        console.warn("Unable to read saved preferences:", error);
    }

    applyTheme(savedTheme);
    applyLanguage(savedLanguage);

    /* =====================================
       THEME BUTTON
    ===================================== */

    themeButton?.addEventListener("click", () => {
        const currentTheme = root.getAttribute("data-theme");

        const newTheme = currentTheme === "dark"
            ? "light"
            : "dark";

        applyTheme(newTheme);
    });

    /* =====================================
       LANGUAGE BUTTONS
    ===================================== */

    document.querySelectorAll(".language-choice").forEach(button => {
        button.addEventListener("click", () => {
            applyLanguage(button.dataset.language);
        });
    });

    /* =====================================
       DESKTOP SIDEBAR
    ===================================== */

    const desktopSidebarToggle =
        document.getElementById("desktopSidebarToggle");

    // Restore saved sidebar preference
    try {
        const savedSidebar =
            localStorage.getItem("room-rental-sidebar");

        if (savedSidebar === "compact") {
            document.body.classList.add("sidebar-compact");
        }
    } catch (error) {
        console.warn("Unable to read sidebar preference:", error);
    }

    // Toggle sidebar
    desktopSidebarToggle?.addEventListener("click", () => {
        document.body.classList.toggle("sidebar-compact");

        const isCompact =
            document.body.classList.contains("sidebar-compact");

        try {
            localStorage.setItem(
                "room-rental-sidebar",
                isCompact ? "compact" : "expanded"
            );
        } catch (error) {
            console.warn("Unable to save sidebar preference:", error);
        }
    });
});
