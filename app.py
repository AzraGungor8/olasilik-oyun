"""Olasılık ve İstatistik Oyun Laboratuvarı — Streamlit sürümü (v2, yeni tasarım).

Çalıştırmak için:
    pip install -r requirements.txt
    streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy import integrate, stats

st.set_page_config(page_title="Olasılık Oyun Laboratuvarı", page_icon="🎲", layout="wide",
                   initial_sidebar_state="expanded")

# =====================================================================
# Renk paleti (Seeing Theory'nin canlı nokta renklerinden esinlenildi)
# =====================================================================
KOYU = "#3B4472"        # başlangıç ekranı ve kenar çubuğu
KOYU_2 = "#4A5488"
PANEL = "#D6EBF7"       # bölümlerdeki açık mavi anlatım paneli
PEMBE = "#C8457A"
MERCAN = "#E0675A"
TURUNCU = "#DB8B2C"
HARDAL = "#C2B41E"
TURKUAZ = "#3A9E92"
MAVI = "#1F7FB8"
YESIL = "#00B894"
REF = "#5AB4F0"         # kesikli referans çizgileri
GRI = "#C9C9D6"
NOKTA_RENKLERI = [PEMBE, MERCAN, TURUNCU, HARDAL, TURKUAZ, MAVI]

# Grafik rol renkleri
RENK_ANA, RENK_IKINCIL, RENK_VURGU, RENK_ACIK = MAVI, TURKUAZ, YESIL, GRI
RENK_TEORI = PEMBE

# =====================================================================
# Oturum durumu (puanlar, tohum, rastgele üreteç, oyun durumları)
# =====================================================================
VARSAYILAN_TOHUM = 42


def _durum_baslat():
    ss = st.session_state
    ss.setdefault("tohum", VARSAYILAN_TOHUM)
    ss.setdefault("rng", np.random.default_rng(VARSAYILAN_TOHUM))
    ss.setdefault("kayitlar", [])          # (modül, madalya, puan)
    ss.setdefault("sonuclar", {})          # modül adı -> son oyun sonucu
    ss.setdefault("bayes", None)           # KutuOyunu nesnesi
    ss.setdefault("bayes_tahmin_bekliyor", False)
    ss.setdefault("bayes_mesaj", None)     # (tür, metin)
    ss.setdefault("bayes_rapor", None)     # son tahminin ayrıntıları
    ss.setdefault("bayes_gecmis", [])      # açıklanan P(A|gözlemler) değerleri
    ss.setdefault("bayes_karar", None)


_durum_baslat()


def tohum_ayarla(tohum):
    """Global rastgele sayı üretecini verilen tohumla yeniden başlatır."""
    st.session_state.tohum = int(tohum)
    st.session_state.rng = np.random.default_rng(int(tohum))


def rng():
    """Modüllerin kullandığı ortak rastgele sayı üretecini döndürür."""
    return st.session_state.rng


# =====================================================================
# Puanlama ve doğrulama (hesaplama katmanı — notebook ile aynı)
# =====================================================================
MADALYALAR = [("🥇 Altın", 10), ("🥈 Gümüş", 6), ("🥉 Bronz", 3)]
KACIRDIN = ("❌ Kaçırdın", 0)


def madalya_ver(hata, esikler):
    """Hatayı (küçük = iyi) üç eşikle karşılaştırıp (madalya, puan) döndürür.

    esikler: (altin, gumus, bronz) sırasıyla artan üst sınırlar.
    """
    for (ad, puan), esik in zip(MADALYALAR, esikler):
        if hata <= esik:
            return ad, puan
    return KACIRDIN


def seviye(toplam):
    """Toplam puana göre seviye adını döndürür."""
    if toplam >= 80:
        return "Usta 🏆"
    if toplam >= 30:
        return "Uzman ⭐"
    return "Çaylak 🌱"


class GirdiHatasi(ValueError):
    """Kullanıcı girdisi geçersiz olduğunda fırlatılır; mesajı Türkçedir."""


def olasilik_dogrula(x):
    """x'in [0, 1] aralığında bir sayı olduğunu kontrol eder."""
    if x is None or not np.isfinite(x) or not 0 <= x <= 1:
        raise GirdiHatasi("Olasılık 0 ile 1 arasında olmalı (örneğin 0.25).")
    return float(x)


def pozitif_dogrula(x, ad="Değer"):
    """x'in sıfırdan büyük sonlu bir sayı olduğunu kontrol eder."""
    if x is None or not np.isfinite(x) or x <= 0:
        raise GirdiHatasi(f"{ad} sıfırdan büyük olmalı.")
    return x


def puan_ekle(modul, madalya, puan):
    """Puan tablosuna bir kayıt ekler."""
    st.session_state.kayitlar.append((modul, madalya, puan))


def toplam_puan():
    return sum(p for _, _, p in st.session_state.kayitlar)


def puanlari_sifirla():
    st.session_state.kayitlar = []
    st.session_state.sonuclar = {}


# =====================================================================
# Modül 1 — Zar (hesaplama)
# =====================================================================
def zar_at(n, yuz_sayisi, uretec=None):
    """k yüzlü adil zarı n kez atar; tek tek atış sonuçlarını döndürür."""
    n = int(pozitif_dogrula(n, "Atış sayısı"))
    if yuz_sayisi < 2:
        raise GirdiHatasi("Zarın en az 2 yüzü olmalı.")
    uretec = uretec or rng()
    return uretec.integers(1, yuz_sayisi + 1, size=n)


def zar_simule(n, yuz_sayisi, uretec=None):
    """k yüzlü adil zarı n kez atar; her yüzün gelme sayısını (uzunluk k) döndürür."""
    atislar = zar_at(n, yuz_sayisi, uretec)
    return np.bincount(atislar, minlength=yuz_sayisi + 1)[1:]


# =====================================================================
# Modül 2 — Monte Carlo (hesaplama)
# =====================================================================
SEKILLER = {
    "Çeyrek daire  y = √(1 − x²),  [0, 1]": (lambda x: np.sqrt(np.clip(1 - x**2, 0, None)), 0.0, 1.0, 1.0),
    "Parabol altı  y = x²,  [0, 2]": (lambda x: x**2, 0.0, 2.0, 4.0),
    "Sinüs altı  y = sin x,  [0, π]": (np.sin, 0.0, np.pi, 1.0),
}


def monte_carlo_alan(f, a, b, n, yukseklik, uretec=None):
    """[a,b]×[0,yukseklik] kutusuna n rastgele nokta atarak f'nin altındaki alanı tahmin eder.

    Döndürür: (tahmini_alan, x, y, icerde_maskesi)
    """
    n = int(pozitif_dogrula(n, "Nokta sayısı"))
    if b <= a:
        raise GirdiHatasi("Aralığın sonu başından büyük olmalı.")
    uretec = uretec or rng()
    x = uretec.uniform(a, b, n)
    y = uretec.uniform(0, yukseklik, n)
    icerde = y <= f(x)
    return (b - a) * yukseklik * icerde.mean(), x, y, icerde


def kesin_alan(f, a, b):
    """scipy.integrate.quad ile kesin (sayısal) integral değeri."""
    return integrate.quad(f, a, b)[0]


def hata_egrisi(f, a, b, yukseklik, n_degerleri, uretec=None, tekrar=5):
    """Her n için Monte Carlo tahmininin ortalama mutlak hatasını (tekrar sayısı kadar deneme) döndürür."""
    gercek = kesin_alan(f, a, b)
    return np.array([np.mean([abs(monte_carlo_alan(f, a, b, n, yukseklik, uretec)[0] - gercek)
                              for _ in range(tekrar)]) for n in n_degerleri])


# =====================================================================
# Modül 3 — MLT (hesaplama)
# =====================================================================
DAGILIMLAR = {
    "Düzgün U(0,1)": (lambda u, s: u.uniform(0, 1, s), 0.5, 1 / np.sqrt(12)),
    "Üstel (λ=1)": (lambda u, s: u.exponential(1.0, s), 1.0, 1.0),
    "Zar (tek atış)": (lambda u, s: u.integers(1, 7, s).astype(float), 3.5, np.sqrt(35 / 12)),
}


def ornek_ortalamalari(dagilim, n, ornek_sayisi, uretec=None):
    """Seçilen dağılımdan ornek_sayisi adet n elemanlı örnek çekip ortalamalarını döndürür."""
    n = int(pozitif_dogrula(n, "Örnek boyutu"))
    ornek_sayisi = int(pozitif_dogrula(ornek_sayisi, "Örnek sayısı"))
    uretec = uretec or rng()
    cekici = DAGILIMLAR[dagilim][0]
    return cekici(uretec, (ornek_sayisi, n)).mean(axis=1)


def teorik_ortalama_std(dagilim, n):
    """MLT'ye göre örnek ortalamasının beklenen değeri ve standart sapması: (μ, σ/√n)."""
    _, mu, sigma = DAGILIMLAR[dagilim]
    return mu, sigma / np.sqrt(n)


# =====================================================================
# Modül 4 — Büyük Sayılar Yasası (hesaplama)
# =====================================================================
YARIS_N = 50000
def para_at(N, uretec=None):
    """Adil parayı N kez atar; her adımdaki kümülatif tura oranını döndürür."""
    N = int(pozitif_dogrula(N, "Atış sayısı"))
    uretec = uretec or rng()
    turalar = uretec.integers(0, 2, N)
    return np.cumsum(turalar) / np.arange(1, N + 1)


def kalici_giris(oranlar, tolerans=0.01, hedef=0.5):
    """Oranın [hedef±tolerans] bandına girip bir daha çıkmadığı ilk atış numarasını (1'den başlayan) döndürür.

    Son atışta bile bant dışındaysa None döndürür.
    """
    disarda = np.abs(oranlar - hedef) > tolerans
    if disarda[-1]:
        return None
    son_disari = np.flatnonzero(disarda)
    return 1 if son_disari.size == 0 else int(son_disari[-1]) + 2


