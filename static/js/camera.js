// ==========================================
// FACESHAPE - CAMERA, AUTO CAPTURE, E17 SVM & VIRTUAL TRY-ON
// ==========================================

const video = document.getElementById("cameraVideo");
const canvas = document.getElementById("captureCanvas");
const liveTryOnCanvas = document.getElementById("liveTryOnCanvas");
const capturedImage = document.getElementById("capturedImage");

const cameraContainer = document.querySelector(".camera-container");
const faceOval = document.getElementById("faceOval");
const countdownOverlay = document.getElementById("countdownOverlay");
const countdownNumber = document.getElementById("countdownNumber");
const captureFlash = document.getElementById("captureFlash");

const autoCaptureToggle = document.getElementById("autoCaptureToggle");
const liveTryOnBar = document.getElementById("liveTryOnBar");
const liveTryOnPills = document.getElementById("liveTryOnPills");

const startCameraBtn = document.getElementById("startCameraBtn");
const captureBtn = document.getElementById("captureBtn");
const retakeBtn = document.getElementById("retakeBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const downloadTestPhotoBtn = document.getElementById("downloadTestPhotoBtn");

const cameraBadge = document.getElementById("cameraBadge");
const cameraMessage = document.getElementById("cameraMessage");
const statusMessage = document.getElementById("statusMessage");

const liveStatus = document.getElementById("liveStatus");
const statusIndicator = liveStatus.querySelector(".status-indicator");

const resultSection = document.getElementById("resultSection");
const recommendationBtn = document.getElementById("recommendationBtn");
const predictedShape = document.getElementById("predictedShape");
const predictedDescription = document.getElementById("predictedDescription");
const scoreList = document.getElementById("scoreList");
const newDetectionBtn = document.getElementById("newDetectionBtn");

// Post-Capture Try-On Studio Elements
const tryOnStudio = document.getElementById("tryOnStudio");
const tryOnCanvas = document.getElementById("tryOnCanvas");
const tryOnActiveLabel = document.getElementById("tryOnActiveLabel");
const tryOnFrameGrid = document.getElementById("tryOnFrameGrid");
const tryOnScaleRange = document.getElementById("tryOnScaleRange");
const tryOnScaleValue = document.getElementById("tryOnScaleValue");
const tryOnOffsetYRange = document.getElementById("tryOnOffsetYRange");
const tryOnOffsetYValue = document.getElementById("tryOnOffsetYValue");
const tryOnResetBtn = document.getElementById("tryOnResetBtn");
const downloadTryOnBtn = document.getElementById("downloadTryOnBtn");

const qualityChecks = document.createElement("div");
qualityChecks.id = "qualityChecks";
qualityChecks.className = "quality-checks";

liveStatus.insertAdjacentElement("afterend", qualityChecks);

const AUTO_CAPTURE_SECONDS = 3;

let cameraStream = null;
let qualityTimer = null;
let checkingFrame = false;
let latestQuality = null;
let capturedPhoto = null;
let isAnalyzing = false;

// Auto Capture Countdown State
let autoCaptureTimer = null;
let countdownRemaining = AUTO_CAPTURE_SECONDS;

// Live Try-On State
let selectedLiveFrame = { name: "", overlay_url: "" };

// Post-Capture Try-On Studio State
let tryOnAnchors = null;
let tryOnShape = null;
let tryOnAllFrames = [];
let selectedTryOnFrame = { name: "", overlay_url: "" };
let tryOnAdjustments = { scale: 1.0, offsetY: 0 };

const frameCanvas = document.createElement("canvas");
const frameContext = frameCanvas.getContext("2d");

// Preload initial overlay images for smooth live & post-capture switching
(function preloadInitialCatalog() {
    const dataEl = document.getElementById("initialFramesData");
    if (!dataEl || !window.FaceShapeTryOn) return;
    try {
        const frames = JSON.parse(dataEl.textContent || "[]");
        window.FaceShapeTryOn.preloadOverlays(frames);
    } catch (err) {
        console.warn("Gagal memuat katalog awal frame:", err);
    }
})();


// ==========================================
// STATUS & COUNTDOWN HELPERS
// ==========================================

function updateMainStatus(type, message) {
    statusMessage.textContent = message;
    statusIndicator.className = "status-indicator";
    if (type) {
        statusIndicator.classList.add(`status-${type}`);
    }
}

function cancelAutoCapture() {
    if (autoCaptureTimer !== null) {
        clearInterval(autoCaptureTimer);
        autoCaptureTimer = null;
    }
    countdownRemaining = AUTO_CAPTURE_SECONDS;
    if (countdownOverlay) {
        countdownOverlay.hidden = true;
    }
    if (faceOval) {
        faceOval.classList.remove("face-ready");
    }
}

function startAutoCaptureCountdown() {
    if (
        !autoCaptureToggle?.checked ||
        !cameraStream ||
        isAnalyzing ||
        capturedPhoto ||
        autoCaptureTimer !== null
    ) {
        return;
    }

    countdownRemaining = AUTO_CAPTURE_SECONDS;
    if (countdownNumber) {
        countdownNumber.textContent = String(countdownRemaining);
    }
    if (countdownOverlay) {
        countdownOverlay.hidden = false;
    }
    if (faceOval) {
        faceOval.classList.add("face-ready");
    }

    cameraMessage.textContent = `Posisi sudah pas! Mengambil foto otomatis dalam ${countdownRemaining} detik...`;

    autoCaptureTimer = setInterval(() => {
        if (
            !cameraStream ||
            !autoCaptureToggle?.checked ||
            !latestQuality ||
            !latestQuality.ready
        ) {
            cancelAutoCapture();
            return;
        }

        countdownRemaining -= 1;

        if (countdownRemaining <= 0) {
            cancelAutoCapture();
            capturePhoto({ autoAnalyze: true });
            return;
        }

        if (countdownNumber) {
            countdownNumber.textContent = String(countdownRemaining);
        }
        cameraMessage.textContent = `Posisi sudah pas! Mengambil foto otomatis dalam ${countdownRemaining} detik...`;
    }, 1000);
}

function triggerShutterFlash() {
    if (!captureFlash) return;
    captureFlash.classList.remove("flash-active");
    void captureFlash.offsetWidth;
    captureFlash.classList.add("flash-active");
}


// ==========================================
// RENDER QUALITY CHECKS
// ==========================================

function renderQualityChecks(data) {
    qualityChecks.innerHTML = "";
    if (!data.checks) return;

    data.checks.forEach((check) => {
        const item = document.createElement("div");
        item.className = `quality-check ${check.state}`;

        const indicator = document.createElement("span");
        indicator.className = "quality-dot";

        const content = document.createElement("div");
        content.className = "quality-content";

        const title = document.createElement("strong");
        title.textContent = check.label;

        const message = document.createElement("p");
        message.textContent = check.message;

        content.append(title, message);
        item.append(indicator, content);
        qualityChecks.appendChild(item);
    });
}


// ==========================================
// LIVE TRY-ON OVERLAY
// ==========================================

function updateLiveTryOnCanvas(anchors) {
    if (!window.FaceShapeTryOn || !liveTryOnCanvas) return;

    if (!cameraStream || !anchors || !selectedLiveFrame.overlay_url) {
        window.FaceShapeTryOn.clearLiveOverlay(liveTryOnCanvas);
        return;
    }

    window.FaceShapeTryOn.renderLiveOverlay(
        liveTryOnCanvas,
        anchors,
        selectedLiveFrame.overlay_url,
        selectedLiveFrame.name,
        window.FaceShapeTryOn.DEFAULT_ADJUSTMENTS
    );
}

if (liveTryOnPills) {
    liveTryOnPills.addEventListener("click", (event) => {
        const btn = event.target.closest(".tryon-pill");
        if (!btn) return;

        liveTryOnPills.querySelectorAll(".tryon-pill").forEach((el) => {
            el.classList.remove("active");
        });
        btn.classList.add("active");

        selectedLiveFrame = {
            name: btn.dataset.frameName || "",
            overlay_url: btn.dataset.overlayUrl || "",
        };

        if (latestQuality && latestQuality.face_detected && latestQuality.eyewear_anchors) {
            updateLiveTryOnCanvas(latestQuality.eyewear_anchors);
        } else {
            updateLiveTryOnCanvas(null);
        }
    });
}


// ==========================================
// REALTIME QUALITY CHECK
// ==========================================

async function checkFrameQuality() {
    if (
        !cameraStream ||
        checkingFrame ||
        video.readyState < 2 ||
        !video.videoWidth
    ) {
        return;
    }

    checkingFrame = true;

    try {
        frameCanvas.width = video.videoWidth;
        frameCanvas.height = video.videoHeight;

        // Gambar hanya video mentah (tanpa overlay kacamata) untuk kualitas & landmark akurat
        frameContext.drawImage(
            video,
            0,
            0,
            frameCanvas.width,
            frameCanvas.height
        );

        const imageData = frameCanvas.toDataURL("image/jpeg", 0.65);

        const response = await fetch("/api/quality", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: imageData }),
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Pemeriksaan wajah gagal.");
        }

        // Jika kamera sudah dimatikan selama request berjalan, abaikan hasil lama
        if (!cameraStream) return;

        latestQuality = result;
        renderQualityChecks(result);

        if (!result.face_detected) {
            captureBtn.disabled = true;
            cancelAutoCapture();
            updateLiveTryOnCanvas(null);
            updateMainStatus(
                "bad",
                "Wajah belum terdeteksi. Posisikan wajah di depan kamera."
            );
            return;
        }

        // Perbarui Live Try-On overlay jika user memilih kacamata
        updateLiveTryOnCanvas(result.eyewear_anchors || null);

        if (result.ready) {
            captureBtn.disabled = false;
            if (faceOval) {
                faceOval.classList.add("face-ready");
            }

            if (autoCaptureToggle?.checked) {
                updateMainStatus(
                    "good",
                    "Posisi wajah siap! Tahan sebentar untuk Auto Capture..."
                );
                startAutoCaptureCountdown();
            } else {
                cancelAutoCapture();
                if (faceOval) {
                    faceOval.classList.add("face-ready");
                }
                cameraMessage.textContent =
                    "Kondisi wajah sudah sesuai. Silakan tekan Ambil Foto.";
                updateMainStatus(
                    "good",
                    "Posisi wajah sudah bagus. Silakan ambil foto."
                );
            }
        } else {
            captureBtn.disabled = true;
            cancelAutoCapture();

            const problem = result.checks.find(
                (check) => check.blocking && check.state !== "good"
            );

            updateMainStatus(
                "warning",
                problem ? problem.message : "Perbaiki posisi wajah terlebih dahulu."
            );

            cameraMessage.textContent =
                "Tunggu sampai kondisi wajah memenuhi persyaratan.";
        }
    } catch (error) {
        console.error("Quality Check Error:", error);
        captureBtn.disabled = true;
        cancelAutoCapture();
        updateLiveTryOnCanvas(null);
        updateMainStatus(
            "bad",
            "Gagal memeriksa wajah. Periksa koneksi server."
        );
    } finally {
        checkingFrame = false;
    }
}

