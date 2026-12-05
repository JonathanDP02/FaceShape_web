from flask import Flask, render_template, request, jsonify, session

import cv2
import numpy as np
  
from feature_extractor import (
    evaluate_face_quality,
    aligned_landmarks,
    extract_e14_features,
    distance,
    MODEL_FEATURES
)

from config import (
    SECRET_KEY,
    MAX_CONTENT_LENGTH,
    MODEL_PATH,
    LANDMARKER_PATH
)

from data.recommendations import (
    FACE_SHAPE_RECOMMENDATIONS,
    FRAME_IMAGES
)

from services.model_service import (
    model_features,
    predict_face_shape
)

from services.mediapipe_service import (
    detect_landmarks
)

from services.analysis_service import prepare_e14_features

from services.image_service import decode_camera_image

# ==========================================
# KONFIGURASI APLIKASI
# ==========================================

app = Flask(__name__)

app.secret_key = SECRET_KEY

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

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
# MEMBACA GAMBAR DARI REQUEST
# ==========================================

def get_request_image():

    data = request.get_json(silent=True)

    if not data or "image" not in data:
        raise ValueError("Gambar tidak ditemukan.")

    image_data = data["image"]

    return decode_camera_image(image_data)

# ==========================================
# API PEMERIKSAAN KUALITAS WAJAH
# ==========================================

@app.route("/api/quality", methods=["POST"])
def check_face_quality():

    try:

        # 1. Membaca gambar dari kamera
        image_bgr = get_request_image()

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
        image_bgr = get_request_image()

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
# MENJALANKAN FLASK
# ==========================================

if __name__ == "__main__":

    app.run(
        debug=True,
        use_reloader=False
    )