# =====================================================================
# Modül 5 — Bayes (hesaplama)
# =====================================================================
def bayes_guncelle(onsel_A, p_renk_A, p_renk_B):
    """Bir gözlem sonrası P(A | renk) sonsal olasılığını döndürür."""
    pay = p_renk_A * onsel_A
    payda = pay + p_renk_B * (1 - onsel_A)
    if payda == 0:
        raise GirdiHatasi("Bu renk iki kutuda da yok; gözlem imkânsız.")
    return pay / payda


def bayes_adim_latex(onsel_A, p_renk_A, p_renk_B, renk):
    """Bayes hesabını adım adım gösteren LaTeX metni üretir (st.latex için)."""
    sonsal = bayes_guncelle(onsel_A, p_renk_A, p_renk_B)
    pay = p_renk_A * onsel_A
    payda = pay + p_renk_B * (1 - onsel_A)
    return (rf"P(A\mid \text{{{renk}}}) = \dfrac{{{p_renk_A:.3f}\times{onsel_A:.3f}}}"
            rf"{{{p_renk_A:.3f}\times{onsel_A:.3f} + {p_renk_B:.3f}\times{1 - onsel_A:.3f}}}"
            rf" = \dfrac{{{pay:.4f}}}{{{payda:.4f}}} = \mathbf{{{sonsal:.4f}}}")


class KutuOyunu:
    """Kutu ve top oyununun durumunu tutar (gizli kutu, önsel olasılık, gözlem geçmişi)."""

    def __init__(self, a_kirmizi, a_mavi, b_kirmizi, b_mavi, uretec=None):
        if min(a_kirmizi, a_mavi, b_kirmizi, b_mavi) < 0 or a_kirmizi + a_mavi == 0 or b_kirmizi + b_mavi == 0:
            raise GirdiHatasi("Her kutuda en az bir top olmalı ve top sayıları negatif olamaz.")
        self.p_kirmizi = {"A": a_kirmizi / (a_kirmizi + a_mavi), "B": b_kirmizi / (b_kirmizi + b_mavi)}
        self.uretec = uretec or rng()
        self.gizli = "A" if self.uretec.random() < 0.5 else "B"
        self.onsel_A = 0.5
        self.gecmis = []
        self.son_metin = None
        self.bitti = False

    def top_cek(self):
        """Gizli kutudan iadeli bir top çeker, olasılığı günceller ve rengi döndürür."""
        renk = "kırmızı" if self.uretec.random() < self.p_kirmizi[self.gizli] else "mavi"
        pa = self.p_kirmizi["A"] if renk == "kırmızı" else 1 - self.p_kirmizi["A"]
        pb = self.p_kirmizi["B"] if renk == "kırmızı" else 1 - self.p_kirmizi["B"]
        self.son_metin = bayes_adim_latex(self.onsel_A, pa, pb, renk)
        self.onsel_A = bayes_guncelle(self.onsel_A, pa, pb)
        self.gecmis.append(renk)
        return renk


def toplari_goster(gecmis):
    return " ".join("🔴" if r == "kırmızı" else "🔵" for r in gecmis) or "—"


# =====================================================================
# Stil (CSS)
# =====================================================================
ORTAK_CSS = f"""
<style>
[data-testid="stHeader"] {{ background: transparent; }}
h1, h2, h3 {{ font-weight: 700 !important; letter-spacing: .2px; }}

/* Bölüm şeridi (Seeing Theory'deki 'Chapter 1' başlığı gibi) */
.bolum-serit {{ background:{KOYU}; color:#fff; border-radius:14px; padding:22px 28px; margin-bottom:18px;
  position:relative; overflow:hidden; }}
.bolum-serit .etiket {{ font-size:.95rem; letter-spacing:2px; text-transform:uppercase; font-weight:700; color:#fff; }}
.bolum-serit .baslik {{ font-size:2.2rem; font-weight:700; margin-top:4px; color:#fff; }}
.bolum-serit .alt {{ margin-top:6px; color:#fff; font-weight:500; font-size:1.08rem; }}
.bolum-serit svg {{ position:absolute; right:-10px; top:-10px; opacity:.9; }}

/* Genel yazılar: daha koyu ve kalın */
[data-testid="stMain"] p, [data-testid="stMain"] li, [data-testid="stMain"] label,
[data-testid="stMain"] td, [data-testid="stMain"] th {{ color:#0d0d0d; font-weight:500; }}
[data-testid="stMain"] th {{ font-weight:700; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {{ color:#000; }}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p {{ font-weight:700; font-size:1rem; }}
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stMain"] [data-testid="stCaptionContainer"] p {{ color:#222; font-weight:500; }}
[data-testid="stMain"] [data-testid="stAlert"] p {{ color:#0b2440; font-weight:500; }}
[data-testid="stMain"] button p {{ color:inherit !important; font-weight:600; }}
[data-testid="stMain"] .katex {{ color:#000; }}
[data-testid="stSidebar"] [data-testid="stRadioOption"] p {{ font-weight:600; font-size:1rem; }}

/* Açık mavi anlatım paneli */
[class*="st-key-panel"] {{ background:{PANEL}; border-radius:14px; padding:26px 28px 22px 28px; }}
[class*="st-key-panel"] h2, [class*="st-key-panel"] h3 {{ color:#000; }}
[class*="st-key-panel"] p, [class*="st-key-panel"] li {{ font-size:1.08rem; line-height:1.6; color:#000; font-weight:500; }}
[class*="st-key-panel"] [data-testid="stForm"] {{ border:none; padding:0; }}
[class*="st-key-panel"] button p, [class*="st-key-kart_"] button p {{ color:inherit !important; }}
[data-testid="stAppDeployButton"] {{ display:none; }}
/* Streamlit'in varsayılan kırmızı vurgusunu palete çevir */
[data-testid="stSlider"] {{ filter:hue-rotate(212deg); }}
[data-testid="stRadioOption"] > div > div:first-child,
[data-testid="stSidebar"] [role="radiogroup"] label > div:first-child {{ filter:hue-rotate(175deg); }}

/* Düğmeler: Seeing Theory'deki beyaz 'Roll the Die' düğmeleri gibi */
.main .stButton button, .main .stFormSubmitButton button,
[data-testid="stMain"] .stButton button, [data-testid="stMain"] .stFormSubmitButton button {{
  background:#fff; color:#000; border:1.5px solid #9fb3c8; border-radius:8px; font-weight:600;
  box-shadow:0 1px 2px rgba(0,0,0,.06); transition:all .15s; }}
[data-testid="stMain"] .stButton button:hover, [data-testid="stMain"] .stFormSubmitButton button:hover {{
  border-color:{MAVI}; color:{MAVI}; transform:translateY(-1px); }}
[data-testid="stMain"] button[kind="primary"], [data-testid="stMain"] button[kind="primaryFormSubmit"] {{
  background:{KOYU}; color:#fff; border-color:{KOYU}; }}
[data-testid="stMain"] button[kind="primary"]:hover, [data-testid="stMain"] button[kind="primaryFormSubmit"]:hover {{
  background:{MAVI}; border-color:{MAVI}; color:#fff; }}

/* İstatistik kartları ve madalya rozeti */
.kartlar {{ display:flex; gap:12px; flex-wrap:wrap; margin:6px 0 12px 0; }}
.kart {{ flex:1 1 140px; background:#fff; border:1px solid #e3e8ef; border-radius:12px; padding:12px 16px; }}
.kart .k-etiket {{ font-size:.85rem; color:#222; font-weight:700; text-transform:uppercase; letter-spacing:1px; }}
.kart .k-deger {{ font-size:1.7rem; color:#000; font-weight:700; }}
.rozet {{ display:inline-flex; align-items:center; gap:10px; padding:10px 18px; border-radius:999px; color:#fff;
  font-size:1.15rem; font-weight:600; margin:4px 0 10px 0; animation:pop .35s ease-out; }}
@keyframes pop {{ 0%{{transform:scale(.6);opacity:0}} 80%{{transform:scale(1.06)}} 100%{{transform:scale(1);opacity:1}} }}
.yer-tutucu {{ border:2px dashed #cfd8e3; border-radius:14px; min-height:380px; display:flex; flex-direction:column;
  align-items:center; justify-content:center; color:#222; font-weight:500; text-align:center; padding:20px; }}
.yer-tutucu .buyuk {{ font-size:1.25rem; margin-top:12px; }}
.serit-satir {{ display:flex; gap:6px; flex-wrap:wrap; margin:4px 0 10px 0; }}

/* Bölüm kartları (PhET'teki simülasyon kartları gibi) */
[class*="st-key-kart_"] {{ background:#fff; border:1px solid #e3e8ef; border-radius:16px; padding:0 0 14px 0;
  overflow:hidden; box-shadow:0 2px 10px rgba(30,40,60,.06); transition:transform .15s, box-shadow .15s; }}
[class*="st-key-kart_"]:hover {{ transform:translateY(-3px); box-shadow:0 8px 22px rgba(30,40,60,.12); }}
.kart-gorsel {{ height:150px; display:flex; align-items:center; justify-content:center; }}
.kart-baslik {{ font-size:1.3rem; padding:10px 16px 0 16px; color:#000; font-weight:700; }}
.kart-alt {{ font-size:1rem; padding:2px 16px 8px 16px; color:#222; font-weight:500; }}
[class*="st-key-kart_"] .stButton {{ padding:0 16px; }}

/* Koyu kenar çubuğu */
[data-testid="stSidebar"] {{ background:{KOYU}; }}
[data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] summary, [data-testid="stSidebar"] small {{ color:#fff !important; font-weight:600; }}
[data-testid="stSidebar"] input {{ color:#1c2333 !important; }}
[data-testid="stSidebar"] .stButton button {{ background:transparent; color:#fff; border:1.5px solid #aab3dc;
  border-radius:8px; }}
[data-testid="stSidebar"] .stButton button:hover {{ border-color:{YESIL}; color:{YESIL}; }}
[data-testid="stSidebar"] [data-testid="stExpander"] {{ border-color:#4a4462; }}
[data-testid="stSidebar"] [data-testid="stExpander"] details {{ background:{KOYU_2}; }}
.puan-kart {{ background:{KOYU_2}; border-radius:14px; padding:16px; margin-top:4px; }}
.puan-kart .p-sayi {{ font-size:2.6rem; font-weight:700; color:#fff; line-height:1; }}
.puan-kart .p-seviye {{ font-size:1.1rem; color:#fff; font-weight:700; margin-top:4px; }}
.p-cubuk {{ height:8px; background:#2c3358; border-radius:99px; margin:10px 0 4px 0; overflow:hidden; }}
.p-cubuk div {{ height:100%; background:linear-gradient(90deg,{TURKUAZ},{HARDAL},{PEMBE}); border-radius:99px; }}
.p-not {{ font-size:.85rem; color:#fff; font-weight:600; }}
.p-liste {{ margin-top:10px; font-size:.95rem; color:#fff; font-weight:500; }}
.p-liste div {{ display:flex; justify-content:space-between; padding:3px 0; border-bottom:1px solid #6a74a8; }}
.marka {{ font-size:1.4rem; color:#fff; font-weight:700; margin-bottom:6px; }}
</style>
"""


