// ==========================================
// FACESHAPE - CAMERA & SVM INTEGRATION
// ==========================================

const video = document.getElementById("cameraVideo");
const canvas = document.getElementById("captureCanvas");
const capturedImage = document.getElementById("capturedImage");

const cameraContainer = document.querySelector(".camera-container");

const startCameraBtn = document.getElementById("startCameraBtn");
const captureBtn = document.getElementById("captureBtn");
const retakeBtn = document.getElementById("retakeBtn");
const analyzeBtn = document.getElementById("analyzeBtn");
const downloadTestPhotoBtn =
    document.getElementById("downloadTestPhotoBtn");

const cameraBadge = document.getElementById("cameraBadge");
const cameraMessage = document.getElementById("cameraMessage");
const statusMessage = document.getElementById("statusMessage");

const liveStatus = document.getElementById("liveStatus");
const statusIndicator = liveStatus.querySelector(".status-indicator");

const resultSection = document.getElementById("resultSection");
const recommendationBtn = document.getElementById("recommendationBtn");
const predictedShape = document.getElementById("predictedShape");
const scoreList = document.getElementById("scoreList");
const newDetectionBtn = document.getElementById("newDetectionBtn");

const qualityChecks = document.createElement("div");
qualityChecks.id = "qualityChecks";
qualityChecks.className = "quality-checks";

liveStatus.insertAdjacentElement("afterend", qualityChecks);

let cameraStream = null;
let qualityTimer = null;
let checkingFrame = false;
let latestQuality = null;
let capturedPhoto = null;

const frameCanvas = document.createElement("canvas");
const frameContext = frameCanvas.getContext("2d");


// ==========================================
// STATUS
// ==========================================

function updateMainStatus(type, message) {

    statusMessage.textContent = message;

    statusIndicator.className = "status-indicator";

    if (type) {
        statusIndicator.classList.add(`status-${type}`);
    }

}


// ==========================================
// RENDER QUALITY CHECKS
// ==========================================

function renderQualityChecks(data) {

    qualityChecks.innerHTML = "";

    if (!data.checks) return;

    data.checks.forEach(check => {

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

        frameContext.drawImage(
            video,
            0,
            0,
            frameCanvas.width,
            frameCanvas.height
        );

        const imageData = frameCanvas.toDataURL(
            "image/jpeg",
            0.65
        );

        const response = await fetch("/api/quality", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                image: imageData
            })
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(
                result.message || "Pemeriksaan wajah gagal."
            );
        }

        latestQuality = result;

        renderQualityChecks(result);

        if (!result.face_detected) {

            captureBtn.disabled = true;

            updateMainStatus(
                "bad",
                "Wajah belum terdeteksi. Posisikan wajah di depan kamera."
            );

            return;
        }

        if (result.ready) {

            captureBtn.disabled = false;

            cameraMessage.textContent =
                "Kondisi wajah sudah sesuai. Silakan ambil foto.";

            updateMainStatus(
                "good",
                "Posisi wajah sudah bagus. Silakan ambil foto."
            );

        } else {

            captureBtn.disabled = true;

            const problem = result.checks.find(
                check => check.blocking && check.state !== "good"
            );

            updateMainStatus(
                "warning",
                problem
                    ? problem.message
                    : "Perbaiki posisi wajah terlebih dahulu."
            );

            cameraMessage.textContent =
                "Tunggu sampai kondisi wajah memenuhi persyaratan.";

        }

    } catch (error) {

        console.error("Quality Check Error:", error);

        captureBtn.disabled = true;

        updateMainStatus(
            "bad",
            "Gagal memeriksa wajah. Periksa koneksi server."
        );

    } finally {

        checkingFrame = false;

    }

}


// ==========================================
// START QUALITY MONITORING
// ==========================================

function startQualityMonitoring() {

    stopQualityMonitoring();

    checkFrameQuality();

    qualityTimer = setInterval(
        checkFrameQuality,
        800
    );

}


function stopQualityMonitoring() {

    if (qualityTimer !== null) {

        clearInterval(qualityTimer);
        qualityTimer = null;

    }

}


// ==========================================
// START CAMERA
// ==========================================