function startQualityMonitoring() {
    stopQualityMonitoring();
    checkFrameQuality();
    qualityTimer = setInterval(checkFrameQuality, 650);
}

function stopQualityMonitoring() {
    if (qualityTimer !== null) {
        clearInterval(qualityTimer);
        qualityTimer = null;
    }
}


// ==========================================
// START / STOP CAMERA
// ==========================================

async function startCamera() {
    try {
        if (!navigator.mediaDevices?.getUserMedia) {
            throw new Error("BROWSER_UNSUPPORTED");
        }

        cameraBadge.textContent = "Mengaktifkan...";
        updateMainStatus("warning", "Sedang mengaktifkan kamera.");

        cameraStream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: {
                facingMode: { ideal: "user" },
                width: { ideal: 1280 },
                height: { ideal: 720 },
            },
        });

        video.srcObject = cameraStream;
        await video.play();

        cameraContainer.classList.add("camera-active");
        cameraContainer.classList.remove("photo-captured");

        cameraBadge.textContent = "Kamera Aktif";
        startCameraBtn.textContent = "Matikan Kamera";

        startCameraBtn.hidden = false;
        captureBtn.hidden = false;
        captureBtn.disabled = true;

        retakeBtn.hidden = true;
        analyzeBtn.hidden = true;
        downloadTestPhotoBtn.hidden = true;
        if (liveTryOnBar) {
            liveTryOnBar.hidden = false;
        }

        qualityChecks.innerHTML = "";
        latestQuality = null;
        cancelAutoCapture();

        cameraMessage.textContent = autoCaptureToggle?.checked
            ? "Sedang memeriksa posisi wajah. Foto akan diambil otomatis saat posisi siap."
            : "Sedang memeriksa posisi wajah.";

        startQualityMonitoring();
    } catch (error) {
        console.error("Camera Error:", error);
        cameraBadge.textContent = "Kamera Tidak Aktif";

        if (error.name === "NotAllowedError") {
            cameraMessage.textContent =
                "Izinkan akses kamera melalui pengaturan browser.";
        } else if (error.name === "NotFoundError") {
            cameraMessage.textContent = "Kamera tidak ditemukan.";
        } else if (error.message === "BROWSER_UNSUPPORTED") {
            cameraMessage.textContent =
                "Browser tidak mendukung akses kamera.";
        } else {
            cameraMessage.textContent = "Kamera tidak dapat diaktifkan.";
        }

        updateMainStatus("bad", cameraMessage.textContent);
    }
}

