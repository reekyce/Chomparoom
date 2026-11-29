
document.addEventListener("DOMContentLoaded", function () {

    // ==============================
    // MODAL ELEMENTS
    // ==============================

    const viewModalElement = document.getElementById("viewRoomModal");
    const editModalElement = document.getElementById("editRoomModal");

    if (
        !viewModalElement ||
        !editModalElement ||
        typeof bootstrap === "undefined"
    ) {
        console.error("Room modal elements or Bootstrap JS are missing.");
        return;
    }

    const viewModal = bootstrap.Modal.getOrCreateInstance(viewModalElement);
    const editModal = bootstrap.Modal.getOrCreateInstance(editModalElement);

    // ==============================
    // FORM AND BUTTON ELEMENTS
    // ==============================

    const deleteRoomForm = document.getElementById("deleteRoomForm");
    const editRoomForm = document.getElementById("editRoomForm");

    const openEditButton = document.getElementById("openEditRoom");
    const openBookingButton = document.getElementById("openBooking");

    let selectedRoom = null;

    // ==============================
    // HELPER FUNCTIONS
    // ==============================

    function getElement(id) {
        return document.getElementById(id);
    }

    function setText(id, value) {
        const element = getElement(id);

        if (element) {
            element.textContent = value ?? "";
        }
    }

    function setValue(id, value) {
        const element = getElement(id);

        if (element) {
            element.value = value ?? "";
        }
    }

    function money(value) {
        const number = Number(value || 0);

        return "$" + number.toLocaleString("en-US", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    const statusLabels = {
        Available: "ទំនេរ",
        Occupied: "មានអ្នកជួល",
        Maintenance: "កំពុងថែទាំ"
    };

    // ==============================
    // SWITCH MODAL
    // ==============================

    function switchModal(currentModalElement, nextModal) {

        currentModalElement.addEventListener(
            "hidden.bs.modal",
            function () {
                nextModal.show();
            },
            { once: true }
        );

        const currentModal =
            bootstrap.Modal.getOrCreateInstance(currentModalElement);

        currentModal.hide();
    }

    // ==============================
    // OPEN VIEW ROOM MODAL
    // ==============================

    viewModalElement.addEventListener("show.bs.modal", function (event) {

        const button = event.relatedTarget;

        if (!button || !button.classList.contains("room-card")) {
            return;
        }

        selectedRoom = {
            id: button.dataset.roomId,
            number: button.dataset.roomNumber,
            name: button.dataset.roomName,
            floor: button.dataset.floor,
            capacity: button.dataset.capacity,
            rent: button.dataset.rent,
            water: button.dataset.water,
            electricity: button.dataset.electricity,
            status: button.dataset.status,
            description: button.dataset.description
        };

        // Display room information
        setText("viewRoomNumber", selectedRoom.number);
        setText("viewNumber", selectedRoom.number);
        setText("viewFloor", "ជាន់ទី " + selectedRoom.floor);
        setText("viewRent", money(selectedRoom.rent));
        setText("viewCapacity", selectedRoom.capacity + " នាក់");
        setText("viewWater", selectedRoom.water + " m³");
        setText("viewElectricity", selectedRoom.electricity + " kWh");

        setText(
            "viewStatus",
            statusLabels[selectedRoom.status] || selectedRoom.status
        );

        setText(
            "viewDescription",
            selectedRoom.description || "មិនមានការពិពណ៌នា"
        );

        // Set delete form URL
        if (deleteRoomForm) {
            deleteRoomForm.action =
                "/rooms/delete/" + encodeURIComponent(selectedRoom.id);
        }

        // Enable booking only for available rooms
        if (openBookingButton) {
            openBookingButton.disabled =
                selectedRoom.status !== "Available";
        }

    });

    // ==============================
    // OPEN EDIT ROOM MODAL
    // ==============================

    if (openEditButton) {

        openEditButton.addEventListener("click", function () {

            if (!selectedRoom) {
                return;
            }

            if (editRoomForm) {
                editRoomForm.action =
                    "/rooms/edit/" + encodeURIComponent(selectedRoom.id);
            }

            setValue("editRoomNumber", selectedRoom.number);
            setValue("editRoomName", selectedRoom.name);
            setValue("editFloor", selectedRoom.floor);
            setValue("editRent", selectedRoom.rent);
            setValue("editCapacity", selectedRoom.capacity);
            setValue("editWater", selectedRoom.water);
            setValue("editElectricity", selectedRoom.electricity);
            setValue("editStatus", selectedRoom.status);
            setValue("editDescription", selectedRoom.description);

            switchModal(viewModalElement, editModal);

        });

    }

    // ==============================
    // GO TO ADD BOOKING PAGE
    // ==============================

    if (openBookingButton) {

        openBookingButton.addEventListener("click", function () {

            if (!selectedRoom) {
                alert("សូមជ្រើសរើសបន្ទប់ជាមុនសិន។");
                return;
            }

            if (selectedRoom.status !== "Available") {
                alert("បន្ទប់នេះមិនអាចកក់បានទេ។");
                return;
            }

            // Navigate to booking page with selected room ID
            const bookingUrl =
                "/bookings/add?room_id=" +
                encodeURIComponent(selectedRoom.id);

            window.location.href = bookingUrl;

        });

    }

});
