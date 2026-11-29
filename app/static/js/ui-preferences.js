
/* =====================================
   EARLY THEME INITIALIZATION
   Prevent dark/light theme flashing
===================================== */

(function () {
    const root = document.documentElement;

    let savedTheme = "light";

    try {
        savedTheme =
            localStorage.getItem("room-rental-theme") ||
            localStorage.getItem("roomRentalTheme") ||
            "light";
    } catch (error) {
        console.warn("Unable to read theme preference:", error);
    }

    const theme = savedTheme === "dark" ? "dark" : "light";

    root.setAttribute("data-theme", theme);
    root.setAttribute("data-bs-theme", theme);
})();


document.addEventListener("DOMContentLoaded", () => {

    const root = document.documentElement;

    const themeButton = document.getElementById("themeToggle");
    const themeIcon = document.getElementById("themeToggleIcon");
    const languageLabel = document.getElementById("currentLanguageLabel");

    let currentTranslations = {};
    let languageRequestId = 0;


    /* =====================================
       THEME MANAGEMENT
    ===================================== */

    function applyTheme(theme, notify = true) {

        const selected = theme === "dark" ? "dark" : "light";

        root.setAttribute("data-theme", selected);
        root.setAttribute("data-bs-theme", selected);

        try {
            localStorage.setItem("room-rental-theme", selected);
        } catch (error) {
            console.warn("Unable to save theme preference:", error);
        }

        if (themeIcon) {
            themeIcon.className =
                selected === "dark"
                    ? "bi bi-sun-fill"
                    : "bi bi-moon-stars-fill";
        }

        if (themeButton) {
            const label =
                selected === "dark"
                    ? "Switch to light mode"
                    : "Switch to dark mode";

            themeButton.setAttribute("aria-label", label);
            themeButton.setAttribute("title", label);
            themeButton.setAttribute(
                "aria-pressed",
                selected === "dark" ? "true" : "false"
            );
        }

        if (notify) {
            document.dispatchEvent(
                new CustomEvent("room-rental:theme-changed", {
                    detail: { theme: selected }
                })
            );
        }
    }


    /* =====================================
       TRANSLATION HELPER
    ===================================== */

    function getTranslation(key) {

        return key.split(".").reduce((value, part) => {

            return value && value[part] !== undefined
                ? value[part]
                : undefined;

        }, currentTranslations);
    }


    /* =====================================
       APPLY TRANSLATIONS
    ===================================== */

    function translatePage() {

        // Normal text
        document.querySelectorAll("[data-i18n]").forEach(element => {

            const translation = getTranslation(
                element.dataset.i18n
            );

            if (translation !== undefined) {
                element.textContent = translation;
            }
        });


        // Placeholders
        document.querySelectorAll("[data-i18n-placeholder]").forEach(element => {

            const translation = getTranslation(
                element.dataset.i18nPlaceholder
            );

            if (translation !== undefined) {
                element.setAttribute("placeholder", translation);
            }
        });


        // Titles
        document.querySelectorAll("[data-i18n-title]").forEach(element => {

            const translation = getTranslation(
                element.dataset.i18nTitle
            );

            if (translation !== undefined) {
                element.setAttribute("title", translation);
            }
        });


        // Accessibility labels
        document.querySelectorAll("[data-i18n-aria-label]").forEach(element => {

            const translation = getTranslation(
                element.dataset.i18nAriaLabel
            );

            if (translation !== undefined) {
                element.setAttribute("aria-label", translation);
            }
        });
    }


    /* =====================================
       LANGUAGE MANAGEMENT
    ===================================== */

    async function applyLanguage(language) {

        const selected = language === "km" ? "km" : "en";

        const requestId = ++languageRequestId;

        try {

            const fileName = selected === "km" ? "kh" : "en";

            const response = await fetch(
                `/static/lang/${fileName}.json`
            );

            if (!response.ok) {
                throw new Error(
                    `Cannot load ${fileName}.json: ${response.status}`
                );
            }

            const translations = await response.json();

            // Ignore outdated requests
            if (requestId !== languageRequestId) {
                return;
            }

            currentTranslations = translations;

            root.setAttribute("lang", selected);

            translatePage();

            try {
                localStorage.setItem(
                    "room-rental-language",
                    selected
                );
            } catch (error) {
                console.warn("Unable to save language preference:", error);
            }

            if (languageLabel) {
                languageLabel.textContent = selected.toUpperCase();
            }

            document.querySelectorAll(".language-choice").forEach(button => {

                const isActive =
                    button.dataset.language === selected;

                button.classList.toggle("active", isActive);

                button.setAttribute(
                    "aria-checked",
                    isActive ? "true" : "false"
                );
            });

            document.dispatchEvent(
                new CustomEvent("room-rental:language-changed", {
                    detail: { language: selected }
                })
            );

        } catch (error) {

            if (requestId === languageRequestId) {
                console.error("Language loading error:", error);
            }
        }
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

    // Initialize without firing unnecessary events
    applyTheme(savedTheme, false);

    // Load saved language
    applyLanguage(savedLanguage);


    /* =====================================
       THEME BUTTON
    ===================================== */

    if (themeButton) {

        themeButton.addEventListener("click", event => {

            event.preventDefault();

            const currentTheme =
                root.getAttribute("data-theme");

            applyTheme(
                currentTheme === "dark" ? "light" : "dark"
            );
        });
    }


    /* =====================================
       LANGUAGE BUTTONS
    ===================================== */

    document.querySelectorAll(".language-choice").forEach(button => {

        button.addEventListener("click", event => {

            event.preventDefault();

            applyLanguage(button.dataset.language);
        });
    });

});
