import os
import time
import re
import pdfplumber
import streamlit as st
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
import db_utils

# --- 🛡️ OCR KÜTÜPHANELERİ KONTROLÜ ---
try:
    from pdf2image import convert_from_path
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# --- 🛡️ OLLAMA ENTEGRASYONU ---
try:
    from langchain_ollama import OllamaLLM as Ollama
except ImportError:
    try:
        from langchain_community.llms import Ollama
    except ImportError:
        Ollama = None

pytesseract_cmd_path = "/opt/homebrew/bin/tesseract"
if OCR_AVAILABLE and os.path.exists(pytesseract_cmd_path):
    pytesseract.pytesseract.tesseract_cmd = pytesseract_cmd_path

# --- 🎯 EMBEDDING VE LLM YAPILANDIRMASI ---

@st.cache_resource
def embedding_modelini_yukle():
    """Staj 1 ve Staj 2 için ortak önbellekli embedding modeli."""
    try:
        return HuggingFaceEmbeddings(
            model_name="paraphrase-multilingual-MiniLM-L12-v2", 
            model_kwargs={'device': 'mps'}, 
            encode_kwargs={"normalize_embeddings": True}
        )
    except Exception:
        return HuggingFaceEmbeddings(
            model_name="paraphrase-multilingual-MiniLM-L12-v2", 
            model_kwargs={'device': 'cpu'}, 
            encode_kwargs={"normalize_embeddings": True}
        )

def yerel_model_yukle():
    """Lokal Ollama Llama 3 model bağlantısı."""
    if Ollama:
        try:
            return Ollama(model="llama3.1", temperature=0.0)
        except Exception:
            try:
                return Ollama(model="llama3", temperature=0.0)
            except Exception:
                return None
    return None

def get_embeddings():
    return embedding_modelini_yukle()

def get_llm():
    return yerel_model_yukle()

# --- 🧹 METİN TEMİZLEYİCİ ---
def clean_llm_meta_talk(text):
    if not text:
        return text
    unwanted_patterns = [
        r"Bu cevap[^\n]*sadık[^\n]*\.",
        r"Bu cevap[^\n]*verilmiştir\.",
        r"Kullanıcı sorusuna yanıt olarak:\s*",
        r"Kullanıcı sorusuna yanıt olarak",
        r"Bu cevap kullanıcı[^\n]*\.",
        r"Kullanıcı Sorusunun cevabı:\s*"
    ]
    cleaned = text
    for pattern in unwanted_patterns:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()

# --- 📄 STAJ 1: FAISS & SQLITE TABANLI PDF İŞLEME VE KALICI KAYIT ---

def pdf_dosyasini_isle(kayit_yolu, dosya_adi, index_dir, embedding_model):
    parcalanmis_dokumanlar = []
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=100)
    doc_start_time = time.time()

    with pdfplumber.open(kayit_yolu) as pdf:
        toplam_sayfa = len(pdf.pages)
        progress_bar = st.progress(0, text="PDF analiz ediliyor...")
        for i, page in enumerate(pdf.pages):
            oran = int(((i + 1) / toplam_sayfa) * 100)
            progress_bar.progress(oran, text=f"📄 Sayfa {i+1}/{toplam_sayfa} işleniyor...")
            
            dijital_metin = page.extract_text() or ""
            ocr_metin = ""
            if OCR_AVAILABLE:
                try:
                    images = convert_from_path(kayit_yolu, first_page=i+1, last_page=i+1)
                    if images: 
                        ocr_metin = pytesseract.image_to_string(images[0], lang="tur") or ""
                except Exception: 
                    pass
            
            metin = ocr_metin if len(ocr_metin.strip()) > len(dijital_metin.strip()) else dijital_metin
            
            if metin and len(metin.strip()) > 0:
                temiz_satirlar = [line.strip() for line in metin.split("\n") if line.strip()]
                metin = "\n".join(temiz_satirlar)
                
                # SQLite Veritabanı Kaydı
                db_utils.sqlite_metin_kaydet(dosya_adi, i + 1, metin)
                
                for parca in text_splitter.split_text(metin):
                    parcalanmis_dokumanlar.append(Document(page_content=parca, metadata={"sayfa": i + 1, "dokuman": dosya_adi}))
        
        progress_bar.empty()
        
    if parcalanmis_dokumanlar:
        # FAISS İndeksini dosyaya özel dizine kaydetme
        db_instance = FAISS.from_documents(parcalanmis_dokumanlar, embedding_model)
        db_instance.save_local(index_dir)
        elapsed_doc_time = (time.time() - doc_start_time) * 1000
        return db_instance, elapsed_doc_time
    else:
        return None, 0.0

# --- 📄 %100 YALITILMIŞ VE DOĞRU PDF RAG MOTORU ---

def process_pdf_and_get_answer(pdf_path, question):
    if not pdf_path or not os.path.exists(pdf_path):
        return "Lütfen sol panelden geçerli bir PDF belgesi yükleyin."

    try:
        embedding_model = get_embeddings()
        dosya_adi = os.path.basename(pdf_path)
        
        # Her dosya adı için çakışmayı önleyen özel klasör ismi
        sanitized_filename = re.sub(r'[^\w\.-]', '_', dosya_adi)
        index_dir = os.path.join("faiss_indexes", sanitized_filename)
        db_instance = None

        if os.path.exists(index_dir):
            try:
                db_instance = FAISS.load_local(index_dir, embedding_model, allow_dangerous_deserialization=True)
            except Exception:
                db_instance = None

        if not db_instance:
            db_instance, _ = pdf_dosyasini_isle(pdf_path, dosya_adi, index_dir, embedding_model)

        if not db_instance:
            return "PDF içeriği okunamadı veya metin işlenemedi."

        # Sadece yüklenen PDF'e özel indekste arama
        relevant_docs = db_instance.similarity_search(question, k=6)
        
        context_parts = [f"Sayfa {doc.metadata.get('sayfa', 'N/A')}: {doc.page_content}" for doc in relevant_docs]
        context_text = "\n\n".join(context_parts)

        prompt = f"""Aşağıda verilen PDF metin parçalarını incele ve SADECE bu metinlerdeki bilgilere dayanarak kullanıcının sorusunu yanıtla.

--- PDF METİN PARÇALARI ---
{context_text}

Soru: {question}

Kurallar:
1. Yanıtını tamamen yukarıdaki PDF metinlerine dayandır.
2. Giriş cümlesi veya 'Kullanıcı sorusuna yanıt olarak:' gibi ifadeler KESİNLİKLE EKLEME. Doğrudan tanımı ver.
3. Eğer sorulan terimin tanımı verilen parçalarda geçmiyorsa dürüstçe "Bu bilgi yüklenen PDF belgesinde yer almamaktadır." yaz."""

        llm = get_llm()
        if llm:
            response = llm.invoke(prompt)
            return clean_llm_meta_talk(response)
        return "Lokal LLM (Ollama) başlatılamadı."

    except Exception as e:
        return f"PDF işlenirken hata oluştu: {e}"

def generate_llm_response(prompt):
    llm = get_llm()
    if llm:
        response = llm.invoke(prompt)
        return clean_llm_meta_talk(response)
    return "LLM servisi aktif değil."