
import math

import cv2
import numpy as np


# =====================================================
# 1. KONFIGURASI E17
# =====================================================

MIN_FACE_LENGTH_PX = 90.0
MAX_YAW_ASYM = 1.45

# Urutan fitur HARUS sama dengan urutan saat training E17.
MODEL_FEATURES = [
    "Jawline_Ratio",
    "Upper_to_Lower_Area_Ratio",
    "Forehead_Ratio",
    "Lower_Cheek_Width_Ratio",
    "Upper_Cheek_Width_Ratio",
    "Jaw_Angle_Deg",
    "Lower_Jaw_V_Angle_Deg",
    "Chin_Taper_Ratio",
    "Jaw_to_Chin_Ratio",
    "Nose_to_Mouth_Ratio",
    "Mouth_to_Chin_Ratio",
    "Circularity",
    "Contour_Perimeter",
]


# =====================================================
# 2. KONFIGURASI PANDUAN KAMERA
# =====================================================

MAX_ROLL_HINT_DEG = 12.0
MIN_FACE_BRIGHTNESS = 65.0
MAX_FACE_HEIGHT_RATIO = 0.82

CENTER_MIN_X = 0.38
CENTER_MAX_X = 0.62

CENTER_MIN_Y = 0.38
CENTER_MAX_Y = 0.62


# =====================================================
# 3. LANDMARK E17
# =====================================================

CONTOUR_IDS = [
    10, 338, 297, 332, 284, 251, 389, 356, 454, 323,
    361, 288, 397, 365, 379, 400, 152, 176, 150, 136,
    172, 58, 132, 93, 234, 127, 162, 21, 54, 103,
    67, 109
]

ALL_IDS = sorted(
    set(
        [
            1, 2, 10, 13, 33, 50, 58, 71, 93, 136,
            150, 152, 172, 176, 234, 263, 280, 288,
            301, 323, 365, 379, 397, 400, 454
        ] + CONTOUR_IDS
    )
)


# =====================================================
# 4. FUNGSI BANTU GEOMETRIS
# =====================================================

def distance(points, first, second):
    return float(
        np.linalg.norm(
            points[first] - points[second]
        )
    )


def vertical_distance(points, first, second):
    return float(
        abs(
            points[first][1] - points[second][1]
        )
    )


def angle_deg(points, first, vertex, second):

    v1 = points[first] - points[vertex]
    v2 = points[second] - points[vertex]

    denominator = (
        np.linalg.norm(v1) *
        np.linalg.norm(v2)
    )

    if denominator <= 1e-8:
        raise ValueError("Sudut tidak valid.")

    cosine = np.clip(
        np.dot(v1, v2) / denominator,
        -1.0,
        1.0
    )

    return float(
        np.degrees(
            np.arccos(cosine)
        )
    )


# =====================================================
# 5. FUNGSI PEMBAGIAN AREA KONTUR E17
# =====================================================

def polygon_area(poly):

    pts = np.asarray(
        poly,
        dtype=np.float64
    )

    if len(pts) < 3:
        return 0.0

    x = pts[:, 0]
    y = pts[:, 1]

    return float(
        0.5 * abs(
            np.dot(x, np.roll(y, -1)) -
            np.dot(y, np.roll(x, -1))
        )
    )


def clip_polygon_y(poly, y_line, keep_le=True):

    pts = np.asarray(
        poly,
        dtype=np.float64
    )

    n = len(pts)

    if n < 3:
        return np.empty(
            (0, 2),
            dtype=np.float64
        )

    def inside(point):

        if keep_le:
            return point[1] <= y_line

        return point[1] >= y_line

    output = []

    for i in range(n):

        p1 = pts[i]
        p2 = pts[(i + 1) % n]

        in1 = inside(p1)
        in2 = inside(p2)

        if in1 and in2:

            output.append(p2)

        elif in1 and not in2:

            dy = p2[1] - p1[1]

            t = (
                (y_line - p1[1]) / dy
                if abs(dy) > 1e-12
                else 0.0
            )

            output.append(
                p1 + t * (p2 - p1)
            )

        elif not in1 and in2:

            dy = p2[1] - p1[1]

            t = (
                (y_line - p1[1]) / dy
                if abs(dy) > 1e-12
                else 0.0
            )

            output.append(
                p1 + t * (p2 - p1)
            )

            output.append(p2)

    if output:
        return np.asarray(
            output,
            dtype=np.float64
        )

    return np.empty(
        (0, 2),
        dtype=np.float64
    )


