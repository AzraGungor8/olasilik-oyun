"""Ustalar Kütüphanesi: özgün olasılık soruları ve cevabı doğrulayan simülasyonları.

Her sorunun "simule" fonksiyonu n deneme yapar ve her deneme için olayın gerçekleşip
gerçekleşmediğini döndürür. "ornek" ise tek bir denemenin çizimini üretir.
"""
from oyun.cizimler import iskambil_svg, para_svg, top_svg, zar_svg


def _zarlar(u, n, adet=2):
    return u.integers(1, 7, (n, adet))


def _iki_top(u, n):
    a = u.random(n) < 4 / 10
    b = u.random(n) < (4 - a) / 9
    return a & b


def _iki_top_ornek(u):
    torba = ["kırmızı"] * 4 + ["mavi"] * 6
    return "".join(top_svg(torba[i], 40, s) for s, i in enumerate(u.permutation(10)[:2]))


def _kart(u, n):
    k = u.integers(0, 52, n)
    return (k // 13 == 0) | (k % 13 == 12)


def _kart_ornek(u):
    adlar = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "V", "K", "A", "P"]
    return "".join(iskambil_svg(adlar[k % 13], ["kupa", "karo", "maca", "sinek"][k // 13], 92, s)
                   for s, k in enumerate(u.permutation(52)[:5]))


def _kosullu_zar(u, n):
    return 2 * u.integers(1, 4, n) > 4


def _gec(u, n):
    yagmur = u.random(n) < .3
    return u.random(n) < yagmur * .5 + ~yagmur * .1


def _ekip(u, n):
    secilen = u.random((n, 9)).argsort(axis=1)[:, :3]
    return (secilen < 5).sum(axis=1) == 2


def _uc_basamak(u, n):
    s = u.random((3 * n, 5)).argsort(axis=1)[:, :3]  # 0-4 arası üç farklı rakam
    return s[s[:, 0] != 0][:n, 2] % 2 == 0


def _firin(u, n):
    ikinci = u.random(30 * n) < .4
    yanik = u.random(30 * n) < ikinci * .10 + ~ikinci * .05
    return ikinci[yanik][:n]


def _hedef(u, n):
    x, y = u.uniform(-10, 10, (2, 2 * n))
    r = x**2 + y**2
    return r[r <= 100][:n] <= 25


def _iki_torba(u, n):
    return (u.random(n) < 3 / 5) != (u.random(n) < 1 / 5)


def _yan_yana(u, n):
    s = u.random((n, 5)).argsort(axis=1).argsort(axis=1)
    return abs(s[:, 0] - s[:, 1]) == 1


SORULAR = [
    dict(soru="Kahvede iki zar birlikte atılıyor. Üst yüzlerin toplamının 7 olma olasılığı kaçtır?",
         secenekler=["1/12", "1/9", "1/6", "7/36"], cevap=2, deger=1 / 6,
         aciklama="36 eş olası sonucun 6'sında toplam 7 olur: (1,6), (2,5), (3,4), (4,3), (5,2), (6,1). 6/36 = 1/6.",
         simule=lambda u, n: _zarlar(u, n).sum(axis=1) == 7, ornek=lambda u: "".join(zar_svg(int(d), 52, False, i) for i, d in enumerate(_zarlar(u, 1)[0]))),
    dict(soru="Şelalenin havuzuna üç madeni para atılıyor. En az birinin tura gelme olasılığı kaçtır?",
         secenekler=["1/2", "3/4", "5/8", "7/8"], cevap=3, deger=7 / 8,
         aciklama="Tersini düşün: hiç tura gelmemesi, üçünün de yazı olmasıdır ve olasılığı 1/8'dir. 1 − 1/8 = 7/8.",
         simule=lambda u, n: u.integers(0, 2, (n, 3)).any(axis=1), ornek=lambda u: "".join(para_svg(int(t), 50, i) for i, t in enumerate(u.integers(0, 2, 3)))),
    dict(soru="Bir torbada 4 kırmızı, 6 mavi top var. Geri konulmadan art arda iki top çekiliyor. İkisinin de kırmızı olma olasılığı kaçtır?",
         secenekler=["2/15", "4/25", "2/5", "1/6"], cevap=0, deger=2 / 15,
         aciklama="İlk top için 4/10. Kırmızı çıktıysa geriye 9 topun 3'ü kırmızı kalır: 4/10 · 3/9 = 12/90 = 2/15.",
         simule=_iki_top, ornek=_iki_top_ornek),
    dict(soru="52 kartlık desteden bir kart çekiliyor. Kartın kupa ya da papaz (P) olma olasılığı kaçtır?",
         secenekler=["17/52", "4/13", "1/4", "1/13"], cevap=1, deger=4 / 13,
         aciklama="13 kupa + 4 papaz = 17, ama kupa papazını iki kez saydık. 17 − 1 = 16 ve 16/52 = 4/13.",
         simule=_kart, ornek=_kart_ornek),
    dict(soru="Bir zar atıldı ve sonucun çift olduğu söylendi. Sonucun 4'ten büyük olma olasılığı kaçtır?",
         secenekler=["1/6", "1/2", "1/3", "2/3"], cevap=2, deger=1 / 3,
         aciklama="Çift olduğunu bilince örnek uzay {2, 4, 6}'ya küçülür. Bunlardan yalnızca 6, 4'ten büyüktür: 1/3.",
         simule=_kosullu_zar, ornek=lambda u: "".join(zar_svg(int(2 * d), 52, d == 3, i) for i, d in enumerate(u.integers(1, 4, 5)))),
    dict(soru="Kasabada yağmur yağma olasılığı %30. Postacı yağmurda %50, kuru havada %10 olasılıkla geç kalıyor. Yarın geç kalma olasılığı kaçtır?",
         secenekler=["%22", "%30", "%60", "%15"], cevap=0, deger=.22,
         aciklama="İki yolu ayrı hesaplayıp topla: 0,3 · 0,5 = 0,15 ve 0,7 · 0,1 = 0,07. Toplam 0,22.",
         simule=_gec, ornek=None),
    dict(soru="Ela, Can ve üç arkadaşı bir banka rastgele yan yana oturuyor. Ela ile Can'ın yan yana olma olasılığı kaçtır?",
         secenekler=["1/5", "2/5", "1/2", "1/4"], cevap=1, deger=2 / 5,
         aciklama="İkisini tek kişi say: 4! sıralama, kendi aralarında 2 yer değiştirme. 2 · 24 / 120 = 2/5.",
         simule=_yan_yana, ornek=None),
    dict(soru="Hedefi Defne 1/2, Mert 2/3 olasılıkla vuruyor. Birer atış yaptıklarında hedefin en az bir kez vurulma olasılığı kaçtır?",
         secenekler=["1/3", "2/3", "7/6", "5/6"], cevap=3, deger=5 / 6,
         aciklama="İkisinin de ıskalaması 1/2 · 1/3 = 1/6. Öyleyse en az bir isabet 1 − 1/6 = 5/6. (7/6 olamaz: olasılık 1'i geçmez.)",
         simule=lambda u, n: (u.random(n) < .5) | (u.random(n) < 2 / 3), ornek=None),
    dict(soru="Yürüyüş kulübünde 5 kadın, 4 erkek var. Rastgele seçilen 3 kişilik ekipte tam 2 kadın bulunma olasılığı kaçtır?",
         secenekler=["5/21", "10/21", "2/3", "5/9"], cevap=1, deger=10 / 21,
         aciklama="Kadınlar C(5,2) = 10, erkek C(4,1) = 4 yolla seçilir. Bütün ekipler C(9,3) = 84. 40/84 = 10/21.",
         simule=_ekip, ornek=None),
    dict(soru="Bir para art arda 4 kez atılıyor. Tam 2 tura gelme olasılığı kaçtır?",
         secenekler=["1/2", "1/4", "5/16", "3/8"], cevap=3, deger=3 / 8,
         aciklama="Turaların yerini C(4,2) = 6 yolla seçersin, toplam 2⁴ = 16 sonuç var. 6/16 = 3/8. Ortalama 2 tura beklemek, tam 2 tura gelmesini garanti etmez.",
         simule=lambda u, n: u.integers(0, 2, (n, 4)).sum(axis=1) == 2, ornek=lambda u: "".join(para_svg(int(t), 50, i) for i, t in enumerate(u.integers(0, 2, 4)))),
    dict(soru="40 kişilik sınıfta 24 öğrenci satranç, 15 öğrenci müzik kulübünde; 9 öğrenci ikisinde de var. Müzik kulübünden seçilen birinin satranç kulübünde de olma olasılığı kaçtır?",
         secenekler=["3/5", "3/8", "9/40", "5/8"], cevap=0, deger=3 / 5,
         aciklama="Öğrencinin müzik kulübünden olduğunu biliyoruz, örnek uzay 15 kişidir. Bunların 9'u satranç da oynuyor: 9/15 = 3/5.",
         simule=lambda u, n: u.integers(0, 15, n) < 9, ornek=None),
    dict(soru="0, 1, 2, 3, 4 rakamlarıyla yazılan rakamları farklı üç basamaklı sayılardan biri rastgele seçiliyor. Sayının çift olma olasılığı kaçtır?",
         secenekler=["3/5", "1/2", "5/8", "2/3"], cevap=2, deger=5 / 8,
         aciklama="Toplam 4 · 4 · 3 = 48 sayı var (sıfır başa gelemez). 0 ile bitenler 4 · 3 = 12, 2 ya da 4 ile bitenler 2 · 3 · 3 = 18. 30/48 = 5/8.",
         simule=_uc_basamak, ornek=None),
    dict(soru="Ekmeklerin %60'ını birinci, %40'ını ikinci fırın pişiriyor. Birinci fırın ekmeklerin %5'ini, ikinci fırın %10'unu yakıyor. Yanık bir ekmeğin ikinci fırından çıkmış olma olasılığı kaçtır?",
         secenekler=["2/5", "4/7", "1/10", "2/3"], cevap=1, deger=4 / 7,
         aciklama="100 ekmekte birinci fırından 60 · 0,05 = 3, ikinciden 40 · 0,10 = 4 yanık beklenir. 7 yanığın 4'ü ikinci fırındandır: 4/7.",
         simule=_firin, ornek=None),
    dict(soru="Yarıçapı 10 cm olan daire biçimli bir hedefe rastgele bir ok saplanıyor. Okun merkeze 5 cm'den yakın olma olasılığı kaçtır?",
         secenekler=["1/2", "1/3", "1/5", "1/4"], cevap=3, deger=1 / 4,
         aciklama="Geometrik olasılıkta uzunluklar değil alanlar oranlanır: 25π / 100π = 1/4. Yarıçap yarıya inince alan dörtte bire iner.",
         simule=_hedef, ornek=None),
    dict(soru="Birinci torbada 3 kırmızı 2 mavi, ikinci torbada 1 kırmızı 4 mavi top var. Her torbadan birer top çekiliyor. Topların farklı renkte olma olasılığı kaçtır?",
         secenekler=["14/25", "12/25", "2/25", "11/25"], cevap=0, deger=14 / 25,
         aciklama="Kırmızı–mavi: 3/5 · 4/5 = 12/25. Mavi–kırmızı: 2/5 · 1/5 = 2/25. İki yol ayrık, toplanır: 14/25.",
         simule=_iki_torba, ornek=lambda u: top_svg("kırmızı" if u.random() < .6 else "mavi", 40, 0) + top_svg("kırmızı" if u.random() < .2 else "mavi", 40, 1)),
]


def sinav_madalyasi(dogru):
    """15 soruda 13+ doğru altın, 10+ gümüş, 6+ bronz."""
    from oyun.hesaplama import KACIRDIN, MADALYALAR
    for (madalya, puan), esik in zip(MADALYALAR, (13, 10, 6)):
        if dogru >= esik:
            return madalya, puan
    return KACIRDIN
