# Integrasi OpenCV dan library face_recognition (dlib). Data wajah akan dienkripsi memakai Fernet.
import base64
import os
import numpy as np
import cv2
import cryptography
import face_recognition as fr
from cryptography.fernet import Fernet
import config
from database import get_db

def _fernet():
    if not os.path.exists(config.KEY_PATH):
        with open(config.KEY_PATH, "wb") as f:
            f.write(Fernet.generate_key())
    with open(config.KEY_PATH, "rb") as f:
        return Fernet(f.read())

def encrypt_encoding(enc):
    return _fernet().encrypt(np.asarray(enc, dtype=np.float64).tobytes())

def decrypt_encoding(blob):
    return np.frombuffer(_fernet().decrypt(bytes(blob)), dtype=np.float64)

def bgr_from_bytes(b):
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)

def bgr_from_dataurl(s):
    return bgr_from_bytes(base64.b64decode(s.split(",", 1)[1]))

def encode_single(bgr):
    # Return (encoding, jumlah_wajah). Akan mengencod None jika wajah != 1.
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    locs = fr.face_locations(rgb)
    if len(locs) != 1:
        return None, len(locs)
    return fr.face_encodings(rgb, locs)[0], 1

_known = {"ids": [], "encs": []}

def reload_known():
    db = get_db()
    rows = db.execute("SELECT id, face_encoding FROM users WHERE face_encoding IS NOT NULL").fetchall()
    db.close()
    _known["ids"], _known["encs"] = [], []
    for r in rows:
        try:
            _known["encs"].append(decrypt_encoding(r["face_encoding"]))
            _known["ids"].append(r["id"])
        except Exception:
            continue

def recognize(bgr, max_faces=5):
    # Deteksi & kenali wajah. Box dalam koordinat gambar asli: [left, top, right, bottom].
    small = cv2.resize(bgr, None, fx=0.5, fy=0.5)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
    locs = fr.face_locations(rgb)[:max_faces]
    encs = fr.face_encodings(rgb, locs)
    out = []
    for (t, r, b, l), enc in zip(locs, encs):
        uid = None
        if _known["encs"]:
            d = fr.face_distance(_known["encs"], enc)
            i = int(np.argmin(d))
            if d[i] <= config.FACE_TOLERANCE:
                uid = _known["ids"][i]
        out.append({"box": [l * 2, t * 2, r * 2, b * 2], "user_id": uid})
    return out