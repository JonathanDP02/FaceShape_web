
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