def split_contour_area_ratio(
    points,
    contour_ids=CONTOUR_IDS
):

    contour = np.array(
        [
            points[index]
            for index in contour_ids
        ],
        dtype=np.float64
    )

    # Garis pembagi berdasarkan landmark tulang pipi 93 dan 323.
    y_mid = 0.5 * (
        float(points[93][1]) +
        float(points[323][1])
    )

    # Menentukan orientasi bagian atas wajah.
    upper_is_le = (
        float(points[10][1]) <
        float(points[152][1])
    )

    upper_poly = clip_polygon_y(
        contour,
        y_mid,
        keep_le=upper_is_le
    )

    lower_poly = clip_polygon_y(
        contour,
        y_mid,
        keep_le=(not upper_is_le)
    )

    upper_area = polygon_area(upper_poly)
    lower_area = polygon_area(lower_poly)

    if lower_area <= 1e-10:
        raise ValueError(
            "Luas kontur bawah tidak valid."
        )

    return float(
        upper_area / lower_area
    )


# =====================================================
# 6. HELPER PEMERIKSAAN KUALITAS
# =====================================================

def add_check(
    checks,
    label,
    state,
    message,
    blocking=False
):

    checks.append({
        "label": label,
        "state": state,
        "message": message,
        "blocking": blocking
    })


# =====================================================
# 7. PEMERIKSAAN KUALITAS WAJAH
# =====================================================

