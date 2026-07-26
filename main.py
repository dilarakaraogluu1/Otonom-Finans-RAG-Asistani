import os
import time
import shutil
from datetime import datetime
import streamlit as st
from langchain_community.vectorstores import FAISS
from langchain_community.chat_message_histories import StreamlitChatMessageHistory

# Modüllerimizi çağırıyoruz
import db_utils
import rag_engine
import ui_components

# CSS Temasını uygula
ui_components.premium_temayi_enjekte_et()

base_dir = os.path.abspath(os.path.dirname(__file__))
data_dir = os.path.join(base_dir, "data")
index_dir = os.path.join(data_dir, "faiss_multi_index")
db_path = os.path.join(data_dir, "multi_rag_database.db")

db_utils.sqlite_veritabanini_ilklendir()

if "sessions" not in st.session_state:
    kayitli_oturumlar = db_utils.sqlite_tum_oturumlari_yukle()
    if kayitli_oturumlar:
        st.session_state.sessions = kayitli_oturumlar
        st.session_state.active_session = list(kayitli_oturumlar.keys())[-1]
    else:
        simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
        ilk_oturum = "Sohbet 1"
        st.session_state.sessions = {ilk_oturum: {"messages": [], "created_at": simdi}}
        st.session_state.active_session = ilk_oturum
        db_utils.sqlite_oturum_kaydet(ilk_oturum, simdi)

if "active_session" not in st.session_state:
    st.session_state.active_session = list(st.session_state.sessions.keys())[-1]

aktif_oturum_verisi = st.session_state.sessions[st.session_state.active_session]
aktif_gecmis = aktif_oturum_verisi["messages"]

msgs = StreamlitChatMessageHistory(key="langchain_messages")

# --- Sidebar Düzeni ---
with st.sidebar:
    st.markdown("<h2 style='text-align: center;'>👑 Dilara</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #d8b4fe; font-size: 13px; font-style: italic; margin-top: -8px;'>Akıllı Döküman Asistanı</p>", unsafe_allow_html=True)
    st.write("---")

    stats = db_utils.sqlite_istatistikleri_getir()
    st.markdown("### Sistem Bilgisi")
    c1, c2, c3 = st.columns(3)
    with c1: st.metric(label="💬 Sohbet", value=stats["sessions"])
    with c2: st.metric(label="✉️ Mesaj", value=stats["messages"])
    with c3: st.metric(label="📄 Belge", value=stats["docs"])
    st.write("---")

    st.markdown("### Sohbet Geçmişi")
    if st.button("➕ Yeni Sohbet Başlat", use_container_width=True, type="primary"):
        yeni_id = f"Sohbet {len(st.session_state.sessions) + 1}"
        simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
        st.session_state.sessions[yeni_id] = {"messages": [], "created_at": simdi}
        db_utils.sqlite_oturum_kaydet(yeni_id, simdi)
        st.session_state.active_session = yeni_id
        msgs.clear()
        st.rerun()

    st.write("")
    for session_name, session_data in list(st.session_state.sessions.items()):
        is_active = (session_name == st.session_state.active_session)
        btn_type = "primary" if is_active else "secondary"
        mesajlar = session_data["messages"]
        butun_adi = session_name
        if len(mesajlar) > 0:
            butun_adi = f"✏️ {mesajlar[0]['content'][:18]}..."

        if st.button(butun_adi, key=f"btn_{session_name}", use_container_width=True, type=btn_type):
            st.session_state.active_session = session_name
            msgs.clear()
            st.rerun()
        st.markdown(f"<div class='session-date'>📅 {session_data['created_at']}</div>", unsafe_allow_html=True)

    st.write("---")
    if st.button("🗑️ Verileri Temizle", use_container_width=True, type="secondary"):
        try:
            import gc
            gc.collect()
        except Exception: pass
        if os.path.exists(index_dir):
            try: shutil.rmtree(index_dir)
            except Exception: pass
        if os.path.exists(db_path):
            try: os.remove(db_path)
            except Exception: pass
        for file in os.listdir(data_dir):
            file_path = os.path.join(data_dir, file)
            if os.path.isfile(file_path) and not file.endswith('.py'):
                try: os.remove(file_path)
                except Exception: pass
        db_utils.sqlite_veritabanini_ilklendir()
        simdi = datetime.now().strftime("%d.%m.%Y %H:%M")
        ilk_oturum = "Sohbet 1"
        st.session_state.sessions = {ilk_oturum: {"messages": [], "created_at": simdi}}
        st.session_state.active_session = ilk_oturum
        db_utils.sqlite_oturum_kaydet(ilk_oturum, simdi)
        msgs.clear()
        if "db_instance" in st.session_state: del st.session_state["db_instance"]
        st.rerun()

