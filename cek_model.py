import joblib
from pathlib import Path

# Lokasi file model
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "E14_SVM_model.joblib"

# Membaca model
bundle = joblib.load(MODEL_PATH)

print("=== PENGUJIAN MODEL SVM ===")

# Informasi model
print("\nModel berhasil dimuat!")
print("Jumlah fitur:", len(bundle["features"]))

print("\nDaftar fitur:")
for fitur in bundle["features"]:
    print("-", fitur)

print("\nDaftar kelas:")
for label in bundle["labels"]:
    print("-", label)

print("\nParameter SVM:")
print(bundle["best_params"])

print("\nPengujian selesai!")