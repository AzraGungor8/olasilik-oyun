"""Oyun kuralları: seri, Sezgi Puanı, rozetler, Zamana Karşı süresi ve hızlı soru üretici.

Bu dosya Streamlit'ten bağımsızdır; her kural tek başına sınanabilir.
"""
from fractions import Fraction

import numpy as np

# ---------------------------------------------------------------------
# Seri: "doğru" = tahmin oyununda en az bronz, soruda doğru şık
# ---------------------------------------------------------------------
def seri_isle(seri, en_uzun, dogru):
    seri = seri + 1 if dogru else 0
    return seri, max(en_uzun, seri)


# ---------------------------------------------------------------------
# Sezgi Puanı (0-100)
# ---------------------------------------------------------------------
# 1) Oyunların hataları farklı birimlerdedir (oran, kat, yüzde puan). Bu yüzden her hata önce o oyunun
#    bronz eşiğine bölünür: oran = hata / bronz eşiği. oran 0 kusursuz, 1 tam bronz sınırıdır.
# 2) Tek tahminin puanı 100 · (1 − oran / 2)'dir, 0'ın altına inmez. Bronz sınırı 50, iki katı 0 eder.
# 3) Sezgi Puanı bu puanların ağırlıklı ortalamasıdır. Son tahminin ağırlığı 1, bir öncekinin 0,8,
#    ondan öncekinin 0,64'tür… Böylece puan oyuncunun bugünkü sezgisini gösterir.
SEZGI_AGIRLIK = .8
SEZGI_BASLANGIC = 3  # başlangıç düzeyi, ilk üç tahminin puanıdır


def tahmin_puani(oran):
    return 100 * max(0., 1 - oran / 2)


def sezgi_puani(puanlar):
    if not puanlar:
        return None
    agirlik = SEZGI_AGIRLIK ** np.arange(len(puanlar))[::-1]
    return float(np.dot(agirlik, puanlar) / agirlik.sum())


def sezgi_gecmisi(puanlar):
    return [sezgi_puani(puanlar[:i + 1]) for i in range(len(puanlar))]


_AYRILMA = {0: "dan", 1: "den", 2: "den", 3: "ten", 4: "ten", 5: "ten", 6: "dan", 7: "den", 8: "den", 9: "dan", 10: "dan", 20: "den", 30: "dan", 40: "tan", 50: "den", 60: "tan", 70: "ten", 80: "den", 90: "dan", 100: "den"}
_YONELME = {0: "a", 1: "e", 2: "ye", 3: "e", 4: "e", 5: "e", 6: "ya", 7: "ye", 8: "e", 9: "a", 10: "a", 20: "ye", 30: "a", 40: "a", 50: "ye", 60: "a", 70: "e", 80: "e", 90: "a", 100: "e"}


def _ek(sayi, tablo):
    """Sayının okunuşuna uyan ek: 40'tan, 75'e, 60'a."""
    return tablo[sayi if sayi in (0, 100) else sayi % 10 or sayi]


def sezgi_cumlesi(puanlar):
    if len(puanlar) <= SEZGI_BASLANGIC:
        return f"Gelişimini görmek için {SEZGI_BASLANGIC + 1 - len(puanlar)} tahmin daha yap."
    ilk, son = round(sezgi_puani(puanlar[:SEZGI_BASLANGIC])), round(sezgi_puani(puanlar))
    if ilk == son:
        return f"Olasılık sezgin %{son} düzeyinde sabit duruyor."
    return f"Olasılık sezgin %{ilk}'{_ek(ilk, _AYRILMA)} %{son}'{_ek(son, _YONELME)} {'çıktı' if son > ilk else 'indi'}."


# ---------------------------------------------------------------------
# Rozetler
# ---------------------------------------------------------------------
HIZ_HEDEFI = 10
ROZETLER = {
    "seri5": ("5'li Seri", "Üst üste 5 doğru yap.", lambda i: i["en_uzun"] >= 5),
    "seri10": ("10'lu Seri", "Üst üste 10 doğru yap.", lambda i: i["en_uzun"] >= 10),
    "bayes": ("Bayes Ustası", "Kutu Atölyesi'nde 3 kez altın tahmin yap.", lambda i: i["bayes_altin"] >= 3),
    "monty": ("Monty Hall'u Çözdü", "Kampta 1.000 oyunluk tahminde en az gümüş al.", lambda i: i["monty_cozdu"]),
    "hiz": ("Hız Canavarı", f"Zamana Karşı modunda {HIZ_HEDEFI} doğruya ulaş.", lambda i: i["hiz_dogru"] >= HIZ_HEDEFI),
    "kusursuz": ("Kusursuz Bölüm", "Sınavı ya da bir Zorluk turunu hatasız bitir.", lambda i: i["kusursuz"]),
    "kasif": ("Kasabanın Kâşifi", "Yedi mekânın hepsinde en az 1 yıldız kazan.", lambda i: i["yildizli_mekan"] >= 7),
}


