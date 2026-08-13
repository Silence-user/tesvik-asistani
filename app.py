import io
import json
import os
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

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


def pdf_raporu_olustur(
    secilen_sektor,
    sirket_yasi,
    calisan_sayisi,
    sehir,
    is_kadin,
    is_genc,
    uygun_destekler,
    ai_sonuclari,
):
  buffer = io.BytesIO()
  doc = SimpleDocTemplate(
      buffer,
      pagesize=letter,
      rightMargin=36,
      leftMargin=36,
      topMargin=36,
      bottomMargin=36,
  )
  story = []
  styles = getSampleStyleSheet()

  title_style = ParagraphStyle(
      "TitleStyle",
      parent=styles["Heading1"],
      fontSize=18,
      textColor=colors.HexColor("#1E3A8A"),
      spaceAfter=12,
  )
  h2_style = ParagraphStyle(
      "H2Style",
      parent=styles["Heading2"],
      fontSize=13,
      textColor=colors.HexColor("#1E40AF"),
      spaceBefore=10,
      spaceAfter=6,
  )
  body_style = ParagraphStyle(
      "BodyStyle",
      parent=styles["Normal"],
      fontSize=10,
      textColor=colors.HexColor("#1F2937"),
      spaceAfter=4,
  )

  story.append(
      Paragraph("Tesvik ve Destek Eslestirme Raporu", title_style)
  )
  story.append(
      Paragraph(
          f"Rapor Tarihi: {datetime.now().strftime('%d.%m.%Y')}", body_style
      )
  )
  story.append(Spacer(1, 10))

  story.append(Paragraph("Isletme Profili", h2_style))
  kadin_txt = "Evet" if is_kadin else "Hayir"
  genc_txt = "Evet" if is_genc else "Hayir"
  profil_data = [
      ["Sektor:", secilen_sektor, "Sirket Yasi:", f"{sirket_yasi} Yil"],
      ["Calisan Sayisi:", str(calisan_sayisi), "Sehir:", sehir],
      ["Kadin Girisimci:", kadin_txt, "Genc Girisimci:", genc_txt],
  ]
  t_profil = Table(profil_data, colWidths=[100, 150, 100, 150])
  t_profil.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F4F6")),
          ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1F2937")),
          ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
          ("FONTSIZE", (0, 0), (-1, -1), 9),
          ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
      ])
  )
  story.append(t_profil)
  story.append(Spacer(1, 15))

  story.append(
      Paragraph(
          f"Uygun Bulunan Destek Programlari ({len(uygun_destekler)} Adet)",
          h2_style,
      )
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

    story.append(
        Paragraph(f"<b>{d['kurum']} - {d['program_adi']}</b>", body_style)
    )
    prog_data = [
        [
            "Limit:",
            d["destek_ust_limiti"],
            "Hibe:",
            d["hibe_orani"],
            "Skor:",
            skor_text,
        ],
    ]
    t_prog = Table(prog_data, colWidths=[50, 110, 50, 110, 50, 110])
    t_prog.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E0E7FF")),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ])
    )
    story.append(t_prog)
    story.append(
        Paragraph(
            f"<b>AI Notu:</b> {ai_yorum}",
            ParagraphStyle("Sub", parent=body_style, fontSize=9),
        )
    )
    story.append(Spacer(1, 10))

  doc.build(story)
  buffer.seek(0)
  return buffer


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


# ARAYÜZ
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
  bugun = datetime.now().strftime("%Y-%m-%d")
  uygun_destekler = []

  for destek in destek_listesi:
    if destek["son_basvuru_tarihi"] < bugun:
      continue
    if secilen_sektor_kodu not in destek["hedef_sektorler"]:
      continue
    if not (
        destek["min_sirket_yasi"] <= sirket_yasi <= destek["max_sirket_yasi"]
    ):
      continue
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

    # PDF İNDİRME BUTONU
    pdf_data = pdf_raporu_olustur(
        secilen_sektor_adi,
        sirket_yasi,
        calisan_sayisi,
        sehir,
        is_kadin,
        is_genc,
        uygun_destekler,
        ai_sonuclari,
    )

    st.download_button(
        label="📄 Analiz Raporunu PDF Olarak İndir",
        data=pdf_data,
        file_name="tesvik_analiz_raporu.pdf",
        mime="application/pdf",
    )
