
from flask import Flask, render_template, request, jsonify, session

from pathlib import Path
import base64
import atexit

import cv2
import joblib
import mediapipe as mp
import numpy as np
import pandas as pd
  
from feature_extractor import (
    evaluate_face_quality,
    aligned_landmarks,
    extract_e14_features,
    distance,
    MODEL_FEATURES
)


# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

app = Flask(__name__)
app.secret_key = "faceshape-local-development-key"
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "E14_SVM_model.joblib"

LANDMARKER_PATH = BASE_DIR / "models" / "face_landmarker.task"


# ==========================================
# MEMUAT MODEL SVM E14
# ==========================================

model_bundle = joblib.load(MODEL_PATH)

svm_model = model_bundle["model"]

model_features = model_bundle["features"]

class_names = model_bundle["labels"]

# Pastikan urutan fitur sama dengan model training
if model_features != MODEL_FEATURES:
    raise RuntimeError(
        "Urutan fitur website tidak sesuai dengan model SVM E14."
    )

print("Model SVM E14 berhasil dimuat.")
print("Jumlah fitur:", len(model_features))
print("Kelas:", class_names)

# ==========================================
# DATABASE REKOMENDASI KACAMATA
# ==========================================

FACE_SHAPE_RECOMMENDATIONS = {

    "Heart": {
        "description": (
            "Bentuk wajah Heart dapat mencoba berbagai "
            "frame yang memberikan keseimbangan visual "
            "pada area wajah."
        ),

        "recommendations": [

            {
                "category": "RECOMMENDED",
                "name": "Aviator",
                "description": (
                    "Frame dengan bentuk khas dan bagian "
                    "bawah yang lebih lebar."
                ),
                "reason": (
                    "Memberikan keseimbangan visual pada "
                    "bagian atas dan bawah wajah."
                )
            },

            {
                "category": "RECOMMENDED",
                "name": "Round Frame",
                "description": (
                    "Kacamata dengan bentuk lensa membulat."
                ),
                "reason": (
                    "Memberikan kontras lembut terhadap "
                    "garis wajah."
                )
            },

            {
                "category": "ALTERNATIVE",
                "name": "Oval Frame",
                "description": (
                    "Frame dengan desain lensa oval."
                ),
                "reason": (
                    "Menawarkan tampilan yang sederhana "
                    "dan proporsional."
                )
            }

        ]
    },


    "Oblong": {
        "description": (
            "Bentuk wajah Oblong dapat mencoba frame "
            "yang memiliki lebar dan tinggi visual "
            "lebih menonjol."
        ),

        "recommendations": [

            {
                "category": "RECOMMENDED",
                "name": "Oversized",
                "description": (
                    "Frame berukuran relatif besar."
                ),
                "reason": (
                    "Memberikan dimensi visual lebih "
                    "pada area wajah."
                )
            },

            {
                "category": "RECOMMENDED",
                "name": "Wayfarer",
                "description": (
                    "Frame dengan bentuk geometris klasik."
                ),
                "reason": (
                    "Memberikan aksen horizontal pada "
                    "tampilan wajah."
                )
            },

            {
                "category": "ALTERNATIVE",
                "name": "Square Frame",
                "description": (
                    "Frame dengan bentuk lensa persegi."
                ),
                "reason": (
                    "Memberikan karakter yang tegas "
                    "pada penampilan."
                )
            }

        ]
    },


    "Oval": {
        "description": (
            "Bentuk wajah Oval memiliki fleksibilitas "
            "dalam mencoba berbagai variasi model frame."
        ),

        "recommendations": [

            {
                "category": "RECOMMENDED",
                "name": "Wayfarer",
                "description": (
                    "Frame klasik dengan desain geometris."
                ),
                "reason": (
                    "Memberikan karakter dan struktur "
                    "pada penampilan."
                )
            },

            {
                "category": "RECOMMENDED",
                "name": "Square Frame",
                "description": (
                    "Frame dengan sudut yang lebih tegas."
                ),
                "reason": (
                    "Memberikan kontras terhadap kontur "
                    "wajah yang cenderung melengkung."
                )
            },

            {
                "category": "ALTERNATIVE",
                "name": "Cat Eye",
                "description": (
                    "Frame dengan sudut luar yang terangkat."
                ),
                "reason": (
                    "Memberikan aksen menarik pada "
                    "bagian atas wajah."
                )
            }

        ]
    },


    "Square": {
        "description": (
            "Bentuk wajah Square dapat mengeksplorasi "
            "frame dengan garis melengkung."
        ),

        "recommendations": [

            {
                "category": "RECOMMENDED",
                "name": "Round Frame",
                "description": (
                    "Frame dengan desain lensa membulat."
                ),
                "reason": (
                    "Memberikan kontras terhadap garis "
                    "wajah yang cenderung tegas."
                )
            },

            {
                "category": "RECOMMENDED",
                "name": "Oval Frame",
                "description": (
                    "Frame dengan desain oval."
                ),
                "reason": (
                    "Memberikan variasi bentuk yang "
                    "lebih lembut."
                )
            },

            {
                "category": "ALTERNATIVE",
                "name": "Cat Eye",
                "description": (
                    "Frame dengan ujung luar sedikit terangkat."
                ),
                "reason": (
                    "Memberikan variasi garis pada "
                    "tampilan wajah."
                )
            }

        ]
    },


    "Round": {
        "description": (
            "Bentuk wajah Round dapat mencoba frame "
            "dengan garis geometris dan sudut yang tegas."
        ),

        "recommendations": [

            {
                "category": "RECOMMENDED",
                "name": "Rectangle",
                "description": (
                    "Frame berbentuk persegi panjang."
                ),
                "reason": (
                    "Memberikan aksen garis horizontal "
                    "dan sudut pada wajah."
                )
            },

            {
                "category": "RECOMMENDED",
                "name": "Square Frame",
                "description": (
                    "Frame dengan bentuk persegi."
                ),
                "reason": (
                    "Memberikan kontras terhadap kontur "
                    "wajah yang membulat."
                )
            },

            {
                "category": "ALTERNATIVE",
                "name": "Geometric",
                "description": (
                    "Frame dengan bentuk geometris unik."
                ),
                "reason": (
                    "Memberikan karakter visual yang "
                    "lebih bervariasi."
                )
            }

        ]
    }

}