function stopCamera() {
    cancelAutoCapture();
    stopQualityMonitoring();
    updateLiveTryOnCanvas(null);

    if (cameraStream) {
        cameraStream.getTracks().forEach((track) => track.stop());
        cameraStream = null;
    }

    video.srcObject = null;
    cameraContainer.classList.remove("camera-active");
    captureBtn.disabled = true;

    if (liveTryOnBar) {
        liveTryOnBar.hidden = true;
    }
}


// ==========================================
// TOGGLE CAMERA & AUTO CAPTURE
// ==========================================

startCameraBtn.addEventListener("click", () => {
    if (cameraStream) {
        stopCamera();
        cameraBadge.textContent = "Kamera Mati";
        startCameraBtn.textContent = "Mulai Kamera";
        cameraMessage.textContent = "Kamera telah dimatikan.";
        qualityChecks.innerHTML = "";
        updateMainStatus("warning", "Menunggu kamera diaktifkan.");
    } else {
        startCamera();
    }
});

if (autoCaptureToggle) {
    autoCaptureToggle.addEventListener("change", () => {
        if (!autoCaptureToggle.checked) {
            cancelAutoCapture();
            if (cameraStream && latestQuality?.ready) {
                if (faceOval) faceOval.classList.add("face-ready");
                cameraMessage.textContent =
                    "Auto Capture dimatikan. Silakan tekan Ambil Foto secara manual.";
            }
        } else if (cameraStream && latestQuality?.ready) {
            startAutoCaptureCountdown();
        }
    });
}