def acilis_css():
    """Başlangıç ekranına özel stil: koyu arka plan, kenar çubuğu gizli."""
    return f"""
<style>
.stApp {{ background:{KOYU}; }}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] {{ display:none; }}
[data-testid="stMainBlockContainer"], .block-container {{ padding-top:0 !important; max-width:1200px; }}
.ust-bar {{ display:flex; justify-content:space-between; align-items:center; color:#fff; font-weight:600; padding:22px 8px 8px 8px;
  font-size:1.05rem; }}
.ust-bar .sol span {{ margin-right:26px; font-weight:600; }}
.ust-bar .sol span:first-child {{ border-bottom:2px solid #fff; padding-bottom:3px; }}
.ust-bar .orta {{ font-weight:700; }}
.sahne {{ position:relative; height:min(80vh, 760px); display:flex; align-items:center; justify-content:center; }}
.sahne svg {{ position:absolute; inset:0; width:100%; height:100%; }}
.sahne .icerik {{ position:relative; text-align:center; color:#fff; z-index:2; text-shadow:0 2px 12px rgba(20,24,50,.85); }}
.sahne h1 {{ font-size:clamp(2.2rem, 4.4vw, 3.6rem); line-height:1.1; font-weight:700 !important; color:#fff; margin:0; padding:0; }}
.sahne p {{ font-size:1.3rem; color:#fff; font-weight:600; margin:12px 0 26px 0; }}
.basla {{ display:inline-block; background:#fff; color:{KOYU} !important; text-decoration:none !important;
  font-size:1.25rem; font-weight:700; padding:13px 0; width:230px; text-shadow:none; border-radius:999px; transition:all .2s;
  box-shadow:0 6px 20px rgba(0,0,0,.25); }}
.basla:hover {{ background:{YESIL}; color:#fff !important; transform:translateY(-2px); }}
.sahne .not {{ font-size:1rem; color:#fff; font-weight:600; margin-top:22px; }}
@keyframes belir {{ from {{ opacity:0; transform:scale(.3); }} to {{ opacity:.92; transform:scale(1); }} }}
@keyframes suzul {{ 0%,100% {{ transform:translateY(0); }} 50% {{ transform:translateY(-6px); }} }}
.sahne circle {{ transform-box:fill-box; transform-origin:center; opacity:0;
  animation:belir .6s ease-out forwards; }}
.sahne g.yuzen {{ animation:suzul 7s ease-in-out infinite; }}
</style>
"""

# =====================================================================
# SVG çizimleri (başlangıç halkası, zar, para, kutular, kart görselleri)
# =====================================================================
def halka_svg():
    """Seeing Theory tarzı renkli nokta halkası (sabit tohumla, her açılışta aynı)."""
    u = np.random.default_rng(7)
    cx, cy, R = 500, 450, 330
    parcalar = []
    for i in range(420):
        t = u.uniform(0, 2 * np.pi)
        sag = (np.cos(t) + 1) / 2                      # sağ tarafta 1, solda 0
        if u.random() > 0.18 + 0.82 * sag ** 1.4:      # sol taraf seyrek
            continue
        yayilma = 12 + 85 * sag ** 2
        r = R - 15 + abs(u.normal(0, yayilma)) * (1 if u.random() < 0.8 else -0.35)
        x, y = cx + 1.5 * r * np.cos(t), cy + r * np.sin(t)
        boyut = u.uniform(3, 9) + 14 * sag * u.random()
        renk = NOKTA_RENKLERI[u.integers(len(NOKTA_RENKLERI))]
        gecikme = 0.004 * len(parcalar)
        parcalar.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{boyut:.1f}" fill="{renk}" '
                        f'style="animation-delay:{gecikme:.2f}s"/>')
    return ('<svg viewBox="-260 -20 1520 940" preserveAspectRatio="xMidYMid meet"><g class="yuzen">'
            + "".join(parcalar) + "</g></svg>")


ZAR_NOKTALARI = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)],
                 4: [(0, 0), (2, 0), (0, 2), (2, 2)], 5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
                 6: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)]}


def zar_svg(deger, boyut=46, vurgu=False):
    """Tek bir zar yüzü; 6'dan büyük değerler sayı olarak yazılır."""
    kenar = YESIL if vurgu else "#2b2b2b"
    ic = (f'<rect x="3" y="3" width="54" height="54" rx="11" fill="#fff" stroke="{kenar}" '
          f'stroke-width="{4 if vurgu else 2.5}"/>')
    if deger in ZAR_NOKTALARI:
        ic += "".join(f'<circle cx="{15 + 15 * a}" cy="{15 + 15 * b}" r="5" fill="#1c1c1c"/>'
                      for a, b in ZAR_NOKTALARI[deger])
    else:
        ic += f'<text x="30" y="39" text-anchor="middle" font-size="24" font-weight="700" fill="#1c1c1c">{deger}</text>'
    return f'<svg width="{boyut}" height="{boyut}" viewBox="0 0 60 60">{ic}</svg>'


def para_svg(tura, boyut=30):
    renk, harf = (HARDAL, "T") if tura else (MAVI, "Y")
    return (f'<svg width="{boyut}" height="{boyut}" viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="{renk}" '
            f'stroke="#fff" stroke-width="2"/><text x="20" y="26" text-anchor="middle" font-size="17" font-weight="700" '
            f'fill="#fff">{harf}</text></svg>')


def top_svg(renk, boyut=26):
    dolgu = MERCAN if renk == "kırmızı" else MAVI
    return (f'<svg width="{boyut}" height="{boyut}" viewBox="0 0 30 30"><circle cx="15" cy="15" r="13" fill="{dolgu}"/>'
            f'<circle cx="10.5" cy="10" r="3.5" fill="#fff" opacity=".45"/></svg>')


def kutu_html(ad, kirmizi, mavi, gizli=False, vurgu=None):
    """Bir kutunun içindeki topları çizer. gizli=True ise '?' kutusu çizilir."""
    cerceve = {"dogru": YESIL, "yanlis": MERCAN}.get(vurgu, "#9fb3c8")
    if gizli:
        ic = '<div style="font-size:3rem;color:#7b8496;line-height:90px">?</div>'
    else:
        ic = "".join(top_svg("kırmızı") for _ in range(kirmizi)) + "".join(top_svg("mavi") for _ in range(mavi))
    return (f'<div style="flex:1;text-align:center"><div style="border:3px solid {cerceve};border-top:none;'
            f'border-radius:0 0 18px 18px;background:#fff;min-height:96px;padding:10px;display:flex;flex-wrap:wrap;'
            f'gap:4px;justify-content:center;align-items:center">{ic}</div>'
            f'<div style="margin-top:6px;font-weight:700;color:#000">{ad}</div></div>')


KART_GORSELLERI = {
    "zar": lambda: (f'<div style="display:flex;gap:10px;transform:rotate(-8deg)">{zar_svg(5, 64)}'
                    f'{zar_svg(3, 64, True)}{zar_svg(6, 64)}</div>'),
    "mc": lambda: ('<svg width="150" height="120" viewBox="0 0 150 120">'
                   + "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="{TURKUAZ if (x-10)**2+(y-110)**2 < 100**2 else GRI}"/>'
                             for x, y in np.random.default_rng(3).uniform([10, 10], [140, 110], (120, 2)).astype(int))
                   + f'<path d="M10 10 A100 100 0 0 1 110 110" fill="none" stroke="{PEMBE}" stroke-width="3"/></svg>'),
    "mlt": lambda: ('<svg width="170" height="120" viewBox="0 0 170 120">'
                    + "".join(f'<rect x="{8 + i * 14}" y="{110 - h}" width="12" height="{h}" fill="{TURKUAZ}" rx="2"/>'
                              for i, h in enumerate([6, 14, 30, 55, 80, 92, 80, 55, 30, 14, 6]))
                    + f'<path d="M5 108 C45 108 60 10 85 10 C110 10 125 108 165 108" fill="none" stroke="{PEMBE}" '
                      'stroke-width="3"/></svg>'),
    "para": lambda: ('<div style="display:flex;flex-direction:column;align-items:center;gap:8px">'
                     '<div style="display:flex;gap:6px">' + "".join(para_svg(t, 34) for t in [1, 0, 0, 1, 1, 0]) + '</div>'
                     f'<svg width="200" height="50" viewBox="0 0 200 50"><line x1="0" y1="25" x2="200" y2="25" '
                     f'stroke="{REF}" stroke-dasharray="5 4" stroke-width="2"/><path d="M0 5 L15 40 L30 12 L50 35 L75 18 L100 30 '
                     f'L130 22 L160 27 L200 25" fill="none" stroke="{YESIL}" stroke-width="3"/></svg></div>'),
    "bayes": lambda: ('<div style="display:flex;gap:16px;width:190px">'
                      + kutu_html("A", 3, 1) + kutu_html("B", 1, 3) + "</div>"),
}


