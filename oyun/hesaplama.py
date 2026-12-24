"""Olasılık hesaplamaları. Bu dosyada arayüz kodu yoktur; Streamlit'e bağımlı değildir."""
import numpy as np
from scipy import integrate

# Rastgele sayı üreteci dışarıdan verilir: uygulama her oyuncunun kendi üretecini bağlar,
# testler ise sabit tohumlu bir üreteci doğrudan parametre olarak geçirir.
_yedek_uretec = np.random.default_rng(42)
_uretec_kaynagi = None


def uretec_kaynagi_ayarla(fonksiyon):
    """Çağrıldığında o anki oyuncunun üretecini döndüren fonksiyonu kaydeder."""
    global _uretec_kaynagi
    _uretec_kaynagi = fonksiyon


def rng():
    """Oyunların kullandığı rastgele sayı üretecini döndürür."""
    return _uretec_kaynagi() if _uretec_kaynagi else _yedek_uretec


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


# =====================================================================
# Monty Hall (hesaplama)
# =====================================================================
class MontyHall:
    """Tek bir Monty Hall oyununun durumu: ödülün yeri, seçim, sunucunun açtığı çadır."""

    def __init__(self, uretec=None):
        self.uretec = uretec or rng()
        self.odul = int(self.uretec.integers(1, 4))
        self.secim = None
        self.acilan = None
        self.son_secim = None

    def cadir_sec(self, cadir):
        """Oyuncunun ilk seçimi; sunucu ödülsüz ve seçilmemiş bir çadırı açar."""
        if cadir not in (1, 2, 3):
            raise GirdiHatasi("Çadır 1, 2 ya da 3 olmalı.")
        if self.secim is not None:
            raise GirdiHatasi("Çadırını zaten seçtin.")
        self.secim = cadir
        adaylar = [k for k in (1, 2, 3) if k not in (cadir, self.odul)]
        self.acilan = int(self.uretec.choice(adaylar))
        return self.acilan

    def karar_ver(self, degistir):
        """Kal ya da değiştir kararını uygular; kazanıp kazanmadığını döndürür."""
        if self.secim is None:
            raise GirdiHatasi("Önce bir çadır seç.")
        if self.son_secim is not None:
            raise GirdiHatasi("Bu oyun bitti.")
        self.son_secim = 6 - self.secim - self.acilan if degistir else self.secim
        return self.son_secim == self.odul


def monty_simule(n, uretec=None):
    """n bağımsız oyun oynatır; (kalınca kazandı mı, değiştirince kazandı mı) dizilerini döndürür."""
    n = int(pozitif_dogrula(n, "Oyun sayısı"))
    uretec = uretec or rng()
    odul, secim = uretec.integers(0, 3, n), uretec.integers(0, 3, n)
    kal = odul == secim
    return kal, ~kal


# =====================================================================
# Yıldızlar ve mekân kilitleri
# =====================================================================
def yildiz_sayisi(madalya):
    """Madalyayı yıldıza çevirir: altın 3, gümüş 2, bronz 1, kaçırdın 0."""
    return {"🥇": 3, "🥈": 2, "🥉": 1}.get(madalya[:1], 0)


def acik_mekanlar(sira, yildizlar, hepsi_acik=False):
    """İlk mekân hep açıktır; diğerleri bir önceki mekânda en az 1 yıldız alınınca açılır."""
    if hepsi_acik:
        return set(sira)
    acik = {sira[0]}
    for onceki, mekan in zip(sira, sira[1:]):
        if yildizlar.get(onceki, 0) >= 1:
            acik.add(mekan)
    return acik


def isim_dogrula(isim):
    """Oyuncu adını temizleyip döndürür; boşsa ya da 20 karakterden uzunsa uyarı fırlatır."""
    isim = " ".join((isim or "").split())
    if not isim:
        raise GirdiHatasi("Karakterinin bir adı olmalı.")
    if len(isim) > 20:
        raise GirdiHatasi(f"İsim en fazla 20 karakter olabilir (şu an {len(isim)}).")
    return isim
