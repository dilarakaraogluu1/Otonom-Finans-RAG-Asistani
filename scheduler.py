import os
import time
import schedule
import logging
from datetime import datetime
from scraper import fetch_financial_news
from chroma_store import ChromaNewsStore
from db_utils import log_sync_event

# ==========================================
# 🔹 11. GÜN: LOG DOSYASI YAPILANDIRMASI
# ==========================================

# 1. Proje dizininde 'logs' klasörü yoksa otomatik oluştur
if not os.path.exists("logs"):
    os.makedirs("logs")

# 2. Python Logging yapılandırması (Hem dosyaya hem terminale yazar)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("logs/scheduler.log", encoding="utf-8"), # Log dosyasına yazar
        logging.StreamHandler() # Terminale yazar
    ]
)

def otonom_veri_toplama_gorevi():
    """
    11. GÜN HEDEFİ: Hem 'logs/scheduler.log' dosyasına detaylı log tutar
    hem de SQLite veritabanına özet durum kaydeder.
    """
    simdi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    logging.info("--------------------------------------------------")
    logging.info(f"⏰ Otonom Zamanlayıcı Tetiklendi. Saat: {simdi}")
    logging.info("🔄 Arka plan veri toplama servisi başlatılıyor...")
    
    try:
        # İnternetten haberleri çek
        logging.info("🌐 Google News üzerinden haber akışı çekiliyor...")
        haberler = fetch_financial_news()
        
        if haberler:
            logging.info(f"📰 {len(haberler)} adet güncel haber çekildi. ChromaDB indekslemesi başlıyor...")
            
            # ChromaDB'ye ve SQLite'a kaydet (Mükerrer kontrolü otomatik çalışır)
            store = ChromaNewsStore()
            store.add_news_chunks(haberler, source_name="Otonom Arka Plan Servisi")
            
            logging.info("✅ Otonom görev başarıyla tamamlandı.")
        else:
            logging.warning("⚠️ İnternetten çekilen haber içeriği boş geldi.")
            log_sync_event("Otonom Arka Plan Servisi", 0, 0, "WARNING_EMPTY")

    except Exception as e:
        # Kritik hata durumunda log dosyasına hatayı tam detaylı kaydet
        logging.error(f"❌ Otonom görevde kritik hata oluştu! Hata Detayı: {e}", exc_info=True)
        log_sync_event("Otonom Arka Plan Servisi", 0, 0, f"FAILED: {type(e).__name__}")

# ==========================================
# 🔹 ZAMANLAYICI BAŞLATICI
# ==========================================

schedule.every().day.at("09:00").do(otonom_veri_toplama_gorevi)

logging.info("🚀 11. Gün: Dosya Tabanlı Loglama ve Otonom Zamanlayıcı Çalıştırıldı.")
logging.info("📌 Loglar 'logs/scheduler.log' dosyasına otomatik kaydediliyor.\n")

# Test amaçlı anında 1 kere tetikliyoruz
otonom_veri_toplama_gorevi()

# Sonsuz döngü
while True:
    schedule.run_pending()
    time.sleep(1)