def _serit_noktalari(tohum):
    u = np.random.default_rng(tohum)
    daireler = "".join(
        f'<circle cx="{u.uniform(20, 300):.0f}" cy="{u.uniform(10, 150):.0f}" r="{u.uniform(3, 15):.1f}" '
        f'fill="{NOKTA_RENKLERI[u.integers(6)]}" opacity=".9"/>' for _ in range(34))
    return f'<svg width="320" height="160" viewBox="0 0 320 160">{daireler}</svg>'


def bolum_seridi(no, baslik, alt, gorsel_anahtari=None):
    """Bölüm sayfalarının üstündeki koyu başlık şeridi (sağda renkli noktalarla)."""
    st.markdown(
        f'<div class="bolum-serit">{_serit_noktalari(no if isinstance(no, int) else 9)}<div class="etiket">{"Bölüm " + str(no) if isinstance(no, int) else "Ek"}</div>'
        f'<div class="baslik">{baslik}</div><div class="alt">{alt}</div></div>', unsafe_allow_html=True)


def kartlar_html(ogeler):
    """[(etiket, değer), ...] listesinden beyaz istatistik kartları üretir."""
    return '<div class="kartlar">' + "".join(
        f'<div class="kart"><div class="k-etiket">{e}</div><div class="k-deger">{d}</div></div>' for e, d in ogeler) + "</div>"


def madalya_rozeti(madalya, puan):
    renk = {"🥇": "#D4A017", "🥈": "#8E9AAB", "🥉": "#B87333", "✅": YESIL}.get(madalya[:1], "#8a8f99")
    st.markdown(f'<div class="rozet" style="background:{renk}">{madalya} &nbsp;·&nbsp; +{puan} puan</div>',
                unsafe_allow_html=True)


def yer_tutucu(ikon_html, metin):
    st.markdown(f'<div class="yer-tutucu">{ikon_html}<div class="buyuk">{metin}</div></div>', unsafe_allow_html=True)


# =====================================================================
# Grafikler (Plotly, Seeing Theory'deki sade eksen stili)
# =====================================================================
def _duzen(fig, baslik=None, yukseklik=430):
    fig.update_layout(template="simple_white", height=yukseklik,
                      title=dict(text=f"<b>{baslik}</b>", font=dict(size=18, color="#000")) if baslik else None,
                      font=dict(family="Source Sans Pro, sans-serif", size=15, color="#000"),
                      margin=dict(l=50, r=20, t=70 if baslik else 40, b=40),
                      legend=dict(orientation="h", yanchor="top", y=-0.2, x=0, bgcolor="rgba(0,0,0,0)",
                                  font=dict(size=15, color="#000")),
                      hoverlabel=dict(bgcolor="#fff"))
    fig.update_xaxes(linewidth=2, linecolor="#000", ticks="outside", tickfont=dict(size=14, color="#000"))
    fig.update_yaxes(linewidth=2, linecolor="#000", ticks="outside", tickfont=dict(size=14, color="#000"))
    return fig


def zar_grafigi(frekans, hedef, tahmin, n):
    k = len(frekans)
    teorik = 1 / k
    fig = go.Figure(go.Bar(x=list(range(1, k + 1)), y=frekans, name="Gözlenen frekans",
                           marker=dict(color=[YESIL if i == hedef - 1 else MAVI for i in range(k)],
                                       line=dict(width=0)),
                           hovertemplate="Yüz %{x}<br>Frekans %{y:.4f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[0.5, k + 0.5], y=[teorik, teorik], mode="lines", name=f"Teorik 1/{k} = {teorik:.4f}",
                             line=dict(color=REF, dash="dash", width=3), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[0.5, k + 0.5], y=[tahmin, tahmin], mode="lines", name=f"Tahminin = {tahmin:.4f}",
                             line=dict(color=PEMBE, dash="dot", width=3), hoverinfo="skip"))
    fig.update_xaxes(title="Yüz", dtick=1, range=[0.5, k + 0.5])
    fig.update_yaxes(title="Göreli frekans")
    fig.update_layout(bargap=0.25)
    return _duzen(fig, f"{n:,} atışta {k} yüzlü zar (hedef yüz: {hedef})".replace(",", "."))


def mc_grafigi(sekil_adi, n, hata_grafigi=True):
    """Noktaları ve (istenirse) hata–n grafiğini çizer; (fig, tahmini_alan, kesin_alan) döndürür."""
    f, a, b, h = SEKILLER[sekil_adi]
    alan, x, y, icerde = monte_carlo_alan(f, a, b, n, h)
    gercek = kesin_alan(f, a, b)
    m = min(n, 5000)  # çizim hızı için en fazla 5000 nokta göster
    x, y, icerde = x[:m], y[:m], icerde[:m]
    baslik = f"n = {n:,} → tahmin {alan:.4f} (kesin {gercek:.4f})".replace(",", ".")
    fig = make_subplots(rows=1, cols=2 if hata_grafigi else 1, horizontal_spacing=0.12,
                        subplot_titles=[baslik, "Nokta sayısı arttıkça hata küçülür"] if hata_grafigi else [baslik])
    fig.add_trace(go.Scattergl(x=x[icerde], y=y[icerde], mode="markers", name="İçeride",
                               marker=dict(size=4, color=TURKUAZ, opacity=0.85)), 1, 1)
    fig.add_trace(go.Scattergl(x=x[~icerde], y=y[~icerde], mode="markers", name="Dışarıda",
                               marker=dict(size=4, color=GRI, opacity=0.7)), 1, 1)
    xx = np.linspace(a, b, 400)
    fig.add_trace(go.Scatter(x=xx, y=f(xx), mode="lines", name="f(x)", line=dict(color=PEMBE, width=3.5)), 1, 1)
    fig.update_xaxes(range=[a, b], row=1, col=1)
    fig.update_yaxes(range=[0, h], row=1, col=1)
    if hata_grafigi:
        ns = np.unique(np.logspace(2, 5, 13).astype(int))
        hatalar = hata_egrisi(f, a, b, h, ns)
        fig.add_trace(go.Scatter(x=ns, y=hatalar, mode="lines+markers", name="Ortalama mutlak hata (5 deneme)",
                                 line=dict(color=MAVI, width=2.5), marker=dict(size=8)), 1, 2)
        fig.add_trace(go.Scatter(x=ns, y=(b - a) * h / np.sqrt(ns) * 0.5, mode="lines", name="∝ 1/√n referansı",
                                 line=dict(color=REF, dash="dash", width=2.5)), 1, 2)
        fig.update_xaxes(type="log", title="Nokta sayısı n", row=1, col=2)
        fig.update_yaxes(type="log", title="|tahmin − kesin|", row=1, col=2)
    fig.update_annotations(font=dict(size=16, color="#000"))
    return _duzen(fig, yukseklik=470), alan, gercek


def mlt_grafigi(dagilim, n, ornek_sayisi):
    """Başlangıç dağılımı ile örnek ortalamalarının histogramını yan yana çizer."""
    ortalamalar = ornek_ortalamalari(dagilim, n, ornek_sayisi)
    tek = ornek_ortalamalari(dagilim, 1, 20000)
    mu, s = teorik_ortalama_std(dagilim, n)
    zar = dagilim.startswith("Zar")
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.1,
                        subplot_titles=[f"Başlangıç dağılımı: {dagilim}", f"n = {n} için örnek ortalamaları"])
    fig.add_trace(go.Histogram(x=tek, histnorm="probability density", name="Tek gözlem",
                               marker=dict(color=HARDAL, line=dict(color="white", width=1)),
                               xbins=dict(start=0.5, end=6.5, size=1) if zar else None, nbinsx=None if zar else 40),
                  1, 1)
    xbins2 = dict(start=1 - 0.5 / n, end=6 + 0.5 / n, size=1 / n) if zar and n <= 10 else None
    fig.add_trace(go.Histogram(x=ortalamalar, histnorm="probability density", name=f"{ornek_sayisi} örnek ortalaması",
                               marker=dict(color=TURKUAZ, line=dict(color="white", width=1)), opacity=0.9,
                               xbins=xbins2, nbinsx=None if xbins2 else 50), 1, 2)
    xx = np.linspace(ortalamalar.min(), ortalamalar.max(), 300)
    fig.add_trace(go.Scatter(x=xx, y=stats.norm.pdf(xx, mu, s), mode="lines", name=f"N({mu:.2f}, {s:.3f}²)",
                             line=dict(color=PEMBE, width=3.5)), 1, 2)
    fig.update_layout(bargap=0.04)
    fig.update_annotations(font=dict(size=16, color="#000"))
    return _duzen(fig, yukseklik=440), ortalamalar, s


def para_grafigi(oranlar, giris=None, tahmin=None):
    """Tura oranının seyrini logaritmik x ekseninde çizer."""
    N = len(oranlar)
    idx = np.unique(np.geomspace(1, N, 2500).astype(int)) - 1  # çizim için seyreltme
    fig = go.Figure()
    fig.add_hrect(y0=0.49, y1=0.51, fillcolor=REF, opacity=0.18, line_width=0,
                  annotation_text="0.5 ± 0.01 bandı", annotation_position="top left", annotation_font_color=MAVI)
    fig.add_trace(go.Scatter(x=idx + 1, y=oranlar[idx], mode="lines", name="Tura oranı",
                             line=dict(color=YESIL, width=2.5),
                             hovertemplate="Atış %{x}<br>Oran %{y:.4f}<extra></extra>"))
    fig.add_hline(y=0.5, line=dict(color=REF, dash="dash", width=2.5))
    if giris:
        fig.add_vline(x=giris, line=dict(color=TURUNCU, width=3),
                      annotation_text=f"Kalıcı giriş: {giris}", annotation_position="bottom right",
                      annotation_font_color=TURUNCU)
    if tahmin:
        fig.add_vline(x=tahmin, line=dict(color=PEMBE, dash="dot", width=2.5),
                      annotation_text=f"Tahminin: {tahmin}", annotation_position="top right",
                      annotation_font_color=PEMBE)
    fig.update_xaxes(type="log", title="Atış numarası (log ölçek)")
    fig.update_yaxes(range=[0.3, 0.7], title="Tura oranı")
    return _duzen(fig, yukseklik=450)