def rozet_kontrol(istatistik):
    """Koşulu sağlanan rozetlerin kimlikleri."""
    return [ad for ad, (_, _, kosul) in ROZETLER.items() if kosul(istatistik)]


# ---------------------------------------------------------------------
# Zamana Karşı: süre sunucu saatiyle ölçülür
# ---------------------------------------------------------------------
YARIS_SURESI, EK_SURE = 60, 5


class Yaris:
    """Bitiş anı bir kez belirlenir ve yalnızca doğru cevapla ileri gider.

    Ekrandaki sayaç yalnızca bu anı gösterir; tıklamak ya da ekranı yeniden çizmek süreyi değiştirmez.
    """

    def __init__(self, simdi):
        self.bitis = simdi + YARIS_SURESI

    def kalan(self, simdi):
        return max(0., self.bitis - simdi)

    def cevap(self, dogru, simdi):
        """Süre içinde gelen cevabı kabul eder (True); süre dolduysa sayılmaz (False)."""
        if self.kalan(simdi) <= 0:
            return False
        if dogru:
            self.bitis += EK_SURE
        return True


ZORLUKLAR = {"kolay": ("Kolay", "Zar ve para", 10), "orta": ("Orta", "Koşullu olasılık ve Merkezi Limit", 15), "zor": ("Zor", "Bayes ve Monty Hall", 20)}
TUR_SORUSU = 10


def soru_puani(zorluk, seri):
    """Zorluğun puanı + seri ödülü (her halka 2 puan, en çok 10)."""
    return ZORLUKLAR[zorluk][2] + min(10, 2 * max(0, seri - 1))


def yaris_zorlugu(no):
    """Zamana Karşı'da sorular giderek zorlaşır: 4 kolay, 4 orta, sonrası karışık."""
    return "kolay" if no < 4 else "orta" if no < 8 else ("orta", "zor", "kolay", "zor")[no % 4]


# ---------------------------------------------------------------------
# Hızlı sorular: sayıları her seferinde değişen özgün kalıplar
# ---------------------------------------------------------------------
F = Fraction


def _yaz(x):
    if isinstance(x, Fraction) and x.denominator > 1:
        return f"{x.numerator}/{x.denominator}"
    return f"{float(x):g}".replace(".", ",")


def _soru(u, metin, dogru, celdiriciler, aciklama, simule, olcu="oran"):
    """Çeldiricilerden üçünü seçip şıkları karıştırır; olasılık sorularında 0-1 dışı şık vermez."""
    aday = []
    for c in celdiriciler:
        if c != dogru and c not in aday and c > 0 and (olcu == "sapma" or c < 1):
            aday.append(c)
    yedek = 2
    while len(aday) < 3:
        c = dogru / yedek
        yedek += 1
        if c not in aday:
            aday.append(c)
    siklar = [dogru, *aday[:3]]
    sira = u.permutation(4)
    return dict(soru=metin, secenekler=[_yaz(siklar[i]) for i in sira], cevap=int(np.flatnonzero(sira == 0)[0]), deger=float(dogru), aciklama=aciklama, simule=simule, olcu=olcu)


def _kosullu(dene, n):
    """dene(m) -> (koşul, olay). Koşulu sağlayan n deneme birikene kadar sürdürür."""
    parca, adet = [], 0
    while adet < n:
        kosul, olay = dene(4 * n)
        parca.append(olay[kosul])
        adet += len(parca[-1])
    return np.concatenate(parca)[:n]


def _s(u, *deger):
    return deger[int(u.integers(len(deger)))]


def _buyuk_gelme(u):
    k = _s(u, 6, 8, 10, 12, 20)
    m = int(u.integers(2, k - 1))
    return _soru(u, f"{k} yüzlü bir zar atılıyor. {m} sayısından büyük gelme olasılığı kaçtır?", F(k - m, k), [F(k - m + 1, k), F(m, k), F(1, k), F(m - 1, k)],
                 f"{m} sayısından büyük {k - m} yüz var: {k - m}/{k}.", lambda v, n: v.integers(1, k + 1, n) > m)


