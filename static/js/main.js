document.addEventListener("DOMContentLoaded", function () {
    // Auto-dismiss flash alerts after 5 seconds
    const alerts = document.querySelectorAll(".alert.auto-dismiss");
    alerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            bsAlert.close();
        }, 5000);
    });
});