def bayes_grafigi(gecmis):
    fig = go.Figure(go.Scatter(x=list(range(0, len(gecmis) + 1)), y=[0.5] + gecmis, mode="lines+markers",
                               line=dict(color=MAVI, width=3), marker=dict(size=10, color=MAVI),
                               name="P(A | gözlemler)", fill="tozeroy", fillcolor="rgba(31,127,184,.08)"))
    fig.add_hline(y=0.5, line=dict(color=REF, dash="dash", width=2))
    fig.update_xaxes(title="Çekilen top sayısı", dtick=1)
    fig.update_yaxes(range=[0, 1.02], title="P(A | gözlemler)")
    return _duzen(fig, "İnancın gözlemlerle nasıl değişti?", yukseklik=340)


# =====================================================================
# Başlangıç ekranı
# =====================================================================
BOLUMLER = [
    ("zar", "🎲 1. Zar Oyunu", "Zar Oyunu", "Göreli frekans ve klasik olasılık"),
    ("mc", "🎯 2. Monte Carlo Alan", "Monte Carlo Alan Tahmini", "Rastgele noktalarla integral"),
    ("mlt", "🔔 3. Merkezi Limit Teoremi", "Merkezi Limit Teoremi", "Ortalamalar neden çan eğrisi çizer?"),
    ("para", "🪙 4. Para Atma Yarışı", "Para Atma Yarışı", "Büyük Sayılar Yasası"),
    ("bayes", "🎁 5. Kutu ve Top (Bayes)", "Kutu ve Top Oyunu", "Koşullu olasılık ve Bayes teoremi"),
]
SAYFALAR = ["📚 Bölümler"] + [b[1] for b in BOLUMLER] + ["✅ Testler ve Notlar"]


def baslangic_ekrani():
    st.markdown(acilis_css(), unsafe_allow_html=True)
    st.markdown(
        '<div class="ust-bar"><div class="sol"><span>Ana Sayfa</span><span>Bölümler</span><span>Hakkında</span></div>'
        '<div class="orta">Tahmin et · Simüle et · Öğren</div><div>Türkçe ▾</div></div>'
        f'<div class="sahne">{halka_svg()}<div class="icerik"><h1>Olasılık Oyun<br>Laboratuvarı</h1>'
        '<p>Olasılık ve istatistiğe oyunlarla, görsel bir giriş.</p>'
        '<a class="basla" href="?basla=1" target="_self">Başla</a>'
        '<div class="not">5 bölüm · Zar · Monte Carlo · Merkezi Limit Teoremi · Para Yarışı · Bayes</div>'
        '</div></div>', unsafe_allow_html=True)


def _git(sayfa_adi):
    st.session_state.sayfa = sayfa_adi


def _baslangica_don():
    st.query_params.clear()


# =====================================================================
# Sayfalar
# =====================================================================
def sayfa_bolumler():
    st.markdown(
        f'<div class="bolum-serit" style="padding:30px 32px"><div class="etiket">Olasılık Oyun Laboratuvarı</div>'
        f'<div class="baslik">Bir bölüm seç ve ilk tahminini yap</div><div class="alt">Her bölümde önce sen tahmin '
        f'edersin, sonra bilgisayar binlerce deneme yapar. Tahminin ne kadar yakınsa o kadar çok puan kazanırsın: '
        f'🥇 10 · 🥈 6 · 🥉 3</div></div>', unsafe_allow_html=True)
    sutunlar = st.columns(3, gap="medium")
    for i, (anahtar, sayfa_adi, baslik, alt) in enumerate(BOLUMLER):
        with sutunlar[i % 3]:
            with st.container(key=f"kart_{anahtar}"):
                st.markdown(f'<div class="kart-gorsel" style="background:{PANEL}">{KART_GORSELLERI[anahtar]()}</div>'
                            f'<div class="kart-baslik">{i + 1}. {baslik}</div><div class="kart-alt">{alt}</div>',
                            unsafe_allow_html=True)
                st.button("Bölüme git →", key=f"git_{anahtar}", on_click=_git, args=(sayfa_adi,), width="stretch")
    with sutunlar[2]:
        with st.container(key="kart_testler"):
            st.markdown(f'<div class="kart-gorsel" style="background:{KOYU};color:#fff;font-size:3rem">✅</div>'
                        '<div class="kart-baslik">Testler ve Notlar</div>'
                        '<div class="kart-alt">Birim testleri, kazanımlar, değerlendirme soruları</div>',
                        unsafe_allow_html=True)
            st.button("Aç →", key="git_testler", on_click=_git, args=("✅ Testler ve Notlar",), width="stretch")
    st.caption("İlham kaynakları: Seeing Theory (Brown Üniversitesi), PhET Interactive Simulations, Wolfram "
               "Demonstrations Project, Desmos. Bu kaynaklardan kod alınmamıştır; yalnızca görsel ve etkileşim fikirleri "
               "örnek alınmıştır.")


def sayfa_zar():
    bolum_seridi(1, "Zar Oyunu: Tahmin Et ve Doğrula", "Göreli frekans ve klasik olasılık", "zar")
    sol, sag = st.columns([5, 7], gap="large")
    with sol:
        with st.container(key="panel_zar"):
            st.markdown("## Olasılık ve frekans")
            st.markdown("Adil bir zarda her yüzün gelme olasılığı aynıdır. $k$ yüzlü bir zar için:")
            st.latex(r"P(\text{belirli bir yüz}) = \frac{1}{k}")
            st.markdown("Ama **deneyde** gözlediğimiz *göreli frekans* teorik değerden biraz sapar:")
            st.latex(r"\hat p = \frac{\text{o yüzün gelme sayısı}}{n}")
            st.markdown("**Oyun:** Hedef yüzün göreli frekansını tahmin et, sonra zarı at!  \n"
                        "*🥇 fark ≤ 0.01 · 🥈 ≤ 0.03 · 🥉 ≤ 0.06*")
            c1, c2 = st.columns(2)
            k = c1.selectbox("Zar yüzü", [4, 6, 8, 12], index=1)
            hedef = c2.number_input("Hedef yüz", min_value=1, max_value=k, value=min(6, k), step=1)
            with st.form("zar_form"):
                n = st.slider("Atış sayısı", 1000, 50000, 1000, step=1000)
                tahmin = st.number_input("Tahminin (göreli frekans)", value=0.0, step=0.01, format="%.4f")
                atildi = st.form_submit_button("🎲  Zarı At!", type="primary", width="stretch")

    if atildi:
        try:
            tahmin = olasilik_dogrula(tahmin)
            atislar = zar_at(n, k)
        except GirdiHatasi as e:
            with sol:
                st.warning(str(e))
        else:
            sayilar = np.bincount(atislar, minlength=k + 1)[1:]
            frekans = sayilar / sayilar.sum()
            gercek = frekans[hedef - 1]
            madalya, puan = madalya_ver(abs(tahmin - gercek), (0.01, 0.03, 0.06))
            puan_ekle("Zar", madalya, puan)
            st.session_state.sonuclar["zar"] = dict(frekans=frekans, hedef=hedef, tahmin=tahmin, n=n, ilk=atislar[:14],
                                                    gercek=gercek, teorik=1 / k, madalya=madalya, puan=puan)

    with sag:
        s = st.session_state.sonuclar.get("zar")
        if not s:
            yer_tutucu(f'<div style="display:flex;gap:10px;opacity:.55">{zar_svg(1, 60)}{zar_svg(4, 60)}'
                       f'{zar_svg(6, 60)}</div>', "Tahminini yaz ve <b>Zarı At!</b> düğmesine bas.")
            return
        st.markdown("**İlk atışlar:**")
        st.markdown('<div class="serit-satir">' + "".join(zar_svg(int(v), 42, int(v) == s["hedef"]) for v in s["ilk"])
                    + "</div>", unsafe_allow_html=True)
        st.plotly_chart(zar_grafigi(s["frekans"], s["hedef"], s["tahmin"], s["n"]), width="stretch")
        st.markdown(kartlar_html([("Gözlenen frekans", f"{s['gercek']:.4f}"), ("Teorik olasılık", f"{s['teorik']:.4f}"),
                                  ("Tahminin", f"{s['tahmin']:.4f}")]), unsafe_allow_html=True)
        madalya_rozeti(s["madalya"], s["puan"])
        st.info("💡 Göreli frekans, atış sayısı arttıkça teorik olasılığa yaklaşır. Ama her deneyde küçük rastgele "
                "sapmalar olur: bu sapmanın tipik büyüklüğü yaklaşık √(p(1−p)/n)'dir. 1/k'yı tahmin etmek bu yüzden "
                "en akıllıca stratejidir!")