# ==========================================
# PEMETAAN GAMBAR FRAME KACAMATA
# ==========================================

FRAME_IMAGES = {
    "Aviator": "aviator-gold.png",
    "Round Frame": "round-tortoise.png",
    "Oval Frame": "oval-gold.png",
    "Oversized": "oversized-square.png",
    "Wayfarer": "wayfarer-black.png",
    "Square Frame": "square-amber.png",
    "Cat Eye": "cat-eye-black.png",
    "Rectangle": "rectangle-metal.png",
    "Geometric": "geometric-black.png"
}


# ==========================================
# MEDIAPIPE
# ==========================================

landmarker = None


def get_landmarker():

    global landmarker

    if landmarker is None:

        options = mp.tasks.vision.FaceLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(
                model_asset_path=str(LANDMARKER_PATH)
            ),
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5
        )

        landmarker = (
            mp.tasks.vision.FaceLandmarker
            .create_from_options(options)
        )

        print("MediaPipe berhasil diinisialisasi.")

    return landmarker


# ==========================================
# MEMBACA GAMBAR BASE64
# ==========================================

def decode_camera_image():

    data = request.get_json(silent=True)

    if not data or "image" not in data:
        raise ValueError("Gambar tidak ditemukan.")

    image_data = data["image"]

    if not image_data.startswith("data:image/"):
        raise ValueError("Format gambar tidak valid.")

    if "," not in image_data:
        raise ValueError("Data gambar tidak valid.")

    encoded_image = image_data.split(",", 1)[1]

    image_bytes = base64.b64decode(
        encoded_image,
        validate=True
    )

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    image_bgr = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if image_bgr is None:
        raise ValueError("Gambar tidak dapat dibaca.")

    return image_bgr


# ==========================================
# MEDIAPIPE IMAGE DETECTION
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
# EKSTRAKSI 13 FITUR E14
# ==========================================

def prepare_e14_features(image_bgr, landmarks):

    height, width = image_bgr.shape[:2]

    raw, aligned, roll_deg, inter_eye = aligned_landmarks(
        landmarks,
        width,
        height
    )

    # Panjang wajah pada gambar asli
    raw_face_len = distance(
        raw,
        10,
        152
    )

    # Menghitung asimetri yaw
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

    yaw_asym = max(d_left, d_right) / (
        min(d_left, d_right) + 1e-6
    )

    # Ekstraksi fitur dengan fungsi E14
    features = extract_e14_features(
        aligned,
        raw_face_len,
        yaw_asym,
        roll_deg
    )

    # Mengikuti urutan fitur model training
    feature_values = [
        features[name]
        for name in model_features
    ]

    feature_values = np.asarray(
        feature_values,
        dtype=float
    )

    if not np.isfinite(feature_values).all():
        raise ValueError(
            "Fitur wajah mengandung NaN atau infinity."
        )

    X_input = pd.DataFrame(
        [feature_values],
        columns=model_features
    )

    return X_input, features


