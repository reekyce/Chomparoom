
document.addEventListener("DOMContentLoaded", function () {

    // ==========================================
    // ELEMENTS
    // ==========================================

    const getElement = (id) => document.getElementById(id);

    const form = getElement("invoiceCustomizeForm");
    const designKey = getElement("designKey");
    const designFrame = getElement("invoiceDesignFrame");
    const previewWrapper = getElement("invoiceLivePreview");

    if (!form || !designFrame) return;

    let frameReady = false;
    let businessLogoUrl = null;

    const qrObjectUrls = {
        usd: null,
        khr: null
    };

    // ==========================================
    // MOBILE EDIT / PREVIEW
    // ==========================================

    const customizePage = document.querySelector(
        ".invoice-customize-page"
    );

    const mobileEditButton = getElement("mobileEditButton");
    const mobilePreviewButton = getElement("mobilePreviewButton");
    const backToEditButton = getElement("backToEditButton");

    function updateMobileButtonStyles(showPreview) {

        mobileEditButton?.classList.toggle("btn-primary", !showPreview);
        mobileEditButton?.classList.toggle("btn-outline-primary", showPreview);
        mobileEditButton?.classList.toggle("active", !showPreview);

        mobilePreviewButton?.classList.toggle("btn-primary", showPreview);
        mobilePreviewButton?.classList.toggle("btn-outline-primary", !showPreview);
        mobilePreviewButton?.classList.toggle("active", showPreview);
    }

    function showMobileEdit() {

        customizePage?.classList.remove("mobile-show-preview");
        updateMobileButtonStyles(false);
    }

    function showMobilePreview() {

        customizePage?.classList.add("mobile-show-preview");
        updateMobileButtonStyles(true);

        updatePreviewScale();
        sendCustomization();
    }

    mobileEditButton?.addEventListener("click", showMobileEdit);
    mobilePreviewButton?.addEventListener("click", showMobilePreview);
    backToEditButton?.addEventListener("click", showMobileEdit);

    showMobileEdit();

    // ==========================================
    // GET FORM VALUES
    // ==========================================

    function getValue(id) {
        return getElement(id)?.value?.trim() || "";
    }

    function isChecked(id) {
        return getElement(id)?.checked ?? false;
    }

    // ==========================================
    // A4 PREVIEW SCALING
    // ==========================================

    const A4_WIDTH = 794;
    const A4_HEIGHT = 1123;

    function updatePreviewScale() {

        if (!previewWrapper || !designFrame) return;

        const availableWidth = previewWrapper.clientWidth;

        if (!availableWidth) return;

        const scale = Math.min(
            availableWidth / A4_WIDTH,
            1
        );

        designFrame.style.setProperty(
            "--invoice-preview-scale",
            scale.toString()
        );

        previewWrapper.style.height =
            `${A4_HEIGHT * scale}px`;
    }

    if (previewWrapper && "ResizeObserver" in window) {

        const resizeObserver = new ResizeObserver(function () {
            updatePreviewScale();
        });

        resizeObserver.observe(previewWrapper);

    } else {

        window.addEventListener("resize", updatePreviewScale);
    }

    // ==========================================
    // SEND CUSTOMIZATION TO INVOICE
    // ==========================================

    function sendCustomization() {

        if (!frameReady || !designFrame.contentWindow) {
            return;
        }

        const customization = {

            businessName: getValue("businessName"),
            businessAddress: getValue("businessAddress"),
            businessPhone: getValue("businessPhone"),
            businessEmail: getValue("businessEmail"),

            footerText: getValue("footerText"),

            primaryColor:
                getValue("primaryColor") || "#800000",

            language:
                getValue("invoiceLanguage") || "en",

            logo: businessLogoUrl || "",

            showTenantPhone: isChecked("showTenantPhone"),
            showTenantAddress: isChecked("showTenantAddress"),
            showRoomNumber: isChecked("showRoomNumber"),
            showPaymentStatus: isChecked("showPaymentStatus"),
            showPaidAmount: isChecked("showPaidAmount"),
            showBalance: isChecked("showBalance"),

            showUsdQr: isChecked("showUsdQr"),
            showKhrQr: isChecked("showKhrQr"),

            usdQrUrl: qrObjectUrls.usd || "",
            khrQrUrl: qrObjectUrls.khr || ""
        };

        designFrame.contentWindow.postMessage(
            {
                type: "invoice-customize-update",
                data: customization
            },
            window.location.origin
        );
    }

    // ==========================================
    // IFRAME READY MESSAGE
    // ==========================================

    window.addEventListener("message", function (event) {

        if (event.origin !== window.location.origin) return;
        if (!event.data) return;

        if (event.data.type === "invoice-preview-ready") {

            frameReady = true;

            updatePreviewScale();
            sendCustomization();
        }
    });

    // Do not reset frameReady in the iframe load event.
    // The iframe sends invoice-preview-ready after its own
    // document and preview JavaScript are ready.

    designFrame.addEventListener("load", function () {
        updatePreviewScale();
    });

    // ==========================================
    // BUSINESS INFORMATION
    // ==========================================

    const businessFields = [
        "businessName",
        "businessAddress",
        "businessPhone",
        "businessEmail",
        "footerText"
    ];

    businessFields.forEach(id => {

        const input = getElement(id);

        input?.addEventListener("input", sendCustomization);
        input?.addEventListener("change", sendCustomization);
    });

    // ==========================================
    // PRIMARY COLOR
    // ==========================================

    const primaryColor = getElement("primaryColor");
    const colorValue = getElement("colorValue");

    function updatePrimaryColor() {

        if (colorValue && primaryColor) {
            colorValue.textContent =
                primaryColor.value.toUpperCase();
        }

        sendCustomization();
    }

    primaryColor?.addEventListener("input", updatePrimaryColor);
    primaryColor?.addEventListener("change", updatePrimaryColor);

    // ==========================================
    // IMAGE VALIDATION
    // ==========================================

    const allowedImageTypes = [
        "image/png",
        "image/jpeg",
        "image/webp"
    ];

    const maximumImageSize = 5 * 1024 * 1024;

    function validateImage(file, label) {

        if (!file) return false;

        if (!allowedImageTypes.includes(file.type)) {

            alert(
                label + " must be a PNG, JPG, or WEBP image."
            );

            return false;
        }

        if (file.size > maximumImageSize) {

            alert(
                label + " must not exceed 5 MB."
            );

            return false;
        }

        return true;
    }

    // ==========================================
    // BUSINESS LOGO UPLOAD
    // ==========================================

    const businessLogoInput = getElement("businessLogo");

    businessLogoInput?.addEventListener("change", function () {

        const file = this.files?.[0];

        if (!file) return;

        if (!validateImage(file, "Business logo")) {
            this.value = "";
            return;
        }

        if (businessLogoUrl) {
            URL.revokeObjectURL(businessLogoUrl);
        }

        businessLogoUrl = URL.createObjectURL(file);

        sendCustomization();
    });

    // ==========================================
    // QR CODE UPLOAD
    // ==========================================

    const qrSettings = [
        {
            type: "usd",
            input: "usdQrCode",
            preview: "usdQrPreview",
            empty: "usdQrEmpty"
        },
        {
            type: "khr",
            input: "khrQrCode",
            preview: "khrQrPreview",
            empty: "khrQrEmpty"
        }
    ];

    qrSettings.forEach(config => {

        const input = getElement(config.input);
        const preview = getElement(config.preview);
        const empty = getElement(config.empty);

        input?.addEventListener("change", function () {

            const file = this.files?.[0];

            if (!file) return;

            if (!validateImage(
                file,
                config.type.toUpperCase() + " QR code"
            )) {
                this.value = "";
                return;
            }

            if (qrObjectUrls[config.type]) {
                URL.revokeObjectURL(qrObjectUrls[config.type]);
            }

            const imageUrl = URL.createObjectURL(file);

            qrObjectUrls[config.type] = imageUrl;

            if (preview) {
                preview.src = imageUrl;
                preview.hidden = false;
            }

            if (empty) {
                empty.hidden = true;
            }

            sendCustomization();
        });
    });

    // ==========================================
    // VISIBILITY SETTINGS
    // ==========================================

    const visibilityInputs = [
        "showTenantPhone",
        "showTenantAddress",
        "showRoomNumber",
        "showPaymentStatus",
        "showPaidAmount",
        "showBalance",
        "showUsdQr",
        "showKhrQr"
    ];

    visibilityInputs.forEach(id => {

        getElement(id)?.addEventListener(
            "change",
            sendCustomization
        );
    });

    // ==========================================
    // LANGUAGE
    // ==========================================

    getElement("invoiceLanguage")?.addEventListener(
        "change",
        sendCustomization
    );

    // ==========================================
    // CHANGE DESIGN
    // ==========================================

    function loadSelectedDesign() {

        const selectedDesign = getValue("designKey") || "modern";

        const allowedDesigns = [
            "modern",
            "classic",
            "minimal",
            "premium"
        ];

        if (!allowedDesigns.includes(selectedDesign)) {
            alert("Invalid invoice design.");
            return;
        }

        const currentUrl = new URL(
            designFrame.src,
            window.location.origin
        );

        const pathParts = currentUrl.pathname.split("/");

        pathParts[pathParts.length - 1] = selectedDesign;

        currentUrl.pathname = pathParts.join("/");

        // Mark the frame as not ready before navigation.
        frameReady = false;

        designFrame.src = currentUrl.toString();

        const designName = getElement("previewDesignName");

        if (designName) {
            designName.textContent =
                selectedDesign.charAt(0).toUpperCase() +
                selectedDesign.slice(1) +
                " Invoice Design";
        }
    }

    designKey?.addEventListener("change", loadSelectedDesign);

    // ==========================================
    // PRINT ACTUAL INVOICE
    // ==========================================

    getElement("printInvoicePreviewButton")?.addEventListener(
        "click",
        function () {

            if (!frameReady) {
                alert("Please wait for the invoice preview to load.");
                return;
            }

            designFrame.contentWindow?.focus();
            designFrame.contentWindow?.print();
        }
    );

    // ==========================================
    // RESET
    // ==========================================

    getElement("resetCustomizeButton")?.addEventListener(
        "click",
        function () {

            const confirmed = confirm(
                "Reset all customization settings?"
            );

            if (!confirmed) return;

            form.reset();

            // Remove logo preview URL.
            if (businessLogoUrl) {

                URL.revokeObjectURL(businessLogoUrl);
                businessLogoUrl = null;
            }

            // Remove QR preview URLs.
            qrSettings.forEach(config => {

                const type = config.type;

                if (qrObjectUrls[type]) {

                    URL.revokeObjectURL(qrObjectUrls[type]);
                    qrObjectUrls[type] = null;
                }

                const preview = getElement(config.preview);
                const empty = getElement(config.empty);

                if (preview) {
                    preview.removeAttribute("src");
                    preview.hidden = true;
                }

                if (empty) {
                    empty.hidden = false;
                }
            });

            // Restore color display.
            if (colorValue && primaryColor) {
                colorValue.textContent =
                    primaryColor.value.toUpperCase();
            }

            // Apply reset values to the invoice.
            sendCustomization();
        }
    );

    // ==========================================
    // INITIALIZE
    // ==========================================

    if (primaryColor && colorValue) {
        colorValue.textContent =
            primaryColor.value.toUpperCase();
    }

    updatePreviewScale();

});
