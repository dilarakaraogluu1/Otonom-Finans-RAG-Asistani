import os
import pytest
from langchain_community.vectorstores import FAISS

# Kendi proje modüllerimizi çağırıyoruz
import db_utils
import rag_engine

# ==========================================
# 🧪 1. BİRİM TESTLERİ (UNIT TESTS)
# ==========================================

def test_sqlite_db_initialization():
    """SQLite veritabanının doğru ilklendirilip ilklendirilmediğini test eder."""
    db_utils.sqlite_veritabanini_ilklendir()
    stats = db_utils.sqlite_istatistikleri_getir()
    
    assert isinstance(stats, dict)
    assert isinstance(stats["sessions"], int)
    assert isinstance(stats["messages"], int)

def test_session_and_message_logging():
    """Yeni oturum açma ve SQLite mesaj kaydetme mekanizmasını test eder."""
    test_session_id = "Test_Oturumu_14Gun"
    simdi = "20.07.2026 12:40"
    
    db_utils.sqlite_oturum_kaydet(test_session_id, simdi)
    oturumlar = db_utils.sqlite_tum_oturumlari_yukle()
    assert test_session_id in oturumlar
    
    db_utils.sqlite_mesaj_kaydet(test_session_id, "user", "Birim testi mesajı")
    db_utils.sqlite_mesaj_kaydet(test_session_id, "assistant", "Birim testi yanıtı")
    
    stats = db_utils.sqlite_istatistikleri_getir()
    assert stats["messages"] >= 2


# ==========================================
# 🧪 2. ENTEGRASYON TESTLERİ (INTEGRATION TESTS)
# ==========================================

@pytest.mark.skipif(os.getenv("GITHUB_ACTIONS") == "true", reason="CI ortaminda model indirmeyi atlar")
def test_embedding_and_faiss_search_integration():
    """
    Embedding modeli ile FAISS vektör tabanının entegre çalışma kararlılığını
    ve k=3 arama optimizasyonunu test eder.
    """
    embed_model = rag_engine.embedding_modelini_yukle()
    assert embed_model is not None, "Embedding modeli yüklenemedi!"
    
    test_dokumanlari = [
        "Sıralı arama (Sequential Search) dizinin elemanlarını baştan sona tek tek kontrol eder.",
        "Brute-Force String Matching metin içinde örüntü arayan kaba kuvvet algoritmasıdır.",
        "Selection sort en küçük elemanı bularak başa taşır."
    ]
    
    vector_db = FAISS.from_texts(test_dokumanlari, embed_model)
    assert vector_db is not None
    
    sorgu = "String eşleştirme algoritması nasıl çalışır?"
    sonuclar = vector_db.similarity_search_with_score(sorgu, k=3)
    
    assert len(sonuclar) > 0
    en_yakin_metin = sonuclar[0][0].page_content.lower()
    assert "string" in en_yakin_metin or "örüntü" in en_yakin_metin