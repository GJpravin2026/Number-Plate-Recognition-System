/* history.js
   Filter/search (via page navigation with query params for simplicity and
   reliability), plus AJAX single-row delete and clear-all. */

(function () {
    const searchInput = document.getElementById("searchInput");
    const statusFilter = document.getElementById("statusFilter");
    const sourceFilter = document.getElementById("sourceFilter");
    const applyBtn = document.getElementById("applyFilters");
    const clearAllBtn = document.getElementById("clearAllBtn");

    function buildUrlAndGo() {
        const params = new URLSearchParams();
        if (searchInput.value.trim()) params.set("search", searchInput.value.trim());
        if (statusFilter.value) params.set("status", statusFilter.value);
        if (sourceFilter.value) params.set("source", sourceFilter.value);
        window.location.href = "/history?" + params.toString();
    }

    applyBtn.addEventListener("click", buildUrlAndGo);
    searchInput.addEventListener("keydown", (e) => { if (e.key === "Enter") buildUrlAndGo(); });

    document.addEventListener("click", async (e) => {
        const btn = e.target.closest(".delete-row-btn");
        if (!btn) return;

        const id = btn.dataset.id;
        if (!confirm(`Delete record #${id}? This cannot be undone.`)) return;

        try {
            const res = await fetch(`/api/history/${id}`, { method: "DELETE" });
            const data = await res.json();
            if (data.success) {
                const row = document.getElementById(`row-${id}`);
                if (row) row.remove();
                showAlert("Record deleted.", "success");
            } else {
                showAlert(data.error || "Could not delete record.", "error");
            }
        } catch (err) {
            showAlert("Delete failed: " + err.message, "error");
        }
    });

    clearAllBtn.addEventListener("click", async () => {
        if (!confirm("This will permanently delete ALL detection history. Continue?")) return;
        try {
            const res = await fetch("/api/history/clear", { method: "DELETE" });
            const data = await res.json();
            if (data.success) {
                showAlert("All history cleared.", "success");
                setTimeout(() => window.location.reload(), 800);
            }
        } catch (err) {
            showAlert("Failed to clear history: " + err.message, "error");
        }
    });
})();