def _iki_zar(u):
    t = int(u.integers(3, 12))
    yol = 6 - abs(t - 7)
    return _soru(u, f"İki zar birlikte atılıyor. Toplamın {t} olma olasılığı kaçtır?", F(yol, 36), [F(1, 11), F(yol + 1, 36), F(yol - 1, 36), F(t, 36)],
                 f"36 sonucun {yol} tanesinde toplam {t} olur.", lambda v, n: v.integers(1, 7, (n, 2)).sum(1) == t)


def _hepsi_tura(u):
    p = int(u.integers(2, 6))
    return _soru(u, f"{p} para birlikte atılıyor. Hepsinin tura gelme olasılığı kaçtır?", F(1, 2**p), [F(1, 2 * p) if p > 2 else F(1, 3), F(1, 2**(p - 1)), F(1, 2**(p + 1)), F(1, p + 1)],
                 f"Her para bağımsızdır: 1/2, {p} kez çarpılır.", lambda v, n: v.integers(0, 2, (n, p)).all(1))


def _en_az_bir(u):
    p = int(u.integers(2, 6))
    d = 1 - F(1, 2**p)
    return _soru(u, f"{p} para atılıyor. En az birinin tura gelme olasılığı kaçtır?", d, [F(p, p + 1), F(1, 2), 1 - F(1, 2**(p + 1)), F(1, 2**p)],
                 f"Tersi, hepsinin yazı gelmesidir: 1 − 1/{2**p} = {_yaz(d)}.", lambda v, n: v.integers(0, 2, (n, p)).any(1))


def _ayni_yuz(u):
    k = _s(u, 4, 6, 8, 12)
    return _soru(u, f"{k} yüzlü iki zar atılıyor. İkisinin aynı gelme olasılığı kaçtır?", F(1, k), [F(1, k * k), F(2, k), F(k - 1, k), F(1, 2 * k)],
                 f"İlk zar ne gelirse gelsin, ikincinin ona uyması 1/{k} olasılıklıdır.",
                 lambda v, n: v.integers(0, k, n) == v.integers(0, k, n))


def _ipuclu_zar(u):
    m = int(u.integers(1, 5))
    kalan = range(m + 1, 7)
    cift = sum(x % 2 == 0 for x in kalan)
    return _soru(u, f"Bir zar atıldı ve sonucun {m} sayısından büyük olduğu söylendi. Çift olma olasılığı kaçtır?", F(cift, len(kalan)), [F(cift, 6), F(1, 2), F(len(kalan), 6), F(1, 3), F(3, 4)],
                 f"Örnek uzay {{{', '.join(map(str, kalan))}}} oldu; {cift} tanesi çift.", lambda v, n: _kosullu(lambda k: (lambda z: (z > m, z % 2 == 0))(v.integers(1, 7, k)), n))


def _geri_koymadan(u):
    a, b = int(u.integers(3, 7)), int(u.integers(2, 6))
    t = a + b
    return _soru(u, f"Torbada {a} kırmızı, {b} mavi top var. Geri konmadan iki top çekiliyor. İkisinin de kırmızı olma olasılığı kaçtır?", F(a * (a - 1), t * (t - 1)),
                 [F(a * a, t * t), F(a, t), F(b * (b - 1), t * (t - 1)), F(a - 1, t - 1)], f"{a}/{t} · {a - 1}/{t - 1} = {_yaz(F(a * (a - 1), t * (t - 1)))}.",
                 lambda v, n: (lambda ilk: ilk & (v.random(n) < (a - 1) / (t - 1)))(v.random(n) < a / t))


def _standart_hata(u):
    kok, kat = _s(u, 2, 3, 4, 5, 10), _s(u, 1, 2, 3, 4)
    sigma = kok * kat
    return _soru(u, f"Bir ölçümün standart sapması {sigma}. {kok**2} ölçümün ortalamasının standart sapması kaçtır?", F(kat), [F(sigma, kok**2), F(sigma), F(sigma, 2) if kok != 2 else F(sigma, 3), F(kat * 2)],
                 f"σ/√n = {sigma}/{kok} = {kat}.", lambda v, n: v.normal(0, sigma, (n, kok**2)).mean(1), "sapma")


def _kac_kat(u):
    k = _s(u, 2, 3, 4, 5)
    return _soru(u, f"Örnek sayısını {k * k} katına çıkarırsan ortalamanın standart sapması eskisinin kaç katı olur?", F(1, k), [F(1, k * k), F(1, 2 * k), F(k), F(1, k + 1)],
                 f"Sapma √n ile küçülür: 1/√{k * k} = 1/{k}.", lambda v, n: v.normal(0, 1, (n, k * k)).mean(1), "sapma")


