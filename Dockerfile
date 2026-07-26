# 1. Base Image: Python 3.10 tabanlı hafif Linux ortamı
FROM python:3.10-slim

# 2. Çalışma dizinini konteyner içinde oluştur
WORKDIR /app

# 3. Sistem bağımlılıklarını yükle
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 4. requirements.txt dosyasını kopyala ve kütüphaneleri yükle
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Projedeki tüm kodları konteyner içine kopyala
COPY . .

# 6. Streamlit portunu dış dünyaya aç
EXPOSE 8501

# 7. Konteyner başladığında uygulamayı çalıştır
CMD ["streamlit", "run", "main.py", "--server.port=8501", "--server.address=0.0.0.0"]