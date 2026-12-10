
from flask import Flask, render_template, request, jsonify, session

from config import (
    SECRET_KEY,
    MAX_CONTENT_LENGTH
)

from feature_extractor import evaluate_face_quality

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

from services.analysis_service import (
    prepare_e17_features
)

from services.image_service import (
    decode_camera_image
)


# =====================================================
# 1. KONFIGURASI APLIKASI FLASK
# =====================================================

app = Flask(__name__)

app.secret_key = SECRET_KEY

app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH


# =====================================================
# 2. HALAMAN HOME
# =====================================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================================
# 3. HALAMAN DETEKSI
# =====================================================

@app.route("/deteksi")
def detect():

    return render_template("detect.html")


# =====================================================
# 4. HALAMAN REKOMENDASI
# =====================================================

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


# =====================================================
# 5. MEMBACA GAMBAR DARI REQUEST
# =====================================================

def get_request_image():

    data = request.get_json(silent=True)

    if not data or "image" not in data:

        raise ValueError(
            "Gambar tidak ditemukan."
        )

    image_data = data["image"]

    image_bgr = decode_camera_image(
        image_data
    )

    if image_bgr is None:

        raise ValueError(
            "Gambar tidak dapat dibaca."
        )

    return image_bgr


# =====================================================
# 6. API PEMERIKSAAN KUALITAS WAJAH
# =====================================================

@app.route("/api/quality", methods=["POST"])
def check_face_quality():

    try:

        # ---------------------------------------------
        # 1. Membaca gambar
        # ---------------------------------------------

        image_bgr = get_request_image()

        # ---------------------------------------------
        # 2. Mendeteksi landmark
        # ---------------------------------------------

        landmarks = detect_landmarks(
            image_bgr
        )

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

        # ---------------------------------------------
        # 3. Pemeriksaan kualitas wajah
        # ---------------------------------------------

        quality = evaluate_face_quality(
            image_bgr,
            landmarks
        )

        # ---------------------------------------------
        # 4. Mengembalikan hasil
        # ---------------------------------------------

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

        app.logger.exception(
            "Quality API Error"
        )

        return jsonify({

            "success": False,

            "message": "Terjadi kesalahan saat memeriksa wajah."

        }), 500


# =====================================================
# 7. API ANALISIS BENTUK WAJAH E17
# =====================================================

@app.route("/api/analyze", methods=["POST"])
def analyze_face():

    try:

        # ---------------------------------------------
        # 1. Menerima gambar
        # ---------------------------------------------

        image_bgr = get_request_image()

        # ---------------------------------------------
        # 2. Deteksi landmark MediaPipe
        # ---------------------------------------------

        landmarks = detect_landmarks(
            image_bgr
        )

        if landmarks is None:

            return jsonify({

                "success": False,

                "message": "Wajah tidak terdeteksi."

            }), 422

        # ---------------------------------------------
        # 3. Pemeriksaan kualitas gambar
        # ---------------------------------------------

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

        # ---------------------------------------------
        # 4. Ekstraksi 13 fitur E17
        # ---------------------------------------------

        X_input, features = prepare_e17_features(
            image_bgr,
            landmarks
        )

        # ---------------------------------------------
        # 5. Validasi fitur
        # ---------------------------------------------

        if list(X_input.columns) != model_features:

            raise ValueError(
                "Urutan fitur tidak sesuai dengan model E17."
            )

        # ---------------------------------------------
        # 6. Prediksi menggunakan SVM E17
        # ---------------------------------------------

        prediction, relative_scores = predict_face_shape(
            X_input
        )

        # ---------------------------------------------
        # 7. Menyimpan hasil prediksi
        # ---------------------------------------------

        session["face_shape"] = prediction

        # ---------------------------------------------
        # 8. Menyiapkan hasil fitur
        # ---------------------------------------------

        feature_results = {

            name: round(
                float(features[name]),
                5
            )

            for name in model_features

        }

        # ---------------------------------------------
        # 9. Mengembalikan hasil analisis
        # ---------------------------------------------

        return jsonify({

            "success": True,

            "face_shape": prediction,

            "scores": relative_scores,

            "score_description": (
                "Skor relatif dari softmax decision function SVM, "
                "bukan probabilitas terkalibrasi."
            ),

            "features": feature_results,

            "quality": quality

        })

    except ValueError as error:

        return jsonify({

            "success": False,

            "message": str(error)

        }), 400

    except Exception as error:

        app.logger.exception(
            "Analysis API Error"
        )

        return jsonify({

            "success": False,

            "message": "Terjadi kesalahan saat analisis wajah."

        }), 500


# =====================================================
# 8. PENANGANAN FILE TERLALU BESAR
# =====================================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({

        "success": False,

        "message": "Ukuran gambar terlalu besar."

    }), 413


# =====================================================
# 9. MENJALANKAN APLIKASI
# =====================================================

if __name__ == "__main__":

    app.run(

        debug=True,

        use_reloader=False

    )
