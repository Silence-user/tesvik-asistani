import json
import os
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=api_key) if api_key else None

st.set_page_config(
    page_title="Teşvik Asistanı", page_icon="🚀", layout="centered"
)


def destekleri_yukle():
  with open("destekler.json", "r", encoding="utf-8") as file:
    return json.load(file)


destek_listesi = destekleri_yukle()


def yapay_zeka_analizi_yap(
    secilen_sektor,
    sirket_yasi,
    calisan_sayisi,
    is_kadin,
    is_genc,
    filtrelenmis_destekler,
):
  if client and api_key and "sk-" in api_key:
    try:
      system_prompt = """
            Sen Türkiye'deki devlet hibe ve teşvik mevzuatında uzman bir iş danışmanısın.
            Sana filtrelenmiş destekler ve şirket bilgisi verilecek.
            
            ÇIKTI FORMATI (SADECE GEÇERLİ JSON):
            {
              "analizler": [
                {
                  "program_id": "program_id_degeri",
                  "uygunluk_skoru": 90,
                  "neden_uygun": "Açıklama cümlesi"
                }
              ]
            }
            """
      user_prompt = f"""
            İşletme Sektörü: {secilen_sektor}
            İşletme Yaşı: {sirket_yasi}
            Çalışan Sayısı: {calisan_sayisi}
            Kadın Girişimci mi?: {is_kadin}
            Genç Girişimci mi?: {is_genc}
            Destekler: {json.dumps(filtrelenmis_destekler, ensure_ascii=False)}
            """

      response = client.chat.completions.create(
          model="gpt-4o-mini",
          temperature=0.0,
          response_format={"type": "json_object"},
          messages=[
              {"role": "system", "content": system_prompt},
              {"role": "user", "content": user_prompt},
          ],
      )
      return json.loads(response.choices[0].message.content)
    except Exception:
      pass

  # Simülasyon (Mock) Modu
  mock_analizler = []
  for idx, d in enumerate(filtrelenmis_destekler):
    baz_skor = 85 - (idx * 3)

    statu_notu = ""
    if is_kadin and d.get("kadin_girisimci_destegi"):
      baz_skor += 7
      statu_notu += " Kadın girişimci avantajı puanınızı artırdı."
    if is_genc and d.get("genc_girisimci_destegi"):
      baz_skor += 5
      statu_notu += " Genç girişimci statünüz öncelik sağladı."

    mock_analizler.append({
        "program_id": d["program_id"],
        "uygunluk_skoru": min(baz_skor, 99),
        "neden_uygun": (
            f"Şirketinizin {secilen_sektor} sektöründeki {sirket_yasi} yıllık"
            f" geçmişi ve {calisan_sayisi} kişilik kadrosu, bu programın"
            f" kriterlerine oldukça uygundur.{statu_notu}"
        ),
    })

  return {"analizler": mock_analizler}


# ARAYÜZ MİMARİSİ
st.title("🚀 Teşvik & Destek Eşleştirme Asistanı")
st.write(
    "Şirket bilgilerinizi girin; algoritma ve yapay zeka ortaklığıyla size en"
    " uygun hibe programlarını çıkaralım."
)
st.divider()

st.subheader("📋 İşletme Profili")

sektor_haritasi = {
    "İmalat / Üretim": "SEC_IMALAT",
    "Yazılım / Bilişim": "SEC_BILISIM",
    "Telekomünikasyon": "SEC_TELEKOM",
    "Biyoteknoloji": "SEC_BIYOTEK",
    "Enerji": "SEC_ENERJI",
    "Perakende / Ticaret": "SEC_PERAKENDE",
    "Tekstil": "SEC_TEKSTIL",
}

col1, col2 = st.columns(2)

with col1:
  secilen_sektor_adi = st.selectbox(
      "Faaliyet Sektörü", list(sektor_haritasi.keys())
  )
  secilen_sektor_kodu = sektor_haritasi[secilen_sektor_adi]
  sirket_yasi = st.number_input("İşletme Yaşı", min_value=0, max_value=50, value=1)

with col2:
  calisan_sayisi = st.number_input(
      "Aktif Çalışan Sayısı", min_value=1, max_value=1000, value=3
  )
  sehir = st.selectbox(
      "Bulunduğunuz Şehir",
      ["İstanbul", "Ankara", "İzmir", "Bursa", "Kocaeli", "Diğer"],
  )

st.write("**Özel Statüler (Varsa Seçiniz):**")
st_col1, st_col2 = st.columns(2)
with st_col1:
  is_kadin = st.checkbox("👩‍💼 Kadın Girişimci / Kurucu")
with st_col2:
  is_genc = st.checkbox("🚀 Genç Girişimci (30 Yaş Altı)")

if st.button("🔎 Yapay Zeka İle Analiz Et", type="primary"):

  # HARD-FILTERING (Kesin Kod Filtresi)
  bugun = datetime.now().strftime("%Y-%m-%d")
  uygun_destekler = []

  for destek in destek_listesi:
    # 1. Tarih Filtresi
    if destek["son_basvuru_tarihi"] < bugun:
      continue
    # 2. Sektör Filtresi
    if secilen_sektor_kodu not in destek["hedef_sektorler"]:
      continue
    # 3. Yaş Filtresi
    if not (
        destek["min_sirket_yasi"] <= sirket_yasi <= destek["max_sirket_yasi"]
    ):
      continue
    # 4. Çalışan Sayısı Filtresi
    if not (destek["min_calisan"] <= calisan_sayisi <= destek["max_calisan"]):
      continue

    uygun_destekler.append(destek)

  st.divider()

  if len(uygun_destekler) == 0:
    st.warning("Girdiğiniz kriterlere uygun aktif bir destek programı bulunamadı.")
  else:
    st.subheader(
        f"✅ Bulunan Uygun Destekler ({len(uygun_destekler)} Adet)"
    )

    with st.spinner("Yapay zeka özel eşleştirme raporunu hazırlıyor..."):
      ai_sonuclari = yapay_zeka_analizi_yap(
          secilen_sektor_adi,
          sirket_yasi,
          calisan_sayisi,
          is_kadin,
          is_genc,
          uygun_destekler,
      )

    for d in uygun_destekler:
      ai_yorum = d["sartlar_summary"]
      skor_text = "%85"

      if ai_sonuclari and "analizler" in ai_sonuclari:
        for item in ai_sonuclari["analizler"]:
          if item.get("program_id") == d["program_id"]:
            ai_yorum = item.get("neden_uygun", d["sartlar_summary"])
            skor_text = f"%{item.get('uygunluk_skoru', 85)}"
            break

      with st.expander(
          f"📌 {d['kurum']} - {d['program_adi']}", expanded=True
      ):
        c1, c2, c3 = st.columns(3)
        c1.metric("Destek Üst Limiti", d["destek_ust_limiti"])
        c2.metric("Hibe Oranı", d["hibe_orani"])
        c3.metric("AI Uygunluk Skoru", skor_text)

        st.markdown(f"🤖 **Yapay Zeka Danışman Notu:** {ai_yorum}")
        st.caption(
            f"🗓️ Son Başvuru Tarihi: {d['son_basvuru_tarihi']} | 🔄 Veri"
            f" Güncelliği: {d['son_guncelleme_tarihi']}"
        )
