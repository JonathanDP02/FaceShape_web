
import atexit
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np

from config import LANDMARKER_PATH


# ==========================================
# MEDIAPIPE FACE LANDMARKER
# ==========================================

_landmarker = None


# ==========================================
# INISIALISASI MEDIAPIPE
# ==========================================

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

        print("MediaPipe berhasil diinisialisasi.")

    return _landmarker


# ==========================================
# DETEKSI LANDMARK WAJAH
# ==========================================

def detect_landmarks(image_bgr):

    image_rgb = cv2.cvtColor(
        image_bgr,
        cv2.COLOR_BGR2RGB
    )

    image_rgb = np.ascontiguousarray(image_rgb)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=image_rgb
    )

    result = get_landmarker().detect(mp_image)

    if not result.face_landmarks:
        return None

    return result.face_landmarks[0]


# ==========================================
# MENUTUP MEDIAPIPE
# ==========================================

def close_landmarker():

    global _landmarker

    if _landmarker is not None:

        _landmarker.close()
        _landmarker = None

        print("MediaPipe FaceLandmarker ditutup.")


# Jalankan ketika program Python berhenti
atexit.register(close_landmarker)