embedding_model = rag_engine.embedding_modelini_yukle()
llm = rag_engine.yerel_model_yukle()

if "db_instance" not in st.session_state:
    st.session_state["db_instance"] = None

index_gecerli = os.path.exists(index_dir) and os.path.exists(os.path.join(index_dir, "index.faiss"))

# --- PDF YÜKLEME ALANI ---
with st.expander("📂 Belge Kontrol ve Yükleme Paneli"):
    yuklenen_dosya = st.file_uploader("Sisteme eklemek istediğiniz PDF dökümanını seçin:", type=["pdf"])
    zorla_yeniden_isle = st.checkbox("🔄 Bu dosyayı zorla yeniden işle")

if yuklenen_dosya is not None:
    dosya_adi = yuklenen_dosya.name
    kayit_yolu = os.path.join(data_dir, dosya_adi)
    try:
        with open(kayit_yolu, "wb") as f: f.write(yuklenen_dosya.getbuffer())
    except Exception as io_err: st.error(f"⚠️ Dosya yazma hatası: {io_err}")

    st.info(f"📂 Aktif Dosya: {dosya_adi}")

    if db_utils.sqlite_dokuman_tarandi_mi(dosya_adi) and index_gecerli and not zorla_yeniden_isle:
        st.success(f"🚀 '{dosya_adi}' içeriği hafızadan başarıyla yüklendi!")
        if st.session_state["db_instance"] is None:
            try: st.session_state["db_instance"] = FAISS.load_local(index_dir, embedding_model, allow_dangerous_deserialization=True)
            except Exception as db_load_err: st.error(f"⚠️ Vektör tabanı yüklenemedi: {db_load_err}")
    else:
        if zorla_yeniden_isle:
            db_utils.sqlite_dokuman_kayitlarini_sil(dosya_adi)
            if os.path.exists(index_dir):
                try: shutil.rmtree(index_dir)
                except Exception: pass
            index_gecerli = False
            st.session_state["db_instance"] = None
        
        try:
            db_inst, elapsed_doc_time = rag_engine.pdf_dosyasini_isle(kayit_yolu, dosya_adi, index_dir, embedding_model)
            if db_inst:
                st.session_state["db_instance"] = db_inst
                index_gecerli = True
                st.success(f"💾 İŞLEM BAŞARILI: '{dosya_adi}' hafızaya kusursuzca eklendi!")
                st.markdown(f"<div class='metric-badge'>⏱️ Tarama ve Vektörleştirme Süresi: {elapsed_doc_time:.2f} ms</div>", unsafe_allow_html=True)
            else:
                st.error("⚠️ Kritik Hata: Metin çıkarılamadı!")
        except Exception as e: st.error(f"⚠️ Döküman işlenirken kritik hata yakalandı: {e}")

# --- HAFIZA BAĞLANTISI ---
if len(msgs.messages) == 0 and len(aktif_gecmis) > 0:
    for m in aktif_gecmis:
        if m["role"] == "user": msgs.add_user_message(m["content"])
        else: msgs.add_ai_message(m["content"])

for msg in aktif_gecmis:
    with st.chat_message(msg["role"]): st.write(msg["content"])

soru = st.chat_input("Düşünceni buraya fısılda Dilara...")

