import base64
import binascii

import cv2
import numpy as np


# ==========================================
# DECODE CAMERA IMAGE
# ==========================================

def decode_camera_image(image_data):
    
    # 1. Validasi format gambar
    if (
        not isinstance(image_data, str)
        or not image_data.startswith("data:image/")
    ):
        raise ValueError("Format gambar tidak valid.")

    if "," not in image_data:
        raise ValueError("Data gambar tidak valid.")

    # 2. Pisahkan data Base64
    encoded_image = image_data.split(",", 1)[1]

    # 3. Decode Base64
    try:
        image_bytes = base64.b64decode(
            encoded_image,
            validate=True
        )

    except (binascii.Error, ValueError):
        raise ValueError(
            "Data gambar Base64 tidak valid."
        )

    # 4. Konversi menjadi array NumPy
    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    # 5. Decode menggunakan OpenCV
    image_bgr = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    # 6. Validasi gambar
    if image_bgr is None:
        raise ValueError(
            "Gambar tidak dapat dibaca."
        )

    return image_bgr
