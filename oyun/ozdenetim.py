"""Oyunun kendi kendini sınaması: hem pytest hem de Öğretmen Notları ekranı kullanır."""
import numpy as np

from oyun.hesaplama import (DAGILIMLAR, KACIRDIN, MADALYALAR, SEKILLER, GirdiHatasi, KutuOyunu, MontyHall,
                            acik_mekanlar, bayes_guncelle, hata_egrisi, isim_dogrula, kalici_giris, kesin_alan,
                            madalya_ver, monte_carlo_alan, monty_simule, olasilik_dogrula, ornek_ortalamalari,
                            para_at, seviye, teorik_ortalama_std, yildiz_sayisi, zar_simule)
from oyun.sorular import SORULAR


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

    # Monty Hall
    kal, degistir = monty_simule(200_000, t)
    assert abs(kal.mean() - 1 / 3) < 0.01 and abs(degistir.mean() - 2 / 3) < 0.01
    for _ in range(300):
        o = MontyHall(t)
        acilan = o.cadir_sec(int(t.integers(1, 4)))
        assert acilan not in (o.secim, o.odul)
        assert o.karar_ver(True) == (o.secim != o.odul)
    sonuc.append("Monty Hall")

    # Yıldızlar, kilitler, isim
    assert [yildiz_sayisi(m) for m, _ in MADALYALAR] == [3, 2, 1] and yildiz_sayisi(KACIRDIN[0]) == 0
    assert acik_mekanlar(["a", "b", "c"], {}) == {"a"}
    assert acik_mekanlar(["a", "b", "c"], {"a": 1}) == {"a", "b"}
    assert acik_mekanlar(["a", "b", "c"], {}, True) == {"a", "b", "c"}
    assert isim_dogrula("  Elif  Naz ") == "Elif Naz"
    for kotu in ("", "   ", "x" * 21):
        try:
            isim_dogrula(kotu)
            raise AssertionError("Geçersiz isim kabul edildi")
        except GirdiHatasi:
            pass
    sonuc.append("Yıldızlar, kilitler ve isim")

    # Sınav soruları: simülasyon, yazılan cevabı doğruluyor mu?
    for s in SORULAR:
        assert abs(s["simule"](t, 200_000).mean() - s["deger"]) < 0.01, s["soru"]
    sonuc.append("Sınav soruları")
    return sonuc
