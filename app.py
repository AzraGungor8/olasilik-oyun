"""Olasılık Kasabası: tahmin ederek olasılık öğreten bir harita oyunu.

Çalıştırmak için:
    pip install -r requirements.txt
    streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Olasılık Kasabası", page_icon="🗺️", layout="wide", initial_sidebar_state="collapsed")

from oyun import arayuz as a  # noqa: E402
from oyun import cizimler as c  # noqa: E402
from oyun import durum as d  # noqa: E402
from oyun import hesaplama as h  # noqa: E402
from oyun import ekranlar as e  # noqa: E402
from oyun import ses  # noqa: E402
from oyun.harita import EK_DURAKLAR, MEKANLAR  # noqa: E402
from oyun.mekanlar import EKRANLAR  # noqa: E402


def acilis():
    st.markdown(a.CSS_ACILIS, unsafe_allow_html=True)
    a.yaz(f'<div class="kahramanlar"><img src="{a.G}kadin.webp" alt=""><img src="{a.G}erkek.webp" alt=""></div>')
    with st.container(key="acilis"):
        a.yaz(f'<div class="giris">{c.amblem_svg(58)}<h1>Olasılık Kasabası</h1><p>Yedi durak, yedi soru. Önce sezgine güven, sonra binlerce denemenin ne dediğine bak.</p></div>')
        st.button("Yolculuğa başla", type="primary", on_click=d.git, args=("karakter",), width=260)


def _karakter_sec(tip):
    st.session_state.karakter = tip


def _yola_cik():
    ss = st.session_state
    try:
        if not ss.karakter:
            raise h.GirdiHatasi("Önce bir karakter seç.")
        ss.isim = h.isim_dogrula(ss.isim_girdi)
    except h.GirdiHatasi as hata:
        ss.isim_uyari = str(hata)
    else:
        ss.isim_uyari = None
        d.git("harita")


def karakter():
    ss = st.session_state
    st.markdown(a.CSS_KARAKTER, unsafe_allow_html=True)
    with st.container(key="secim_baslik"):
        st.markdown("# Yola kim çıkıyor?")
        st.markdown("Karakterini seç ve ona bir isim ver.")
    kisiler = {"kadin": ("Haritacı", "Önce bütün yolu görmek ister. Çantasında haritadan çok soru taşır."),
               "erkek": ("Gözlemci", "Her denemeyi deftere yazar. Fikrini ancak sayılar değiştirir.")}
    with st.container(key="kisiler"):
        for sutun, (tip, (ad, tanim)) in zip(st.columns(2, gap="medium"), kisiler.items()):
            secili = ss.karakter == tip
            with sutun, st.container(key=f"kagit_k_{tip}{'_secili' if secili else ''}"):
                a.yaz(f'<div class="kisi"><div class="cerceve"><img src="{a.G}{tip}.webp" alt="{ad}"></div><h3>{ad}</h3><p>{tanim}</p></div>')
                st.button("Seçildi" if secili else f"{ad} olarak oyna", key=f"sec_{tip}", on_click=_karakter_sec, args=(tip,), type="primary" if secili else "secondary", width="stretch")
    with st.container(key="kagit_isim"):
        with st.form("isim_form"):
            sol, sag = st.columns([3, 2], vertical_alignment="bottom")
            sol.text_input("Karakterinin adı", value=ss.isim, key="isim_girdi", placeholder="En fazla 20 karakter")
            sag.form_submit_button("Kasabaya gir", type="primary", on_click=_yola_cik, width="stretch")
        if ss.get("isim_uyari"):
            st.warning(ss.isim_uyari)


def harita():
    st.html("<style>[data-testid='stMainBlockContainer']{max-width:1400px}</style>")
    secilen = a.harita()
    if not secilen:
        return
    if secilen.startswith("kilit:"):
        sira = d.SIRA.index(secilen[6:])
        st.toast(f"{MEKANLAR[d.SIRA[sira]]['ad']} henüz kilitli. Önce {MEKANLAR[d.SIRA[sira - 1]]['ad']} için 1 yıldız kazan.", icon="🔒")
    elif secilen in EK_DURAKLAR or secilen in d.acik():
        d.git("mekan", secilen)
        st.rerun()


def notlar():
    from oyun.ozdenetim import testleri_calistir
    with st.container(key="kagit_notlar"):
        st.markdown("""# Öğretmen notları
### Hangi mekân ne öğretiyor?
| Mekân | Kazanım |
|---|---|
| Zar Kahvesi | Göreli frekans ile klasik olasılık arasındaki farkı açıklar. |
| Dilek Şelalesi | Büyük Sayılar Yasasını yorumlar, kumarbaz yanılgısını ayırt eder. |
| Nokta Kumsalı | Belirli integrali olasılık olarak yorumlar; hatanın 1/√n hızıyla azaldığını gözlemler. |
| Çan Gözlemevi | Örnek ortalamasının normale yaklaştığını ve sapmasının σ/√n olduğunu hesaplar. |
| Kutu Atölyesi | Bayes teoremiyle olasılığı adım adım günceller. |
| Monty Hall Kampı | Koşullu olasılıkta sezginin neden yanıldığını açıklar. |
| Ustalar Kütüphanesi | Temel olasılık kurallarını sınav tipi sorularda uygular. |

### Sınıfta kullanım
- **Sınıf Düellosu:** Düello İskelesi'nde oda açın, 4 haneli kodu tahtaya yazın. Sorular herkese aynıdır, tablo canlı güncellenir.
- **Sunum modu:** Ayarlar'dan bütün mekânların kilidini açar.
- **Sezgi Puanı:** Öğrenci "Defterim" ekranında tahminlerinin zamanla nasıl geliştiğini görür.

### Tartışma soruları
1. Monte Carlo'da hatayı 10 kat azaltmak için damla sayısını kaç katına çıkarmak gerekir? Neden?
2. Üstel dağılımda n = 25 iken ortalamaların standart sapması nedir? n = 100 olursa?
3. A'da 3 kırmızı 1 mavi, B'de 1 kırmızı 3 mavi top varken art arda iki kırmızı çıkarsa A olasılığı nedir? *(Cevap: 0,9)*
4. Monty Hall'da 3 yerine 100 çadır olsaydı ve sunucu 98 boş çadır açsaydı, değiştirir miydin?

### Oyun kendini sınasın
Aşağıdaki düğme, hesaplama fonksiyonlarını sabit tohumlu ayrı bir üreteçle kontrol eder; puanını etkilemez.""")
        if st.button("Testleri çalıştır", type="primary"):
            try:
                gecen = testleri_calistir()
            except AssertionError as hata:
                st.error(f"Bir test başarısız oldu: {hata}")
            else:
                st.success(f"{len(gecen)} test grubunun hepsi geçti: " + ", ".join(gecen))


d.baslat()
st.markdown(a.CSS, unsafe_allow_html=True)
ses.calar()
ss = st.session_state
if ss.ekran == "acilis":
    acilis()
elif ss.ekran == "karakter":
    karakter()
else:
    ust = a.hud()
    {"harita": harita, "notlar": notlar, "profil": e.profil}.get(ss.ekran, (EKRANLAR | {"yaris": e.yaris, "duello": e.duello})[ss.konum])()
    a.hud_bilgi(ust)  # yeni kazanılan puan hemen görünsün
    a.bildirimler()
ses.bosalt()
