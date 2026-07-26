import chromadb
from chromadb.utils import embedding_functions
from typing import List, Dict, Any
from db_utils import log_sync_event

class ChromaNewsStore:
    def __init__(self, db_path: str = "./chroma_db"):
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        self.client = chromadb.PersistentClient(path=db_path)
        self.collection = self.client.get_or_create_collection(
            name="financial_news_v2",
            embedding_function=self.ef,
            metadata={"hnsw:space": "cosine"}
        )
        print("🟢 HuggingFace Local Embedding Modeli yüklendi ve ChromaDB bağlantısı kuruldu.")

    def add_news_chunks(self, news_chunks: List[Dict[str, str]], source_name: str = "Google News Finans"):
        """
        9. GÜN HEDEFİ: Mükerrer (Duplike) kayıt kontrolü yaparak 
        sadece benzersiz/yeni haberleri ChromaDB'ye ekler.
        """
        if not news_chunks:
            print("⚠️ Kaydedilecek haber parçası bulunamadı.")
            log_sync_event(source_name, 0, 0, "WARNING_EMPTY")
            return

        # 1. Mevcut veritabanındaki tüm haber linklerini çekip bir kümede (Set) toplayalım
        mevcut_veriler = self.collection.get(include=["metadatas"])
        mevcut_linkler = set()
        
        if mevcut_veriler and mevcut_veriler.get("metadatas"):
            for meta in mevcut_veriler["metadatas"]:
                if meta and "link" in meta:
                    mevcut_linkler.add(meta["link"])

        documents, metadatas, ids = [], [], []
        elenen_sayisi = 0

        # 2. Gelen haberleri tek tek kontrol edelim
        for idx, item in enumerate(news_chunks):
            current_link = item.get("link", "")
            
            # Eğer haberin linki veritabanında zaten varsa bu haberi pas geçiyoruz
            if current_link in mevcut_linkler:
                elenen_sayisi += 1
                continue

            documents.append(item["content"])
            metadatas.append({
                "title": item.get("title", "Başlık Yok"),
                "link": current_link,
                "pub_date": item.get("pub_date", ""),
                "source": item.get("source", "Google News"),
                "chunk_id": idx
            })
            # Çakışmayı önlemek için benzersiz bir ID oluşturuyoruz
            ids.append(f"news_chunk_{idx}_{hash(current_link)}")

        # 3. Eğer filtrelendikten sonra geriye gerçekten yeni haber kaldıysa kaydet
        if documents:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            print(f"✅ Filtreleme Başarılı! {elenen_sayisi} mükerrer haber elendi.")
            print(f"🆕 {len(documents)} adet YENİ haber parçası ChromaDB'ye başarıyla eklendi.")
            
            # SQLite'a kaç haber işlendiğini logla
            log_sync_event(
                source=source_name, 
                fetched_count=len(news_chunks), 
                vector_count=len(documents), 
                status="SUCCESS"
            )
        else:
            print(f"ℹ️ Filtreleme Sonucu: Gelen {len(news_chunks)} haberin tamamı zaten veritabanında mevcut. Yeni kayıt yapılmadı.")
            log_sync_event(
                source=source_name, 
                fetched_count=len(news_chunks), 
                vector_count=0, 
                status="SKIPPED_DUPLICATE"
            )

    def search_financial_context(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        if not query:
            return []
        results = self.collection.query(query_texts=[query], n_results=k)
        formatted_results = []
        if results and results.get("documents") and results["documents"][0]:
            docs = results["documents"][0]
            metas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(docs)
            distances = results["distances"][0] if results.get("distances") else [0.0] * len(docs)
            for doc, meta, dist in zip(docs, metas, distances):
                formatted_results.append({"content": doc, "metadata": meta, "distance": dist})
        return formatted_results

if __name__ == "__main__":
    from scraper import fetch_financial_news
    print("🔄 Canlı test döngüsü başlatılıyor...")
    haberler = fetch_financial_news()
    store = ChromaNewsStore()
    store.add_news_chunks(haberler)