// ==========================================
// CAPTURE PHOTO (BERSIH TANPA OVERLAY)
// ==========================================

function capturePhoto({ autoAnalyze = false } = {}) {
    if (
        !cameraStream ||
        !video.videoWidth ||
        !latestQuality ||
        !latestQuality.ready
    ) {
        return;
    }

    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    const context = canvas.getContext("2d");
    // PENTING: Hanya menggambar frame mentah <video> tanpa liveTryOnCanvas
    context.drawImage(video, 0, 0, canvas.width, canvas.height);

    capturedPhoto = canvas.toDataURL("image/jpeg", 0.95);
    triggerShutterFlash();

    capturedImage.src = capturedPhoto;
    cameraContainer.classList.add("photo-captured");

    stopCamera();

    downloadTestPhotoBtn.hidden = false;
    startCameraBtn.hidden = true;
    captureBtn.hidden = true;
    retakeBtn.hidden = false;
    analyzeBtn.hidden = false;
    analyzeBtn.disabled = false;

    cameraBadge.textContent = autoAnalyze ? "Auto Capture" : "Foto Diambil";

    if (autoAnalyze) {
        cameraMessage.textContent =
            "Foto berhasil diambil otomatis! Memulai analisis E17 & Virtual Try-On...";
        updateMainStatus(
            "good",
            "Foto diambil otomatis. Sedang menganalisis bentuk wajah..."
        );
        analyzeCapturedPhoto();
    } else {
        cameraMessage.textContent =
            "Foto berhasil diambil. Periksa hasil foto kamu lalu klik Lanjutkan Analisis.";
        updateMainStatus(
            "good",
            "Foto berhasil diambil dan siap dianalisis."
        );
    }
}

