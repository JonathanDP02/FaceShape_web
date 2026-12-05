
import numpy as np
import pandas as pd

from feature_extractor import (
    MODEL_FEATURES,
    aligned_landmarks,
    distance,
    extract_e14_features
)


# ==========================================
# PERSIAPAN 13 FITUR E14
# ==========================================

def prepare_e14_features(image_bgr, landmarks):
    """
    Mempersiapkan 13 fitur wajah untuk model SVM E14.

    Proses:
    1. Mengambil ukuran gambar.
    2. Melakukan roll alignment.
    3. Melakukan normalisasi inter-eye.
    4. Menghitung yaw asymmetry.
    5. Mengekstraksi 13 fitur.
    6. Memvalidasi nilai fitur.
    7. Membuat DataFrame sesuai urutan model.
    """

    # 1. Ukuran gambar
    height, width = image_bgr.shape[:2]

    # 2. Alignment dan normalisasi landmark
    raw, aligned, roll_deg, inter_eye = aligned_landmarks(
        landmarks,
        width,
        height
    )

    # 3. Panjang wajah pada gambar asli
    raw_face_len = distance(
        raw,
        10,
        152
    )

    # 4. Menghitung yaw asymmetry
    d_left = distance(raw, 1, 93)
    d_right = distance(raw, 1, 323)

    yaw_asym = max(d_left, d_right) / (
        min(d_left, d_right) + 1e-6
    )

    # 5. Ekstraksi 13 fitur E14
    features = extract_e14_features(
        aligned,
        raw_face_len,
        yaw_asym,
        roll_deg
    )

    # 6. Menyusun fitur sesuai urutan training
    feature_values = [
        features[name]
        for name in MODEL_FEATURES
    ]

    feature_values = np.asarray(
        feature_values,
        dtype=float
    )

    # 7. Validasi fitur
    if not np.isfinite(feature_values).all():
        raise ValueError(
            "Fitur wajah mengandung NaN atau infinity."
        )

    # 8. Membuat DataFrame untuk SVM
    X_input = pd.DataFrame(
        [feature_values],
        columns=MODEL_FEATURES
    )

    return X_input, features
