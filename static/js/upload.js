/* upload.js
   Handles drag-and-drop / file-picker upload, preview, and calling the
   /api/upload endpoint, then rendering the recognition result. */

(function () {
    const dropzone = document.getElementById("dropzone");
    const fileInput = document.getElementById("fileInput");
    const previewRow = document.getElementById("previewRow");
    const previewImg = document.getElementById("previewImg");
    const fileNameEl = document.getElementById("fileName");
    const uploadForm = document.getElementById("uploadForm");
    const resetBtn = document.getElementById("resetBtn");
    const resultSection = document.getElementById("resultSection");

    let selectedFile = null;

    dropzone.addEventListener("click", () => fileInput.click());

    dropzone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
    });
    dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
    dropzone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
        if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
    });

    fileInput.addEventListener("change", () => {
        if (fileInput.files.length) handleFile(fileInput.files[0]);
    });

    function handleFile(file) {
        const allowed = ["image/jpeg", "image/png", "image/bmp"];
        if (!allowed.includes(file.type)) {
            showAlert("Unsupported file type. Please upload a JPG, PNG, or BMP image.", "error");
            return;
        }
        selectedFile = file;
        fileNameEl.textContent = file.name;
        const reader = new FileReader();
        reader.onload = (e) => { previewImg.src = e.target.result; };
        reader.readAsDataURL(file);

        dropzone.style.display = "none";
        previewRow.style.display = "block";
        hideAlert();
        resultSection.style.display = "none";
    }

    resetBtn.addEventListener("click", () => {
        selectedFile = null;
        fileInput.value = "";
        dropzone.style.display = "block";
        previewRow.style.display = "none";
        resultSection.style.display = "none";
        hideAlert();
    });

    uploadForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        if (!selectedFile) {
            showAlert("Please select an image first.", "error");
            return;
        }

        hideAlert();
        showLoading("Detecting plate region and running OCR...");

        const formData = new FormData();
        formData.append("image", selectedFile);

        try {
            const response = await fetch("/api/upload", { method: "POST", body: formData });
            const data = await response.json();
            hideLoading();
            renderResult(data);
        } catch (err) {
            hideLoading();
            showAlert("Something went wrong while contacting the server: " + err.message, "error");
        }
    });

    function renderResult(data) {
        if (!data.success) {
            showAlert(data.error || "Could not recognise a number plate in this image.", "error");
            if (data.original_image_path) {
                resultSection.style.display = "block";
                document.getElementById("imgOriginal").src = data.original_image_path;
                document.getElementById("imgCropped").src = data.cropped_image_path || "";
                document.getElementById("imgProcessed").src = data.processed_image_path || "";
                document.getElementById("plateResultBanner").classList.add("invalid");
                document.getElementById("resultPlateText").textContent = "No plate read";
                document.getElementById("resultConfidence").textContent = "—";
                document.getElementById("resultValidTag").innerHTML =
                    '<i class="fa-solid fa-circle-exclamation"></i> <span>Recognition failed</span>';
                document.getElementById("methodNote").textContent =
                    "Detection method: " + (data.detection_method || "none") +
                    ". OpenCV located a candidate region but EasyOCR could not confidently read the characters, or no plate-like region was found at all.";
            }
            return;
        }

        showAlert("Plate recognised successfully!", "success");
        resultSection.style.display = "block";

        document.getElementById("imgOriginal").src = data.annotated_image_path || data.original_image_path;
        document.getElementById("imgCropped").src = data.cropped_image_path;
        document.getElementById("imgProcessed").src = data.processed_image_path;

        document.getElementById("resultPlateText").textContent = data.display_plate || data.plate_number;
        document.getElementById("resultConfidence").textContent = (data.confidence * 100).toFixed(1) + "%";

        const banner = document.getElementById("plateResultBanner");
        const validTag = document.getElementById("resultValidTag");
        if (data.is_valid_indian_plate) {
            banner.classList.remove("invalid");
            validTag.classList.remove("invalid");
            validTag.innerHTML = `<i class="fa-solid fa-circle-check"></i> <span>Valid Indian plate format (${escapeHtml(data.state_name || data.state_code)})</span>`;
        } else {
            banner.classList.add("invalid");
            validTag.classList.add("invalid");
            validTag.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> <span>Text read, but does not match a standard Indian plate format</span>';
        }

        document.getElementById("methodNote").textContent =
            "Detection method: " + data.detection_method +
            ". OpenCV was used only to locate/crop/clean the plate region — the character text above was produced by the EasyOCR AI model.";
    }
})();