if soru:
    with st.chat_message("user"): st.write(soru)
    aktif_gecmis.append({"role": "user", "content": soru})
    db_utils.sqlite_mesaj_kaydet(st.session_state.active_session, "user", soru)
    msgs.add_user_message(soru)

    sohbet_baglami = ""
    for m in msgs.messages[-4:]:
        prefix = "Dilara" if m.type == "user" else "Asistan"
        sohbet_baglami += f"{prefix}: {m.content}\n"

    bulunan_metin = ""
    elapsed_search = 0.0

    if index_gecerli and st.session_state["db_instance"] is None:
        try: st.session_state["db_instance"] = FAISS.load_local(index_dir, embedding_model, allow_dangerous_deserialization=True)
        except Exception: st.session_state["db_instance"] = None

    if index_gecerli and st.session_state["db_instance"] is not None:
        with st.spinner("Belgeler taranıyor..."):
            try:
                search_start = time.time()
                # 🎯 OPTİMİZASYON: Okuma yükünü azaltıp sistemi hızlandırmak için k=3 seviyesine çekildi
                sonuclar = st.session_state["db_instance"].similarity_search_with_score(soru, k=3)
                search_end = time.time()
                elapsed_search = (search_end - search_start) * 1000
            except Exception as search_err:
                st.sidebar.error(f"Arama hatası: {search_err}")
                sonuclar = []

            if sonuclar:
                en_iyi_skor = sonuclar[0][1]
                with st.expander(f"📊 Sistem Analiz Detayları (Skor: {round(en_iyi_skor, 4)})"):
                    temiz_sonuclar = []
                    for doc, score in sonuclar:
                        parca_metni = f"[Kaynak: Sayfa {doc.metadata.get('sayfa', '?')} | Skor: {round(score, 4)}]\n{doc.page_content}"
                        temiz_sonuclar.append(parca_metni)
                        st.code(parca_metni, language="text")
                    bulunan_metin = "\n\n".join(temiz_sonuclar)

    with st.spinner("Dilara yanıt hazırlıyor..."):
        if llm is None:
            cevap = "⚠️ Hata: Arka planda Ollama veya Llama 3.1 çalışmıyor!"
            elapsed_llm = 0.0
        else:
            # 🎯 HATA DÜZELTME: Sentaks yapısı düzeltilmiş, modelin yorum katmasını engelleyen zırhlı f-string yapısı
            sistem_talimati = (
                f"You are a strict text retrieval assistant for Computer Engineer Dilara.\n"
                f"Always greet her naturally as 'Dilara'.\n\n"
                f"🚨 STRICT RETRIEVAL & NO COMMENT RULES:\n"
                f"1. DIRECT COPY ONLY: Sana aşağıda verilen döküman içeriğinde (context) bir algoritma, pseudo-kod veya döngüsel mantık (`while`, `for`, `i <- i + 1` vb.) varsa, dökümandaki bu mantığı HİÇBİR DEĞİŞİKLİK YAPMADAN, kendi kafandan `swap` veya başka fonksiyonlar eklemeden doğrudan Python diline çevirerek yansıt. Kod düzenini asla bozma!\n"
                f"2. NO HALUCINATION: Eğer kullanıcının sorusu dökümanda kesinlikle yoksa (pizza tarifi vb.) doğrudan 'Bu bilgi yüklediğiniz dökümanda yer almamaktadır Dilara.' de ve kapat.\n"
                f"3. IGNORE CHAT HISTORY CODE: Geçmiş mesajlardaki hatalı `swap` içeren kodları tamamen unut ve asla referans alma. Tek kaynağın aşağıdaki döküman içeriğidir.\n\n"
                f"📄 İLGİLİ DÖKÜMAN İÇERİĞİ:\n{bulunan_metin}\n\n"
                f"💬 ÖNCEKİ SOHBET GEÇMİŞİ PENCERESİ:\n{sohbet_baglami}\n"
                f"Dilara'nın Sorusu: {soru}\n"
                f"Doğrudan Cevap:"
            )
            try:
                llm_start = time.time()
                raw_cevap = llm.invoke(sistem_talimati)
                elapsed_llm = time.time() - llm_start
                cevap = f"{raw_cevap}\n\n---\n⏱️ *Veri Arama Hızı: {elapsed_search:.2f} ms* | 🧠 *Yapay Zeka Latency: {elapsed_llm:.2f} sn*"
            except Exception:
                cevap = "⚠️ Yanıt üretilirken yerel model bağlantı hatası oluştu."
                elapsed_llm = 0.0

        with st.chat_message("assistant"):
            st.write(cevap)
            
        aktif_gecmis.append({"role": "assistant", "content": cevap})
        db_utils.sqlite_mesaj_kaydet(st.session_state.active_session, "assistant", cevap)
        msgs.add_ai_message(cevap)
        st.rerun()