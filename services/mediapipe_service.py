
import atexit

import cv2
import mediapipe as mp
import numpy as np

from config import LANDMARKER_PATH


# =====================================================
# 1. MEDIAPIPE FACE LANDMARKER
# =====================================================

_landmarker = None


# =====================================================
# 2. INISIALISASI MEDIAPIPE
# =====================================================

def get_landmarker():

    global _landmarker

    if _landmarker is None:

        if not LANDMARKER_PATH.exists():
            raise FileNotFoundError(
                f"Model MediaPipe tidak ditemukan: {LANDMARKER_PATH}"
            )

        options = mp.tasks.vision.FaceLandmarkerOptions(

            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(LANDMARKER_PATH)
            ),

            running_mode=mp.tasks.vision.RunningMode.IMAGE,

            num_faces=1,

            min_face_detection_confidence=0.5,

            min_face_presence_confidence=0.5
        )

        _landmarker = (
            mp.tasks.vision.FaceLandmarker
            .create_from_options(options)
        )

        print("MediaPipe FaceLandmarker E17 berhasil diinisialisasi.")

    return _landmarker


# =====================================================
# 3. DETEKSI LANDMARK WAJAH
# =====================================================

def detect_landmarks(image_bgr):

    # ---------------------------------------------
    # Validasi gambar
    # ---------------------------------------------

    if image_bgr is None:
        raise ValueError(
            "Gambar tidak ditemukan."
        )

    if not isinstance(image_bgr, np.ndarray):
        raise ValueError(
            "Format gambar tidak valid."
        )

    if image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
        raise ValueError(
            "Gambar harus memiliki format BGR dengan 3 channel."
        )

    height, width = image_bgr.shape[:2]

    if height <= 0 or width <= 0:
        raise ValueError(
            "Ukuran gambar tidak valid."
        )

    # ---------------------------------------------
    # Konversi BGR menjadi RGB
    # ---------------------------------------------

    image_rgb = cv2.cvtColor(
        image_bgr,
        cv2.COLOR_BGR2RGB
    )

    image_rgb = np.ascontiguousarray(
        image_rgb
    )

    # ---------------------------------------------
    # Membuat MediaPipe Image
    # ---------------------------------------------

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=image_rgb
    )

    # ---------------------------------------------
    # Deteksi wajah
    # ---------------------------------------------

    result = get_landmarker().detect(
        mp_image
    )

    if not result.face_landmarks:
        return None

    # Mengambil landmark wajah pertama
    landmarks = result.face_landmarks[0]

    # Memastikan landmark cukup untuk ekstraksi E17
    if len(landmarks) < 455:
        raise ValueError(
            "Jumlah landmark tidak mencukupi untuk ekstraksi fitur E17."
        )

    return landmarks


# =====================================================
# 4. MENUTUP MEDIAPIPE
# =====================================================

def close_landmarker():

    global _landmarker

    if _landmarker is not None:

        _landmarker.close()

        _landmarker = None

        print("MediaPipe FaceLandmarker ditutup.")


# =====================================================
# 5. REGISTRASI PENUTUPAN
# =====================================================

atexit.register(close_landmarker)
