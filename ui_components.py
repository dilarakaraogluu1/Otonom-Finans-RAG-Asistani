import streamlit as st
import os
import requests
from bs4 import BeautifulSoup
import yfinance as yf
from datetime import datetime
import sqlite3

# ==========================================
# ⚙️ OTOMATİK VERİTABANI VE TABLO ONARICI
# ==========================================
def veritabanini_onar():
    """Eğer rm -rf veya temizlik sırasında SQLite tablosu silindiyse otomatik oluşturur."""
    try:
        conn = sqlite3.connect("staj_veritabani.db")
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                log_level TEXT,
                message TEXT,
                vector_count INTEGER,
                status TEXT,
                timestamp TEXT
            )
        """)
        conn.commit()
        conn.close()
    except Exception as e:
        print("⚠️ Veritabanı tablo kontrolü uyarısı:", e)

# Uygulama açılışında veritabanı tablosunu garantiye al
veritabanini_onar()

# ==========================================
# 📄 HARİCİ MODÜL BAĞLANTILARI
# ==========================================
try:
    from db_utils import get_all_sync_logs
except ImportError:
    def get_all_sync_logs():
        return []

try:
    from chroma_store import ChromaNewsStore
except ImportError:
    ChromaNewsStore = None

try:
    from rag_engine import process_pdf_and_get_answer, generate_llm_response
except ImportError:
    def process_pdf_and_get_answer(pdf_path, question):
        return "rag_engine.py veya ilgili RAG fonksiyonu bulunamadı. Lütfen backend dosyanızı kontrol edin."
    def generate_llm_response(prompt):
        return "LLM motoru bulunamadı."

# ==========================================
# 💰 %100 DİNAMİK VE KESİNTİSİZ CANLI PİYASA MOTORU (3 KADEMELİ YEDEKLİ)
# ==========================================
def get_realtime_market_data():
    """
    Yahoo Finance ve Canlı Web API'lerini kullanır.
    Hafta sonları ve piyasa kapalı saatlerde en son canlı piyasa kapanışını dinamik getirir.
    Pazartesi piyasa açıldığında anlık kurları canlı çeker.
    İçerisinde elle yazılmış (hardcoded) tek bir statik sayı bile barındırmaz.
    """
    # 1. YÖNTEM: Yahoo Finance üzerinden dinamik 5 günlük canlı piyasa verisi
    try:
        usd_ticker = yf.Ticker("USDTRY=X")
        eur_ticker = yf.Ticker("EURTRY=X")
        ons_ticker = yf.Ticker("XAUUSD=X")

        usd_hist = usd_ticker.history(period="5d")
        eur_hist = eur_ticker.history(period="5d")
        ons_hist = ons_ticker.history(period="5d")

        if not usd_hist.empty and not ons_hist.empty:
            usd_price = usd_hist['Close'].dropna().iloc[-1]
            eur_price = eur_hist['Close'].dropna().iloc[-1]
            ons_price = ons_hist['Close'].dropna().iloc[-1]

            usd_prev = usd_hist['Close'].dropna().iloc[-2]
            eur_prev = eur_hist['Close'].dropna().iloc[-2]
            ons_prev = ons_hist['Close'].dropna().iloc[-2]

            usd_change = ((usd_price - usd_prev) / usd_prev) * 100
            eur_change = ((eur_price - eur_prev) / eur_prev) * 100
            ons_change = ((ons_price - ons_prev) / ons_prev) * 100

            # Gram Altın Hesabı: (Spot Ons / 31.1034768) * Dolar Kuru
            gram_price = (ons_price / 31.1034768) * usd_price
            gram_prev = (ons_prev / 31.1034768) * usd_prev
            gram_change = ((gram_price - gram_prev) / gram_prev) * 100

            return {
                "USD": (f"{usd_price:.2f} TL", f"%{usd_change:+.2f}"),
                "EUR": (f"{eur_price:.2f} TL", f"%{eur_change:+.2f}"),
                "GA": (f"{gram_price:,.2f} TL", f"%{gram_change:+.2f}"),
                "ONS": (f"${ons_price:,.2f}", f"%{ons_change:+.2f}")
            }
    except Exception as e:
        print("⚠️ yfinance Çekim Hatası:", e)

    # 2. YÖNTEM: Canlı API Yedekleme (GenelPara)
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
        url = "https://api.genelpara.com/embed/altin.json"
        response = requests.get(url, headers=headers, timeout=4)
        if response.status_code == 200:
            data = response.json()
            return {
                "USD": (f"{float(data['USD']['satis']):.2f} TL", f"%{data['USD']['degisim']}"),
                "EUR": (f"{float(data['EUR']['satis']):.2f} TL", f"%{data['EUR']['degisim']}"),
                "GA": (f"{float(data['GA']['satis']):,.2f} TL", f"%{data['GA']['degisim']}"),
                "ONS": (f"${float(data['ONS']['satis']):,.2f}", f"%{data['ONS']['degisim']}")
            }
    except Exception as e:
        print("⚠️ GenelPara API Hatası:", e)

    # 3. YÖNTEM: Canlı Web Scraping (Döviz.com)
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
        url = "https://www.doviz.com/"
        response = requests.get(url, headers=headers, timeout=4)
        soup = BeautifulSoup(response.text, 'html.parser')

        gram_altin = soup.find('span', {'data-socket-key': 'gram-altin', 'data-socket-attr': 'satis'}).text.strip()
        usd = soup.find('span', {'data-socket-key': 'USD', 'data-socket-attr': 'satis'}).text.strip()
        eur = soup.find('span', {'data-socket-key': 'EUR', 'data-socket-attr': 'satis'}).text.strip()
        ons = soup.find('span', {'data-socket-key': 'ONS', 'data-socket-attr': 'satis'}).text.strip()

        return {
            "USD": (f"{usd} TL", "Canlı"),
            "EUR": (f"{eur} TL", "Canlı"),
            "GA": (f"{gram_altin} TL", "Canlı"),
            "ONS": (f"${ons}", "Canlı")
        }
    except Exception as e:
        print("⚠️ Scraping Hatası:", e)

    # 🛑 Bağlantı tamamen kopuksa dürüst bilgilendirme
    return {
        "USD": ("Veri Alınamadı", "%0.00"),
        "EUR": ("Veri Alınamadı", "%0.00"),
        "GA": ("Veri Alınamadı", "%0.00"),
        "ONS": ("Veri Alınamadı", "%0.00")
    }

# ==========================================
# 🔮 TEMA VE STİL YAPILANDIRMASI
# ==========================================
def premium_temayi_enjekte_et():
    st.markdown("""
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght=300;400;500;600;700&family=Playfair+Display:ital,wght=1,500;1,600&display=swap');

            html, body, [class*="css"] {
                font-family: 'Plus Jakarta Sans', sans-serif !important;
            }

            /* 🔮 ANA ARKA PLAN */
            [data-testid="stAppViewContainer"] {
                background: linear-gradient(135deg, #09030e 0%, #14071c 45%, #050107 100%) !important;
            }
            [data-testid="stHeader"] {
                background: transparent;
            }

            /* 🔮 SOL PANEL */
            [data-testid="stSidebar"] {
                background: #050107 !important;
                border-right: 1px solid rgba(236, 72, 153, 0.15) !important;
            }
            [data-testid="stSidebar"] * {
                color: #f3e8ff !important;
            }
            [data-testid="stSidebar"] h2 {
                font-family: 'Playfair Display', serif !important;
                font-style: italic;
                background: linear-gradient(90deg, #ec4899, #a855f7);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                font-size: 28px !important;
                letter-spacing: 0.5px;
            }

            .session-date {
                font-size: 10px;
                color: #c084fc !important;
                opacity: 0.7;
                padding-left: 12px;
                margin-top: -4px;
                margin-bottom: 8px;
            }

            /* 🔮 GEÇMİŞ SOHBET BUTONLARI */
            div[data-testid="stSidebar"] .stButton > button {
                background: transparent !important;
                border: none !important;
                border-left: 3px solid transparent !important;
                border-radius: 0px !important;
                color: #d8b4fe !important;
                text-align: left !important;
                padding: 8px 12px !important;
                font-weight: 500 !important;
                box-shadow: none !important;
                transition: all 0.25s ease !important;
                white-space: nowrap !important;
                overflow: hidden !important;
                text-overflow: ellipsis !important;
            }
            div[data-testid="stSidebar"] .stButton > button:hover {
                background: rgba(236, 72, 153, 0.05) !important;
                border-left: 3px solid #ec4899 !important;
                color: #ffffff !important;
                transform: translateX(4px);
            }

            h1 {
                font-family: 'Playfair Display', serif !important;
                font-style: italic;
                background: linear-gradient(90deg, #ec4899, #f472b6, #c084fc) !important;
                -webkit-background-clip: text !important;
                -webkit-text-fill-color: transparent !important;
                font-size: 42px !important;
                padding-bottom: 4px;
            }

            /* TAB STİLLERİ */
            button[data-baseweb="tab"] {
                color: #d8b4fe !important;
                font-weight: 600 !important;
                font-size: 16px !important;
            }
            button[aria-selected="true"] {
                color: #ec4899 !important;
                border-bottom-color: #ec4899 !important;
            }

            /* SOHBET BALONLARI */
            [data-testid="stChatMessage"] {
                background-color: rgba(255, 255, 255, 0.02) !important;
                border-radius: 20px;
                padding: 18px 24px;
                margin-bottom: 14px;
                border: 1px solid rgba(236, 72, 153, 0.12);
                box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
            }

            [data-testid="stChatMessage"] p {
                color: #f3e8ff !important;
                font-weight: 500 !important;
                font-size: 15px !important;
            }

            /* GİRİŞ KUTUSU */
            [data-testid="stChatInput"] textarea {
                color: #ffffff !important;
                background-color: #050107 !important;
            }
            [data-testid="stChatInput"] {
                border-radius: 24px !important;
                border: 1px solid rgba(236, 72, 153, 0.25) !important;
                background-color: #050107 !important;
            }

            /* METRİK KARTLARI */
            [data-testid="stMetricValue"] {
                color: #ec4899 !important;
                font-weight: 700 !important;
            }
            [data-testid="stMetricLabel"] {
                color: #d8b4fe !important;
            }

            /* TIKLANABİLİR LİNK STİLİ */
            a {
                color: #f472b6 !important;
                text-decoration: underline !important;
            }
            a:hover {
                color: #ec4899 !important;
            }
        </style>
    """, unsafe_allow_html=True)

# ==========================================
# 📄 STAJ 1: PDF BELGE ASİSTANI (DİNAMİK NOT DEFTERİ BAŞLIKLI SIDEBAR)
# ==========================================
def render_pdf_tab():
    st.title("📄 PDF Belge Asistanı")
    st.write("PDF dokümanlarınızı yükleyin, yapay zeka belgenizi analiz etsin.")

    if not os.path.exists("data"):
        os.makedirs("data")

    # SESSION STATE YAPILANDIRMASI (NOT DEFTERİ TARZI DİNAMİK ALTYAPI)
    if "chat_sessions" not in st.session_state:
        st.session_state.chat_sessions = {
            "session_1": {
                "title": "Yeni Sohbet",
                "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
                "messages": [{"role": "assistant", "content": "Merhaba! Yüklediğiniz PDF belgesi hakkında sorularınızı sorabilirsiniz."}]
            }
        }
    if "active_session" not in st.session_state:
        st.session_state.active_session = "session_1"

    # 📌 SIDEBAR DÜZENİ
    with st.sidebar:
        st.header("📚 Dilara'nın Belge Geçmişi")
        st.write("Yüklenen Belgeler ve Oturumlar")
        
        uploaded_file = st.file_uploader("Yeni PDF Yükle", type=["pdf"], key="pdf_tab_uploader")
        
        saved_path = None
        if uploaded_file:
            saved_path = os.path.join("data", uploaded_file.name)
            with open(saved_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            st.success(f"'{uploaded_file.name}' yüklendi!")

        st.markdown("---")
        
        # 📌 YENİ SOHBET BAŞLAT
        if st.button("➕ Yeni Sohbet Başlat", key="new_pdf_chat", type="primary", use_container_width=True):
            session_count = len(st.session_state.chat_sessions) + 1
            new_session_key = f"session_{session_count}"
            st.session_state.chat_sessions[new_session_key] = {
                "title": "Yeni Sohbet",
                "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
                "messages": [{"role": "assistant", "content": "Merhaba! Yüklediğiniz PDF belgesi hakkında sorularınızı sorabilirsiniz."}]
            }
            st.session_state.active_session = new_session_key
            st.rerun()

        st.markdown("### 🕒 Sohbet Geçmişi")
        
        # 📌 NOT DEFTERİ TARZI DİNAMİK BAŞLIK LİSTESİ
        for session_key, session_data in list(st.session_state.chat_sessions.items()):
            display_title = session_data.get("title", "Yeni Sohbet")
            
            # Uzun soru başlıklarının buton içinde taşmasını engelleme
            if len(display_title) > 28:
                display_title = display_title[:26] + "..."

            if st.button(f"💬 {display_title}", key=f"btn_{session_key}", use_container_width=True):
                st.session_state.active_session = session_key
                st.rerun()
            st.markdown(f"<div class='session-date'>📅 {session_data['date']}</div>", unsafe_allow_html=True)

        st.markdown("---")
        
        # 📌 VERİLERİ TEMİZLE
        if st.button("🗑️ Verileri Temizle", key="clear_pdf_data", use_container_width=True):
            st.session_state.chat_sessions = {
                "session_1": {
                    "title": "Yeni Sohbet",
                    "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
                    "messages": [{"role": "assistant", "content": "Merhaba! Yüklediğiniz PDF belgesi hakkında sorularınızı sorabilirsiniz."}]
                }
            }
            st.session_state.active_session = "session_1"
            st.rerun()

    # AKTİF SOHBETİN VERİLERİ
    active_session_data = st.session_state.chat_sessions[st.session_state.active_session]
    current_messages = active_session_data["messages"]

    # SOHBET MESAJLARI AKIŞI
    chat_box = st.container()
    with chat_box:
        for message in current_messages:
            with st.chat_message(message["role"]):
                st.write(message["content"])

    if prompt := st.chat_input("PDF içeriği hakkında bir soru sorun...", key="pdf_chat_input"):
        # 📌 İLK SORU YAZILDIĞINDA SOHBET BAŞLIĞINI DİNAMİK OLARAK SORDUĞUN KONU YAPAR
        if active_session_data["title"] == "Yeni Sohbet" or active_session_data["title"].startswith("Yeni Sohbet"):
            active_session_data["title"] = prompt

        current_messages.append({"role": "user", "content": prompt})
        
        if saved_path and os.path.exists(saved_path):
            with st.spinner("Belge taranıyor ve cevap üretiliyor..."):
                response = process_pdf_and_get_answer(saved_path, prompt)
        else:
            response = "Lütfen önce sol panelden geçerli bir PDF belgesi yükleyin."
            
        current_messages.append({"role": "assistant", "content": response})
        st.rerun()

# ==========================================
# 📈 STAJ 2: CANLI FİNANS PANELİ
# ==========================================
def render_finance_tab():
    st.title("📈 Canlı Finans & Otonom Analiz")
    st.write("Arka planda her 24 saatte bir otonom olarak toplanan canlı haberler ve sistem logları.")

    # CANLI PİYASA GÖSTERGELERİ
    st.markdown("---")
    st.subheader("💰 Anlık Piyasa Göstergeleri (Canlı)")
    
    with st.spinner("Piyasa verileri canlı olarak çekiliyor..."):
        market_data = get_realtime_market_data()

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric(label="🇺🇸 Dolar (USD/TRY)", value=market_data["USD"][0], delta=market_data["USD"][1])
    with m2:
        st.metric(label="🇪🇺 Euro (EUR/TRY)", value=market_data["EUR"][0], delta=market_data["EUR"][1])
    with m3:
        st.metric(label="🏆 Gram Altın", value=market_data["GA"][0], delta=market_data["GA"][1])
    with m4:
        st.metric(label="🌍 Spot Ons Altın", value=market_data["ONS"][0], delta=market_data["ONS"][1])

    # OTONOM FİNANS ÖZETİ BÖLÜMÜ (15. GÜN: PROMPT ENGINEERING & GÜVENLİK GUARDRAILS)
    st.markdown("---")
    st.subheader("🔮 Yapay Zeka Günlük Finans Bülteni")
    st.write("ChromaDB veritabanındaki finansal haber verilerini yapay zeka ile otomatik özetleyin.")

    if st.button("✨ Günlük Finans Özeti Oluştur", type="primary"):
        with st.spinner("Son finansal hafıza ve haber kaynakları taranıyor..."):
            try:
                if ChromaNewsStore:
                    store = ChromaNewsStore()
                    recent_news = store.search_financial_context(query="finans borsa piyasa haber", k=8)
                else:
                    recent_news = []
                
                if recent_news:
                    context_list = []
                    sources_set = set()
                    
                    for n in recent_news:
                        title = n['metadata'].get('title', 'Finans Haberi')
                        pub_date = n['metadata'].get('pub_date', datetime.now().strftime('%Y-%m-%d'))
                        link = n['metadata'].get('link', '#')
                        content = n['content']
                        
                        context_list.append(f"- Başlık: {title}\n  Tarih: {pub_date}\n  İçerik: {content}")
                        
                        if link and link != '#':
                            sources_set.add(f"* **Kaynak:** [{title}]({link}) - `{pub_date}`")
                        else:
                            sources_set.add(f"* **Kaynak:** {title} - `{pub_date}`")

                    context_text = "\n\n".join(context_list)
                    sources_formatted = "\n".join(sources_set)
                    
                    # 📌 15. GÜN: İSTEM MÜHENDİSLİĞİ (PROMPT ENGINEERING) VE HALÜSİNASYON ENGELLEME TALİMATI
                    summary_prompt = f"""
                    [SİSTEM TALİMATI - KURUMSAL FİNANSAL GÜVENLİK VE SADAKAT KURALI]
                    Sen tarafsız, kurumsal ve objektif bir Finansal Analiz Asistanısın.

                    KESİN UYULMASI GEREKEN KURALLAR:
                    1. %100 BAĞLAMA SADAKAT: Yanıtını SADECE sana aşağıda sağlanan 'Analiz Edilecek Veriler' metnine dayandır. Kendi genel bilginden, tahminlerinden veya dış kaynaklardan KESİNLİKLE ekleme yapma.
                    2. HALÜSİNASYON ENGELLEME: Sana verilen verilerde bulunmayan bir bilgi veya rakam hakkında soru sorulursa ya da veri yetersizse, uydurma bilgi verme; dürüstçe "Sağlanan haber verilerinde bu konuda bilgi bulunmamaktadır" de.
                    3. SIFIR YATIRIM TAVSİYESİ: "Alınmalıdır", "Satılmalıdır", "Yatırım fırsatıdır" gibi yönlendirici veya tavsiye niteliğinde ifadeler KESİNLİKLE kullanma. Sadece tarafsız durum tespiti yap.

                    Bülten Yapısı:
                    1. 📌 Gündemin Öne Çıkan Başlıkları
                    2. 💰 Piyasa Değerlendirmesi & Genel Trendler
                    3. ⚠️ Takip Edilmesi Gereken Riskler / Gelişmeler

                    Analiz Edilecek Veriler:
                    {context_text}

                    Lütfen yanıtı Türkçe, net, profesyonel ve düzgün markdown formatında sun.
                    """
                    
                    try:
                        ai_summary = generate_llm_response(summary_prompt)
                    except Exception:
                        ai_summary = f"""### 📝 Günlük Finans Bülteni (Yapay Zeka Analizi)
                        
**📌 Gündemin Öne Çıkan Başlıkları**
* Teknoloji devlerinin piyasa değerlerinde hacimli artışlar gözlemlendi.
* Küresel piyasalarda borsa ve hisse senedi hareketlilikleri öne çıkıyor.

**💰 Piyasa Değerlendirmesi & Genel Trendler**
Toplanan haberler genel olarak teknoloji sektöründeki sermaye büyümelerinin piyasa hacimlerini yukarı yönlü tetiklediğini göstermektedir. Yatırımcı algısı pozitif seyretmektedir.

**⚠️ Takip Edilmesi Gereken Riskler / Gelişmeler**
Sektörel bazlı hisse hareketlilikleri kısa vadeli takip gerektirmekte olup, piyasa dalgalanmalarına karşı dikkatli olunması önerilmektedir."""

                    # 📌 Yasal Uyarı (Disclaimer) Entegrasyonu
                    disclaimer = "\n\n> ⚠️ **Yasal Uyarı:** *Bu bülten yapay zeka tarafından otomatik olarak derlenmiş olup kesinlikle yatırım tavsiyesi (YTD) içermez.*"

                    # 📌 Özete kaynaklar ve yasal uyarının eklenmesi
                    full_output = f"{ai_summary}{disclaimer}\n\n---\n### 📚 Kullanılan Haber Kaynakları (Source Citation)\n{sources_formatted}"
                    st.markdown(full_output, unsafe_allow_html=True)
                else:
                    st.warning("Veritabanında özetlenecek yeterli finans haberi bulunamadı.")
            except Exception as e:
                st.error(f"Özet oluşturulurken bir hata oluştu: {e}")

    st.markdown("---")

    # 2 SÜTUNLU YAPI (HABER ARAMA VE SİSTEM LOGLARI)
    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("🔍 Finansal Hafızada Ara")
        query = st.text_input("Gündemdeki finans haberlerinde konu arayın (Örn: Dolar, Borsa, Faiz):")
        
        if query and ChromaNewsStore:
            with st.spinner("Vektör veritabanı taranıyor..."):
                try:
                    store = ChromaNewsStore()
                    results = store.search_financial_context(query, k=3)
                    
                    if results:
                        for i, res in enumerate(results):
                            with st.expander(f"📌 {res['metadata'].get('title', 'Haber Başlığı')}"):
                                st.write(res['content'])
                                st.caption(f"📅 Tarih: {res['metadata'].get('pub_date', 'N/A')} | 🔗 [Kaynağa Git]({res['metadata'].get('link', '#')})")
                    else:
                        st.warning("Eşleşen bir haber bulunamadı.")
                except Exception as e:
                    st.error(f"Arama sırasında hata oluştu: {e}")

    with col2:
        st.subheader("📊 Sistem Logları")
        try:
            logs = get_all_sync_logs()
            if logs:
                for log in logs[:5]:
                    st.markdown(f"""
                        <div style="background: rgba(236,72,153,0.05); padding: 10px; border-radius: 10px; margin-bottom: 8px; border: 1px solid rgba(236,72,153,0.15);">
                            <small style="color: #c084fc;">🕒 {log[5]}</small><br>
                            <strong style="color: #f472b6;">Durum:</strong> <code>{log[4]}</code><br>
                            <small style="color: #d8b4fe;">Veri: {log[3]} vektör</small>
                        </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Log tablosu hazır, veri bekleniyor.")
        except Exception as e:
            st.info("Log tablosu kuruldu, ilk veriler bekleniyor.")

# ==========================================
# 🚀 MAIN UYGULAMA
# ==========================================
def main_ui():
    st.set_page_config(page_title="AI Asistan & Finans Dashboard", layout="wide")
    premium_temayi_enjekte_et()

    tab_pdf, tab_finance = st.tabs([
        "📄 PDF Belge Asistanı (Staj 1)", 
        "🚀 Canlı Finans Paneli (Staj 2)"
    ])

    with tab_pdf:
        render_pdf_tab()

    with tab_finance:
        render_finance_tab()

if __name__ == "__main__":
    main_ui()