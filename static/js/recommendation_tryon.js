// ==========================================
// FACESHAPE - RECOMMENDATION PAGE VIRTUAL TRY-ON
// ==========================================

(function () {
    "use strict";

    if (!window.FaceShapeTryOn) return;

    const section = document.getElementById("recTryOnSection");
    const canvas = document.getElementById("recTryOnCanvas");
    const activeLabel = document.getElementById("recTryOnActiveLabel");
    const scaleRange = document.getElementById("recTryOnScaleRange");
    const scaleValue = document.getElementById("recTryOnScaleValue");
    const offsetYRange = document.getElementById("recTryOnOffsetYRange");
    const offsetYValue = document.getElementById("recTryOnOffsetYValue");
    const resetBtn = document.getElementById("recTryOnResetBtn");
    const downloadBtn = document.getElementById("recDownloadTryOnBtn");
    const framePillBar = document.getElementById("recTryOnPills");
    const tryButtons = Array.from(document.querySelectorAll(".frame-tryon-btn"));

    const savedState = window.FaceShapeTryOn.loadState();

    // Preload semua overlay yang ada di halaman
    const dataEl = document.getElementById("recFramesData");
    let allFrames = [];
    if (dataEl) {
        try {
            allFrames = JSON.parse(dataEl.textContent || "[]");
            window.FaceShapeTryOn.preloadOverlays(allFrames);
        } catch (err) {
            console.warn("Gagal membaca katalog frame rekomendasi:", err);
        }
    }

    if (!savedState || !section || !canvas) {
        // Jika belum ada foto tersimpan di sessionStorage, arahkan tombol "Coba di Wajahmu" ke /deteksi
        tryButtons.forEach((btn) => {
            btn.textContent = "Ambil Foto untuk Try-On";
            btn.addEventListener("click", () => {
                window.location.href = "/deteksi";
            });
        });
        return;
    }

    let adjustments = {
        scale: savedState.adjustments?.scale ?? 1.0,
        offsetY: savedState.adjustments?.offsetY ?? 0,
    };

    // Cari frame awal: frame terakhir dipilih di /deteksi, atau rekomendasi pertama
    const firstCardBtn = tryButtons[0];
    let selectedFrame = {
        name: savedState.selectedFrame || firstCardBtn?.dataset.frameName || "",
        overlay_url: "",
    };

    const matchedFrame = allFrames.find((f) => f.name === selectedFrame.name);
    if (matchedFrame) {
        selectedFrame.overlay_url = matchedFrame.overlay_url;
    } else if (firstCardBtn) {
        selectedFrame = {
            name: firstCardBtn.dataset.frameName || "",
            overlay_url: firstCardBtn.dataset.overlayUrl || "",
        };
    }

    function syncSliderUI() {
        if (scaleRange) scaleRange.value = String(Math.round(adjustments.scale * 100));
        if (scaleValue) scaleValue.textContent = `${Math.round(adjustments.scale * 100)}%`;
        if (offsetYRange) offsetYRange.value = String(Math.round(adjustments.offsetY));
        if (offsetYValue) {
            const v = Math.round(adjustments.offsetY);
            offsetYValue.textContent = `${v > 0 ? "+" : ""}${v} px`;
        }
    }

    function syncActiveButtons() {
        tryButtons.forEach((btn) => {
            const isActive = btn.dataset.frameName === selectedFrame.name;
            btn.classList.toggle("active", isActive);
            btn.textContent = isActive ? "Sedang Dicoba ✓" : "Coba di Wajahmu";
        });

        if (framePillBar) {
            framePillBar.querySelectorAll(".tryon-pill").forEach((pill) => {
                pill.classList.toggle("active", (pill.dataset.frameName || "") === selectedFrame.name);
            });
        }

        if (activeLabel) {
            activeLabel.textContent = selectedFrame.name
                ? `Frame aktif: ${selectedFrame.name}`
                : "Frame aktif: Tanpa Kacamata";
        }
    }

    async function renderPreview() {
        syncActiveButtons();
        try {
            await window.FaceShapeTryOn.renderComposite(
                canvas,
                savedState.photo,
                savedState.anchors,
                selectedFrame.overlay_url,
                selectedFrame.name,
                adjustments
            );
            window.FaceShapeTryOn.saveState({
                ...savedState,
                selectedFrame: selectedFrame.name,
                adjustments,
            });
        } catch (err) {
            console.error("Recommendation Try-On Render Error:", err);
        }
    }

    tryButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            selectedFrame = {
                name: btn.dataset.frameName || "",
                overlay_url: btn.dataset.overlayUrl || "",
            };
            renderPreview();
            section.scrollIntoView({ behavior: "smooth", block: "start" });
        });
    });

    if (framePillBar) {
        framePillBar.addEventListener("click", (event) => {
            const pill = event.target.closest(".tryon-pill");
            if (!pill) return;
            selectedFrame = {
                name: pill.dataset.frameName || "",
                overlay_url: pill.dataset.overlayUrl || "",
            };
            renderPreview();
        });
    }

    if (scaleRange) {
        scaleRange.addEventListener("input", () => {
            adjustments.scale = Number(scaleRange.value) / 100.0;
            syncSliderUI();
            renderPreview();
        });
    }

    if (offsetYRange) {
        offsetYRange.addEventListener("input", () => {
            adjustments.offsetY = Number(offsetYRange.value);
            syncSliderUI();
            renderPreview();
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener("click", () => {
            adjustments = { scale: 1.0, offsetY: 0 };
            syncSliderUI();
            renderPreview();
        });
    }

    if (downloadBtn) {
        downloadBtn.addEventListener("click", () => {
            window.FaceShapeTryOn.downloadCanvas(canvas, selectedFrame.name);
        });
    }

    // Tampilkan panel Try-On dan render pratinjau awal
    section.hidden = false;
    syncSliderUI();
    renderPreview();
})();