def sayfa_monte_carlo():
    bolum_seridi(2, "Monte Carlo Alan Tahmini", "Rastgele noktalarla integral hesaplamak", "mc")
    oyun, kesif = st.tabs(["🎮  Oyun", "🔭  Keşif paneli"])
    with oyun:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_mc"):
                st.markdown("## Noktalarla alan")
                st.markdown("1. Eğriyi içine alan $[a,b] \\times [0,h]$ dikdörtgenine $n$ rastgele nokta at.\n"
                            "2. Eğrinin **altında kalan** noktaların oranını say.\n"
                            "3. Alanı şu formülle tahmin et:")
                st.latex(r"\text{Alan} \approx (b-a)\,h \times \frac{\text{içerideki nokta sayısı}}{n}")
                st.markdown(r"Hata yaklaşık $1/\sqrt{n}$ hızında küçülür. Kesin değer: $\int_a^b f(x)\,dx$.")
                st.markdown("**Oyun:** Şekli seç, alanı tahmin et.  \n*🥇 göreli hata ≤ %5 · 🥈 ≤ %15 · 🥉 ≤ %30*")
                with st.form("mc_form"):
                    sekil = st.selectbox("Şekil", list(SEKILLER))
                    n = st.slider("Nokta sayısı", 100, 100000, 2000, step=100)
                    tahmin = st.number_input("Alan tahminin", value=0.0, step=0.1, format="%.4f")
                    atildi = st.form_submit_button("🎯  Noktaları At!", type="primary", width="stretch")
        if atildi:
            try:
                tahmin = pozitif_dogrula(tahmin, "Alan tahmini")
            except GirdiHatasi as e:
                with sol:
                    st.warning(str(e))
            else:
                fig, alan, gercek = mc_grafigi(sekil, n)
                goreli = abs(tahmin - gercek) / gercek
                madalya, puan = madalya_ver(goreli, (0.05, 0.15, 0.30))
                puan_ekle("Monte Carlo", madalya, puan)
                st.session_state.sonuclar["mc"] = dict(fig=fig, tahmin=tahmin, gercek=gercek, alan=alan,
                                                       goreli=goreli, madalya=madalya, puan=puan,
                                                       daire="daire" in sekil)
        with sag:
            s = st.session_state.sonuclar.get("mc")
            if not s:
                yer_tutucu(f'<div style="opacity:.55">{KART_GORSELLERI["mc"]()}</div>',
                           "Alan tahminini yaz ve <b>Noktaları At!</b> düğmesine bas.")
            else:
                st.plotly_chart(s["fig"], width="stretch")
                st.markdown(kartlar_html([("Tahminin", f"{s['tahmin']:.4f}"), ("Kesin alan", f"{s['gercek']:.4f}"),
                                          ("Göreli hata", f"%{100 * s['goreli']:.1f}")]), unsafe_allow_html=True)
                madalya_rozeti(s["madalya"], s["puan"])
                ek = (" Çeyrek dairenin alanı π/4 olduğundan, bu yöntemle π'yi de tahmin edebilirsin: "
                      f"π ≈ 4 × alan = {4 * s['alan']:.4f}.") if s["daire"] else ""
                st.info("💡 Monte Carlo yöntemi integrali bir **olasılık** olarak görür: rastgele bir noktanın eğri "
                        "altına düşme olasılığı = alan / kutu alanı. Hatayı 10 kat azaltmak için 100 kat fazla nokta "
                        "gerekir." + ek)
    with kesif:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_mc_kesif"):
                st.markdown("## 2b. Keşif paneli")
                st.markdown("Kaydırıcıyla nokta sayısını değiştir: grafik **anında güncellenir**. Tahminin kesin değere "
                            "nasıl yaklaştığını izle.")
                k_sekil = st.selectbox("Şekil", list(SEKILLER), key="kesif_sekil")
                k_n = st.slider("n", 100, 100000, 500, step=100, key="kesif_n")
        with sag:
            fig, _, _ = mc_grafigi(k_sekil, k_n, hata_grafigi=False)
            st.plotly_chart(fig, width="stretch")


def sayfa_mlt():
    bolum_seridi(3, "Merkezi Limit Teoremi", "Ortalamalar neden hep çan eğrisi çizer?", "mlt")
    oyun, kesif = st.tabs(["🎮  Oyun", "🔭  Keşif paneli"])
    with oyun:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_mlt"):
                st.markdown("## Ortalamaların dağılımı")
                st.markdown(r"Ortalaması $\mu$, standart sapması $\sigma$ olan **herhangi bir** dağılımdan $n$ "
                            r"elemanlı örnekler alıp ortalamalarını hesaplayalım. $n$ büyüdükçe:")
                st.latex(r"\bar X \;\sim\; \mathcal{N}\!\left(\mu,\; \frac{\sigma^2}{n}\right)")
                st.markdown(
                    "| Dağılım | μ | σ |\n|---|---|---|\n| Düzgün U(0,1) | 0.5 | 1/√12 ≈ 0.2887 |\n"
                    "| Üstel (λ=1) | 1 | 1 |\n| Zar (n zarın ortalaması) | 3.5 | √(35/12) ≈ 1.7078 |")
                st.markdown("**Oyun:** Ortalamaların **standart sapmasını** tahmin et.  \n"
                            "*🥇 göreli hata ≤ %5 · 🥈 ≤ %15 · 🥉 ≤ %30*")
                with st.form("mlt_form"):
                    dag = st.selectbox("Dağılım", list(DAGILIMLAR), index=1)
                    n = st.slider("Örnek boyutu n", 1, 100, 25)
                    tahmin = st.number_input("Std tahminin", value=0.0, step=0.01, format="%.4f")
                    gonderildi = st.form_submit_button("🔔  Tahmini Kontrol Et", type="primary", width="stretch")
        if gonderildi:
            try:
                tahmin = pozitif_dogrula(tahmin, "Standart sapma tahmini")
            except GirdiHatasi as e:
                with sol:
                    st.warning(str(e))
            else:
                _, s_teorik = teorik_ortalama_std(dag, n)
                madalya, puan = madalya_ver(abs(tahmin - s_teorik) / s_teorik, (0.05, 0.15, 0.30))
                puan_ekle("MLT", madalya, puan)
                fig, ortalamalar, _ = mlt_grafigi(dag, n, 5000)
                st.session_state.sonuclar["mlt"] = dict(fig=fig, gozlenen=ortalamalar.std(ddof=1), teorik=s_teorik,
                                                        tahmin=tahmin, madalya=madalya, puan=puan)
        with sag:
            s = st.session_state.sonuclar.get("mlt")
            if not s:
                yer_tutucu(f'<div style="opacity:.55">{KART_GORSELLERI["mlt"]()}</div>',
                           "Tahminini yaz ve <b>Tahmini Kontrol Et</b> düğmesine bas.")
            else:
                st.plotly_chart(s["fig"], width="stretch")
                st.markdown(kartlar_html([("Tahminin", f"{s['tahmin']:.4f}"), ("Doğru cevap σ/√n", f"{s['teorik']:.4f}"),
                                          ("Simülasyonda", f"{s['gozlenen']:.4f}")]), unsafe_allow_html=True)
                madalya_rozeti(s["madalya"], s["puan"])
                st.info("💡 Ortalama almak dalgalanmayı azaltır: standart sapma √n oranında küçülür. n'yi 4 katına "
                        "çıkarmak yayılımı yarıya indirir. Üstel dağılım sağa çarpık olsa da n ≈ 30 civarında "
                        "ortalamaların histogramı neredeyse kusursuz bir çan eğrisine dönüşür.")
    with kesif:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_mlt_kesif"):
                st.markdown("## 3b. Keşif paneli")
                st.markdown("Kaydırıcıları oynat, grafik anında güncellenir. **Deneyin:** Üstel dağılımı seç ve "
                            "$n$'yi 1'den 50'ye yavaşça artır.")
                k_dag = st.selectbox("Dağılım", list(DAGILIMLAR), index=1, key="k_dag")
                k_n = st.slider("n", 1, 100, 1, key="k_n")
                k_m = st.slider("Örnek sayısı", 100, 10000, 2000, step=100, key="k_m")
        with sag:
            fig, ortalamalar, s_teorik = mlt_grafigi(k_dag, k_n, k_m)
            st.plotly_chart(fig, width="stretch")
            st.markdown(kartlar_html([("Gözlenen std", f"{ortalamalar.std(ddof=1):.4f}"),
                                      ("Teorik σ/√n", f"{s_teorik:.4f}")]), unsafe_allow_html=True)


def sayfa_para():
    bolum_seridi(4, "Büyük Sayılar Yasası: Para Atma Yarışı", "Oran 0.5'e ne zaman yerleşir?", "para")
    oyun, kesif = st.tabs(["🎮  Oyun", "🔭  Keşif paneli"])
    with oyun:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_para"):
                st.markdown("## Uzun vadede ne olur?")
                st.markdown(r"Adil bir parayı $N$ kez atalım. $i$. atıştan sonraki tura oranı "
                            r"$\hat p_i = \dfrac{\text{tura sayısı}}{i}$ olsun. Büyük Sayılar Yasası:")
                st.latex(r"\hat p_i \xrightarrow[i \to \infty]{} 0.5")
                st.markdown("Peki oran **0.5 ± 0.01** bandına hangi atıştan sonra *kalıcı olarak* girer?")
                st.markdown(f"**Oyun:** Bu atış numarasını tahmin et, sonra {YARIS_N:,} atışlık yarışı başlat!  \n"
                            .replace(",", ".") + "*🥇 gerçeğin 1.5 katı içinde · 🥈 3 katı · 🥉 6 katı*")
                with st.form("para_form"):
                    tahmin = st.number_input("Atış no tahmini", min_value=0, max_value=10**7, value=0, step=100)
                    basla = st.form_submit_button("🏁  Yarışı Başlat!", type="primary", width="stretch")
        if basla:
            try:
                tahmin = int(pozitif_dogrula(tahmin, "Atış numarası tahmini"))
                if tahmin > YARIS_N:
                    raise GirdiHatasi(f"Tahmin en fazla {YARIS_N} olabilir.")
            except GirdiHatasi as e:
                with sol:
                    st.warning(str(e))
            else:
                oranlar = para_at(YARIS_N)
                giris = kalici_giris(oranlar)
                turalar = np.rint(np.diff(np.concatenate([[0], oranlar[:24] * np.arange(1, 25)]))).astype(int)
                sonuc = dict(fig=para_grafigi(oranlar, giris, tahmin), giris=giris, tahmin=tahmin, ilk=turalar)
                if giris is not None:
                    kat = max(tahmin, giris) / min(tahmin, giris)
                    madalya, puan = madalya_ver(kat, (1.5, 3, 6))
                    puan_ekle("Para Yarışı", madalya, puan)
                    sonuc.update(kat=kat, madalya=madalya, puan=puan)
                st.session_state.sonuclar["para"] = sonuc
        with sag:
            s = st.session_state.sonuclar.get("para")
            if not s:
                yer_tutucu(f'<div style="opacity:.6">{KART_GORSELLERI["para"]()}</div>',
                           "Tahminini yaz ve <b>Yarışı Başlat!</b> düğmesine bas.")
            else:
                st.markdown("**İlk atışlar** (T = tura, Y = yazı):")
                st.markdown('<div class="serit-satir">' + "".join(para_svg(t) for t in s["ilk"]) + "</div>",
                            unsafe_allow_html=True)
                st.plotly_chart(s["fig"], width="stretch")
                if s["giris"] is None:
                    st.warning(f"Bu yarışta oran {YARIS_N} atışta bile bandın dışında kaldı! Puan yok, tekrar dene.")
                else:
                    st.markdown(kartlar_html([("Kalıcı giriş", f"{s['giris']}. atış"), ("Tahminin", s["tahmin"]),
                                              ("Oran", f"{s['kat']:.2f} kat")]), unsafe_allow_html=True)
                    madalya_rozeti(s["madalya"], s["puan"])
                st.info("💡 Büyük Sayılar Yasası ortalamanın *sonunda* 0.5'e yaklaşacağını garanti eder, ama ne zaman "
                        "yaklaşacağı rastgeledir. Kabaca: ±0.01 hassasiyet için n ≈ 2500 gerekir; kalıcı giriş "
                        "genellikle bundan birkaç kat geç olur. Geçmişteki turalar gelecekteki atışları etkilemez "
                        "(**kumarbaz yanılgısı**): oran, fazlalık 'telafi edildiği' için değil, yeni atışlar içinde "
                        "eridiği için 0.5'e yaklaşır.")
    with kesif:
        sol, sag = st.columns([5, 7], gap="large")
        with sol:
            with st.container(key="panel_para_kesif"):
                st.markdown("## 4b. Keşif paneli")
                st.markdown("Atış sayısını değiştirdikçe yeni bir yarış çizilir. Her yarışın farklı yoldan 0.5'e "
                            "ulaştığına dikkat et.")
                N = st.slider("N", 100, 50000, 2000, step=100, key="pk_N")
        with sag:
            oranlar = para_at(N)
            st.plotly_chart(para_grafigi(oranlar, kalici_giris(oranlar)), width="stretch")


