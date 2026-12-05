
import joblib
import numpy as np
import pandas as pd

from config import MODEL_PATH
from feature_extractor import MODEL_FEATURES


# ==========================================
# MEMUAT MODEL SVM E14
# ==========================================

model_bundle = joblib.load(MODEL_PATH)

svm_model = model_bundle["model"]

model_features = model_bundle["features"]

class_names = model_bundle["labels"]


# ==========================================
# VALIDASI URUTAN FITUR
# ==========================================

if model_features != MODEL_FEATURES:

    raise RuntimeError(
        "Urutan fitur website tidak sesuai dengan model SVM E14."
    )


print("Model SVM E14 berhasil dimuat.")
print("Jumlah fitur:", len(model_features))
print("Kelas:", class_names)


# ==========================================
# FUNGSI PREDIKSI SVM
# ==========================================

def predict_face_shape(X_input):

    # Prediksi kelas
    prediction = svm_model.predict(X_input)[0]

    # Mengambil decision function
    raw_scores = svm_model.decision_function(
        X_input
    )[0]

    raw_scores = np.asarray(
        raw_scores,
        dtype=float
    )

    # Softmax untuk skor relatif
    exp_scores = np.exp(
        raw_scores - np.max(raw_scores)
    )

    relative_scores = exp_scores / np.sum(
        exp_scores
    )

    svm_classes = list(svm_model.classes_)

    score_series = pd.Series(
        relative_scores,
        index=svm_classes
    ).reindex(class_names)

    results = []

    for label, score in score_series.items():

        results.append({
            "label": label,
            "score": round(float(score) * 100, 2)
        })

    return str(prediction), results