def evaluate_face_quality(image_bgr, landmarks):

    height, width = image_bgr.shape[:2]

    if height <= 0 or width <= 0:
        raise ValueError(
            "Ukuran gambar tidak valid."
        )

    checks = []
    warnings = []

    # Mengubah koordinat landmark menjadi piksel.
    raw = {
        index: np.array([
            float(landmarks[index].x) * width,
            float(landmarks[index].y) * height
        ])
        for index in ALL_IDS
    }

    # ---------------------------------------------
    # 1. UKURAN WAJAH
    # ---------------------------------------------

    face_length = distance(
        raw,
        10,
        152
    )

    if face_length < MIN_FACE_LENGTH_PX:

        add_check(
            checks,
            "Ukuran Wajah",
            "bad",
            "Wajah terlalu jauh. Dekatkan wajah ke kamera.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Ukuran Wajah",
            "good",
            "Ukuran wajah sudah mencukupi."
        )

    # ---------------------------------------------
    # 2. ASIMETRI YAW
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

    if yaw_asym > MAX_YAW_ASYM:

        add_check(
            checks,
            "Arah Wajah",
            "bad",
            "Wajah terlalu menoleh. Hadapkan wajah lurus ke kamera.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Arah Wajah",
            "good",
            "Arah wajah sudah sesuai."
        )

    # ---------------------------------------------
    # 3. KEMIRINGAN KEPALA
    # ---------------------------------------------

    eye_left = raw[33]
    eye_right = raw[263]

    eye_vector = eye_right - eye_left

    roll_deg = float(
        np.degrees(
            np.arctan2(
                eye_vector[1],
                eye_vector[0]
            )
        )
    )

    if abs(roll_deg) > MAX_ROLL_HINT_DEG:

        add_check(
            checks,
            "Kemiringan Kepala",
            "warning",
            "Kepala sedikit miring. Coba tegakkan kepala."
        )

        warnings.append(
            "Kemiringan kepala perlu diperbaiki."
        )

    else:

        add_check(
            checks,
            "Kemiringan Kepala",
            "good",
            "Posisi kepala sudah baik."
        )

    # ---------------------------------------------
    # 4. POSISI WAJAH DI KAMERA
    # ---------------------------------------------

    contour = np.array([
        raw[index]
        for index in CONTOUR_IDS
    ])

    min_x = float(contour[:, 0].min())
    max_x = float(contour[:, 0].max())

    min_y = float(contour[:, 1].min())
    max_y = float(contour[:, 1].max())

    face_center_x = (
        (min_x + max_x) / 2
    ) / width

    face_center_y = (
        (min_y + max_y) / 2
    ) / height

    if face_center_x < CENTER_MIN_X:

        add_check(
            checks,
            "Posisi Horizontal",
            "bad",
            "Geser wajah sedikit ke kiri.",
            blocking=True
        )

    elif face_center_x > CENTER_MAX_X:

        add_check(
            checks,
            "Posisi Horizontal",
            "bad",
            "Geser wajah sedikit ke kanan.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Posisi Horizontal",
            "good",
            "Posisi wajah sudah di tengah."
        )

    # Posisi vertikal.
    if face_center_y < CENTER_MIN_Y:

        add_check(
            checks,
            "Posisi Vertikal",
            "bad",
            "Turunkan posisi wajah sedikit.",
            blocking=True
        )

    elif face_center_y > CENTER_MAX_Y:

        add_check(
            checks,
            "Posisi Vertikal",
            "bad",
            "Naikkan posisi wajah sedikit.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Posisi Vertikal",
            "good",
            "Posisi vertikal wajah sudah sesuai."
        )

    # ---------------------------------------------
    # 5. JARAK KAMERA
    # ---------------------------------------------

    face_height_ratio = (
        (max_y - min_y) / height
    )

    if face_height_ratio > MAX_FACE_HEIGHT_RATIO:

        add_check(
            checks,
            "Jarak Kamera",
            "bad",
            "Wajah terlalu dekat. Mundur sedikit dari kamera.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Jarak Kamera",
            "good",
            "Jarak kamera sudah sesuai."
        )

    # ---------------------------------------------
    # 6. PENCAHAYAAN
    # ---------------------------------------------

    gray = cv2.cvtColor(
        image_bgr,
        cv2.COLOR_BGR2GRAY
    )

    x1 = max(0, int(min_x))
    x2 = min(width, int(max_x))

    y1 = max(0, int(min_y))
    y2 = min(height, int(max_y))

    face_roi = gray[y1:y2, x1:x2]

    if face_roi.size == 0:
        raise ValueError(
            "Area wajah tidak valid."
        )

    brightness = float(
        np.mean(face_roi)
    )

    if brightness < MIN_FACE_BRIGHTNESS:

        add_check(
            checks,
            "Pencahayaan",
            "bad",
            "Pencahayaan terlalu gelap. Cari tempat yang lebih terang.",
            blocking=True
        )

    else:

        add_check(
            checks,
            "Pencahayaan",
            "good",
            "Pencahayaan sudah mencukupi."
        )

    # ---------------------------------------------
    # 7. STATUS AKHIR
    # ---------------------------------------------

    blocking_errors = [
        item
        for item in checks
        if item["blocking"] and item["state"] != "good"
    ]

    ready = len(blocking_errors) == 0

    return {
        "face_detected": True,
        "ready": ready,
        "face_length": round(face_length, 2),
        "yaw_asym": round(yaw_asym, 3),
        "roll_deg": round(roll_deg, 2),
        "brightness": round(brightness, 2),
        "checks": checks,
        "warnings": warnings
    }


# =====================================================
# 8. ALIGNMENT DAN NORMALISASI LANDMARK
# =====================================================