# ---------- Modül 5: düğme geri çağrıları (durum st.session_state'te) ----------
def _bayes_yeni_tur():
    ss = st.session_state
    try:
        ss.bayes = KutuOyunu(ss.b_ak, ss.b_am, ss.b_bk, ss.b_bm)
    except GirdiHatasi as e:
        ss.bayes = None
        ss.bayes_mesaj = ("uyari", str(e))
        return
    ss.bayes_tahmin_bekliyor = False
    ss.bayes_rapor = None
    ss.bayes_gecmis = []
    ss.bayes_karar = None
    ss.b_tahmin = 0.5
    d = ss.bayes
    ss.bayes_mesaj = ("bilgi", f"Yeni tur başladı! Bir kutu gizlice seçildi. P(🔴 | A) = {d.p_kirmizi['A']:.2f}, "
                               f"P(🔴 | B) = {d.p_kirmizi['B']:.2f}. **Top Çek**'e bas.")


def _bayes_top_cek():
    ss = st.session_state
    d = ss.bayes
    if d is None or d.bitti:
        ss.bayes_mesaj = ("uyari", "Önce **Yeni Tur** butonuna bas.")
        return
    if ss.bayes_tahmin_bekliyor:
        ss.bayes_mesaj = ("uyari", "Önce bu çekiş için tahminini gönder.")
        return
    renk = d.top_cek()
    ss.bayes_tahmin_bekliyor = True
    ss.bayes_rapor = None
    ss.bayes_mesaj = ("bilgi", f"Çekilen top: **{'🔴 kırmızı' if renk == 'kırmızı' else '🔵 mavi'}**. Şimdi "
                               "kaydırıcıyla P(A | gözlemler) tahminini ayarla ve gönder.")


def _bayes_gonder():
    ss = st.session_state
    d = ss.bayes
    if d is None or not ss.bayes_tahmin_bekliyor:
        ss.bayes_mesaj = ("uyari", "Tahmin göndermek için önce bir top çek.")
        return
    ss.bayes_tahmin_bekliyor = False
    madalya, puan = madalya_ver(abs(ss.b_tahmin - d.onsel_A), (0.03, 0.08, 0.15))
    puan_ekle("Bayes", madalya, puan)
    ss.bayes_gecmis.append(d.onsel_A)
    ss.bayes_rapor = dict(latex=d.son_metin, tahmin=ss.b_tahmin, dogru=d.onsel_A, madalya=madalya, puan=puan)
    ss.bayes_mesaj = None


def _bayes_karar(secim):
    ss = st.session_state
    d = ss.bayes
    if d is None or d.bitti:
        ss.bayes_mesaj = ("uyari", "Önce **Yeni Tur** butonuna bas.")
        return
    if not d.gecmis:
        ss.bayes_mesaj = ("uyari", "Karar vermeden önce en az bir top çek.")
        return
    if ss.bayes_tahmin_bekliyor:  # açıklanmamış son çekişi de grafiğe ekle
        ss.bayes_gecmis.append(d.onsel_A)
        ss.bayes_tahmin_bekliyor = False
    d.bitti = True
    dogru = secim == d.gizli
    if dogru:
        puan_ekle("Bayes kararı", "✅ Doğru kutu", 5)
    ss.bayes_karar = dict(secim=secim, gizli=d.gizli, dogru=dogru, son=d.onsel_A)
    ss.bayes_mesaj = None


def sayfa_bayes():
    ss = st.session_state
    bolum_seridi(5, "Koşullu Olasılık ve Bayes: Kutu ve Top Oyunu", "Kanıt geldikçe inancını güncelle", "bayes")
    sol, sag = st.columns([5, 7], gap="large")
    with sol:
        with st.container(key="panel_bayes"):
            st.markdown("## Gizli kutu hangisi?")
            st.markdown("Bilgisayar iki kutudan birini gizlice seçer (her biri 1/2). Sen o kutudan **iadeli** top "
                        "çekersin. Her gözlemden sonra kutunun A olma olasılığını tahmin et.")
            st.latex(r"P(A \mid \text{renk}) = \frac{P(\text{renk} \mid A)\,P(A)}{P(\text{renk})}")
            st.markdown("Payda, rengin iki kutudan gelme yollarının toplamıdır:  \n"
                        "P(renk) = P(renk | A)·P(A) + P(renk | B)·P(B)")
            st.markdown("Bulduğun **sonsal** olasılık, bir sonraki çekiş için **önsel** olur.  \n"
                        "*Tahmin: 🥇 fark ≤ 0.03 · 🥈 ≤ 0.08 · 🥉 ≤ 0.15 · Doğru kutu kararı: +5*")
            c1, c2, c3, c4 = st.columns(4)
            c1.number_input("A 🔴", 0, 20, 3, key="b_ak")
            c2.number_input("A 🔵", 0, 20, 1, key="b_am")
            c3.number_input("B 🔴", 0, 20, 1, key="b_bk")
            c4.number_input("B 🔵", 0, 20, 3, key="b_bm")
            c1, c2 = st.columns(2)
            c1.button("🔄  Yeni Tur", on_click=_bayes_yeni_tur, width="stretch")
            c2.button("✋  Top Çek", on_click=_bayes_top_cek, type="primary", width="stretch")
            ss.setdefault("b_tahmin", 0.5)
            st.slider("P(A | gözlemler) tahminin", 0.0, 1.0, step=0.01, key="b_tahmin")
            st.button("✔️  Tahminimi Gönder", on_click=_bayes_gonder, width="stretch")
            c1, c2 = st.columns(2)
            c1.button("Kutu A!", on_click=_bayes_karar, args=("A",), width="stretch")
            c2.button("Kutu B!", on_click=_bayes_karar, args=("B",), width="stretch")

    with sag:
        d = ss.bayes
        karar = ss.bayes_karar
        vurgu_a = vurgu_b = None
        if karar:
            hedef = "dogru" if karar["dogru"] else "yanlis"
            vurgu_a, vurgu_b = (hedef, None) if karar["secim"] == "A" else (None, hedef)
        kutular = [kutu_html("Kutu A", ss.b_ak, ss.b_am, vurgu=vurgu_a)]
        if d is not None and not karar:
            kutular.append(kutu_html("Gizli kutu", 0, 0, gizli=True))
        kutular.append(kutu_html("Kutu B", ss.b_bk, ss.b_bm, vurgu=vurgu_b))
        st.markdown('<div style="display:flex;gap:18px;margin:4px 0 14px 0">' + "".join(kutular) + "</div>",
                    unsafe_allow_html=True)
        if d is not None and d.gecmis:
            st.markdown("**Çekilen toplar:**")
            st.markdown('<div class="serit-satir">' + "".join(top_svg(r, 34) for r in d.gecmis) + "</div>",
                        unsafe_allow_html=True)
        if ss.bayes_mesaj:
            tur, metin = ss.bayes_mesaj
            (st.warning if tur == "uyari" else st.info)(metin)
        if d is None and not ss.bayes_mesaj:
            st.info("**Yeni Tur** düğmesine basarak oyunu başlat.")
        if ss.bayes_rapor:
            r = ss.bayes_rapor
            st.markdown("**Adım adım Bayes:**")
            st.latex(r["latex"])
            st.markdown(kartlar_html([("Tahminin", f"{r['tahmin']:.2f}"), ("Doğru değer", f"{r['dogru']:.4f}")]),
                        unsafe_allow_html=True)
            madalya_rozeti(r["madalya"], r["puan"])
            st.caption(f"Yeni önsel olasılık artık {r['dogru']:.4f}. Tekrar çekebilir ya da kutuyu tahmin edebilirsin.")
        if karar:
            (st.success if karar["dogru"] else st.error)(
                f"Gizli kutu: **Kutu {karar['gizli']}**. Senin kararın: Kutu {karar['secim']} → "
                f"{'✅ Doğru! +5 bonus' if karar['dogru'] else '❌ Yanlış'} · Son P(A | gözlemler) = {karar['son']:.4f}")
            st.info("💡 Bayes teoremi kanıtla inancın nasıl güncelleneceğini söyler. Aynı renkte toplar geldikçe "
                    "olasılık hızla 0'a ya da 1'e kayar. Ama doğru sonsal olasılık 0.9 iken bile 10 turdan 1'inde "
                    "yanılırsın; bu, kötü bir karar değil *belirsizliğin* doğasıdır.")
        if ss.bayes_gecmis:
            st.plotly_chart(bayes_grafigi(ss.bayes_gecmis), width="stretch")