captureBtn.addEventListener("click", () => {
    cancelAutoCapture();
    capturePhoto({ autoAnalyze: false });
});


// ==========================================
// RETAKE PHOTO
// ==========================================

retakeBtn.addEventListener("click", async () => {
    capturedPhoto = null;
    capturedImage.src = "";
    cameraContainer.classList.remove("photo-captured");

    retakeBtn.hidden = true;
    analyzeBtn.hidden = true;
    downloadTestPhotoBtn.hidden = true;
    resultSection.hidden = true;
    if (tryOnStudio) tryOnStudio.hidden = true;

    startCameraBtn.hidden = false;
    startCameraBtn.textContent = "Mulai Kamera";

    await startCamera();
});


// ==========================================
// POST-CAPTURE VIRTUAL TRY-ON STUDIO
// ==========================================

function syncSliderLabels() {
    if (tryOnScaleValue) {
        tryOnScaleValue.textContent = `${Math.round(tryOnAdjustments.scale * 100)}%`;
    }
    if (tryOnOffsetYValue) {
        const val = Math.round(tryOnAdjustments.offsetY);
        tryOnOffsetYValue.textContent = `${val > 0 ? "+" : ""}${val} px`;
    }
}

function persistTryOnState() {
    if (!window.FaceShapeTryOn || !capturedPhoto || !tryOnAnchors) return;
    window.FaceShapeTryOn.saveState({
        photo: capturedPhoto,
        anchors: tryOnAnchors,
        shape: tryOnShape,
        selectedFrame: selectedTryOnFrame.name || "",
        adjustments: tryOnAdjustments,
    });
}

async function renderTryOnStudioCanvas() {
    if (!window.FaceShapeTryOn || !tryOnCanvas || !capturedPhoto) return;

    if (tryOnActiveLabel) {
        tryOnActiveLabel.textContent = selectedTryOnFrame.name
            ? `Frame aktif: ${selectedTryOnFrame.name}`
            : "Frame aktif: Tanpa Kacamata";
    }

    try {
        await window.FaceShapeTryOn.renderComposite(
            tryOnCanvas,
            capturedPhoto,
            tryOnAnchors,
            selectedTryOnFrame.overlay_url,
            selectedTryOnFrame.name,
            tryOnAdjustments
        );
        persistTryOnState();
    } catch (error) {
        console.error("Post-Capture Try-On Render Error:", error);
    }
}

