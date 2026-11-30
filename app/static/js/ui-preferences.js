
document.addEventListener("DOMContentLoaded", () => {

    const root = document.documentElement;

    const themeButton = document.getElementById("themeToggle");
    const themeIcon = document.getElementById("themeToggleIcon");
    const languageLabel = document.getElementById("currentLanguageLabel");

    let currentTranslations = {};
    let languageRequestId = 0;

    /* =====================================
       THEME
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

        if (notify) {
            document.dispatchEvent(
                new CustomEvent("room-rental:theme-changed", {
                    detail: { theme: selected }
                })
            );
        }
    }


    /* =====================================
       TRANSLATION
    ===================================== */

    function getTranslation(key) {

        return key.split(".").reduce((value, part) => {
            return value && value[part] !== undefined
                ? value[part]
                : undefined;
        }, currentTranslations);
    }


    function translatePage() {

        // Translate text without removing nested icons or HTML.
        document.querySelectorAll("[data-i18n]").forEach(element => {

            const translation = getTranslation(element.dataset.i18n);

            if (translation === undefined) return;

            let textNode = Array.from(element.childNodes).find(
                node => node.nodeType === Node.TEXT_NODE &&
                        node.textContent.trim() !== ""
            );

            if (textNode) {
                textNode.textContent = translation;
            } else {
                element.prepend(
                    document.createTextNode(translation)
                );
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
       LANGUAGE
    ===================================== */

    async function applyLanguage(language) {

        const selected = language === "km" ? "km" : "en";
        const requestId = ++languageRequestId;

        const fileName = selected === "km" ? "kh" : "en";
        const cacheKey = `room-rental-translations-${selected}`;

        try {

            let translations = null;

            // First, try cached translations.
            try {
                const cached = localStorage.getItem(cacheKey);

                if (cached) {
                    translations = JSON.parse(cached);
                }
            } catch (error) {
                console.warn("Translation cache unavailable:", error);
            }

            // Use cached translations immediately.
            if (translations && requestId === languageRequestId) {

                currentTranslations = translations;

                root.setAttribute("lang", selected);

                translatePage();
                updateLanguageControls(selected);
            }

            // Fetch latest translation file.
            const response = await fetch(
                `/static/lang/${fileName}.json`
            );

            if (!response.ok) {
                throw new Error(
                    `Cannot load ${fileName}.json: ${response.status}`
                );
            }

            const latestTranslations = await response.json();

            if (requestId !== languageRequestId) return;

            currentTranslations = latestTranslations;

            root.setAttribute("lang", selected);

            translatePage();
            updateLanguageControls(selected);

            // Save translations for the next page navigation.
            try {
                localStorage.setItem(
                    cacheKey,
                    JSON.stringify(latestTranslations)
                );

                localStorage.setItem(
                    "room-rental-language",
                    selected
                );
            } catch (error) {
                console.warn("Unable to save translations:", error);
            }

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
       LANGUAGE CONTROLS
    ===================================== */

    function updateLanguageControls(selected) {

        if (languageLabel) {
            languageLabel.textContent = selected.toUpperCase();
        }

        document.querySelectorAll(".language-choice").forEach(button => {

            const isActive = button.dataset.language === selected;

            button.classList.toggle("active", isActive);

            button.setAttribute(
                "aria-checked",
                isActive ? "true" : "false"
            );
        });
    }


    /* =====================================
       INITIALIZE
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

    applyTheme(savedTheme, false);
    applyLanguage(savedLanguage);


    /* =====================================
       THEME BUTTON
    ===================================== */

    if (themeButton) {

        themeButton.addEventListener("click", event => {

            event.preventDefault();

            const currentTheme = root.getAttribute("data-theme");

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
