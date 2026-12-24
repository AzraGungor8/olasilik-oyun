"""Haritanın bütün konum bilgisi: binalar, etiketler, duraklar ve yollar.

Sayıların hepsi harita görselinin yüzdesidir: (0, 0) sol üst, (100, 100) sağ alt köşe.
Harita görseli değişirse yalnızca bu dosyayı güncellemek yeterlidir.
"""
import heapq
import math

# alan: binayı çevreleyen çokgen (tıklama, ışık ve sis bunu kullanır)
# etiket: ad levhasının orta noktası, durak: oyuncunun yolda durduğu nokta
MEKANLAR = {
    "zar": dict(ad="Zar Kahvesi", konu="Olasılık ve frekans", durak="kahve", etiket=(56.5, 17.6),
                alan=[(62, 10), (68, 6.5), (82, 1), (90.5, 8.5), (94.5, 10.5), (94, 15.5), (77.5, 22.5), (62, 15)]),
    "para": dict(ad="Dilek Şelalesi", konu="Büyük Sayılar Yasası", durak="selale", etiket=(65.5, 49.8),
                 alan=[(56.4, 41.6), (57.6, 39.7), (61, 38.3), (65.4, 36.1), (66.8, 38.4), (68, 41), (71, 42.6), (74.4, 44), (72, 45.4), (67, 46.2), (61, 47), (57.2, 46.4)]),
    "nokta": dict(ad="Nokta Kumsalı", konu="Rastgele noktalarla alan", durak="kumsal", etiket=(56, 91),
                  alan=[(43.6, 85), (50, 86.8), (58, 84.6), (64, 89.5), (72, 90), (78, 97), (70, 99.5), (56, 94), (47, 91)]),
    "can": dict(ad="Çan Gözlemevi", konu="Merkezi Limit Teoremi", durak="gozlemevi", etiket=(86.5, 34.8),
                alan=[(83.2, 21.5), (90.5, 19.4), (98, 23), (97.5, 28.6), (89.5, 32.6), (83, 28.6)]),
    "kutu": dict(ad="Kutu Atölyesi", konu="Koşullu olasılık ve Bayes", durak="atolye", etiket=(41, 46.6),
                 alan=[(28, 38.5), (31.4, 31), (36, 30), (47.8, 33.6), (48.2, 37), (51.6, 40), (41, 47), (29, 41.6)]),
    "monty": dict(ad="Monty Hall Kampı", konu="Üç çadır, bir ödül", durak="kamp", etiket=(17, 66),
                  alan=[(8.4, 60.5), (10.5, 54), (15, 43.4), (22.5, 46), (24.5, 50), (31, 50), (38, 47), (42, 53), (37.5, 56.8), (22, 57), (21, 61), (15.5, 63.6)]),
    "sinav": dict(ad="Ustalar Kütüphanesi", konu="Sınav tipi sorular", durak="kutuphane", etiket=(19.5, 32.4),
                  alan=[(4.4, 13.5), (12.6, 5), (33, 2), (38.3, 6.6), (37.8, 19), (30, 25), (19.5, 30), (5, 24.6)]),
}

# Yıldızı ve kilidi olmayan duraklar: hız ve sınıf modları
EK_DURAKLAR = {
    "yaris": dict(ad="Yarış Kulübesi", konu="Zamana Karşı ve Zorluk turları", durak="kulube", etiket=(65, 76.4),
                  alan=[(58, 72), (60, 68.6), (62.6, 63.6), (69.4, 66.2), (71, 70.6), (70.6, 72.8), (65.6, 74.6), (62, 77.4), (58.2, 75.6)]),
    "duello": dict(ad="Düello İskelesi", konu="Oda koduyla sınıf yarışması", durak="iskele", etiket=(17, 96.2),
                   alan=[(8.8, 91), (13.4, 88.6), (13.2, 84.6), (16.4, 81.8), (22, 84.6), (21.4, 88.2), (28.4, 88.4), (30.8, 90.6), (33.8, 96), (31.4, 97.8), (25.4, 94.4), (15.4, 95.6)]),
}

# Yolların düğümleri ve bağlantıları
NOKTALAR = {
    "kahve": (75.5, 23.5), "meydan_k": (74.5, 27.5), "gozlemevi": (79.5, 32), "viraj1": (86.5, 36.5), "viraj2": (91, 40.5),
    "viraj3": (87, 44.8), "kopru_d": (79, 49), "toprak1": (71.5, 53.6), "ayrim": (66, 56), "selale": (59.5, 55.6), "kopru_o": (49, 57),
    "cakil1": (41.5, 58.4), "kamp": (28, 56), "cakil2": (30, 49), "atolye": (30.5, 44), "plaza": (21.5, 36.4), "kutuphane": (31, 29),
    "ust1": (42, 30), "kopru_b": (48.5, 28), "ada": (55, 25.6), "kopru_k": (62.5, 21.6), "ust2": (69.5, 20.6),
    "toprak2": (70, 61.5), "toprak3": (77.5, 69.5), "dortyol": (75.5, 76.5), "patika": (68, 79), "merdiven": (62.3, 81.6), "kumsal": (57.5, 87.6),
    "kulube": (70.5, 74.8), "cakil3": (17, 66), "cakil4": (6, 70.6), "cakil5": (1.8, 76), "cakil6": (3.4, 84), "iskele": (10.5, 92),
}
BAGLAR = [
    ("kahve", "meydan_k"), ("meydan_k", "gozlemevi"), ("gozlemevi", "viraj1"), ("viraj1", "viraj2"), ("viraj2", "viraj3"), ("viraj3", "kopru_d"),
    ("kopru_d", "toprak1"), ("toprak1", "ayrim"), ("ayrim", "selale"), ("selale", "kopru_o"), ("kopru_o", "cakil1"), ("cakil1", "kamp"),
    ("kamp", "cakil2"), ("cakil2", "atolye"), ("atolye", "plaza"), ("plaza", "kutuphane"), ("kutuphane", "ust1"), ("ust1", "kopru_b"),
    ("kopru_b", "ada"), ("ada", "kopru_k"), ("kopru_k", "ust2"), ("ust2", "kahve"),
    ("ayrim", "toprak2"), ("toprak2", "toprak3"), ("toprak3", "dortyol"), ("dortyol", "patika"), ("patika", "merdiven"), ("merdiven", "kumsal"),
    ("dortyol", "kulube"), ("kulube", "patika"), ("kamp", "cakil3"), ("cakil3", "cakil4"), ("cakil4", "cakil5"), ("cakil5", "cakil6"), ("cakil6", "iskele"),
]


def yol_bul(baslangic, hedef):
    """İki mekân arasındaki en kısa yol: geçilen noktaların [x, y] listesi."""
    komsu = {n: [] for n in NOKTALAR}
    for a, b in BAGLAR:
        uzaklik = math.dist(NOKTALAR[a], NOKTALAR[b])
        komsu[a].append((b, uzaklik))
        komsu[b].append((a, uzaklik))
    yerler = MEKANLAR | EK_DURAKLAR
    ilk, son = yerler[baslangic]["durak"], yerler[hedef]["durak"]
    sira, gorulen = [(0, ilk, [ilk])], set()
    while sira:
        toplam, dugum, yol = heapq.heappop(sira)
        if dugum == son:
            return [list(NOKTALAR[n]) for n in yol]
        if dugum in gorulen:
            continue
        gorulen.add(dugum)
        for n, u in komsu[dugum]:
            if n not in gorulen:
                heapq.heappush(sira, (toplam + u, n, yol + [n]))
    raise ValueError(f"{baslangic} ile {hedef} arasında yol yok")
