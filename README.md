# Smart Attendance

Aplikasi absensi berbasis web dengan pengenalan wajah (*face recognition*). Dibangun menggunakan Flask, SQLite, OpenCV, dan `face_recognition`.

## Fitur

- Dashboard ringkasan kehadiran dan grafik.
- Manajemen pengguna, termasuk foto profil dan data wajah.
- Absensi melalui kamera browser.
- Pencatatan status Hadir, Terlambat, Izin, Sakit, dan Tidak Hadir.
- Input, pencarian, penyaringan, dan penghapusan data kehadiran.
- Rekap absensi harian, mingguan, dan bulanan.
- Ekspor rekap ke Excel (`.xlsx`) dan PDF.
- Pengaturan jam absensi dan penggantian kata sandi administrator.
- Encoding wajah disimpan dalam bentuk terenkripsi menggunakan Fernet.

## Teknologi

| Bagian | Teknologi |
| --- | --- |
| Backend | Python, Flask |
| Database | SQLite |
| Antarmuka | HTML, CSS, Bootstrap 5, JavaScript |
| Grafik | Chart.js |
| Pengenalan wajah | OpenCV, `face_recognition` |
| Enkripsi encoding wajah | Cryptography (Fernet) |
| Ekspor laporan | OpenPyXL, ReportLab |

## Persyaratan

- Python 3.9 atau lebih baru.
- pip dan virtual environment.
- CMake serta compiler C/C++ yang sesuai untuk instalasi `dlib` pada sistem yang memerlukannya.
- Browser dengan dukungan kamera. Akses kamera umumnya memerlukan `localhost` atau HTTPS.

> Catatan: instalasi `face_recognition`/`dlib` dapat berbeda antar sistem operasi. Pastikan dependensi sistem untuk `dlib` sudah tersedia sebelum memasang requirements.

## Instalasi

### 1. Masuk ke direktori proyek

```bash
cd smart_attendance
```

### 2. Buat virtual environment

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Pasang dependensi

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Jalankan aplikasi

```bash
python app.py
```

Buka `http://127.0.0.1:5000` di browser.

## Login awal

| Username | Password |
| --- | --- |
| `admin` | `admin123` |

Segera ubah password awal melalui menu **Pengaturan** setelah berhasil masuk.

## Alur penggunaan

1. Masuk sebagai administrator.
2. Buka **Data Pengguna**, lalu tambahkan pengguna beserta foto wajah yang jelas.
3. Buka **Absensi Face Recognition** dan izinkan akses kamera.
4. Sistem mengirim cuplikan kamera ke endpoint pengenalan wajah untuk dicocokkan dengan data yang terdaftar.
5. Hasil absensi tersimpan dan dapat ditinjau melalui **Data Kehadiran** atau **Rekap Absensi**.

Gunakan foto dengan satu wajah, menghadap kamera, pencahayaan cukup, dan tidak tertutup aksesori yang menghalangi wajah.

## Struktur proyek

```text
smart_attendance/
├── app.py                  # Routing dan logika aplikasi Flask
├── attendance.py           # Logika pencatatan dan rekap kehadiran
├── database.py             # Koneksi dan inisialisasi SQLite
├── face_engine.py          # Deteksi, pencocokan, dan enkripsi encoding wajah
├── config.py               # Konfigurasi aplikasi
├── requirements.txt
├── database/               # Database dan kunci enkripsi saat runtime
├── static/
│   ├── css/style.css
│   ├── js/                 # JavaScript antarmuka dan kamera
│   ├── images/
│   └── uploads/            # Foto pengguna
└── templates/              # Template halaman Jinja
```

## Konfigurasi keamanan

Untuk penggunaan lokal, aplikasi menyediakan nilai `SECRET_KEY` bawaan pada `config.py`. Sebelum digunakan di lingkungan selain pengembangan, atur secret key acak melalui environment variable.

Linux/macOS:

```bash
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

Windows PowerShell:

```powershell
$env:SECRET_KEY = "ganti-dengan-random-secret-yang-panjang"
python app.py
```
Atau anda bisa membuat secret key sendiri menggunakan openssl
```bash
openssl rand -base64 32
```

Jaga file `database/secret.key` dan database tetap aman. Kunci tersebut diperlukan untuk membaca kembali encoding wajah yang terenkripsi. Jangan membagikan file database, foto pengguna, atau kunci enkripsi ke publik. 

## Catatan

- Aplikasi ini ditujukan sebagai proyek pembelajaran/prototipe. Uji akurasi pengenalan wajah dan aturan absensi sebelum digunakan untuk kebutuhan operasional.
- Pastikan pengguna mengetahui dan menyetujui pemrosesan data wajah.
- Jangan menjalankan server pengembangan Flask sebagai server produksi. Buat server fisik sendiri / beli VPS untuk deploy ke publik. Modal Dikit lah bro

## Lisensi
[MIT LICENSE](https://choosealicense.com/licenses/mit/)