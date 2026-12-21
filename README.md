# FaceShape — Klasifikasi Bentuk Wajah (E17 SVM) & Virtual Eyewear Try-On

Aplikasi web berbasis **Flask** untuk mendeteksi bentuk wajah secara real-time melalui kamera, mengklasifikasikannya ke dalam **5 kategori bentuk wajah** (`Heart`, `Oblong`, `Oval`, `Round`, `Square`) menggunakan **MediaPipe FaceLandmarker (468 titik)** dan model **SVM RBF (`E17`, 13 fitur hibrida)**, memberikan rekomendasi model frame kacamata, serta mencoba kacamata secara virtual (*Virtual Try-On*).

---

## Fitur Utama

1. **Real-Time Face Quality Gating (`/api/quality`)**
   - Memeriksa kualitas wajah sebelum pengambilan gambar agar inferensi stabil dan akurat:
     - Ukuran wajah (`FaceLength >= 90 px`)
     - Arah wajah / pose frontal (`Yaw Asymmetry <= 1.45`)
     - Posisi wajah di tengah bingkai oval (horizontal & vertikal)
     - Jarak kamera (`face_height_ratio <= 0.82`)
     - Pencahayaan area wajah (`brightness >= 65`)
     - Indikator kemiringan kepala (`|Roll| <= 12°`)
2. **Auto Capture Otomatis (3 Detik)**
   - Saat seluruh syarat kualitas terpenuhi (`ready = true`), bingkai oval berubah hijau dan hitung mundur **3 → 2 → 1** berjalan otomatis (bisa dimatikan lewat toggle **Auto Capture** untuk mode manual).
   - Hitung mundur otomatis batal jika posisi wajah keluar dari syarat.
   - Setelah foto diambil, sistem **otomatis menjalankan analisis E17 SVM** dan langsung membuka **Virtual Try-On Studio** dengan frame rekomendasi pertama terpasang.
3. **Klasifikasi Bentuk Wajah E17 SVM (`/api/analyze`)**
   - Menggunakan model produksi `models/E17_SVM_model.joblib` (`StandardScaler` + `SVC(kernel='rbf', C=50, gamma=0.02, class_weight='balanced')`).
   - Mengekstrak **13 fitur geometris hibrida E17** (identik 100% dengan pipeline training Colab, bebas *train-test skew*) dan menampilkan skor relatif 5 kelas (softmax dari `decision_function`).
4. **Virtual Try-On Kacamata (3 Mode)**
   - **Live Try-On (`/deteksi`):** Mencoba 9 model frame secara langsung saat kamera aktif. Overlay hanya digambar pada `<canvas>` visual (cermin `scaleX(-1)`) dan **tidak pernah ikut ter-capture** ke foto yang dikirim ke MediaPipe/SVM sehingga akurasi klasifikasi tetap terjaga.
   - **Post-Capture Try-On Studio (`/deteksi`):** Otomatis memasang frame rekomendasi #1 setelah analisis selesai, menyediakan pemilih 9 frame (dengan badge **Rekomendasi**), slider penyesuaian **Ukuran Frame (`80%–130%`)** dan **Posisi Atas/Bawah (`-20px` s/d `+20px`)**, tombol **Reset Posisi**, serta **Simpan Foto Try-On**.
   - **Try-On Halaman Rekomendasi (`/rekomendasi`):** Foto dan titik anchor wajah tersimpan di `sessionStorage` sehingga pengguna dapat menekan tombol **"Coba di Wajahmu"** pada setiap kartu rekomendasi kacamata.
5. **Rekomendasi Kacamata Personalisasi**
   - Menampilkan 3 model frame rekomendasi beserta deskripsi dan alasan kesesuaiannya untuk setiap bentuk wajah dari koleksi 9 frame (`Aviator`, `Round Frame`, `Oval Frame`, `Oversized`, `Wayfarer`, `Square Frame`, `Cat Eye`, `Rectangle`, `Geometric`).

---

## Ringkasan 13 Fitur Model `E17`

Seluruh koordinat landmark dinormalisasi melalui *roll alignment* berbasis garis mata (`33–263`) dan dibagi dengan jarak antarmata (*inter-eye distance*):

