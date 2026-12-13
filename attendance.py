"""Logika absensi, statistik dashboard, dan rekapitulasi."""
import sqlite3
from datetime import date, datetime, timedelta
from database import get_db


def get_settings():
    db = get_db()
    s = {r["key"]: r["value"] for r in db.execute("SELECT key,value FROM settings")}
    db.close()
    return s


def mark_attendance(user_id):
    s = get_settings()
    now = datetime.now()
    today, jam = now.date().isoformat(), now.strftime("%H:%M:%S")
    db = get_db()
    try:
        row = db.execute("SELECT status,jam_masuk FROM attendance WHERE user_id=? AND tanggal=?",
                         (user_id, today)).fetchone()
        if row:  # pencegahan absensi ganda
            return {"result": "duplicate", "status": row["status"], "jam": row["jam_masuk"] or "-"}
        if now.strftime("%H:%M") > s["jam_tutup"]:
            return {"result": "closed", "status": "-", "jam": jam}
        status = "Terlambat" if now.strftime("%H:%M") > s["batas_terlambat"] else "Hadir"
        try:
            db.execute("INSERT INTO attendance(user_id,tanggal,jam_masuk,status,keterangan) VALUES(?,?,?,?,?)",
                       (user_id, today, jam, status, "Face Recognition"))
            db.commit()
        except sqlite3.IntegrityError:
            return {"result": "duplicate", "status": status, "jam": jam}
        return {"result": "success", "status": status, "jam": jam}
    finally:
        db.close()


def today_stats():
    db = get_db()
    t = date.today().isoformat()
    total = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    c = {r["status"]: r["c"] for r in db.execute(
        "SELECT status,COUNT(*) c FROM attendance WHERE tanggal=? GROUP BY status", (t,))}
    h, l, i, s = (c.get(k, 0) for k in ("Hadir", "Terlambat", "Izin", "Sakit"))
    recent = db.execute("""SELECT a.*,u.nama FROM attendance a JOIN users u ON u.id=a.user_id
                           ORDER BY a.created_at DESC, a.id DESC LIMIT 8""").fetchall()
    db.close()
    pct = round((h + l) / total * 100, 1) if total else 0
    return {"total": total, "hadir": h, "terlambat": l, "izin": i, "sakit": s,
            "tidak_hadir": max(0, total - h - l - i - s), "persen": pct, "recent": recent}


def chart_data():
    db = get_db()
    today = date.today()
    days, hadir, telat = [], [], []
    for n in range(6, -1, -1):
        d = (today - timedelta(days=n)).isoformat()
        r = db.execute("SELECT SUM(status='Hadir'),SUM(status='Terlambat') FROM attendance WHERE tanggal=?", (d,)).fetchone()
        days.append(d[5:]); hadir.append(r[0] or 0); telat.append(r[1] or 0)
    months = db.execute("""SELECT substr(tanggal,1,7) m, COUNT(*) FROM attendance
                           WHERE status IN ('Hadir','Terlambat') GROUP BY m ORDER BY m DESC LIMIT 6""").fetchall()[::-1]
    db.close()
    return {"days": days, "hadir": hadir, "telat": telat,
            "months": [m[0] for m in months], "month_vals": [m[1] for m in months]}


def period_range(period, ref):
    if period == "harian":
        return ref, ref
    if period == "mingguan":
        s = ref - timedelta(days=ref.weekday())
        return s, s + timedelta(days=6)
    s = ref.replace(day=1)
    nxt = (s.replace(day=28) + timedelta(days=4)).replace(day=1)
    return s, nxt - timedelta(days=1)


def workdays(s, e):
    e = min(e, date.today())
    n, d = 0, s
    while d <= e:
        n += d.weekday() < 5
        d += timedelta(days=1)
    return n


def recap(period, ref, user_id=None):
    s, e = period_range(period, ref)
    wd = workdays(s, e)
    db = get_db()
    users = db.execute("SELECT id,nama,nomor_identitas,jabatan FROM users" +
                       (" WHERE id=?" if user_id else "") + " ORDER BY nama", (user_id,) if user_id else ()).fetchall()
    cnt = {}
    for r in db.execute("SELECT user_id,status,COUNT(*) c FROM attendance WHERE tanggal BETWEEN ? AND ? GROUP BY user_id,status",
                        (s.isoformat(), e.isoformat())):
        cnt.setdefault(r["user_id"], {})[r["status"]] = r["c"]
    db.close()
    rows = []
    for u in users:
        c = cnt.get(u["id"], {})
        h, t, i, sk, ta = (c.get(k, 0) for k in ("Hadir", "Terlambat", "Izin", "Sakit", "Tidak Hadir"))
        ta += max(0, wd - (h + t + i + sk + ta))
        rows.append({"nama": u["nama"], "nomor": u["nomor_identitas"], "jabatan": u["jabatan"] or "-",
                     "hadir": h, "terlambat": t, "izin": i, "sakit": sk, "tidak_hadir": ta,
                     "total_hadir": h + t, "persen": round((h + t) / wd * 100, 1) if wd else 0})
    return s, e, wd, rows
