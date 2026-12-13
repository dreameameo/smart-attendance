import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SECRET_KEY = os.environ.get("SECRET_KEY", "ganti-dengan-kunci-rahasia-acak-anda")

DB_PATH = os.path.join(BASE_DIR, "database", "attendance.db")

KEY_PATH = os.path.join(BASE_DIR, "database", "secret.key")   # kunci enkripsi data wajah

UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")

ALLOWED_EXT = {"png", "jpg", "jpeg"}

MAX_CONTENT_LENGTH = 5 * 1024 * 1024

FACE_TOLERANCE = 0.5          # makin kecil makin ketat

STATUSES = ["Hadir", "Terlambat", "Izin", "Sakit", "Tidak Hadir"]

DEFAULT_SETTINGS = {"jam_masuk": "08:00", "batas_terlambat": "08:15", "jam_tutup": "17:00"}

DEFAULT_ADMIN = ("admin", "admin123")