| No | Nama Fitur | Deskripsi Singkat |
| :-: | :--- | :--- |
| 1 | `Jawline_Ratio` | Rasio lebar rahang (`234–454`) terhadap panjang wajah (`10–152`) |
| 2 | `Upper_to_Lower_Area_Ratio` | Rasio luas kontur wajah atas vs bawah (dipotong pada garis pipi `93–323`) |
| 3 | `Forehead_Ratio` | Rasio lebar dahi (`71–301`) terhadap lebar tulang pipi (`93–323`) |
| 4 | `Lower_Cheek_Width_Ratio` | Rasio lebar pipi bawah (`172–397`) terhadap panjang wajah |
| 5 | `Upper_Cheek_Width_Ratio` | Rasio lebar pipi atas (`50–280`) terhadap panjang wajah |
| 6 | `Jaw_Angle_Deg` | Rata-rata sudut rahang kiri (`58–172–136`) dan kanan (`288–397–365`) |
| 7 | `Lower_Jaw_V_Angle_Deg` | Sudut V rahang bawah (`150–152–379`) untuk menangkap peruncingan `Heart` |
| 8 | `Chin_Taper_Ratio` | Rasio lebar dagu (`176–400`) terhadap rahang bawah (`150–379`) |
| 9 | `Jaw_to_Chin_Ratio` | Rasio lebar rahang (`234–454`) terhadap lebar dagu (`176–400`) |
| 10 | `Nose_to_Mouth_Ratio` | Proporsi vertikal hidung ke mulut (`2–13`) terhadap panjang wajah |
| 11 | `Mouth_to_Chin_Ratio` | Proporsi vertikal mulut ke dagu (`13–152`) terhadap panjang wajah |
| 12 | `Circularity` | Kebulatan kontur 32 titik wajah ($4\pi \cdot \text{Area} / \text{Perimeter}^2$) |
| 13 | `Contour_Perimeter` | Keliling kontur 32 titik wajah ternormalisasi |

---

## Struktur Proyek

```text
FaceShape_web/
├── app.py                              # Aplikasi utama Flask & endpoint API
├── config.py                           # Konfigurasi path model & Flask
├── feature_extractor.py                # Quality check, ekstraksi 13 fitur E17 & anchor Try-On
├── cek_model.py                        # Script utilitas verifikasi file model .joblib
├── requirements.txt                    # Daftar dependensi Python
├── data/
│   └── recommendations.py              # Pemetaan 5 bentuk wajah ke rekomendasi & gambar frame
├── models/
│   ├── E17_SVM_model.joblib            # Model klasifikasi produksi (E17 SVM)
│   ├── E17_DecisionTree_model.joblib   # Model pembanding (E17 Decision Tree)
│   └── face_landmarker.task            # Model MediaPipe FaceLandmarker (468 landmark)
├── services/
│   ├── analysis_service.py             # Persiapan DataFrame 13 fitur E17 untuk inferensi
│   ├── image_service.py                # Decode gambar Base64 dari kamera
│   ├── mediapipe_service.py            # Inisialisasi & deteksi landmark MediaPipe
│   └── model_service.py                # Loader & validasi model SVM + skor softmax
├── static/
│   ├── css/style.css                   # Styling halaman Home, Deteksi, Try-On & Rekomendasi
│   ├── images/                         # 9 gambar kartu produk kacamata
│   │   └── overlays/                   # 9 aset kacamata RGBA transparan untuk Virtual Try-On
│   └── js/
│       ├── tryon.js                    # Engine canvas Virtual Try-On berbasis anchor landmark
│       ├── camera.js                   # Kontrol kamera, Auto Capture, Live & Post-Capture Try-On
│       └── recommendation_tryon.js     # Integrasi pratinjau Try-On di halaman /rekomendasi
└── templates/
    ├── index.html                      # Halaman utama (Home)
    ├── detect.html                     # Halaman kamera, Auto Capture, hasil E17 & Try-On Studio
    └── recommendation.html             # Halaman rekomendasi kacamata & pratinjau Try-On
```

---

## Cara Instalasi & Menjalankan Secara Lokal

### Prasyarat
- **Python 3.10** (direkomendasikan agar kompatibel penuh dengan `scikit-learn==1.6.1` dan `mediapipe==0.10.35`)
- Webcam aktif & browser modern (Chrome / Edge / Firefox)

### 1. Buat & Aktifkan Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Verifikasi Model E17 (Opsional)
```bash
python cek_model.py
```

### 3. Jalankan Server Flask
```bash
python app.py
```
Buka browser dan akses: **`http://127.0.0.1:5000`**

---

## Daftar Route & API

| Method | Endpoint | Fungsi |
| :---: | :--- | :--- |
| `GET` | `/` | Halaman utama (*landing page*) |
| `GET` | `/deteksi` | Halaman kamera, Auto Capture, hasil klasifikasi `E17`, & Try-On Studio |
| `GET` | `/rekomendasi` | Halaman rekomendasi kacamata berdasarkan hasil `session["face_shape"]` & Try-On |
| `POST` | `/api/quality` | Memeriksa kualitas frame kamera real-time dan mengembalikan `eyewear_anchors` |
| `POST` | `/api/analyze` | Mengekstrak 13 fitur `E17`, memprediksi bentuk wajah, dan mengembalikan skor, `eyewear_anchors`, `recommendations`, serta `all_frames` |

---

## Catatan & Batasan
- **Pose & Pencahayaan:** Akurasi terbaik diperoleh pada pose wajah frontal (`Yaw <= 1.45`), pencahayaan merata, dan tanpa kacamata asli saat proses deteksi.
- **Interpretasi Skor:** Persentase pada grafik hasil merupakan skor relatif hasil *softmax* dari `decision_function` SVM (untuk perbandingan antar kelas), bukan probabilitas terkalibrasi.
- **Aset Kacamata:** Gambar frame di `static/images/` dan `static/images/overlays/` bersifat ilustratif dan disusun secara modular sehingga mudah ditambah koleksi frame baru.