# ==========================================
# PREDIKSI SVM
# ==========================================

def predict_face_shape(X_input):

    # Prediksi kelas
    prediction = svm_model.predict(X_input)[0]

    # Skor decision function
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


# ==========================================
# HALAMAN HOME
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")


# ==========================================
# HALAMAN DETEKSI
# ==========================================

@app.route("/deteksi")
def detect():
    return render_template("detect.html")


# ==========================================
# HALAMAN REKOMENDASI
# ==========================================

@app.route("/rekomendasi")
def recommendation():

    shape = session.get("face_shape")

    if shape not in FACE_SHAPE_RECOMMENDATIONS:

        return render_template(
            "recommendation.html",
            shape=None,
            description=None,
            recommendations=[]
        )

    data = FACE_SHAPE_RECOMMENDATIONS[shape]

    # Menghubungkan setiap frame dengan gambar
    recommendations = []

    for item in data["recommendations"]:

        frame = item.copy()

        frame["image"] = FRAME_IMAGES.get(
            frame["name"],
            "geometric-black.png"
        )

        recommendations.append(frame)

    return render_template(
        "recommendation.html",
        shape=shape,
        description=data["description"],
        recommendations=recommendations
    )


# ==========================================
# API PEMERIKSAAN KUALITAS WAJAH
# ==========================================

@app.route("/api/quality", methods=["POST"])
def check_face_quality():

    try:

        # 1. Membaca gambar dari kamera
        image_bgr = decode_camera_image()

        # 2. Mendeteksi landmark wajah
        landmarks = detect_landmarks(image_bgr)

        # 3. Jika wajah tidak ditemukan
        if landmarks is None:

            return jsonify({
                "success": True,
                "face_detected": False,
                "ready": False,
                "message": "Wajah belum terdeteksi.",
                "checks": [{
                    "label": "Deteksi Wajah",
                    "state": "bad",
                    "message": "Posisikan wajah di depan kamera.",
                    "blocking": True
                }]
            })

        # 4. Memeriksa kualitas wajah
        quality = evaluate_face_quality(
            image_bgr,
            landmarks
        )

        # 5. Mengembalikan hasil ke JavaScript
        return jsonify({
            "success": True,
            **quality
        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception as error:

        print("Quality API Error:", error)

        return jsonify({
            "success": False,
            "message": "Terjadi kesalahan saat memeriksa wajah."
        }), 500


# ==========================================
# API ANALISIS BENTUK WAJAH
# ==========================================

@app.route("/api/analyze", methods=["POST"])
def analyze_face():

    try:

        # 1. Menerima foto
        image_bgr = decode_camera_image()

        # 2. Deteksi landmark
        landmarks = detect_landmarks(image_bgr)

        if landmarks is None:

            return jsonify({
                "success": False,
                "message": "Wajah tidak terdeteksi."
            }), 422

        # 3. Validasi kualitas foto kembali
        quality = evaluate_face_quality(
            image_bgr,
            landmarks
        )

        if not quality["ready"]:

            return jsonify({
                "success": False,
                "message": (
                    "Kualitas foto belum memenuhi persyaratan."
                ),
                "quality": quality
            }), 422

        # 4. Ekstraksi 13 fitur
        X_input, features = prepare_e14_features(
            image_bgr,
            landmarks
        )

        # 5. Prediksi menggunakan SVM
        prediction, relative_scores = predict_face_shape(
            X_input
        )

        # Simpan hasil prediksi untuk halaman rekomendasi
        session["face_shape"] = prediction

        # 6. Hasil analisis
        return jsonify({

            "success": True,

            "face_shape": prediction,

            "scores": relative_scores,

            "score_description": (
                "Skor relatif dari softmax decision function SVM, "
                "bukan probabilitas terkalibrasi."
            ),

            "features": {
                name: round(float(features[name]), 5)
                for name in model_features
            },

            "quality": quality

        })

    except ValueError as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception as error:

        print("Analysis API Error:", error)

        return jsonify({
            "success": False,
            "message": "Terjadi kesalahan saat analisis wajah."
        }), 500


# ==========================================
# PENANGANAN FILE TERLALU BESAR
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "success": False,
        "message": "Ukuran gambar terlalu besar."
    }), 413


# ==========================================
# MENUTUP MEDIAPIPE
# ==========================================

@atexit.register
def close_landmarker():

    global landmarker

    if landmarker is not None:

        landmarker.close()
        landmarker = None

        print("MediaPipe ditutup.")


# ==========================================
# MENJALANKAN FLASK
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        use_reloader=False
    )
