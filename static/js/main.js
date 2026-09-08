/**
 * Global JS for the AI-Based Deepfake Detection System.
 *
 * Page-specific upload/preview/drag-and-drop behaviour lives inline in
 * analyze_image.html and analyze_video.html (each page has its own
 * #dropZone / #imagePreview / #videoPreview elements and a small script
 * block at the bottom of the template). This file is for behaviour shared
 * across every page — currently just auto-dismissing alerts.
 */
document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll(".alert").forEach(function (alertEl) {
        setTimeout(function () {
            if (window.bootstrap && window.bootstrap.Alert) {
                window.bootstrap.Alert.getOrCreateInstance(alertEl).close();
            }
        }, 6000);
    });
});