function buildTryOnFrameSelector(allFrames, activeName) {
    if (!tryOnFrameGrid) return;
    tryOnFrameGrid.innerHTML = "";

    // Urutkan: Tanpa Kacamata -> Frame Rekomendasi -> Frame Lainnya
    const recommended = allFrames.filter((f) => f.is_recommended);
    const others = allFrames.filter((f) => !f.is_recommended);
    const ordered = [
        { name: "", overlay_url: "", image_url: "", is_recommended: false },
        ...recommended,
        ...others,
    ];

    ordered.forEach((frame) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "tryon-frame-option";
        if (frame.name === activeName) {
            btn.classList.add("active");
        }
        if (frame.is_recommended) {
            btn.classList.add("recommended");
        }

        if (frame.image_url) {
            const thumb = document.createElement("img");
            thumb.src = frame.image_url;
            thumb.alt = frame.name;
            thumb.loading = "lazy";
            btn.appendChild(thumb);
        } else {
            const noneIcon = document.createElement("div");
            noneIcon.className = "tryon-none-thumb";
            noneIcon.textContent = "✕";
            btn.appendChild(noneIcon);
        }

        const label = document.createElement("span");
        label.className = "tryon-option-name";
        label.textContent = frame.name || "Tanpa Kacamata";
        btn.appendChild(label);

        if (frame.is_recommended) {
            const badge = document.createElement("small");
            badge.className = "tryon-rec-badge";
            badge.textContent = "Rekomendasi";
            btn.appendChild(badge);
        }

        btn.addEventListener("click", () => {
            tryOnFrameGrid.querySelectorAll(".tryon-frame-option").forEach((el) => {
                el.classList.remove("active");
            });
            btn.classList.add("active");
            selectedTryOnFrame = {
                name: frame.name,
                overlay_url: frame.overlay_url,
            };
            renderTryOnStudioCanvas();
        });

        tryOnFrameGrid.appendChild(btn);
    });
}

function initPostCaptureTryOn(result) {
    if (!tryOnStudio || !result.eyewear_anchors) return;

    tryOnAnchors = result.eyewear_anchors;
    tryOnShape = result.face_shape;
    tryOnAllFrames = Array.isArray(result.all_frames) ? result.all_frames : [];

    if (window.FaceShapeTryOn) {
        window.FaceShapeTryOn.preloadOverlays(tryOnAllFrames);
    }

    // Otomatis pilih frame rekomendasi #1 sesuai bentuk wajah E17
    const firstRec =
        (Array.isArray(result.recommendations) && result.recommendations[0]) ||
        tryOnAllFrames.find((f) => f.is_recommended) ||
        tryOnAllFrames[0] ||
        { name: "", overlay_url: "" };

    selectedTryOnFrame = {
        name: firstRec.name || "",
        overlay_url: firstRec.overlay_url || "",
    };

    tryOnAdjustments = { scale: 1.0, offsetY: 0 };
    if (tryOnScaleRange) tryOnScaleRange.value = "100";
    if (tryOnOffsetYRange) tryOnOffsetYRange.value = "0";
    syncSliderLabels();

    buildTryOnFrameSelector(tryOnAllFrames, selectedTryOnFrame.name);
    tryOnStudio.hidden = false;
    renderTryOnStudioCanvas();
}

if (tryOnScaleRange) {
    tryOnScaleRange.addEventListener("input", () => {
        tryOnAdjustments.scale = Number(tryOnScaleRange.value) / 100.0;
        syncSliderLabels();
        renderTryOnStudioCanvas();
    });
}

if (tryOnOffsetYRange) {
    tryOnOffsetYRange.addEventListener("input", () => {
        tryOnAdjustments.offsetY = Number(tryOnOffsetYRange.value);
        syncSliderLabels();
        renderTryOnStudioCanvas();
    });
}

if (tryOnResetBtn) {
    tryOnResetBtn.addEventListener("click", () => {
        tryOnAdjustments = { scale: 1.0, offsetY: 0 };
        if (tryOnScaleRange) tryOnScaleRange.value = "100";
        if (tryOnOffsetYRange) tryOnOffsetYRange.value = "0";
        syncSliderLabels();
        renderTryOnStudioCanvas();
    });
}

if (downloadTryOnBtn) {
    downloadTryOnBtn.addEventListener("click", () => {
        if (window.FaceShapeTryOn && tryOnCanvas) {
            window.FaceShapeTryOn.downloadCanvas(tryOnCanvas, selectedTryOnFrame.name);
        }
    });
}


// ==========================================
// RENDER E17 SVM RESULT
// ==========================================

