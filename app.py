import os
import json
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# 1. Ortam Değişkenlerini (API Key) Güvenli Şekilde Yükle
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

# OpenAI İstemcisini Başlat
client = OpenAI(api_key=api_key) if api_key else None

# Sayfa Yapılandırması
st.set_page_config(page_title="Teşvik Asistanı", page_icon="🚀", layout="centered")

# JSON Verisini Yükle
def destekleri_yukle():
    with open("destekler.json", "r", encoding="utf-8") as file:
        return json.load(file)

destek_listesi = destekleri_yukle()

# 2. Yapay Zeka Analiz Fonksiyonu (Strict JSON Output)
def yapay_zeka_analizi_yap(secilen_sektor, sirket_yasi, filtrelenmis_destekler):
    system_prompt = """
    Sen Türkiye'deki devlet hibe ve teşvik mevzuatında uzman, kıdemli bir iş danışmanısın.
    Sana kod seviyesinde filtrelenmiş destek programları ve bir işletmenin temel bilgileri verilecek.
    
    GÖREVİN:
    1. SADECE sana verilen destek listesini baz al. Asla var olmayan bir program uydurma.
    2. Destek miktarlarını veya hibe oranlarını değiştirme/uydurma.
    3. İşletmenin sektörünü ve yaşını dikkate alarak, her bir destek için Neden Uygun olduğunu açıklayan 2 cümlelik profesyonel bir danışman notu yaz.
    4. %50 ile %99 arasında gerçekçi bir uygunluk skoru belirle.
    
    ÇIKTI FORMATI:
    Sadece geçerli bir JSON objesi döndür:
    {
      "analizler": [
        {
          "program_id": "programın_json_id_degeri",
          "uygunluk_skoru": 90,
          "neden_uygun": "Gerekçe cümlesi."
        }
      ]
    }
    """

    user_prompt = f"""
    İşletme Sektörü: {secilen_sektor}
    İşletme Yaşı: {sirket_yasi}
    
    Uygun Bulunan Destekler:
    {json.dumps(filtrelenmis_destekler, ensure_ascii=False)}
    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.0,  # Sıfır yaratıcılık = Sıfır halüsinasyon
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        st.error(f"Yapay zeka analizi sırasında bir hata oluştu: {e}")
        return None

# ARAYÜZ MİMARİSİ
st.title("🚀 Teşvik & Destek Eşleştirme Asistanı")
st.write("Şirket bilgilerinizi girin; algoritma ve yapay zeka ortaklığıyla size en uygun hibe programlarını çıkaralım.")
st.divider()

st.subheader("📋 İşletme Bilgileri")

sektor_haritasi = {
    "İmalat / Üretim": "SEC_IMALAT",
    "Yazılım / Bilişim": "SEC_BILISIM",
    "Telekomünikasyon": "SEC_TELEKOM",
    "Biyoteknoloji": "SEC_BIYOTEK",
    "Enerji": "SEC_ENERJI",
    "Perakende / Ticaret": "SEC_PERAKENDE",
    "Tekstil": "SEC_TEKSTIL",
}

secilen_sektor_adi = st.selectbox("Hangi sektörde faaliyet gösteriyorsunuz?", list(sektor_haritasi.keys()))
secilen_sektor_kodu = sektor_haritasi[secilen_sektor_adi]

sirket_yasi = st.number_input("İşletmeniz kaç yaşında? (Yeni kurulduysa 0 girin)", min_value=0, max_value=50, value=1)

if st.button("🔎 Yapay Zeka İle Analiz Et", type="primary"):
    
    # HARD-FILTERING (Kesin Kod Filtresi)
    bugun = datetime.now().strftime("%Y-%m-%d")
    uygun_destekler = []

    for destek in destek_listesi:
        if destek["son_basvuru_tarihi"] < bugun:
            continue
        if secilen_sektor_kodu not in destek["hedef_sektorler"]:
            continue
        if not (destek["min_sirket_yasi"] <= sirket_yasi <= destek["max_sirket_yasi"]):
            continue
        uygun_destekler.append(destek)

    st.divider()
    
    if len(uygun_destekler) == 0:
        st.warning("Girdiğiniz kriterlere uygun aktif bir destek programı bulunamadı.")
    else:
        st.subheader(f"✅ Bulunan Uygun Destekler ve AI Danışman Analizi ({len(uygun_destekler)} Adet)")
        
        # Yapay Zeka Çağrısı
        ai_sonuclari = None
        if client and api_key and api_key != "sk-proj-buraya_kendi_api_anahtarini_yaz":
            with st.spinner("Yapay zeka mevzuatı inceliyor ve şirketinize özel analiz raporu hazırlıyor..."):
                ai_sonuclari = yapay_zeka_analizi_yap(secilen_sektor_adi, sirket_yasi, uygun_destekler)

        # Sonuçları Ekrana Basma
        for d in uygun_destekler:
            ai_yorum = d["sartlar_summary"]
            skor_text = "%85"
            
            if ai_sonuclari and "analizler" in ai_sonuclari:
                for item in ai_sonuclari["analizler"]:
                    if item.get("program_id") == d["program_id"]:
                        ai_yorum = item.get("neden_uygun", d["sartlar_summary"])
                        skor_text = f"%{item.get('uygunluk_skoru', 85)}"
                        break

            with st.expander(f"📌 {d['kurum']} - {d['program_adi']}", expanded=True):
                col1, col2, col3 = st.columns(3)
                col1.metric("Destek Üst Limiti", d["destek_ust_limiti"])
                col2.metric("Hibe Oranı", d["hibe_orani"])
                col3.metric("AI Uygunluk Skoru", skor_text)
                
                st.markdown(f"🤖 **Yapay Zeka Danışman Notu:** {ai_yorum}")
                st.caption(f"🗓️ Son Başvuru Tarihi: {d['son_basvuru_tarihi']} | 🔄 Veri Güncelliği: {d['son_guncelleme_tarihi']}")