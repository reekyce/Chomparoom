
document.addEventListener("DOMContentLoaded", function () {

    // Get dashboard data from the HTML template
    const dataElement = document.getElementById("dashboard-chart-data");

    if (!dataElement) {
        console.error("Dashboard chart data was not found.");
        return;
    }

    if (typeof Chart === "undefined") {
        console.error("Chart.js could not be loaded.");
        return;
    }

    let dashboardData;

    try {
        dashboardData = JSON.parse(dataElement.textContent);
    } catch (error) {
        console.error("Could not read dashboard chart data:", error);
        return;
    }

    const root = document.documentElement;

    function isDarkMode() {
        return root.getAttribute("data-theme") === "dark";
    }

    function getChartColors() {
        return {
            text: isDarkMode() ? "#e5e7eb" : "#475569",
            grid: isDarkMode() ? "#374151" : "#e5e7eb",
            tooltip: isDarkMode() ? "#1f2937" : "#ffffff"
        };
    }


    // ==========================================
    // REVENUE AND EXPENSE CHART
    // ==========================================

    const financialCanvas = document.getElementById("financialChart");

    if (financialCanvas) {

        const colors = getChartColors();

        new Chart(financialCanvas, {

            type: "line",

            data: {
                labels: dashboardData.financial_labels,

                datasets: [
                    {
                        label: "Revenue",
                        data: dashboardData.revenue,

                        borderColor: "#16a34a",
                        backgroundColor: "rgba(22, 163, 74, 0.12)",

                        borderWidth: 2,
                        tension: 0.35,
                        fill: true,

                        pointRadius: 4,
                        pointHoverRadius: 6
                    },

                    {
                        label: "Expenses",
                        data: dashboardData.expenses,

                        borderColor: "#dc2626",
                        backgroundColor: "rgba(220, 38, 38, 0.08)",

                        borderWidth: 2,
                        tension: 0.35,
                        fill: true,

                        pointRadius: 4,
                        pointHoverRadius: 6
                    }
                ]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                interaction: {
                    intersect: false,
                    mode: "index"
                },

                plugins: {
                    legend: {
                        position: "top",

                        labels: {
                            color: colors.text,
                            usePointStyle: true,
                            padding: 20
                        }
                    },

                    tooltip: {
                        backgroundColor: colors.tooltip,
                        titleColor: colors.text,
                        bodyColor: colors.text,

                        callbacks: {
                            label: function (context) {
                                return context.dataset.label
                                    + ": $"
                                    + Number(context.raw).toFixed(2);
                            }
                        }
                    }
                },

                scales: {
                    x: {
                        ticks: {
                            color: colors.text
                        },

                        grid: {
                            color: colors.grid
                        }
                    },

                    y: {
                        beginAtZero: true,

                        ticks: {
                            color: colors.text,

                            callback: function (value) {
                                return "$" + value;
                            }
                        },

                        grid: {
                            color: colors.grid
                        }
                    }
                }
            }
        });
    }


    // ==========================================
    // ROOM STATUS DOUGHNUT CHART
    // ==========================================

    const roomCanvas = document.getElementById("roomStatusChart");

    if (roomCanvas) {

        const roomValues = [
            dashboardData.available_rooms,
            dashboardData.occupied_rooms,
            dashboardData.maintenance_rooms
        ];

        new Chart(roomCanvas, {

            type: "doughnut",

            data: {
                labels: [
                    "Available",
                    "Occupied",
                    "Maintenance"
                ],

                datasets: [{
                    data: roomValues,

                    backgroundColor: [
                        "#16a34a",
                        "#f59e0b",
                        "#dc2626"
                    ],

                    borderWidth: 0,
                    hoverOffset: 6
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                cutout: "68%",

                plugins: {
                    legend: {
                        display: false
                    },

                    tooltip: {
                        callbacks: {
                            label: function (context) {
                                return context.label + ": " + context.raw;
                            }
                        }
                    }
                }
            }
        });
    }

});
