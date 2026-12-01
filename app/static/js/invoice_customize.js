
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

    const acceptedQrFiles = {
        usd: null,
        khr: null
    };

    // ==========================================
    // SELECTED DESIGN
    // ==========================================

    const allowedDesigns = [
        "modern",
        "classic",
        "minimal",
        "premium"
    ];

    function getSelectedDesign() {

        const selectedDesign = (
            designKey?.value || "modern"
        ).trim().toLowerCase();

        return allowedDesigns.includes(selectedDesign)
            ? selectedDesign
            : "modern";
    }

    function loadSelectedDesign() {

        const selectedDesign = getSelectedDesign();

        const previewUrl =
            `/invoices/templates/preview/${selectedDesign}`;

        const currentUrl = new URL(
            previewUrl,
            window.location.origin
        );

        const currentFrameUrl = new URL(
            designFrame.src,
            window.location.origin
        );

        if (currentFrameUrl.pathname !== currentUrl.pathname) {

            frameReady = false;
            designFrame.src = currentUrl.toString();
        }

        const designName = getElement("previewDesignName");

        if (designName) {

            designName.textContent =
                selectedDesign.charAt(0).toUpperCase() +
                selectedDesign.slice(1) +
                " Invoice Design";
        }
    }

    // ==========================================
    // EXISTING IMAGE URLS
    // ==========================================

    const logoPreviewElement = document.querySelector(
        'img[alt="Current Business Logo"]'
    );

    const usdQrPreview = getElement("usdQrPreview");
    const khrQrPreview = getElement("khrQrPreview");

    const originalImageUrls = {
        logo: logoPreviewElement?.src || "",
        usd: usdQrPreview?.getAttribute("src") || "",
        khr: khrQrPreview?.getAttribute("src") || ""
    };

    businessLogoUrl = originalImageUrls.logo || null;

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

        mobileEditButton?.classList.toggle(
            "btn-primary",
            !showPreview
        );

        mobileEditButton?.classList.toggle(
            "btn-outline-primary",
            showPreview
        );

        mobileEditButton?.classList.toggle(
            "active",
            !showPreview
        );

        mobilePreviewButton?.classList.toggle(
            "btn-primary",
            showPreview
        );

        mobilePreviewButton?.classList.toggle(
            "btn-outline-primary",
            !showPreview
        );

        mobilePreviewButton?.classList.toggle(
            "active",
            showPreview
        );
    }

    function showMobileEdit() {

        customizePage?.classList.remove(
            "mobile-show-preview"
        );

        updateMobileButtonStyles(false);
    }

    function showMobilePreview() {

        customizePage?.classList.add(
            "mobile-show-preview"
        );

        updateMobileButtonStyles(true);

        updatePreviewScale();
        sendCustomization();
    }

    mobileEditButton?.addEventListener(
        "click",
        showMobileEdit
    );

    mobilePreviewButton?.addEventListener(
        "click",
        showMobilePreview
    );

    backToEditButton?.addEventListener(
        "click",
        showMobileEdit
    );

    showMobileEdit();

    // ==========================================
    // FORM VALUES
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

    if (
        previewWrapper &&
        "ResizeObserver" in window
    ) {

        const resizeObserver = new ResizeObserver(
            function () {
                updatePreviewScale();
            }
        );

        resizeObserver.observe(previewWrapper);

    } else {

        window.addEventListener(
            "resize",
            updatePreviewScale
        );
    }

    // ==========================================
    // APPLY PRIMARY COLOR TO IFRAME
    // ==========================================

    function applyPrimaryColorToFrame(color) {

        if (!frameReady || !designFrame.contentDocument) {
            return;
        }

        try {

            const frameDocument =
                designFrame.contentDocument;

            if (!frameDocument) return;

            frameDocument.documentElement.style.setProperty(
                "--invoice-primary",
                color
            );

            if (frameDocument.body) {

                frameDocument.body.style.setProperty(
                    "--invoice-primary",
                    color
                );
            }

            const designContainers = frameDocument.querySelectorAll(
                ".modern, .classic, .minimal, .premium, [data-invoice-design]"
            );

            designContainers.forEach(container => {

                container.style.setProperty(
                    "--invoice-primary",
                    color
                );
            });

        } catch (error) {

            console.error(
                "Unable to update invoice preview color:",
                error
            );
        }
    }

    // ==========================================
    // SEND CUSTOMIZATION TO INVOICE
    // ==========================================

    function sendCustomization() {

        if (
            !frameReady ||
            !designFrame.contentWindow
        ) {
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

            usdQrUrl:
                qrObjectUrls.usd ||
                originalImageUrls.usd ||
                "",

            khrQrUrl:
                qrObjectUrls.khr ||
                originalImageUrls.khr ||
                ""
        };

        applyPrimaryColorToFrame(
            customization.primaryColor
        );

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

// ==========================================
// IFRAME READY MESSAGE
// ==========================================

window.addEventListener("message", function (event) {
    if (event.origin !== window.location.origin) {
        return;
    }

    if (!event.data) return;

    if (event.data.type === "invoice-preview-ready") {

        if (event.source !== designFrame.contentWindow) {
            return;
        }

        frameReady = true;

        updatePreviewScale();
        sendCustomization();
    }
});

designFrame.addEventListener("load", function () {

    // The iframe has finished loading.
    // It is now safe to send customization data.
    frameReady = true;

    updatePreviewScale();
    sendCustomization();
});
designFrame.addEventListener(
    "load",
    function () {

        frameReady = false;
        updatePreviewScale();
    }
);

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

        input?.addEventListener(
            "input",
            sendCustomization
        );

        input?.addEventListener(
            "change",
            sendCustomization
        );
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

    primaryColor?.addEventListener(
        "input",
        updatePrimaryColor
    );

    primaryColor?.addEventListener(
        "change",
        updatePrimaryColor
    );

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
                label +
                " must be a PNG, JPG, or WEBP image."
            );

            return false;
        }

        if (file.size > maximumImageSize) {

            alert(
                label +
                " must not exceed 5 MB."
            );

            return false;
        }

        return true;
    }

    // ==========================================
    // BUSINESS LOGO UPLOAD
    // ==========================================

    const businessLogoInput = getElement("businessLogo");

    businessLogoInput?.addEventListener(
        "change",
        function () {

            const file = this.files?.[0];

            if (!file) return;

            if (!validateImage(file, "Business logo")) {

                this.value = "";
                return;
            }

            if (businessLogoUrl?.startsWith("blob:")) {

                URL.revokeObjectURL(businessLogoUrl);
            }

            businessLogoUrl = URL.createObjectURL(file);

            sendCustomization();
        }
    );

    // ==========================================
    // QR CODE CROP EDITOR
    // ==========================================

    const qrCropModalElement = getElement("qrCropModal");
    const qrCropImage = getElement("qrCropImage");

    const qrCropModal =
        qrCropModalElement && window.bootstrap?.Modal
            ? window.bootstrap.Modal.getOrCreateInstance(
                qrCropModalElement
            )
            : null;

    let cropper = null;
    let pendingQrCrop = null;

    const qrSettings = [
        {
            type: "usd",
            input: "usdQrCode",
            preview: "usdQrPreview",
            empty: "usdQrEmpty",
            label: "USD"
        },
        {
            type: "khr",
            input: "khrQrCode",
            preview: "khrQrPreview",
            empty: "khrQrEmpty",
            label: "KHR"
        }
    ];

    function destroyQrCropper() {

        if (cropper) {

            cropper.destroy();
            cropper = null;
        }
    }

    function closeQrCropper() {

        destroyQrCropper();

        if (pendingQrCrop?.sourceUrl) {

            URL.revokeObjectURL(
                pendingQrCrop.sourceUrl
            );
        }

        pendingQrCrop = null;
    }

    function restorePreviousQrFile(config) {

        const input = getElement(config.input);

        if (!input) return;

        const previousFile = acceptedQrFiles[config.type];

        const dataTransfer = new DataTransfer();

        if (previousFile) {
            dataTransfer.items.add(previousFile);
        }

        input.files = dataTransfer.files;
    }

    function openQrCropper(file, config) {

        if (
            !window.Cropper ||
            !qrCropModal ||
            !qrCropImage
        ) {

            alert(
                "QR crop editor could not load. Please refresh the page."
            );

            restorePreviousQrFile(config);
            return;
        }

        closeQrCropper();

        const sourceUrl = URL.createObjectURL(file);

        pendingQrCrop = {
            file: file,
            config: config,
            sourceUrl: sourceUrl
        };

        qrCropImage.onload = function () {

            if (!pendingQrCrop) return;

            function initializeCropper() {

                if (!pendingQrCrop) return;

                destroyQrCropper();

                cropper = new Cropper(qrCropImage, {
                    aspectRatio: 1,
                    viewMode: 1,
                    dragMode: "move",
                    autoCropArea: 1,
                    responsive: true,
                    background: false,
                    rotatable: false,
                    scalable: false,
                    zoomable: true,
                    zoomOnWheel: true,
                    cropBoxMovable: false,
                    cropBoxResizable: false,
                    toggleDragModeOnDblclick: false
                });
            }

            qrCropModalElement.addEventListener(
                "shown.bs.modal",
                initializeCropper,
                { once: true }
            );

            qrCropModal.show();
        };

        qrCropImage.onerror = function () {

            alert("Unable to load this QR image.");

            restorePreviousQrFile(config);

            closeQrCropper();
        };

        qrCropImage.src = sourceUrl;
    }

    // ==========================================
    // REPLACE FILE INPUT WITH CROPPED IMAGE
    // ==========================================

    function replaceInputFile(input, file) {

        const dataTransfer = new DataTransfer();

        dataTransfer.items.add(file);

        input.files = dataTransfer.files;
    }

    // ==========================================
    // APPLY QR CROP
    // ==========================================

    function applyQrCrop() {

        if (!cropper || !pendingQrCrop) {

            alert("Please select a QR image first.");
            return;
        }

        const canvas = cropper.getCroppedCanvas({
            width: 600,
            height: 600,
            imageSmoothingEnabled: true,
            imageSmoothingQuality: "high"
        });

        if (!canvas) {

            alert("Unable to crop this QR image.");
            return;
        }

        const cropData = pendingQrCrop;

        canvas.toBlob(function (blob) {

            if (!blob) {

                alert("Unable to process the cropped QR image.");
                return;
            }

            const config = cropData.config;

            const croppedFile = new File(
                [blob],
                cropData.file.name.replace(/\.[^/.]+$/, "") + "-cropped.png",
                {
                    type: "image/png",
                    lastModified: Date.now()
                }
            );

            if (croppedFile.size > maximumImageSize) {

                alert(
                    "The cropped QR image exceeds 5 MB. Please use a smaller original image or adjust the crop."
                );

                return;
            }

            const input = getElement(config.input);
            const preview = getElement(config.preview);
            const empty = getElement(config.empty);

            if (!input) return;

            // Replace the original file with the cropped file.
            replaceInputFile(input, croppedFile);

            // Store the accepted file for form submission.
            acceptedQrFiles[config.type] = croppedFile;

            // Release the previous temporary preview URL.
            if (qrObjectUrls[config.type]) {

                URL.revokeObjectURL(
                    qrObjectUrls[config.type]
                );
            }

            // Create a preview URL for the cropped image.
            const croppedUrl = URL.createObjectURL(croppedFile);

            qrObjectUrls[config.type] = croppedUrl;

            if (preview) {

                preview.src = croppedUrl;
                preview.hidden = false;
            }

            if (empty) {
                empty.hidden = true;
            }

            // Update the invoice preview.
            sendCustomization();

            /*
             * IMPORTANT:
             * Clear pendingQrCrop BEFORE hiding the modal.
             * Otherwise hidden.bs.modal may restore the old file.
             */
            destroyQrCropper();

            if (cropData.sourceUrl) {

                URL.revokeObjectURL(
                    cropData.sourceUrl
                );
            }

            pendingQrCrop = null;

            qrCropModal.hide();

        }, "image/png");
    }

    // ==========================================
    // USD AND KHR QR FILE INPUTS
    // ==========================================

    qrSettings.forEach(config => {

        const input = getElement(config.input);

        input?.addEventListener("change", function () {

            const file = this.files?.[0];

            if (!file) return;

            if (!validateImage(
                file,
                config.label + " QR code"
            )) {

                restorePreviousQrFile(config);
                return;
            }

            openQrCropper(file, config);
        });
    });

    // ==========================================
    // QR CROP CONTROLS
    // ==========================================

    getElement("qrCropZoomIn")?.addEventListener(
        "click",
        function () {

            cropper?.zoom(0.1);
        }
    );

    getElement("qrCropZoomOut")?.addEventListener(
        "click",
        function () {

            cropper?.zoom(-0.1);
        }
    );

    getElement("qrCropReset")?.addEventListener(
        "click",
        function () {

            cropper?.reset();
        }
    );

    getElement("applyQrCropButton")?.addEventListener(
        "click",
        applyQrCrop
    );

    // ==========================================
    // CANCEL QR CROP
    // ==========================================

    getElement("cancelQrCropButton")?.addEventListener(
        "click",
        function () {

            if (pendingQrCrop) {

                restorePreviousQrFile(
                    pendingQrCrop.config
                );
            }
        }
    );

    // ==========================================
    // MODAL CLOSED EVENT
    // ==========================================

    qrCropModalElement?.addEventListener(
        "hidden.bs.modal",
        function () {

            /*
             * If a crop is still pending, the user
             * cancelled or closed the modal.
             *
             * If Apply Crop was successful,
             * pendingQrCrop is already null.
             */
            if (pendingQrCrop) {

                restorePreviousQrFile(
                    pendingQrCrop.config
                );
            }

            closeQrCropper();
        }
    );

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
    // PRINT INVOICE PREVIEW
    // ==========================================

    getElement("printInvoicePreviewButton")?.addEventListener(
        "click",
        function () {

            if (!frameReady) {

                alert(
                    "Please wait for the invoice preview to load."
                );

                return;
            }

            designFrame.contentWindow?.focus();

            designFrame.contentWindow?.print();
        }
    );

    // ==========================================
    // SAVE TEMPLATE
    // ==========================================

    const saveTemplateButton = getElement(
        "saveTemplateButton"
    );

    form.addEventListener(
        "submit",
        function (event) {

            const templateName = getValue("templateName");

            if (!templateName) {

                event.preventDefault();

                alert("Please enter a template name.");

                getElement("templateName")?.focus();

                return;
            }

            if (saveTemplateButton) {

                saveTemplateButton.disabled = true;

                saveTemplateButton.innerHTML =
                    '<span class="spinner-border spinner-border-sm me-2"></span>' +
                    'Saving...';
            }
        }
    );

    // ==========================================
    // RESET CUSTOMIZATION
    // ==========================================

    getElement("resetCustomizeButton")?.addEventListener(
        "click",
        function () {

            const confirmed = confirm(
                "Reset all customization settings to their original saved values?"
            );

            if (!confirmed) return;

            // Close and clean up the crop modal.
            if (qrCropModal) {
                qrCropModal.hide();
            }

            if (pendingQrCrop) {

                restorePreviousQrFile(
                    pendingQrCrop.config
                );
            }

            closeQrCropper();

            form.reset();

            // Restore original business logo.
            if (businessLogoUrl?.startsWith("blob:")) {

                URL.revokeObjectURL(businessLogoUrl);
            }

            businessLogoUrl =
                originalImageUrls.logo || null;

            // Restore original QR images.
            qrSettings.forEach(config => {

                const type = config.type;

                if (qrObjectUrls[type]) {

                    URL.revokeObjectURL(
                        qrObjectUrls[type]
                    );

                    qrObjectUrls[type] = null;
                }

                acceptedQrFiles[type] = null;

                const input = getElement(config.input);
                const preview = getElement(config.preview);
                const empty = getElement(config.empty);

                const originalUrl =
                    originalImageUrls[type];

                if (input) {
                    input.value = "";
                }

                if (preview) {

                    if (originalUrl) {

                        preview.src = originalUrl;
                        preview.hidden = false;

                    } else {

                        preview.removeAttribute("src");
                        preview.hidden = true;
                    }
                }

                if (empty) {
                    empty.hidden = Boolean(originalUrl);
                }
            });

            if (colorValue && primaryColor) {

                colorValue.textContent =
                    primaryColor.value.toUpperCase();
            }

            sendCustomization();
        }
    );

    // ==========================================
    // CLEAN UP TEMPORARY IMAGE URLS
    // ==========================================

    window.addEventListener("beforeunload", function () {

        if (businessLogoUrl?.startsWith("blob:")) {

            URL.revokeObjectURL(businessLogoUrl);
        }

        Object.values(qrObjectUrls).forEach(url => {

            if (url?.startsWith("blob:")) {

                URL.revokeObjectURL(url);
            }
        });

        if (pendingQrCrop?.sourceUrl) {

            URL.revokeObjectURL(
                pendingQrCrop.sourceUrl
            );
        }

        destroyQrCropper();
    });

    // ==========================================
    // INITIALIZE
    // ==========================================

    if (primaryColor && colorValue) {

        colorValue.textContent =
            primaryColor.value.toUpperCase();
    }

    loadSelectedDesign();

    updatePreviewScale();

});