def _tablo(u):
    b = int(u.integers(8, 16))
    ikisi = int(u.integers(3, b - 1))
    a = ikisi + int(u.integers(4, 12))
    t = a + b - ikisi + int(u.integers(3, 9))
    return _soru(u, f"{t} kişilik grupta {a} kişi satranç, {b} kişi tenis oynuyor; {ikisi} kişi ikisini de oynuyor. Tenis oynayan birinin satranç da oynama olasılığı kaçtır?", F(ikisi, b),
                 [F(ikisi, a), F(ikisi, t), F(a, t), F(b, t)], f"Yalnızca tenis oynayan {b} kişiye bak; {ikisi} tanesi satranç da oynuyor.",
                 lambda v, n: _kosullu(lambda k: (lambda i: (i < b, i < ikisi))(v.integers(0, t, k)), n))


def _kavanoz(u, cekilis):
    t = _s(u, 4, 5, 6)
    a = int(u.integers(2, t))
    b = int(u.integers(1, a))
    d = F(a**cekilis, a**cekilis + b**cekilis)
    ne = "Çekilen top kırmızı çıktı" if cekilis == 1 else "Geri konarak çekilen iki top da kırmızı çıktı"
    return _soru(u, f"A kavanozunda {t} topun {a} tanesi, B kavanozunda {t} topun {b} tanesi kırmızı. Kavanoz yazı turayla seçildi. {ne}. Kavanozun A olma olasılığı kaçtır?", d,
                 [F(a, t), F(1, 2), 1 - d, F(a, a + b), F(a**2, a**2 + b**2), F(a, 2 * t)], f"Kanıtın gücünü karşılaştır: A için {a**cekilis}, B için {b**cekilis} pay. {a**cekilis}/{a**cekilis + b**cekilis}.",
                 lambda v, n: _kosullu(lambda k: (lambda A: ((v.random((k, cekilis)) < np.where(A, a, b)[:, None] / t).all(1), A))(v.random(k) < .5), n))


def _cok_cadir(u):
    c = int(u.integers(3, 11))
    return _soru(u, f"{c} çadırın birinde ödül var. Birini seçtin; sunucu kalanlardan {c - 2} boş çadırı açtı. Değiştirirsen kazanma olasılığın kaçtır?", F(c - 1, c), [F(1, 2), F(1, c), F(1, c - 1), F(c - 2, c)],
                 f"İlk seçimin 1/{c} olasılıkla doğruydu; geri kalan {c - 1}/{c} öteki kapalı çadırda toplandı.", lambda v, n: v.integers(0, c, n) != v.integers(0, c, n))


def _kuyu(u):
    p, y = _s(u, 10, 20, 25), _s(u, 5, 10, 20)
    d = F(p * 90, p * 90 + (100 - p) * y)
    return _soru(u, f"Kuyuların %{p} kadarı kirli. Test, kirli suyu %90 olasılıkla yakalıyor; temiz suya da %{y} olasılıkla yanlışlıkla “kirli” diyor. Test “kirli” dedi. Suyun gerçekten kirli olma olasılığı kaçtır?", d,
                 [F(9, 10), F(p, 100), 1 - d, F(p * 90, 10000), F(100 - y, 100)], f"100 kuyuda {_yaz(F(p * 90, 100))} doğru, {_yaz(F((100 - p) * y, 100))} yanlış alarm beklenir. Pay, doğru alarmların bütün alarmlara oranıdır.",
                 lambda v, n: _kosullu(lambda k: (lambda K: (v.random(k) < np.where(K, .9, y / 100), K))(v.random(k) < p / 100), n))


KALIPLAR = {"kolay": [_buyuk_gelme, _iki_zar, _hepsi_tura, _en_az_bir, _ayni_yuz], "orta": [_ipuclu_zar, _geri_koymadan, _standart_hata, _kac_kat, _tablo],
            "zor": [lambda u: _kavanoz(u, 1), lambda u: _kavanoz(u, 2), _cok_cadir, _kuyu]}


def hizli_soru(uretec, zorluk, onceki=None):
    """Zorluğa uygun yeni bir soru üretir; art arda aynı metni vermez."""
    for _ in range(20):
        s = _s(uretec, *KALIPLAR[zorluk])(uretec)
        if s["soru"] != onceki:
            break
    return s | {"zorluk": zorluk}