async function startCamera() {

    try {

        if (!navigator.mediaDevices?.getUserMedia) {
            throw new Error("BROWSER_UNSUPPORTED");
        }

        cameraBadge.textContent = "Mengaktifkan...";

        updateMainStatus(
            "warning",
            "Sedang mengaktifkan kamera."
        );

        cameraStream = await navigator.mediaDevices.getUserMedia({
            audio: false,
            video: {
                facingMode: { ideal: "user" },
                width: { ideal: 1280 },
                height: { ideal: 720 }
            }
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

        qualityChecks.innerHTML = "";

        latestQuality = null;

        cameraMessage.textContent =
            "Sedang memeriksa posisi wajah.";

        startQualityMonitoring();

    } catch (error) {

        console.error("Camera Error:", error);

        cameraBadge.textContent = "Kamera Tidak Aktif";

        if (error.name === "NotAllowedError") {

            cameraMessage.textContent =
                "Izinkan akses kamera melalui pengaturan browser.";

        } else if (error.name === "NotFoundError") {

            cameraMessage.textContent =
                "Kamera tidak ditemukan.";

        } else if (error.message === "BROWSER_UNSUPPORTED") {

            cameraMessage.textContent =
                "Browser tidak mendukung akses kamera.";

        } else {

            cameraMessage.textContent =
                "Kamera tidak dapat diaktifkan.";

        }

        updateMainStatus("bad", cameraMessage.textContent);

    }

}


// ==========================================
// STOP CAMERA
// ==========================================

function stopCamera() {

    stopQualityMonitoring();

    if (cameraStream) {

        cameraStream.getTracks().forEach(track => {
            track.stop();
        });

        cameraStream = null;

    }

    video.srcObject = null;

    cameraContainer.classList.remove("camera-active");

    captureBtn.disabled = true;

}


// ==========================================
// TOGGLE CAMERA
// ==========================================

startCameraBtn.addEventListener("click", () => {

    if (cameraStream) {

        stopCamera();

        cameraBadge.textContent = "Kamera Mati";

        startCameraBtn.textContent = "Mulai Kamera";

        cameraMessage.textContent =
            "Kamera telah dimatikan.";

        qualityChecks.innerHTML = "";

        updateMainStatus(
            "warning",
            "Menunggu kamera diaktifkan."
        );

    } else {

        startCamera();

    }

});


// ==========================================
// CAPTURE PHOTO
// ==========================================

captureBtn.addEventListener("click", () => {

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

    context.drawImage(
        video,
        0,
        0,
        canvas.width,
        canvas.height
    );

    capturedPhoto = canvas.toDataURL(
        "image/jpeg",
        0.95
    );

    downloadTestPhotoBtn.hidden = false;

    capturedImage.src = capturedPhoto;

    cameraContainer.classList.add("photo-captured");

    stopCamera();

    cameraBadge.textContent = "Foto Diambil";

    cameraMessage.textContent =
        "Foto berhasil diambil. Periksa hasil foto kamu.";

    updateMainStatus(
        "good",
        "Foto berhasil diambil dan siap dianalisis."
    );

    startCameraBtn.hidden = true;
    captureBtn.hidden = true;

    retakeBtn.hidden = false;
    analyzeBtn.hidden = false;

    analyzeBtn.disabled = false;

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

    startCameraBtn.hidden = false;
    startCameraBtn.textContent = "Mulai Kamera";

    await startCamera();

});


// ==========================================
// RENDER SVM RESULT
// ==========================================

function renderPrediction(result) {

    predictedShape.textContent = result.face_shape;

    scoreList.innerHTML = "";

    result.scores.forEach(score => {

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

        fill.style.width = `${Math.min(
            100,
            Math.max(0, Number(score.score))
        )}%`;

        track.appendChild(fill);

        item.append(info, track);

        scoreList.appendChild(item);

    });

    resultSection.hidden = false;
    recommendationBtn.hidden = false;

    resultSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

}


// ==========================================
// ANALYZE PHOTO WITH SVM
// ==========================================

analyzeBtn.addEventListener("click", async () => {

    if (!capturedPhoto) {
        alert("Ambil foto terlebih dahulu.");
        return;
    }

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Menganalisis...";

    cameraMessage.textContent =
        "Foto sedang diproses menggunakan MediaPipe dan SVM.";

    updateMainStatus(
        "warning",
        "Sedang melakukan klasifikasi bentuk wajah."
    );

    try {

        const response = await fetch("/api/analyze", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                image: capturedPhoto
            })
        });

        const result = await response.json();

        if (!response.ok || !result.success) {

            let message = result.message ||
                "Analisis wajah gagal.";

            if (
                result.quality &&
                result.quality.checks
            ) {

                renderQualityChecks(result.quality);

            }

            throw new Error(message);

        }

        console.log("Hasil SVM:", result);

        renderPrediction(result);

        cameraBadge.textContent = "Analisis Selesai";

        updateMainStatus(
            "good",
            `Bentuk wajah terdeteksi: ${result.face_shape}`
        );

        cameraMessage.textContent =
            "Analisis berhasil diselesaikan.";

    } catch (error) {

        console.error("SVM Analysis Error:", error);

        cameraMessage.textContent = error.message;

        updateMainStatus(
            "bad",
            error.message
        );

        alert(error.message);

    } finally {

        analyzeBtn.disabled = false;
        analyzeBtn.textContent = "Lanjutkan Analisis";

    }

});


// ==========================================
// NEW DETECTION
// ==========================================

newDetectionBtn.addEventListener("click", async () => {

    resultSection.hidden = true;
    recommendationBtn.hidden = true;

    capturedPhoto = null;
    capturedImage.src = "";

    cameraContainer.classList.remove("photo-captured");

    retakeBtn.hidden = true;
    analyzeBtn.hidden = true;

    startCameraBtn.hidden = false;
    startCameraBtn.textContent = "Mulai Kamera";

    cameraBadge.textContent = "Kamera Mati";

    qualityChecks.innerHTML = "";

    latestQuality = null;

    updateMainStatus(
        "warning",
        "Siap melakukan deteksi wajah baru."
    );

    document.querySelector(".camera-card").scrollIntoView({
        behavior: "smooth",
        block: "start"
    });

    await startCamera();

});


// ==========================================
// CLEANUP
// ==========================================

window.addEventListener("pagehide", () => {

    stopCamera();

});

// ==========================================
// DOWNLOAD FOTO UNTUK VALIDASI
// ==========================================

downloadTestPhotoBtn.addEventListener("click", () => {

    if (!capturedPhoto) return;

    const link = document.createElement("a");

    link.href = capturedPhoto;
    link.download = "faceshape_validation.jpg";

    link.click();

});