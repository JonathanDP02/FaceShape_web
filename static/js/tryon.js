// ==========================================
// FACESHAPE - VIRTUAL EYEWEAR TRY-ON ENGINE
// Reusable for Live Camera, Post-Capture Studio, and Recommendation Page
// ==========================================

(function (global) {
    "use strict";

    const STORAGE_KEY = "faceshape_tryon_state_v1";

    const DEFAULT_ADJUSTMENTS = Object.freeze({
        scale: 1.0,
        offsetY: 0,
    });

    // Kalibrasi proporsi halus per kategori frame agar jatuh natural di pangkal hidung
    const FRAME_PRESETS = {
        "Aviator": { baseScale: 1.08, yBias: 0.08 },
        "Round Frame": { baseScale: 1.03, yBias: 0.03 },
        "Oval Frame": { baseScale: 1.04, yBias: 0.02 },
        "Oversized": { baseScale: 1.15, yBias: 0.04 },
        "Wayfarer": { baseScale: 1.08, yBias: 0.03 },
        "Square Frame": { baseScale: 1.08, yBias: 0.03 },
        "Cat Eye": { baseScale: 1.08, yBias: 0.01 },
        "Rectangle": { baseScale: 1.06, yBias: 0.02 },
        "Geometric": { baseScale: 1.06, yBias: 0.03 },
    };

    const DEFAULT_PRESET = { baseScale: 1.07, yBias: 0.03 };
    const imageCache = new Map();

    function loadImage(src) {
        if (!src) {
            return Promise.resolve(null);
        }

        if (imageCache.has(src)) {
            const cached = imageCache.get(src);
            if (cached.complete && cached.naturalWidth > 0) {
                return Promise.resolve(cached);
            }
        }

        return new Promise((resolve, reject) => {
            const img = new Image();
            img.crossOrigin = "anonymous";
            img.onload = () => {
                imageCache.set(src, img);
                resolve(img);
            };
            img.onerror = () => reject(new Error(`Gagal memuat gambar: ${src}`));
            img.src = src;
        });
    }

    function preloadOverlays(frames) {
        if (!Array.isArray(frames)) return;
        frames.forEach((frame) => {
            if (frame && frame.overlay_url) {
                loadImage(frame.overlay_url).catch(() => {});
            }
        });
    }

    function getPreset(frameName) {
        return FRAME_PRESETS[frameName] || DEFAULT_PRESET;
    }

    function normalizeAdjustments(adjustments) {
        const scale = Number(adjustments?.scale);
        const offsetY = Number(adjustments?.offsetY);
        return {
            scale: Number.isFinite(scale) ? Math.min(1.35, Math.max(0.75, scale)) : DEFAULT_ADJUSTMENTS.scale,
            offsetY: Number.isFinite(offsetY) ? Math.min(30, Math.max(-30, offsetY)) : DEFAULT_ADJUSTMENTS.offsetY,
        };
    }

    function computePlacement(anchors, overlayImg, frameName, adjustments, targetWidthPx, targetHeightPx) {
        if (!anchors || !overlayImg || !overlayImg.naturalWidth) {
            return null;
        }

        const srcW = anchors.image_width || targetWidthPx;
        const srcH = anchors.image_height || targetHeightPx;
        const sx = targetWidthPx / srcW;
        const sy = targetHeightPx / srcH;

        const leftEyeX = anchors.left_eye.x * sx;
        const leftEyeY = anchors.left_eye.y * sy;
        const rightEyeX = anchors.right_eye.x * sx;
        const rightEyeY = anchors.right_eye.y * sy;
        const bridgeX = anchors.nose_bridge.x * sx;
        const bridgeY = anchors.nose_bridge.y * sy;
        const leftTempleX = anchors.left_temple.x * sx;
        const leftTempleY = anchors.left_temple.y * sy;
        const rightTempleX = anchors.right_temple.x * sx;
        const rightTempleY = anchors.right_temple.y * sy;

        const eyeMidX = (leftEyeX + rightEyeX) / 2.0;
        const eyeMidY = (leftEyeY + rightEyeY) / 2.0;
        const templeWidth = Math.hypot(rightTempleX - leftTempleX, rightTempleY - leftTempleY);

        if (!Number.isFinite(templeWidth) || templeWidth < 10) {
            return null;
        }

        const preset = getPreset(frameName);
        const adj = normalizeAdjustments(adjustments);

        const frameWidth = templeWidth * preset.baseScale * adj.scale;
        const aspect = overlayImg.naturalHeight / overlayImg.naturalWidth;
        const frameHeight = frameWidth * aspect;

        // Skala offset vertikal proporsional terhadap lebar wajah agar konsisten di semua resolusi
        const unitScale = templeWidth / 220.0;
        const centerX = 0.78 * eyeMidX + 0.22 * bridgeX;
        const centerY =
            0.65 * eyeMidY +
            0.35 * bridgeY +
            preset.yBias * frameHeight +
            adj.offsetY * unitScale;

        const rollRad = (Number(anchors.roll_deg || 0) * Math.PI) / 180.0;

        return {
            centerX,
            centerY,
            frameWidth,
            frameHeight,
            rollRad,
        };
    }

    function drawOverlayOnContext(ctx, canvasWidth, canvasHeight, anchors, overlayImg, frameName, adjustments) {
        const placement = computePlacement(
            anchors,
            overlayImg,
            frameName,
            adjustments,
            canvasWidth,
            canvasHeight
        );

        if (!placement) return false;

        ctx.save();
        ctx.translate(placement.centerX, placement.centerY);
        ctx.rotate(placement.rollRad);

        // Bayangan halus agar frame menyatu secara visual pada wajah
        ctx.shadowColor = "rgba(0, 0, 0, 0.26)";
        ctx.shadowBlur = Math.max(4, placement.frameWidth * 0.025);
        ctx.shadowOffsetX = 0;
        ctx.shadowOffsetY = Math.max(2, placement.frameHeight * 0.035);

        ctx.drawImage(
            overlayImg,
            -placement.frameWidth / 2.0,
            -placement.frameHeight / 2.0,
            placement.frameWidth,
            placement.frameHeight
        );
        ctx.restore();
        return true;
    }

    async function renderLiveOverlay(canvas, anchors, overlayUrl, frameName, adjustments) {
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (!ctx) return;

        if (!anchors || !overlayUrl) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            return;
        }

        const w = anchors.image_width || canvas.width;
        const h = anchors.image_height || canvas.height;
        if (w > 0 && h > 0 && (canvas.width !== w || canvas.height !== h)) {
            canvas.width = w;
            canvas.height = h;
        }

        try {
            const overlayImg = await loadImage(overlayUrl);
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            if (overlayImg) {
                drawOverlayOnContext(ctx, canvas.width, canvas.height, anchors, overlayImg, frameName, adjustments);
            }
        } catch (err) {
            console.warn("Live Try-On render skipped:", err);
        }
    }

    function clearLiveOverlay(canvas) {
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (ctx) {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
        }
    }

    async function renderComposite(canvas, photoSrc, anchors, overlayUrl, frameName, adjustments) {
        if (!canvas || !photoSrc) return false;
        const ctx = canvas.getContext("2d");
        if (!ctx) return false;

        const faceImg = await loadImage(photoSrc);
        if (!faceImg || !faceImg.naturalWidth) return false;

        canvas.width = faceImg.naturalWidth;
        canvas.height = faceImg.naturalHeight;

        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(faceImg, 0, 0, canvas.width, canvas.height);

        if (overlayUrl && anchors) {
            const overlayImg = await loadImage(overlayUrl);
            if (overlayImg) {
                drawOverlayOnContext(ctx, canvas.width, canvas.height, anchors, overlayImg, frameName, adjustments);
            }
        }

        return true;
    }

    function saveState(state) {
        try {
            const payload = {
                photo: state.photo || null,
                anchors: state.anchors || null,
                shape: state.shape || null,
                selectedFrame: state.selectedFrame || null,
                adjustments: normalizeAdjustments(state.adjustments),
                savedAt: Date.now(),
            };
            sessionStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
            return true;
        } catch (error) {
            console.warn("Gagal menyimpan state Try-On ke sessionStorage:", error);
            return false;
        }
    }

    function loadState() {
        try {
            const raw = sessionStorage.getItem(STORAGE_KEY);
            if (!raw) return null;
            const parsed = JSON.parse(raw);
            if (!parsed || !parsed.photo || !parsed.anchors) return null;
            return parsed;
        } catch (error) {
            console.warn("Gagal membaca state Try-On dari sessionStorage:", error);
            return null;
        }
    }

    function clearState() {
        try {
            sessionStorage.removeItem(STORAGE_KEY);
        } catch (error) {
            console.warn("Gagal menghapus state Try-On:", error);
        }
    }

    function downloadCanvas(canvas, frameName) {
        if (!canvas || !canvas.width || !canvas.height) return;
        const safeSlug = String(frameName || "tanpa-kacamata")
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, "-")
            .replace(/^-|-$/g, "");
        const link = document.createElement("a");
        link.href = canvas.toDataURL("image/jpeg", 0.95);
        link.download = `faceshape-tryon-${safeSlug || "preview"}.jpg`;
        link.click();
    }

    global.FaceShapeTryOn = {
        DEFAULT_ADJUSTMENTS,
        loadImage,
        preloadOverlays,
        computePlacement,
        renderLiveOverlay,
        clearLiveOverlay,
        renderComposite,
        saveState,
        loadState,
        clearState,
        downloadCanvas,
    };
})(window);
