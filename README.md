# 🚀 Otonom Finans Analiz & Haber RAG Asistanı

Bu proje, finansal haber akışlarını otonom olarak kazıyan (web scraping), arka planda zamanlanmış görevlerle (scheduler) vektör veri tabanına işleyen ve yerel yapay zeka modelleri (**Ollama**) kullanarak kullanıcılara anlık finansal analiz sağlayan entegre bir **Retrieval-Augmented Generation (RAG)** platformudur.

---

## 🏛️ 1. Sistem Mimarisi ve Veri Akış Şeması (Data Flow Diagram)

Proje; otonom veri toplama, zamanlayıcı görevler, vektör arama motoru, yerel dil modeli ve ilişkisel veritabanı katmanlarının tam entegrasyonuyla çalışır.

* **1. Arayüz Katmanı (Streamlit - `app.py` & `ui_components.py`)**
  * **Yapı:** Çift sekmeli (Tab 1: PDF Belge Asistanı, Tab 2: Canlı Finans Paneli) modüler arayüz sunar.
  * **İşlev:** Kullanıcıdan döküman girdilerini alır, otonom haber akışlarını ve finansal grafikleri canlı gösterir.

* **2. Otonom Veri Toplama & Zamanlayıcı Katmanı (`scraper.py` & `scheduler.py`)**
  * **Girdi:** Belirlenen finans kaynakları ve web siteleri.
  * **İşlev:** Arka planda çalışan cron/zamanlayıcı mekanizmasıyla güncel piyasa ve finans haberlerini otonom olarak kazır.

* **3. Vektör Veri Tabanı Katmanı (`chroma_store.py` / `db_utils.py`)**
  * **Girdi:** Kazınan finans metinleri ve yüklenen PDF dokümanları chunk'lara bölünerek vektörleştirilir.
  * **Çıktı:** En güncel veriler ChromaDB / FAISS vektör veritabanında saklanır ve sorgu anında en alakalı bağlam (context) hızlıca çekilir.

* **4. Yerel Yapay Zeka Katmanı (Ollama - RAG Engine)**
  * **Girdi:** Vektör veritabanından getirilen güncel finansal bağlam ve zırhlı prompt şablonu.
  * **Çıktı:** Finansal verilere %100 sadık, halüsinasyonsuz ve güvenli analiz raporları üretilerek arayüze basılır.

---

## 🛠️ 2. Teknoloji Yığını (Tech Stack)

* **Arayüz Framework:** Streamlit (Modüler UI Bileşenleri)
* **Yerel Dil Modeli (LLM):** Ollama (macOS Apple Silicon Mimarisiyle Uyumlu)
* **Orkestrasyon & Metin İşleme:** LangChain / Text Splitters
* **Vektör Veritabanı & Embedding:** ChromaDB / FAISS & HuggingFace Embeddings
* **Otonom Veri Kazıma:** BeautifulSoup4 / Requests
* **Zamanlanmış Görevler:** Advanced Python Scheduler / Cron Ağı
* **İlişkisel Veritabanı & Loglama:** SQLite3
* **Test Otomasyonu:** Pytest

---

## ⚡ 3. Uygulanan Optimizasyonlar ve Güvenlik Mekanizmaları

### 🏎️ Performans & Donanım Optimizasyonu
* **Gecikme (Latency) İyileştirmesi:** Vektör arama ve veri getirme parametreleri optimize edilerek yerel donanımdaki tarama yükü hafifletilmiş; otonom veri beslemesiyle birlikte yanıt süreleri **12-14 saniyelere** düşürülmüştür.
* **Bellek Kilitlenmesi (Context Lock) Çözümü:** RAM üzerinde biriken yapay zeka model ağırlık matrisleri ve önbellek kilitlenmeleri, arka plan terminal katmanında `killall Ollama` mekanizması ve akıllı bellek yönetimiyle temizlenerek kararlılık sağlanmıştır.

### 🛡️ Siber Güvenlik ve Prompt Engineering
* **Prompt Injection Koruması:** Kullanıcı girdileri ve web ortamından kazınan dinamik haber metinleri, sistem komutlarını manipüle etmeye yönelik gelebilecek ataklara (prompt injection) karşı sıkı bir filtrelemeden geçirilir ve modele rol değiştirme şansı tanınmaz.

---

## 🧪 4. Birim ve Entegrasyon Testleri (Unit & Integration Testing)

Sistemin otonom veri tabanı kayıt süreçleri, mesaj loglama altyapısı ve entegrasyon testleri `pytest` kütüphanesi ile otomatize edilmiştir.

