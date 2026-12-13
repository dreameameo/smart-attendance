# Smart Attendance System (Face Recognition)

## Instalasi
1. Python 3.9+ dan (untuk dlib) CMake + compiler C++. Windows/macOS tanpa compiler: `pip install dlib-bin` terlebih dulu.
2. `python -m venv venv` lalu aktifkan (`venv\Scripts\activate` di Windows, `source venv/bin/activate` di Linux/macOS)
3. `pip install -r requirements.txt`
4. `python app.py` lalu buka http://127.0.0.1:5000

Login awal: **admin / admin123** (segera ganti di menu Pengaturan).
Set kunci sesi: `SECRET_KEY=teks-acak python app.py`.

## Alur
Admin tambah pengguna + foto wajah -> encoding wajah dienkripsi (Fernet, kunci di database/secret.key) -> menu Absensi
mengirim frame webcam ke /api/recognize tiap ~1 detik -> OpenCV/face_recognition mencocokkan -> absensi tercatat
(Hadir/Terlambat sesuai Pengaturan), absensi ganda diblokir (UNIQUE user_id+tanggal).
Kamera browser hanya jalan di localhost atau HTTPS.