def aligned_landmarks(landmarks, width, height):

    raw_xy = {
        index: np.array([
            float(landmarks[index].x) * width,
            float(landmarks[index].y) * height
        ])
        for index in ALL_IDS
    }

    eye_left = raw_xy[33]
    eye_right = raw_xy[263]

    eye_vector = eye_right - eye_left

    inter_eye = float(
        np.linalg.norm(eye_vector)
    )

    if inter_eye <= 1e-8:
        raise ValueError(
            "Jarak mata tidak valid."
        )

    roll_deg = float(
        np.degrees(
            np.arctan2(
                eye_vector[1],
                eye_vector[0]
            )
        )
    )

    cosine = math.cos(
        -math.radians(roll_deg)
    )

    sine = math.sin(
        -math.radians(roll_deg)
    )

    rotation = np.array([
        [cosine, -sine],
        [sine, cosine]
    ])

    center = (
        eye_left + eye_right
    ) / 2.0

    # Alignment dan normalisasi menggunakan jarak antarmata.
    aligned = {
        index: (
            rotation @ (point - center)
        ) / inter_eye

        for index, point in raw_xy.items()
    }

    return (
        raw_xy,
        aligned,
        roll_deg,
        inter_eye
    )


# =====================================================
# 9. EKSTRAKSI 13 FITUR E17
# =====================================================

def extract_e17_features(
    points,
    face_len_px,
    yaw_asym,
    roll_deg
):

    # ---------------------------------------------
    # MENGHITUNG DIMENSI WAJAH
    # ---------------------------------------------

    jaw_width = distance(
        points,
        234,
        454
    )

    cheek_width = distance(
        points,
        93,
        323
    )

    face_length = distance(
        points,
        10,
        152
    )

    forehead_width = distance(
        points,
        71,
        301
    )

    upper_cheek_width = distance(
        points,
        50,
        280
    )

    lower_cheek_width = distance(
        points,
        172,
        397
    )

    lower_jaw_width = distance(
        points,
        150,
        379
    )

    chin_width = distance(
        points,
        176,
        400
    )

    # ---------------------------------------------
    # VALIDASI DIMENSI
    # ---------------------------------------------

    if (
        face_length <= 1e-8
        or cheek_width <= 1e-8
        or chin_width <= 1e-8
        or lower_jaw_width <= 1e-8
    ):
        raise ValueError(
            "Dimensi wajah tidak valid."
        )

    # ---------------------------------------------
    # 1. JAW ANGLE
    # ---------------------------------------------

    jaw_left = angle_deg(
        points,
        58,
        172,
        136
    )

    jaw_right = angle_deg(
        points,
        288,
        397,
        365
    )

    jaw_angle = (
        jaw_left + jaw_right
    ) / 2.0

    # ---------------------------------------------
    # 2. LOWER JAW V ANGLE
    # ---------------------------------------------

    lower_jaw_v_angle = angle_deg(
        points,
        150,
        152,
        379
    )

    # ---------------------------------------------
    # 3. PROPORSI VERTIKAL
    # ---------------------------------------------

    nose_mouth = vertical_distance(
        points,
        2,
        13
    )

    mouth_chin = vertical_distance(
        points,
        13,
        152
    )

    # ---------------------------------------------
    # 4. DESKRIPTOR KONTUR
    # ---------------------------------------------

    contour = np.array(
        [
            points[index]
            for index in CONTOUR_IDS
        ],
        dtype=np.float32
    )

    area = float(
        abs(
            cv2.contourArea(contour)
        )
    )

    perimeter = float(
        cv2.arcLength(
            contour.reshape((-1, 1, 2)),
            True
        )
    )

    circularity = (
        4.0 * math.pi * area /
        (perimeter * perimeter)

        if perimeter > 1e-8
        else np.nan
    )

    # Fitur pengganti Cheekbone_Ratio pada E17.
    upper_lower_area_ratio = split_contour_area_ratio(
        points,
        CONTOUR_IDS
    )

    # ---------------------------------------------
    # HASIL 13 FITUR E17
    # ---------------------------------------------

    features = {

        # 01
        "Jawline_Ratio":
            jaw_width / face_length,

        # 02
        "Upper_to_Lower_Area_Ratio":
            upper_lower_area_ratio,

        # 03
        "Forehead_Ratio":
            forehead_width / cheek_width,

        # 04
        "Lower_Cheek_Width_Ratio":
            lower_cheek_width / face_length,

        # 05
        "Upper_Cheek_Width_Ratio":
            upper_cheek_width / face_length,

        # 06
        "Jaw_Angle_Deg":
            jaw_angle,

        # 07
        "Lower_Jaw_V_Angle_Deg":
            lower_jaw_v_angle,

        # 08
        "Chin_Taper_Ratio":
            chin_width / lower_jaw_width,

        # 09
        "Jaw_to_Chin_Ratio":
            jaw_width / chin_width,

        # 10
        "Nose_to_Mouth_Ratio":
            nose_mouth / face_length,

        # 11
        "Mouth_to_Chin_Ratio":
            mouth_chin / face_length,

        # 12
        "Circularity":
            circularity,

        # 13
        "Contour_Perimeter":
            perimeter,

        # -----------------------------------------
        # METADATA DIAGNOSTIK
        # Tidak dimasukkan ke MODEL_FEATURES.
        # -----------------------------------------

        "Cheekbone_Ratio":
            cheek_width / face_length,

        "Yaw_Asym":
            yaw_asym,

        "Roll_Angle_Deg":
            roll_deg,

        "Raw_Face_Length_Px":
            face_len_px
    }

    return features


