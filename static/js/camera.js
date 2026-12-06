/* camera.js
   Controls the live webcam feature: start/stop the server-side camera,
   show the MJPEG stream, and capture+recognise a single frame. */

(function () {
    const startBtn = document.getElementById("startCameraBtn");
    const stopBtn = document.getElementById("stopCameraBtn");
    const captureBtn = document.getElementById("captureBtn");
    const statusBadge = document.getElementById("cameraStatusBadge");
    const streamImg = document.getElementById("cameraStream");
    const offlineMsg = document.getElementById("cameraOfflineMsg");

    startBtn.addEventListener("click", async () => {
        hideAlert();
        showLoading("Starting camera...");
        try {
            const res = await fetch("/api/camera/start", { method: "POST" });
            const data = await res.json();
            hideLoading();
            if (!data.success) {
                showAlert(data.error, "error");
                return;
            }
            setCameraActive(true);
        } catch (err) {
            hideLoading();
            showAlert("Failed to start camera: " + err.message, "error");
        }
    });

    stopBtn.addEventListener("click", async () => {
        try {
            await fetch("/api/camera/stop", { method: "POST" });
        } finally {
            setCameraActive(false);
        }
    });

    captureBtn.addEventListener("click", async () => {
        hideAlert();
        showLoading("Capturing frame and running detection + OCR...");
        try {
            const res = await fetch("/api/camera/capture", { method: "POST" });
            const data = await res.json();
            hideLoading();
            renderCamResult(data);
        } catch (err) {
            hideLoading();
            showAlert("Capture failed: " + err.message, "error");
        }
    });

    function setCameraActive(active) {
        startBtn.disabled = active;
        stopBtn.disabled = !active;
        captureBtn.disabled = !active;
        statusBadge.textContent = active ? "Camera Active" : "Camera Off";
        statusBadge.className = "badge " + (active ? "badge-green" : "badge-gray");

        if (active) {
            streamImg.src = "/video_feed?t=" + Date.now();
            streamImg.style.display = "block";
            offlineMsg.style.display = "none";
        } else {
            streamImg.removeAttribute("src");
            streamImg.style.display = "none";
            offlineMsg.style.display = "flex";
        }
    }

    function renderCamResult(data) {
        const emptyBox = document.getElementById("camResultEmpty");
        const contentBox = document.getElementById("camResultContent");

        if (!data.success) {
            showAlert(data.error || "Could not recognise a plate in the captured frame.", "error");
            return;
        }

        showAlert("Plate captured and recognised!", "success");
        emptyBox.style.display = "none";
        contentBox.style.display = "block";

        document.getElementById("camCroppedImg").src = data.cropped_image_path;
        document.getElementById("camPlateText").textContent = data.display_plate || data.plate_number;
        document.getElementById("camConfidence").textContent = (data.confidence * 100).toFixed(1) + "%";

        const banner = document.getElementById("camPlateBanner");
        const validTag = document.getElementById("camValidTag");
        if (data.is_valid_indian_plate) {
            banner.classList.remove("invalid");
            validTag.innerHTML = `<i class="fa-solid fa-circle-check"></i> <span>Valid Indian plate (${escapeHtml(data.state_name || data.state_code)})</span>`;
        } else {
            banner.classList.add("invalid");
            validTag.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> <span>Does not match a standard Indian plate format</span>';
        }
    }

    // Reflect actual camera state on page load (in case of a refresh)
    fetch("/api/camera/status").then(r => r.json()).then(d => setCameraActive(d.active));
})();
