import requests
from bs4 import BeautifulSoup
from typing import List, Dict
import datetime
from langchain_text_splitters import RecursiveCharacterTextSplitter

def fetch_financial_news() -> List[Dict[str, str]]:
    """
    2. GÜN HEDEFİ: Finans/Teknoloji haberlerini çeken, timeout ve try-except
    güvenlik önlemlerine sahip web scraping modülü.
    """
    url = "https://news.google.com/rss/search?q=finans+ekonomi+teknoloji&hl=tr&gl=TR&ceid=TR:tr"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko)"
    }
    
    news_list = []
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "xml")
            items = soup.find_all("item")
            
            for item in items[:10]:
                title = item.title.text if item.title else "Başlık Yok"
                link = item.link.text if item.link else ""
                pub_date = item.pubDate.text if item.pubDate else str(datetime.datetime.now())
                
                raw_content = f"Finans Haber Başlığı: {title}. Yayınlanma Tarihi: {pub_date}."
                
                # 3. GÜN HEDEFİ: Text Chunking (Metin Parçalama) Optimizasyonu
                chunks = chunk_text(raw_content, chunk_size=250, chunk_overlap=30)
                
                for idx, chunk_text_data in enumerate(chunks):
                    news_item = {
                        "title": title,
                        "link": link,
                        "pub_date": pub_date,
                        "source": "Canlı Finans Akışı",
                        "content": chunk_text_data,
                        "chunk_id": idx
                    }
                    news_list.append(news_item)
                
            print(f"🟢 Başarıyla {len(items[:10])} haber çekildi ve {len(news_list)} adet küçük parçaya (chunk) bölündü.")
        else:
            print(f"⚠️ Haber çekilirken bağlantı hatası alındı: HTTP {response.status_code}")
            
    except requests.exceptions.Timeout:
        print("❌ HATA: Sunucu yanıt vermedi, istek zaman aşımına (timeout) uğradı.")
    except Exception as e:
        print(f"❌ Scraping işlemi sırasında hata oluştu: {str(e)}")
        
    return news_list

def chunk_text(text: str, chunk_size: int = 800, chunk_overlap: int = 150) -> List[str]:
    """
    3. GÜN HEDEFİ: RecursiveCharacterTextSplitter kullanarak metni
    belirlenen karakter boyutlarında parçalara böler.
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    return text_splitter.split_text(text)

if __name__ == "__main__":
    print(" Canlı haber çekme ve chunking testi başlatılıyor...")
    canli_haberler = fetch_financial_news()
    if canli_haberler:
        print(f"\n--- Örnek Parçalanmış Veri (Chunk 0) ---")
        print(f"Başlık: {canli_haberler[0]['title']}")
        print(f"İçerik Parçası: {canli_haberler[0]['content']}")

