import os
import sqlite3
from werkzeug.security import generate_password_hash
import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nama TEXT NOT NULL,
  nomor_identitas TEXT NOT NULL UNIQUE,
  jabatan TEXT,
  foto TEXT,
  face_encoding BLOB,
  created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS attendance(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  tanggal TEXT NOT NULL,
  jam_masuk TEXT,
  status TEXT NOT NULL CHECK(status IN ('Hadir','Terlambat','Izin','Sakit','Tidak Hadir')),
  keterangan TEXT,
  created_at TEXT DEFAULT (datetime('now','localtime')),
  FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
  UNIQUE(user_id, tanggal));
CREATE TABLE IF NOT EXISTS admins(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL,
  created_at TEXT DEFAULT (datetime('now','localtime')));
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_att_tanggal ON attendance(tanggal);
"""


def get_db():
    
    db = sqlite3.connect(config.DB_PATH)
    
    db.row_factory = sqlite3.Row
    
    db.execute("PRAGMA foreign_keys=ON")
    
    return db


def init_db():
    
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    
    db = get_db()
    
    db.executescript(SCHEMA)
    
    for k, v in config.DEFAULT_SETTINGS.items():
        db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (k, v))
    
    if not db.execute("SELECT 1 FROM admins").fetchone():
        u, p = config.DEFAULT_ADMIN
        db.execute("INSERT INTO admins(username,password) VALUES(?,?)", (u, generate_password_hash(p)))
    
    db.commit()
    
    db.close()