# =====================================================
# 10. ANCHOR LANDMARK UNTUK VIRTUAL TRY-ON KACAMATA
# =====================================================

def extract_eyewear_anchors(landmarks, width, height):
    """
    Mengekstrak titik anchor piksel dari MediaPipe FaceLandmarker
    untuk penempatan overlay kacamata virtual secara presisi.
    Tidak memengaruhi ekstraksi 13 fitur E17.
    """
    def pt(index):
        return np.array([
            float(landmarks[index].x) * width,
            float(landmarks[index].y) * height,
        ], dtype=float)

    left_outer = pt(33)
    left_inner = pt(133)
    right_outer = pt(263)
    right_inner = pt(362)
    nose_bridge = pt(168)
    left_temple = pt(234)
    right_temple = pt(454)

    left_eye = (left_outer + left_inner) / 2.0
    right_eye = (right_outer + right_inner) / 2.0

    eye_vector = right_outer - left_outer
    inter_eye_px = float(np.linalg.norm(eye_vector))
    face_width_px = float(np.linalg.norm(right_temple - left_temple))
    roll_deg = float(np.degrees(np.arctan2(eye_vector[1], eye_vector[0])))

    return {
        "left_eye": {"x": round(float(left_eye[0]), 2), "y": round(float(left_eye[1]), 2)},
        "right_eye": {"x": round(float(right_eye[0]), 2), "y": round(float(right_eye[1]), 2)},
        "left_eye_outer": {"x": round(float(left_outer[0]), 2), "y": round(float(left_outer[1]), 2)},
        "right_eye_outer": {"x": round(float(right_outer[0]), 2), "y": round(float(right_outer[1]), 2)},
        "nose_bridge": {"x": round(float(nose_bridge[0]), 2), "y": round(float(nose_bridge[1]), 2)},
        "left_temple": {"x": round(float(left_temple[0]), 2), "y": round(float(left_temple[1]), 2)},
        "right_temple": {"x": round(float(right_temple[0]), 2), "y": round(float(right_temple[1]), 2)},
        "inter_eye_px": round(inter_eye_px, 2),
        "face_width_px": round(face_width_px, 2),
        "roll_deg": round(roll_deg, 2),
        "image_width": int(width),
        "image_height": int(height),
    }


# =====================================================
# 11. KOMPATIBILITAS DENGAN KODE LAMA
# =====================================================

# Jika analysis_service.py masih memanggil
# extract_e14_features(), fungsi ini akan tetap tersedia.
# Namun, fitur yang dihasilkan sudah menggunakan E17.

def extract_e14_features(
    points,
    face_len_px,
    yaw_asym,
    roll_deg
):

    return extract_e17_features(
        points,
        face_len_px,
        yaw_asym,
        roll_deg
    )
