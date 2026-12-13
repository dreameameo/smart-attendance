import io
import os
import secrets
import sqlite3
import time
import uuid
from datetime import date, datetime
from functools import wraps

import cv2
from flask import (Flask, abort, flash, jsonify, redirect, render_template, request,
                   send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import attendance as att
import config
import face_engine as fe
from database import get_db, init_db

app = Flask(__name__)
app.config.from_object(config)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
os.makedirs(config.UPLOAD_DIR, exist_ok=True)
init_db()
fe.reload_known()

BADGE = {"Hadir": "success", "Terlambat": "warning", "Izin": "info", "Sakit": "primary", "Tidak Hadir": "danger"}
app.jinja_env.globals.update(csrf_token=lambda: session.get("csrf", ""), BADGE=BADGE, STATUSES=config.STATUSES)
FAILS = {}


@app.before_request
def csrf_protect():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    if request.method == "POST":
        t = request.form.get("csrf") or request.headers.get("X-CSRF-Token") or ""
        if not secrets.compare_digest(t, session["csrf"]):
            abort(400, "Token CSRF tidak valid.")


def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        if "admin_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify(error="Belum login"), 401
            return redirect(url_for("login"))
        return f(*a, **k)
    return wrapper


# ---------------------------------------------------------------- auth
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ip = request.remote_addr
        n, t = FAILS.get(ip, (0, 0))
        if n >= 5 and time.time() - t >= 300:
            n = 0
        if n >= 5:
            flash("Terlalu banyak percobaan gagal. Coba lagi dalam 5 menit.", "danger")
        else:
            u = request.form.get("username", "").strip()
            db = get_db()
            row = db.execute("SELECT * FROM admins WHERE username=?", (u,)).fetchone()
            db.close()
            if row and check_password_hash(row["password"], request.form.get("password", "")):
                FAILS.pop(ip, None)
                session.clear()
                session["admin_id"], session["admin_name"] = row["id"], row["username"]
                return redirect(url_for("dashboard"))
            FAILS[ip] = (n + 1, time.time())
            flash("Username atau password salah.", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html", s=att.today_stats(), chart=att.chart_data())


# ---------------------------------------------------------------- face recognition
@app.route("/absensi")
@login_required
def absensi():
    return render_template("attendance.html", settings=att.get_settings())


@app.route("/api/recognize", methods=["POST"])
@login_required
def api_recognize():
    now = time.time()
    if now - session.get("last_req", 0) < 0.7:   # pembatasan laju
        return jsonify(error="Terlalu cepat"), 429
    session["last_req"] = now
    try:
        img = fe.bgr_from_dataurl((request.get_json(silent=True) or {}).get("image", ""))
    except Exception:
        img = None
    if img is None:
        return jsonify(error="Gambar tidak valid"), 400
    db = get_db()
    faces = []
    for f in fe.recognize(img):
        item = {"box": f["box"], "status": "unknown", "name": "Tidak dikenali"}
        if f["user_id"]:
            u = db.execute("SELECT nama FROM users WHERE id=?", (f["user_id"],)).fetchone()
            if u:
                res = att.mark_attendance(f["user_id"])
                item.update(name=u["nama"], status=res["result"], att_status=res["status"], jam=res["jam"])
        faces.append(item)
    db.close()
    return jsonify(faces=faces, width=img.shape[1], height=img.shape[0])


# ---------------------------------------------------------------- users
def save_photo(file):
    if not file or not file.filename:
        return None, None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in config.ALLOWED_EXT:
        return None, "Format foto harus JPG atau PNG."
    img = fe.bgr_from_bytes(file.read())
    if img is None:
        return None, "File bukan gambar yang valid."
    m = max(img.shape[:2])
    if m > 800:
        img = cv2.resize(img, None, fx=800 / m, fy=800 / m)
    enc, n = fe.encode_single(img)
    if enc is None:
        return None, "Tidak ada wajah terdeteksi pada foto." if n == 0 else "Foto harus berisi satu wajah saja."
    name = uuid.uuid4().hex + ".jpg"
    cv2.imwrite(os.path.join(config.UPLOAD_DIR, name), img)
    return (name, fe.encrypt_encoding(enc)), None


def remove_file(name):
    if name:
        p = os.path.join(config.UPLOAD_DIR, os.path.basename(name))
        if os.path.exists(p):
            os.remove(p)


@app.route("/users")
@login_required
def users():
    q = request.args.get("q", "").strip()
    db = get_db()
    rows = db.execute("SELECT id,nama,nomor_identitas,jabatan,foto,created_at,"
                      "(face_encoding IS NOT NULL) AS has_face FROM users "
                      "WHERE nama LIKE ? OR nomor_identitas LIKE ? ORDER BY nama", (f"%{q}%", f"%{q}%")).fetchall()
    db.close()
    return render_template("users.html", users=rows, q=q)


@app.route("/users/save", methods=["POST"])
@login_required
def users_save():
    uid = request.form.get("id", type=int)
    nama = request.form.get("nama", "").strip()[:100]
    nomor = request.form.get("nomor_identitas", "").strip()[:50]
    jabatan = request.form.get("jabatan", "").strip()[:100]
    if not nama or not nomor:
        flash("Nama dan nomor identitas wajib diisi.", "danger")
        return redirect(url_for("users"))
    saved, err = save_photo(request.files.get("foto"))
    if err or (not uid and not saved):
        flash(err or "Foto wajah wajib diunggah untuk pengguna baru.", "danger")
        return redirect(url_for("users"))
    db = get_db()
    try:
        if uid:
            old = db.execute("SELECT foto FROM users WHERE id=?", (uid,)).fetchone()
            if not old:
                abort(404)
            if saved:
                db.execute("UPDATE users SET nama=?,nomor_identitas=?,jabatan=?,foto=?,face_encoding=? WHERE id=?",
                           (nama, nomor, jabatan, saved[0], saved[1], uid))
                remove_file(old["foto"])
            else:
                db.execute("UPDATE users SET nama=?,nomor_identitas=?,jabatan=? WHERE id=?", (nama, nomor, jabatan, uid))
        else:
            db.execute("INSERT INTO users(nama,nomor_identitas,jabatan,foto,face_encoding) VALUES(?,?,?,?,?)",
                       (nama, nomor, jabatan, saved[0], saved[1]))
        db.commit()
        flash("Data pengguna berhasil disimpan.", "success")
    except sqlite3.IntegrityError:
        if saved:
            remove_file(saved[0])
        flash("Nomor identitas sudah terdaftar.", "danger")
    finally:
        db.close()
    fe.reload_known()
    return redirect(url_for("users"))


@app.route("/users/<int:uid>/delete", methods=["POST"])
@login_required
def users_delete(uid):
    db = get_db()
    row = db.execute("SELECT foto FROM users WHERE id=?", (uid,)).fetchone()
    if row:
        db.execute("DELETE FROM users WHERE id=?", (uid,))
        db.commit()
        remove_file(row["foto"])
        flash("Pengguna dihapus.", "success")
    db.close()
    fe.reload_known()
    return redirect(url_for("users"))


# ---------------------------------------------------------------- data kehadiran
@app.route("/kehadiran")
@login_required
def attendance_data():
    q, tgl, st = (request.args.get(k, "").strip() for k in ("q", "tanggal", "status"))
    sql = ("SELECT a.*,u.nama,u.nomor_identitas FROM attendance a JOIN users u ON u.id=a.user_id "
           "WHERE u.nama LIKE ?")
    p = [f"%{q}%"]
    if tgl:
        sql += " AND a.tanggal=?"; p.append(tgl)
    if st in config.STATUSES:
        sql += " AND a.status=?"; p.append(st)
    db = get_db()
    rows = db.execute(sql + " ORDER BY a.tanggal DESC, a.jam_masuk DESC LIMIT 500", p).fetchall()
    users_ = db.execute("SELECT id,nama FROM users ORDER BY nama").fetchall()
    db.close()
    return render_template("attendance_data.html", rows=rows, users=users_, q=q, tgl=tgl, st=st,
                           today=date.today().isoformat())


@app.route("/kehadiran/save", methods=["POST"])
@login_required
def attendance_save():
    f = request.form
    try:
        tgl = date.fromisoformat(f.get("tanggal", "")).isoformat()
        uid = int(f.get("user_id", ""))
    except ValueError:
        flash("Data tidak valid.", "danger")
        return redirect(url_for("attendance_data"))
    st = f.get("status")
    if st not in config.STATUSES:
        flash("Status tidak valid.", "danger")
        return redirect(url_for("attendance_data"))
    jam = f.get("jam_masuk", "").strip() or None
    if jam:
        try:
            jam = datetime.strptime(jam[:8], "%H:%M:%S" if len(jam) > 5 else "%H:%M").strftime("%H:%M:%S")
        except ValueError:
            jam = None
    db = get_db()
    try:
        db.execute("""INSERT INTO attendance(user_id,tanggal,jam_masuk,status,keterangan) VALUES(?,?,?,?,?)
                      ON CONFLICT(user_id,tanggal) DO UPDATE SET status=excluded.status,
                      jam_masuk=excluded.jam_masuk, keterangan=excluded.keterangan""",
                   (uid, tgl, jam, st, f.get("keterangan", "").strip()[:200]))
        db.commit()
        flash("Data kehadiran disimpan.", "success")
    except sqlite3.IntegrityError:
        flash("Pengguna tidak ditemukan.", "danger")
    finally:
        db.close()
    return redirect(url_for("attendance_data"))


@app.route("/kehadiran/<int:aid>/delete", methods=["POST"])
@login_required
def attendance_delete(aid):
    db = get_db()
    db.execute("DELETE FROM attendance WHERE id=?", (aid,))
    db.commit()
    db.close()
    flash("Data kehadiran dihapus.", "success")
    return redirect(url_for("attendance_data"))


# ---------------------------------------------------------------- rekap
def get_recap():
    period = request.args.get("periode", "harian")
    if period not in ("harian", "mingguan", "bulanan"):
        period = "harian"
    try:
        ref = date.fromisoformat(request.args.get("tanggal", ""))
    except ValueError:
        ref = date.today()
    uid = request.args.get("user_id", type=int)
    s, e, wd, rows = att.recap(period, ref, uid)
    return dict(period=period, ref=ref, uid=uid, start=s, end=e, wd=wd, rows=rows)


@app.route("/rekap")
@login_required
def reports():
    db = get_db()
    users_ = db.execute("SELECT id,nama FROM users ORDER BY nama").fetchall()
    db.close()
    return render_template("reports.html", users=users_, **get_recap())


HEAD = ["Nama", "No. Identitas", "Jabatan", "Hadir", "Terlambat", "Izin", "Sakit", "Tidak Hadir", "Total Hadir", "% Hadir"]


def row_values(r):
    return [r["nama"], r["nomor"], r["jabatan"], r["hadir"], r["terlambat"], r["izin"], r["sakit"],
            r["tidak_hadir"], r["total_hadir"], f'{r["persen"]}%']


@app.route("/rekap/export/<fmt>")
@login_required
def reports_export(fmt):
    d = get_recap()
    title = f'Rekap Absensi {d["period"].title()} {d["start"]} s/d {d["end"]}'
    buf = io.BytesIO()
    if fmt == "xlsx":
        from openpyxl import Workbook
        from openpyxl.styles import Font
        wb = Workbook(); ws = wb.active; ws.title = "Rekap"
        ws.append([title]); ws["A1"].font = Font(bold=True, size=13)
        ws.append(HEAD)
        for c in ws[2]:
            c.font = Font(bold=True)
        for r in d["rows"]:
            ws.append(row_values(r))
        wb.save(buf)
        mime, ext = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
    elif fmt == "pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
        t = Table([HEAD] + [row_values(r) for r in d["rows"]], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                               ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 8),
                               ("GRID", (0, 0), (-1, -1), 0.4, colors.grey)]))
        doc.build([Paragraph(title, getSampleStyleSheet()["Title"]), Spacer(1, 8), t])
        mime, ext = "application/pdf", "pdf"
    else:
        abort(404)
    buf.seek(0)
    return send_file(buf, mimetype=mime, as_attachment=True, download_name=f'rekap_{d["period"]}_{d["start"]}.{ext}')


# pengaturan / settings
@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        db = get_db()
        if request.form.get("action") == "waktu":
            try:
                vals = {k: datetime.strptime(request.form.get(k, ""), "%H:%M").strftime("%H:%M")
                        for k in ("jam_masuk", "batas_terlambat", "jam_tutup")}
                for k, v in vals.items():
                    db.execute("UPDATE settings SET value=? WHERE key=?", (v, k))
                db.commit()
                flash("Pengaturan waktu disimpan.", "success")
            except ValueError:
                flash("Format jam tidak valid.", "danger")
        else:
            row = db.execute("SELECT password FROM admins WHERE id=?", (session["admin_id"],)).fetchone()
            new = request.form.get("new", "")
            if not check_password_hash(row["password"], request.form.get("old", "")):
                flash("Password lama salah.", "danger")
            elif len(new) < 8 or new != request.form.get("confirm"):
                flash("Password baru minimal 8 karakter dan harus sama dengan konfirmasi.", "danger")
            else:
                db.execute("UPDATE admins SET password=? WHERE id=?", (generate_password_hash(new), session["admin_id"]))
                db.commit()
                flash("Password berhasil diganti.", "success")
        db.close()
        return redirect(url_for("settings"))
    return render_template("settings.html", s=att.get_settings())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
