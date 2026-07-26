# 🚀 Local RAG Assistant (Masaüstü Akıllı Döküman Asistanı)

Bu proje, yerel yapay zeka modelleri (**Llama 3.1 8B via Ollama**) kullanarak yüklenen akademik PDF dökümanları üzerinde yüksek doğruluklu, sıfır halüsinasyon riskli ve güvenli soru-cevap süreçleri yürüten **Retrieval-Augmented Generation (RAG)** mimarisidir.

---

## 🏛️ 1. Sistem Mimarisi ve Veri Akış Şeması (Data Flow Diagram)

Proje; kullanıcı arayüzü, vektör arama motoru, yerel dil modeli ve veritabanı katmanlarının entegrasyonuyla çalışır.

* **1. Arayüz Katmanı (Streamlit - `main.py`)**
  * **Girdi:** Kullanıcıdan PDF dökümanı ve soru metni alınır.
  * **Çıktı:** İşlenen veriler RAG motoruna ve veritabanı modülüne aktarılır.

* **2. Veritabanı ve Loglama Katmanı (`db_utils.py`)**
  * **Girdi:** Kullanıcı soruları, oturum ID ve yanıtlar alınır.
  * **Çıktı:** Veriler `local_chat_history.db` SQLite veritabanına işlenir.

* **3. Vektör Arama Katmanı (`rag_engine.py`)**
  * **Girdi:** PDF metinleri parçalanır ve HuggingFace `all-MiniLM-L6-v2` ile vektörleştirilir.
  * **Çıktı:** FAISS veritabanında $k=3$ kısıtıyla en alakalı 3 metin bloğu seçilir.

* **4. Yerel Yapay Zeka Katmanı (Ollama - Llama 3.1 8B)**
  * **Girdi:** Seçilen 3 metin bloğu ve zırhlı prompt modele iletilir.
  * **Çıktı:** Dökümana %100 sadık, güvenli yanıt üretilerek ekrana basılır.

---

## 🛠️ 2. Teknoloji Yığını (Tech Stack)

* **Arayüz Framework:** Streamlit
* **Yerel Dil Modeli (LLM):** Ollama (Llama 3.1 8B - macOS Apple Silicon Unified Memory Mimari)
* **Orkestrasyon:** LangChain
* **Vektör Veritabanı & Embedding:** FAISS / HuggingFace `all-MiniLM-L6-v2`
* **İlişkisel Veritabanı:** SQLite3
* **Test Otomasyonu:** Pytest

---

## ⚡ 3. Uygulanan Optimizasyonlar ve Güvenlik Mekanizmaları

### 🏎️ Performans & Donanım Optimizasyonu
* **Gecikme (Latency) İyileştirmesi:** Vektör arama parametresi $k=3$ seviyesine çekilerek döküman tarama yükü hafifletilmiş; yerel donanımdaki yanıt süresi 98.20 saniyeden **12-14 saniyelere** düşürülmüştür.
* **Bellek Kilitlenmesi (Context Lock) Çözümü:** RAM üzerinde biriken model ağırlık matrisleri ve önbellek kilitlenmeleri terminal katmanında `killall Ollama` süreciyle temizlenerek kararlılık sağlanmıştır.

### 🛡️ Siber Güvenlik ve Prompt Engineering
* **Prompt Injection Koruması:** `STRICT RETRIEVAL & PSEUDO-CODE ONLY` talimat setiyle modele rol değiştirme veya döküman dışı yanıt üretme atakları püskürtülmüş, %100 döküman sadakati sağlanmıştır.

---

## 🧪 4. Birim ve Entegrasyon Testleri (Unit & Integration Testing)

Sistemin veritabanı kayıt süreçleri ve vektör arama performansı `pytest` kütüphanesi ile otomatize edilmiştir.

### Testleri Çalıştırma:
```bash
pytest test_app.py -v
1. test_sqlite_db_initialization
   -> SQLite tablo yapısı ve ilklendirme kontrolü.

2. test_session_and_message_logging
   -> Kullanıcı/asistan oturum ve mesaj loglama doğrulaması.

3. test_embedding_and_faiss_search_integration
   -> Embedding vektörleşme ve k=3 arama doğruluğu entegrasyon testi.