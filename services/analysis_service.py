
import numpy as np
import pandas as pd

from feature_extractor import (
    MODEL_FEATURES,
    aligned_landmarks,
    distance,
    extract_e17_features
)


# =====================================================
# 1. PERSIAPAN 13 FITUR E17
# =====================================================

def prepare_e17_features(image_bgr, landmarks):
    """
    Mempersiapkan 13 fitur wajah untuk model SVM E17.

    Tahapan:
    1. Mengambil ukuran gambar.
    2. Melakukan roll alignment.
    3. Melakukan normalisasi berdasarkan jarak antarmata.
    4. Menghitung yaw asymmetry.
    5. Mengekstraksi 13 fitur E17.
    6. Memvalidasi nilai fitur.
    7. Membuat DataFrame sesuai urutan training E17.

    Returns:
        X_input: DataFrame berisi 13 fitur untuk model.
        features: Dictionary seluruh fitur dan metadata.
    """

    # ---------------------------------------------
    # 1. UKURAN GAMBAR
    # ---------------------------------------------

    if image_bgr is None:
        raise ValueError(
            "Gambar tidak ditemukan."
        )

    height, width = image_bgr.shape[:2]

    if height <= 0 or width <= 0:
        raise ValueError(
            "Ukuran gambar tidak valid."
        )

    # ---------------------------------------------
    # 2. ALIGNMENT DAN NORMALISASI LANDMARK
    # ---------------------------------------------

    raw, aligned, roll_deg, inter_eye = aligned_landmarks(
        landmarks,
        width,
        height
    )

    # ---------------------------------------------
    # 3. PANJANG WAJAH PADA GAMBAR ASLI
    # ---------------------------------------------

    raw_face_len = distance(
        raw,
        10,
        152
    )

    if raw_face_len <= 1e-8:
        raise ValueError(
            "Panjang wajah tidak valid."
        )

    # ---------------------------------------------
    # 4. MENGHITUNG YAW ASYMMETRY
    # ---------------------------------------------

    d_left = distance(
        raw,
        1,
        93
    )

    d_right = distance(
        raw,
        1,
        323
    )

    yaw_asym = max(
        d_left,
        d_right
    ) / (
        min(d_left, d_right) + 1e-6
    )

    # ---------------------------------------------
    # 5. EKSTRAKSI FITUR E17
    # ---------------------------------------------

    features = extract_e17_features(
        aligned,
        raw_face_len,
        yaw_asym,
        roll_deg
    )

    # ---------------------------------------------
    # 6. MEMASTIKAN SELURUH FITUR MODEL TERSEDIA
    # ---------------------------------------------

    missing_features = [
        name
        for name in MODEL_FEATURES
        if name not in features
    ]

    if missing_features:
        raise ValueError(
            "Fitur E17 tidak lengkap: "
            + ", ".join(missing_features)
        )

    # ---------------------------------------------
    # 7. MENYUSUN FITUR SESUAI URUTAN TRAINING
    # ---------------------------------------------

    feature_values = [
        features[name]
        for name in MODEL_FEATURES
    ]

    feature_values = np.asarray(
        feature_values,
        dtype=float
    )

    # ---------------------------------------------
    # 8. VALIDASI NILAI FITUR
    # ---------------------------------------------

    if not np.isfinite(feature_values).all():

        invalid_features = [
            name
            for name, value in zip(
                MODEL_FEATURES,
                feature_values
            )
            if not np.isfinite(value)
        ]

        raise ValueError(
            "Fitur wajah mengandung NaN atau infinity: "
            + ", ".join(invalid_features)
        )

    # ---------------------------------------------
    # 9. MEMBUAT DATAFRAME UNTUK MODEL SVM
    # ---------------------------------------------

    X_input = pd.DataFrame(
        [feature_values],
        columns=MODEL_FEATURES
    )

    return X_input, features


# =====================================================
# 2. KOMPATIBILITAS DENGAN NAMA FUNGSI E14
# =====================================================

def prepare_e14_features(image_bgr, landmarks):
    """
    Alias kompatibilitas untuk kode lama.

    Proses yang dijalankan tetap menggunakan E17.
    """

    return prepare_e17_features(
        image_bgr,
        landmarks
    )
