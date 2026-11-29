document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("mobileSidebar");
    const mobileToggle = document.getElementById("sidebarToggle") || document.getElementById("desktopSidebarToggle");
    const toggleIcon = document.getElementById("sidebarToggleIcon");
    const overlay = document.getElementById("sidebarOverlay");

    const mobileQuery = window.matchMedia("(max-width: 768px)");

    // Ensure desktop never stays stuck in compact mode
    document.body.classList.remove("sidebar-compact");

    function openMobileSidebar() {
        if (!sidebar || !mobileQuery.matches) return;
        sidebar.classList.add("is-open");
        if (overlay) {
            overlay.classList.add("is-visible");
            overlay.style.pointerEvents = "auto";
        }
        document.body.classList.add("sidebar-open");

        if (toggleIcon) toggleIcon.className = "bi bi-layout-sidebar-inset-reverse";
        if (mobileToggle) {
            mobileToggle.setAttribute("aria-expanded", "true");
            mobileToggle.setAttribute("aria-label", "Close sidebar");
        }
        sidebar.setAttribute("aria-hidden", "false");
    }

    function closeMobileSidebar() {
        if (sidebar) {
            sidebar.classList.remove("is-open");
            sidebar.setAttribute("aria-hidden", mobileQuery.matches ? "true" : "false");
        }
        if (overlay) {
            overlay.classList.remove("is-visible");
            overlay.style.pointerEvents = "none";
        }
        document.body.classList.remove("sidebar-open");

        if (toggleIcon) toggleIcon.className = "bi bi-layout-sidebar-inset";
        if (mobileToggle) {
            mobileToggle.setAttribute("aria-expanded", "false");
            mobileToggle.setAttribute("aria-label", "Open sidebar");
        }
    }

    mobileToggle?.addEventListener("click", function (event) {
        if (!mobileQuery.matches) return;
        event.preventDefault();
        event.stopPropagation();
        if (sidebar?.classList.contains("is-open")) {
            closeMobileSidebar();
        } else {
            openMobileSidebar();
        }
    });

    overlay?.addEventListener("click", closeMobileSidebar);

    sidebar?.addEventListener("click", function (event) {
        if (mobileQuery.matches && event.target.closest("a")) {
            closeMobileSidebar();
        }
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && mobileQuery.matches) {
            closeMobileSidebar();
        }
    });

    function handleScreenChange() {
        document.body.classList.remove("sidebar-compact");
        closeMobileSidebar();
    }

    if (mobileQuery.addEventListener) {
        mobileQuery.addEventListener("change", handleScreenChange);
    } else {
        mobileQuery.addListener(handleScreenChange);
    }

    closeMobileSidebar();
});