function renderPrediction(result) {
    predictedShape.textContent = result.face_shape;
    if (predictedDescription) {
        predictedDescription.textContent =
            result.shape_description ||
            "Hasil klasifikasi menggunakan model E17 SVM.";
    }

    scoreList.innerHTML = "";

    result.scores.forEach((score) => {
        const item = document.createElement("div");
        item.className = "score-item";

        const info = document.createElement("div");
        info.className = "score-info";

        const name = document.createElement("span");
        name.className = "score-name";
        name.textContent = score.label;

        const value = document.createElement("span");
        value.className = "score-value";
        value.textContent = `${Number(score.score).toFixed(2)}%`;

        info.append(name, value);

        const track = document.createElement("div");
        track.className = "score-track";

        const fill = document.createElement("div");
        fill.className = "score-fill";
        fill.style.width = `${Math.min(100, Math.max(0, Number(score.score)))}%`;

        track.appendChild(fill);
        item.append(info, track);
        scoreList.appendChild(item);
    });

    resultSection.hidden = false;
    recommendationBtn.hidden = false;

    // Otomatis aktifkan Post-Capture Virtual Try-On Studio dengan rekomendasi #1
    initPostCaptureTryOn(result);

    resultSection.scrollIntoView({
        behavior: "smooth",
        block: "start",
    });
}


// ==========================================
// ANALYZE PHOTO WITH E17 SVM
// ==========================================

async function analyzeCapturedPhoto() {
    if (!capturedPhoto || isAnalyzing) {
        if (!capturedPhoto) alert("Ambil foto terlebih dahulu.");
        return;
    }

    isAnalyzing = true;
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Menganalisis...";

    cameraMessage.textContent =
        "Foto sedang diproses menggunakan MediaPipe dan model E17 SVM...";
    updateMainStatus(
        "warning",
        "Sedang melakukan klasifikasi bentuk wajah E17..."
    );

    try {
        const response = await fetch("/api/analyze", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: capturedPhoto }),
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            const message = result.message || "Analisis wajah gagal.";
            if (result.quality && result.quality.checks) {
                renderQualityChecks(result.quality);
            }
            throw new Error(message);
        }

        console.log("Hasil E17 SVM:", result);
        renderPrediction(result);

        cameraBadge.textContent = "Analisis Selesai";
        updateMainStatus(
            "good",
            `Bentuk wajah terdeteksi: ${result.face_shape}`
        );
        cameraMessage.textContent =
            "Analisis E17 selesai! Coba model kacamata rekomendasi di bawah.";
    } catch (error) {
        console.error("E17 SVM Analysis Error:", error);
        cameraMessage.textContent = error.message;
        updateMainStatus("bad", error.message);
        alert(error.message);
    } finally {
        isAnalyzing = false;
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = "Lanjutkan Analisis";
    }
}

analyzeBtn.addEventListener("click", () => {
    analyzeCapturedPhoto();
});


// ==========================================
// NEW DETECTION
// ==========================================

newDetectionBtn.addEventListener("click", async () => {
    resultSection.hidden = true;
    recommendationBtn.hidden = true;
    if (tryOnStudio) tryOnStudio.hidden = true;

    capturedPhoto = null;
    capturedImage.src = "";
    cameraContainer.classList.remove("photo-captured");

    retakeBtn.hidden = true;
    analyzeBtn.hidden = true;
    downloadTestPhotoBtn.hidden = true;

    startCameraBtn.hidden = false;
    startCameraBtn.textContent = "Mulai Kamera";

    cameraBadge.textContent = "Kamera Mati";
    qualityChecks.innerHTML = "";
    latestQuality = null;

    updateMainStatus("warning", "Siap melakukan deteksi wajah baru.");

    document.querySelector(".camera-card").scrollIntoView({
        behavior: "smooth",
        block: "start",
    });

    await startCamera();
});


// ==========================================
// CLEANUP & DOWNLOAD RAW VALIDATION PHOTO
// ==========================================

window.addEventListener("pagehide", () => {
    stopCamera();
});

downloadTestPhotoBtn.addEventListener("click", () => {
    if (!capturedPhoto) return;
    const link = document.createElement("a");
    link.href = capturedPhoto;
    link.download = "faceshape_validation.jpg";
    link.click();
});