### Testleri Çalıştırma:
```bash
pytest test_app.py -v# 🚀 Otonom Finans Analiz & Haber RAG Asistanı

![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange?style=for-the-badge)
![Ollama](https://img.shields.io/badge/Ollama-Llama_3.1-black?style=for-the-badge)

Bu proje, finansal haber akışlarını otonom olarak kazıyan (web scraping), arka planda zamanlanmış görevlerle (scheduler) vektör veri tabanına işleyen ve yerel yapay zeka modelleri (**Ollama**) kullanarak kullanıcılara anlık finansal analiz sağlayan entegre bir **Retrieval-Augmented Generation (RAG)** platformudur.

---

## 🏛️ 1. Sistem Mimarisi ve Veri Akış Şeması (Data Flow Diagram)

Proje; otonom veri toplama, zamanlayıcı görevler, vektör arama motoru, yerel dil modeli ve ilişkisel veritabanı katmanlarının tam entegrasyonuyla çalışır.

* **1. Arayüz Katmanı (Streamlit - `ui_components.py`)**
  * **Yapı:** Çift sekmeli (Tab 1: PDF Belge Asistanı, Tab 2: Canlı Finans Paneli) modüler arayüz sunar.
  * **İşlev:** Kullanıcıdan döküman girdilerini alır, otonom haber akışlarını ve finansal grafikleri canlı gösterir.

* **2. Otonom Veri Toplama & Zamanlayıcı Katmanı (`scraper.py` & `scheduler.py`)**
  * **Girdi:** Belirlenen finans kaynakları ve web siteleri.
  * **İşlev:** Arka planda çalışan cron/zamanlayıcı mekanizmasıyla güncel piyasa ve finans haberlerini otonom olarak kazır.

* **3. Vektör Veri Tabanı Katmanı (`chroma_store.py` / `db_utils.py`)**
  * **Girdi:** Kazınan finans metinleri ve yüklenen PDF dokümanları chunk'lara bölünerek vektörleştirilir.
  * **Çıktı:** En güncel veriler ChromaDB / FAISS vektör veritabanında saklanır ve sorgu anında en alakalı bağlam (context) hızlıca çekilir.

* **4. Yerel Yapay Zeka Katmanı (Ollama - RAG Engine)**
  * **Girdi:** Vektör veritabanından getirilen güncel finansal bağlam ve zırhlı prompt şablonu.
  * **Çıktı:** Finansal verilere %100 sadık, halüsinasyonsuz ve güvenli analiz raporları üretilerek arayüze basılır.

---

## 🛠️ 2. Teknoloji Yığını (Tech Stack)

* **Arayüz Framework:** Streamlit (Modüler UI Bileşenleri)
* **Yerel Dil Modeli (LLM):** Ollama (macOS Apple Silicon Mimarisiyle Uyumlu)
* **Orkestrasyon & Metin İşleme:** LangChain / Text Splitters
* **Vektör Veritabanı & Embedding:** ChromaDB / FAISS & HuggingFace Embeddings
* **Otonom Veri Kazıma:** BeautifulSoup4 / Requests / yfinance
* **Zamanlanmış Görevler:** Advanced Python Scheduler / Cron Ağı
* **İlişkisel Veritabanı & Loglama:** SQLite3
* **Test Otomasyonu:** Pytest

---

## ⚡ 3. Uygulanan Optimizasyonlar ve Güvenlik Mekanizmaları

### 🏎️ Performans & Donanım Optimizasyonu
* **Gecikme (Latency) İyileştirmesi:** Vektör arama ve veri getirme parametreleri optimize edilerek yerel donanımdaki tarama yükü hafifletilmiş; otonom veri beslemesiyle birlikte yanıt süreleri **12-14 saniyelere** düşürülmüştür.
* **Bellek Kilitlenmesi (Context Lock) Çözümü:** RAM üzerinde biriken yapay zeka model ağırlık matrisleri ve önbellek kilitlenmeleri, arka plan terminal katmanında `killall Ollama` mekanizması ve akıllı bellek yönetimiyle temizlenerek kararlılık sağlanmıştır.

### 🛡️ Siber Güvenlik ve Prompt Engineering
* **Prompt Injection Koruması:** Kullanıcı girdileri ve web ortamından kazınan dinamik haber metinleri, sistem komutlarını manipüle etmeye yönelik gelebilecek ataklara karşı sıkı bir filtrelemeden geçirilir ve modele rol değiştirme şansı tanınmaz.

---

## 💻 4. Adım Adım Kurulum ve Çalıştırma Rehberi

Projeyi kendi bilgisayarınızda çalıştırmak için aşağıdaki adımları sırasıyla takip edebilirsiniz:

### 1. Projeyi İndirin
```bash
git clone [https://github.com/dilarakaraogluu1/Otonom-Finans-RAG-Asistani.git](https://github.com/dilarakaraogluu1/Otonom-Finans-RAG-Asistani.git)
cd Otonom-Finans-RAG-Asistani