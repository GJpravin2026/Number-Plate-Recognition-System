/* common.js
   Shared helpers used across every page: dark mode toggle, mobile sidebar
   toggle, a global alert box, and a full-screen loading overlay. */

(function () {
    const root = document.documentElement;
    const themeToggle = document.getElementById("themeToggle");
    const sidebarToggle = document.getElementById("sidebarToggle");
    const sidebar = document.querySelector(".sidebar");

    // ---- Dark mode ----
    const savedTheme = localStorage.getItem("npr_theme") || "light";
    root.setAttribute("data-theme", savedTheme);
    updateThemeIcon(savedTheme);

    if (themeToggle) {
        themeToggle.addEventListener("click", () => {
            const current = root.getAttribute("data-theme");
            const next = current === "dark" ? "light" : "dark";
            root.setAttribute("data-theme", next);
            localStorage.setItem("npr_theme", next);
            updateThemeIcon(next);
        });
    }

    function updateThemeIcon(theme) {
        if (!themeToggle) return;
        const icon = themeToggle.querySelector("i");
        icon.className = theme === "dark" ? "fa-solid fa-sun" : "fa-solid fa-moon";
    }

    // ---- Mobile sidebar ----
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener("click", () => sidebar.classList.toggle("open"));
    }
})();

/* ---------- Global alert box ---------- */
function showAlert(message, type = "info") {
    const box = document.getElementById("globalAlert");
    if (!box) return;
    const icons = { error: "fa-circle-exclamation", success: "fa-circle-check", info: "fa-circle-info" };
    box.className = `alert-box ${type}`;
    box.innerHTML = `<i class="fa-solid ${icons[type] || icons.info}"></i><span>${message}</span>`;
    box.style.display = "flex";
    box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    if (type !== "error") {
        setTimeout(() => { box.style.display = "none"; }, 5000);
    }
}

function hideAlert() {
    const box = document.getElementById("globalAlert");
    if (box) box.style.display = "none";
}

/* ---------- Loading overlay ---------- */
function showLoading(text = "Processing, please wait...") {
    const overlay = document.getElementById("loadingOverlay");
    const label = document.getElementById("loadingText");
    if (label) label.textContent = text;
    if (overlay) overlay.style.display = "flex";
}

function hideLoading() {
    const overlay = document.getElementById("loadingOverlay");
    if (overlay) overlay.style.display = "none";
}

/* ---------- Small utility ---------- */
function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}