# ---------- Testler ----------
def testleri_calistir():
    """Hesaplama fonksiyonlarını kendi sabit tohumlu üreteciyle sınar; geçen grupların listesini döndürür."""
    t = np.random.default_rng(2024)
    sonuc = []

    assert madalya_ver(0.005, (0.01, 0.03, 0.06)) == ("🥇 Altın", 10)
    assert madalya_ver(0.05, (0.01, 0.03, 0.06)) == ("🥉 Bronz", 3)
    assert madalya_ver(0.5, (0.01, 0.03, 0.06)) == KACIRDIN
    assert seviye(0) == "Çaylak 🌱" and seviye(30) == "Uzman ⭐" and seviye(80) == "Usta 🏆"
    for kotu in (-0.1, 1.5, float("nan")):
        try:
            olasilik_dogrula(kotu)
            raise AssertionError("Geçersiz olasılık kabul edildi")
        except GirdiHatasi:
            pass
    sonuc.append("Ortak araçlar")

    sayilar = zar_simule(300_000, 6, t)
    assert sayilar.sum() == 300_000 and len(sayilar) == 6
    assert np.allclose(sayilar / 300_000, 1 / 6, atol=0.005)
    try:
        zar_simule(0, 6, t)
        raise AssertionError("n=0 kabul edildi")
    except GirdiHatasi:
        pass
    sonuc.append("Modül 1 – Zar")

    f, a, b, h = SEKILLER["Çeyrek daire  y = √(1 − x²),  [0, 1]"]
    assert abs(kesin_alan(f, a, b) - np.pi / 4) < 1e-8
    tahmin, *_ = monte_carlo_alan(f, a, b, 400_000, h, t)
    assert abs(tahmin - np.pi / 4) < 0.005
    f2, a2, b2, _ = SEKILLER["Parabol altı  y = x²,  [0, 2]"]
    assert abs(kesin_alan(f2, a2, b2) - 8 / 3) < 1e-8
    hatalar = hata_egrisi(f, a, b, h, [100, 1_000_000], t)
    assert hatalar[1] < hatalar[0] or hatalar[1] < 0.003
    sonuc.append("Modül 2 – Monte Carlo")

    for ad in DAGILIMLAR:
        ort = ornek_ortalamalari(ad, 40, 20_000, t)
        mu, s = teorik_ortalama_std(ad, 40)
        assert abs(ort.mean() - mu) < 0.05 * max(1, mu)
        assert abs(ort.std(ddof=1) - s) / s < 0.05
    sonuc.append("Modül 3 – MLT")

    oranlar = para_at(200_000, t)
    assert abs(oranlar[-1] - 0.5) < 0.005
    assert kalici_giris(np.array([0.0, 1.0, 0.5, 0.5])) == 3
    assert kalici_giris(np.array([0.5, 0.5])) == 1
    assert kalici_giris(np.array([0.5, 0.7])) is None
    sonuc.append("Modül 4 – Büyük Sayılar Yasası")

    assert abs(bayes_guncelle(0.5, 0.75, 0.25) - 0.75) < 1e-12
    assert abs(bayes_guncelle(0.75, 0.75, 0.25) - 0.9) < 1e-12
    oyun_test = KutuOyunu(3, 1, 1, 3, t)
    for _ in range(60):
        oyun_test.top_cek()
    assert (oyun_test.onsel_A > 0.5) == (oyun_test.gizli == "A")
    try:
        KutuOyunu(0, 0, 1, 1, t)
        raise AssertionError("Boş kutu kabul edildi")
    except GirdiHatasi:
        pass
    sonuc.append("Modül 5 – Bayes")
    return sonuc


def sayfa_testler():
    bolum_seridi("+", "Birim Testleri ve Proje Notları", "Kazanımlar, değerlendirme soruları ve sınırlılıklar")
    st.markdown("Testler hesaplama fonksiyonlarının doğru çalıştığını ve büyük örneklemlerde sonuçların teorik "
                "değerlerle uyuştuğunu kontrol eder. Kendi sabit tohumlu üreteçlerini kullandıkları için oyun durumunu "
                "etkilemezler.")
    if st.button("Testleri Çalıştır", icon="🧪", type="primary"):
        try:
            with st.spinner("Testler çalışıyor..."):
                gecenler = testleri_calistir()
        except AssertionError as e:
            st.error(f"Bir test başarısız oldu: {e}")
        else:
            for g in gecenler:
                st.write("✅", g)
            st.success(f"Tüm testler geçti ({len(gecenler)} grup).")

    st.divider()
    st.subheader("📘 Öğrenme kazanımları")
    st.table(pd.DataFrame({"Kazanım": [
        "Göreli frekans ile klasik olasılık arasındaki farkı ve deneysel sapmanın varlığını açıklar.",
        "Belirli integrali bir olasılık olarak yorumlar ve hatanın 1/√n hızıyla azaldığını gözlemler.",
        "Örnek ortalamasının dağılımının normale yaklaştığını ve standart sapmasının σ/√n olduğunu hesaplar.",
        "Büyük Sayılar Yasasını yorumlar ve kumarbaz yanılgısını ayırt eder.",
        "Bayes teoremiyle gözlemler ışığında olasılıkları ardışık olarak günceller."]},
        index=["1. Zar Oyunu", "2. Monte Carlo", "3. MLT", "4. Para Yarışı", "5. Bayes"]))
    st.subheader("❓ Değerlendirme soruları (öğretmen için)")
    st.markdown(
        "1. Monte Carlo yönteminde hatayı 10 kat azaltmak için nokta sayısını kaç katına çıkarmak gerekir? Neden?\n"
        "2. Üstel dağılım için $n = 25$ iken örnek ortalamalarının standart sapması nedir? $n = 100$ olduğunda nasıl "
        "değişir?\n"
        "3. Kutu A'da 3 kırmızı 1 mavi, Kutu B'de 1 kırmızı 3 mavi top varken art arda iki kırmızı top çekilirse "
        "$P(A \\mid 🔴🔴)$ nedir? *(Cevap: 0.9)*")
    st.subheader("⚠️ Bilinen sınırlılıklar")
    st.markdown(
        "- Puan tablosu tarayıcı oturumu boyunca tutulur; sayfa yenilenince sıfırlanır.\n"
        "- Monte Carlo grafiğinde hız için en fazla 5000 nokta, para grafiğinde ~2500 nokta çizilir; hesaplamalar tüm "
        "verilerle yapılır.\n"
        "- Para yarışında \"kalıcı giriş\" 50.000 atışlık ufka göre tanımlıdır.\n"
        "- Keşif panelleri her güncellemede rastgele üreteci ilerletir; aynı sonuçları almak için tohumu yeniden "
        "uygulayıp aynı sırayla işlem yapmak gerekir.")



# =====================================================================
# Ana akış: önce "Başla" ekranı, sonra uygulama
# =====================================================================
st.markdown(ORTAK_CSS, unsafe_allow_html=True)

if st.query_params.get("basla") != "1":
    baslangic_ekrani()
    st.stop()

st.session_state.setdefault("sayfa", SAYFALAR[0])
with st.sidebar:
    st.markdown('<div class="marka">🎲 Olasılık Oyun<br>Laboratuvarı</div>', unsafe_allow_html=True)
    st.radio("Bölümler", SAYFALAR, key="sayfa", label_visibility="collapsed")
    st.button("🏠  Başlangıç ekranı", on_click=_baslangica_don, width="stretch")
    with st.expander("🌱 Tohum (seed) ayarı"):
        yeni_tohum = st.number_input("Tohum değeri", value=st.session_state.tohum, step=1, format="%d")
        if st.button("Tohumu uygula", width="stretch"):
            tohum_ayarla(yeni_tohum)
            st.toast(f"Rastgele üreteç {int(yeni_tohum)} tohumuyla yeniden başlatıldı.")
        st.caption(f"Etkin tohum: {st.session_state.tohum}")
    puan_alani = st.container()  # sayfa çalıştıktan sonra doldurulur (anlık güncel kalsın diye)

SAYFA_FONKSIYONLARI = dict(zip(SAYFALAR, [sayfa_bolumler, sayfa_zar, sayfa_monte_carlo, sayfa_mlt, sayfa_para,
                                          sayfa_bayes, sayfa_testler]))
SAYFA_FONKSIYONLARI[st.session_state.sayfa]()

# Puan tablosu (sayfa çalıştıktan sonra çizilir; böylece yeni puanlar hemen görünür)
with puan_alani:
    toplam = toplam_puan()
    alt_sinir, ust_sinir, sonraki = (0, 30, "Uzman") if toplam < 30 else (30, 80, "Usta") if toplam < 80 else (80, 80, None)
    oran = 100 if sonraki is None else 100 * (toplam - alt_sinir) / (ust_sinir - alt_sinir)
    not_metni = "En üst seviyedesin! 🏆" if sonraki is None else f"{sonraki} seviyesine {ust_sinir - toplam} puan kaldı"
    son = st.session_state.kayitlar[-6:][::-1]
    liste = "".join(f"<div><span>{m} · {md}</span><b>+{p}</b></div>" for m, md, p in son) or \
        '<div style="border:none;color:#fff">Henüz puan yok. İlk tahminini yap!</div>'
    st.markdown(f'<div class="puan-kart"><div class="p-not">🏅 PUAN TABLOSU</div><div class="p-sayi">{toplam}</div>'
                f'<div class="p-seviye">{seviye(toplam)}</div><div class="p-cubuk"><div style="width:{oran:.0f}%">'
                f'</div></div><div class="p-not">{not_metni}</div><div class="p-liste">{liste}</div></div>',
                unsafe_allow_html=True)
    st.button("🗑️  Puanları Sıfırla", on_click=puanlari_sifirla, width="stretch")
