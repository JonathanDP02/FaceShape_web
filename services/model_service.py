
import joblib
import numpy as np
import pandas as pd

from config import MODEL_PATH
from feature_extractor import MODEL_FEATURES


# =====================================================
# 1. MEMUAT MODEL SVM E17
# =====================================================

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Model E17 tidak ditemukan: {MODEL_PATH}"
    )

model_bundle = joblib.load(MODEL_PATH)

# Memastikan struktur file model sesuai training E17
required_keys = [
    "model",
    "features",
    "labels"
]

for key in required_keys:
    if key not in model_bundle:
        raise RuntimeError(
            f"File model E17 tidak memiliki key: {key}"
        )

svm_model = model_bundle["model"]

model_features = model_bundle["features"]

class_names = model_bundle["labels"]


# =====================================================
# 2. VALIDASI MODEL E17
# =====================================================

if model_features != MODEL_FEATURES:
    raise RuntimeError(
        "Urutan fitur website tidak sesuai dengan model E17."
    )

if len(model_features) != 13:
    raise RuntimeError(
        "Model E17 harus menggunakan tepat 13 fitur."
    )

if not hasattr(svm_model, "predict"):
    raise RuntimeError(
        "Objek model tidak memiliki fungsi predict()."
    )

if not hasattr(svm_model, "decision_function"):
    raise RuntimeError(
        "Model SVM tidak memiliki decision_function()."
    )

# Memastikan kelas model sesuai dengan label training
if list(svm_model.classes_) != list(class_names):
    raise RuntimeError(
        "Urutan kelas model tidak sesuai dengan label E17."
    )

print("======================================")
print("MODEL SVM E17 BERHASIL DIMUAT")
print("======================================")
print("Lokasi model :", MODEL_PATH)
print("Jumlah fitur :", len(model_features))
print("Fitur        :", model_features)
print("Kelas        :", class_names)
print("Pipeline     :", svm_model)
print("======================================")


# =====================================================
# 3. FUNGSI PREDIKSI BENTUK WAJAH
# =====================================================

def predict_face_shape(X_input):

    # ---------------------------------------------
    # Validasi input
    # ---------------------------------------------

    if not isinstance(X_input, pd.DataFrame):
        raise TypeError(
            "Input model harus berupa pandas DataFrame."
        )

    if list(X_input.columns) != model_features:
        raise ValueError(
            "Urutan kolom input tidak sesuai dengan model E17."
        )

    if X_input.shape != (1, 13):
        raise ValueError(
            "Input model harus memiliki ukuran 1 baris dan 13 fitur."
        )

    if not np.isfinite(X_input.to_numpy(dtype=float)).all():
        raise ValueError(
            "Input mengandung NaN atau infinity."
        )

    # ---------------------------------------------
    # Prediksi kelas
    # ---------------------------------------------

    prediction = svm_model.predict(X_input)[0]

    # ---------------------------------------------
    # Mengambil decision function
    # ---------------------------------------------

    raw_scores = svm_model.decision_function(
        X_input
    )

    raw_scores = np.asarray(
        raw_scores,
        dtype=float
    ).reshape(-1)

    # ---------------------------------------------
    # Softmax untuk skor relatif
    # ---------------------------------------------

    exp_scores = np.exp(
        raw_scores - np.max(raw_scores)
    )

    relative_scores = exp_scores / np.sum(
        exp_scores
    )

    # ---------------------------------------------
    # Menyesuaikan urutan kelas
    # ---------------------------------------------

    svm_classes = list(svm_model.classes_)

    score_series = pd.Series(
        relative_scores,
        index=svm_classes
    ).reindex(class_names)

    if score_series.isna().any():
        raise RuntimeError(
            "Terdapat kelas yang tidak memiliki skor prediksi."
        )

    # ---------------------------------------------
    # Membuat hasil prediksi
    # ---------------------------------------------

    results = []

    for label, score in score_series.items():

        results.append({
            "label": label,
            "score": round(
                float(score) * 100,
                2
            )
        })

    return str(prediction), results
