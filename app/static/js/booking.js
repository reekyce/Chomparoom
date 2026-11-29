
document.addEventListener("DOMContentLoaded", function () {

    const roomSelect = document.getElementById("room_id");
    const rentPreview = document.getElementById("monthly_rent_preview");

    const roomSummary = document.getElementById("room_summary");
    const summaryRoom = document.getElementById("summary_room");
    const summaryFloor = document.getElementById("summary_floor");
    const summaryRent = document.getElementById("summary_rent");

    if (!roomSelect) return;

    function updateRoomInformation() {

        const selectedOption = roomSelect.options[
            roomSelect.selectedIndex
        ];

        if (!selectedOption || !selectedOption.value) {

            rentPreview.value = "";
            roomSummary.hidden = true;

            return;
        }

        const rent = selectedOption.dataset.rent || "0";
        const floor = selectedOption.dataset.floor || "";
        const roomNumber = selectedOption.textContent.trim().split("-")[0].trim();

        const rentNumber = Number(rent);

        rentPreview.value = "$" + rentNumber.toLocaleString(
            "en-US",
            {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }
        );

        summaryRoom.textContent = roomNumber;
        summaryFloor.textContent = floor;

        summaryRent.textContent = "$" + rentNumber.toLocaleString(
            "en-US",
            {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }
        );

        roomSummary.hidden = false;
    }

    roomSelect.addEventListener(
        "change",
        updateRoomInformation
    );

    // Show selected room information on page load.
    updateRoomInformation();

});
