import os
import sqlite3
from datetime import datetime
import streamlit as st

# Veritabanı dosya yolları
base_dir = os.path.abspath(os.path.dirname(__file__))
data_dir = os.path.join(base_dir, "data")
db_path = os.path.join(data_dir, "multi_rag_database.db")

if not os.path.exists(data_dir):
    os.makedirs(data_dir)

# ==========================================
# 🔹 STAJ 1: PDF DÖKÜMAN & SOHBET VERİTABANI
# ==========================================

def sqlite_veritabanini_ilklendir():
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dokuman_adi TEXT,
                sayfa_no INTEGER,
                metin_icerigi TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_sessions (
                session_id TEXT PRIMARY KEY,
                created_at TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                role TEXT,
                content TEXT,
                created_at TEXT
            )
        """)
        conn.commit()
    except sqlite3.Error as e:
        print(f"⚠️ Veritabanı başlatma hatası: {e}")
    finally:
        if conn: conn.close()

def sqlite_metin_kaydet(dokuman_adi, sayfa_no, metin):
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO document_chunks (dokuman_adi, sayfa_no, metin_icerigi) VALUES (?, ?, ?)", (dokuman_adi, sayfa_no, metin))
        conn.commit()
    except sqlite3.Error as e: print(f"⚠️ Hata: {e}")
    finally:
        if conn: conn.close()

def sqlite_dokuman_tarandi_mi(dokuman_adi):
    if not os.path.exists(db_path): return False
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM document_chunks WHERE dokuman_adi = ? LIMIT 1", (dokuman_adi,))
        row = cursor.fetchone()
        return row is not None
    except sqlite3.Error: return False
    finally:
        if conn: conn.close()

def sqlite_dokuman_kayitlarini_sil(dokuman_adi):
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM document_chunks WHERE dokuman_adi = ?", (dokuman_adi,))
        conn.commit()
    except sqlite3.Error as e: print(f"⚠️ Hata: {e}")
    finally:
        if conn: conn.close()

def sqlite_oturum_kaydet(session_id, created_at):
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT OR IGNORE INTO chat_sessions (session_id, created_at) VALUES (?, ?)", (session_id, created_at))
        conn.commit()
    except sqlite3.Error as e: print(f"⚠️ Hata: {e}")
    finally:
        if conn: conn.close()

def sqlite_mesaj_kaydet(session_id, role, content):
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO chat_messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)", (session_id, role, content, datetime.now().strftime("%d.%m.%Y %H:%M")))
        conn.commit()
    except sqlite3.Error as e: print(f"⚠️ Hata: {e}")
    finally:
        if conn: conn.close()

def sqlite_tum_oturumlari_yukle():
    conn = None
    sonuc = {}
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT session_id, created_at FROM chat_sessions ORDER BY created_at ASC")
        oturumlar = cursor.fetchall()
        for session_id, created_at in oturumlar:
            cursor.execute("SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
            mesajlar = [{"role": r, "content": c} for r, c in cursor.fetchall()]
            sonuc[session_id] = {"messages": mesajlar, "created_at": created_at}
    except sqlite3.Error as e: print(f"⚠️ Hata: {e}")
    finally:
        if conn: conn.close()
    return sonuc

def sqlite_istatistikleri_getir():
    conn = None
    istatistik = {"sessions": 0, "messages": 0, "docs": 0}
    if not os.path.exists(db_path): return istatistik
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        istatistik["sessions"] = cursor.execute("SELECT COUNT(*) FROM chat_sessions").fetchone()[0]
        istatistik["messages"] = cursor.execute("SELECT COUNT(*) FROM chat_messages WHERE role='user'").fetchone()[0]
        istatistik["docs"] = cursor.execute("SELECT COUNT(DISTINCT dokuman_adi) FROM document_chunks").fetchone()[0]
    except sqlite3.Error: pass
    finally:
        if conn: conn.close()
    return istatistik


# ==========================================
# 🔸 STAJ 2: CANLI FİNANS LOG SENKRONİZASYONU
# ==========================================

def init_sync_db():
    """
    7. GÜN HEDEFİ: Staj 2 Canlı haber senkronizasyon loglarını tutacak SQLite tablosunu oluşturur.
    """
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sync_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            fetched_count INTEGER NOT NULL,
            vector_count INTEGER NOT NULL,
            status TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def log_sync_event(source: str, fetched_count: int, vector_count: int, status: str = "SUCCESS"):
    """
    ChromaDB ve Scraper işlemlerini SQLite veritabanına log kaydı olarak ekler.
    """
    init_sync_db()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute("""
        INSERT INTO sync_logs (source, fetched_count, vector_count, status, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, (source, fetched_count, vector_count, status, timestamp))
    
    conn.commit()
    conn.close()
    print(f"📊 [SQLite Log]: {fetched_count} haber / {vector_count} vektör senkronizasyonu '{status}' durumuyla kaydedildi.")

def get_last_logs(limit: int = 5):
    """
    Son senkronizasyon loglarını okuyup getirir.
    """
    init_sync_db()
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sync_logs ORDER BY id DESC LIMIT ?", (limit,))
    logs = cursor.fetchall()
    conn.close()
    return logs


# 🧪 7. Gün Birim Testi
if __name__ == "__main__":
    print("🧪 7. Gün SQLite Senkronizasyon Testi Çalıştırılıyor...\n")
    sqlite_veritabanini_ilklendir()
    log_sync_event("Google News Finans", 10, 10, "SUCCESS")
    
    print("\n📋 SQLite 'sync_logs' Tablosundaki Son Kayıtlar:")
    for log in get_last_logs():
        print(f"ID: {log[0]} | Kaynak: {log[1]} | Haber: {log[2]} | Vektör: {log[3]} | Durum: {log[4]} | Tarih: {log[5]}")

def get_all_sync_logs():
    """
    12. Gün: SQLite veritabanındaki son senkronizasyon loglarını çekip 
    Streamlit arayüzüne gönderen fonksiyon.
    """
    import sqlite3
    conn = sqlite3.connect("data/multi_rag_database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sync_logs ORDER BY id DESC LIMIT 5")
    logs = cursor.fetchall()
    conn.close()
    return logs        