
const invoiceTranslations = {
    en: {
        back: "Back",
        print: "Print",
        download: "Download PDF",
        invoice: "INVOICE",
        bill_to: "BILL TO",
        invoice_details: "INVOICE DETAILS",
        invoice_date: "Invoice Date",
        due_date: "Due Date",
        booking_code: "Booking Code",
        room: "Room",
        billing_period: "Billing Period:",
        description: "Description",
        amount: "Amount (USD)",
        room_rent: "Room Rent",
        water: "Water",
        electricity: "Electricity",
        garbage: "Garbage Charge",
        subtotal: "Total Charges",
        total: "TOTAL",
        amount_paid: "Amount Paid",
        balance_due: "Balance Due",
        thank_you: "Thank you!",
        footer_note:
            "Thank you for choosing our rental service. Please contact us if you have any questions.",
        authorized_signature: "Authorized Signature"
    },

    km: {
        back: "ត្រឡប់ក្រោយ",
        print: "បោះពុម្ព",
        download: "ទាញយក PDF",
        invoice: "វិក្កយបត្រ",
        bill_to: "ព័ត៌មានអ្នកជួល",
        invoice_details: "ព័ត៌មានវិក្កយបត្រ",
        invoice_date: "កាលបរិច្ឆេទវិក្កយបត្រ",
        due_date: "ថ្ងៃផុតកំណត់",
        booking_code: "លេខកូដការកក់",
        room: "បន្ទប់",
        billing_period: "រយៈពេលគិតថ្លៃ៖",
        description: "បរិយាយ",
        amount: "ចំនួនទឹកប្រាក់ (USD)",
        room_rent: "ថ្លៃជួលបន្ទប់",
        water: "ទឹក",
        electricity: "អគ្គិសនី",
        garbage: "ថ្លៃសំរាម",
        subtotal: "សរុបការគិតថ្លៃ",
        total: "សរុប",
        amount_paid: "ប្រាក់បានបង់",
        balance_due: "ប្រាក់នៅសល់ត្រូវបង់",
        thank_you: "សូមអរគុណ!",
        footer_note:
            "សូមអរគុណដែលបានជ្រើសរើសសេវាកម្មជួលបន្ទប់របស់យើង។",
        authorized_signature: "ហត្ថលេខាអ្នកមានសិទ្ធិ"
    }
};

function applyInvoiceLanguage() {
    let language = "en";

    try {
        language =
            localStorage.getItem("room-rental-language") || "en";
    } catch (error) {
        language = "en";
    }

    language = language === "km" ? "km" : "en";

    document.documentElement.lang = language;

    document.querySelectorAll("[data-i18n]").forEach(element => {
        const key = element.dataset.i18n;

        if (invoiceTranslations[language][key]) {
            element.textContent =
                invoiceTranslations[language][key];
        }
    });
}

applyInvoiceLanguage();
