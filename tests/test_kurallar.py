"""Seri, Sezgi Puanı, süre, rozet, hızlı soru ve oda kurallarının testleri (arayüzsüz)."""
import numpy as np
import pytest

from oyun import modlar as m
from oyun import veri
from oyun.hesaplama import GirdiHatasi
from oyun.sorular import SORULAR, sinav_madalyasi


def test_seri():
    seri = en_uzun = 0
    for dogru, beklenen in zip([1, 1, 1, 0, 1, 1], [(1, 1), (2, 2), (3, 3), (0, 3), (1, 3), (2, 3)]):
        seri, en_uzun = m.seri_isle(seri, en_uzun, dogru)
        assert (seri, en_uzun) == beklenen


def test_tahmin_puani():
    assert [m.tahmin_puani(x) for x in (0, .5, 1, 2, 9)] == [100, 75, 50, 0, 0]


def test_sezgi_puani():
    assert m.sezgi_puani([]) is None and m.sezgi_puani([70]) == 70
    assert m.sezgi_puani([0, 100]) == pytest.approx(100 / 1.8)
    assert m.sezgi_puani([0, 0, 100, 100]) > 50 > m.sezgi_puani([100, 100, 0, 0])  # son tahminler ağır basar
    assert len(m.sezgi_gecmisi([10, 20, 30])) == 3


def test_sezgi_cumlesi():
    assert "3 tahmin daha" in m.sezgi_cumlesi([50])
    assert m.sezgi_cumlesi([40, 40, 40, 100]) == "Olasılık sezgin %40'tan %60'a çıktı."
    assert "indi" in m.sezgi_cumlesi([90, 90, 90, 0]) and "sabit" in m.sezgi_cumlesi([60] * 5)
    assert m._ek(75, m._YONELME) == "e" and m._ek(60, m._YONELME) == "a" and m._ek(100, m._AYRILMA) == "den"
    assert all(m._ek(i, t) for i in range(101) for t in (m._YONELME, m._AYRILMA))


def test_yaris_suresi():
    y = m.Yaris(100)
    assert y.kalan(100) == 60 and y.kalan(130) == 30 and y.kalan(500) == 0
    assert y.cevap(False, 110) and y.bitis == 160
    assert y.cevap(True, 110) and y.bitis == 165
    assert not y.cevap(True, 165) and y.bitis == 165


@pytest.mark.parametrize("rozet, alan, az, tam", [("seri5", "en_uzun", 4, 5), ("seri10", "en_uzun", 9, 10), ("bayes", "bayes_altin", 2, 3), ("monty", "monty_cozdu", False, True),
                                                  ("hiz", "hiz_dogru", 9, 10), ("kusursuz", "kusursuz", False, True), ("kasif", "yildizli_mekan", 6, 7)])
def test_rozet_kosullari(rozet, alan, az, tam):
    bos = dict(en_uzun=0, bayes_altin=0, monty_cozdu=False, hiz_dogru=0, kusursuz=False, yildizli_mekan=0)
    assert m.rozet_kontrol(bos) == []
    assert rozet not in m.rozet_kontrol(bos | {alan: az}) and rozet in m.rozet_kontrol(bos | {alan: tam})


def test_soru_puani():
    assert m.soru_puani("kolay", 1) == 10 and m.soru_puani("zor", 3) == 24 and m.soru_puani("orta", 50) == 25


@pytest.mark.parametrize("no", range(15))
def test_sinav_sorusu_simulasyonla(no):
    """Yazılan cevap, 400.000 denemelik simülasyonla ve işaretli şıkla uyuşmalı."""
    s = SORULAR[no]
    dizi = s["simule"](np.random.default_rng(no), 400_000)
    assert len(dizi) == 400_000 and abs(dizi.mean() - s["deger"]) < .004
    sik = s["secenekler"][s["cevap"]]
    deger = float(sik[1:]) / 100 if sik[0] == "%" else int(sik.split("/")[0]) / int(sik.split("/")[1])
    assert deger == pytest.approx(s["deger"]) and len(set(s["secenekler"])) == 4
    assert len(s["simule"](np.random.default_rng(1), 3000)) == 3000


def test_sinav_sayisi_ve_madalya():
    assert len(SORULAR) == 15 and len({s["soru"] for s in SORULAR}) == 15
    assert [sinav_madalyasi(i)[1] for i in (5, 6, 10, 13, 15)] == [0, 3, 6, 10, 10]


@pytest.mark.parametrize("zorluk, sira", [(z, i) for z, k in m.KALIPLAR.items() for i in range(len(k))])
def test_hizli_soru_kaliplari(zorluk, sira):
    """Her kalıbın farklı sayılarla ürettiği cevaplar simülasyonla uyuşmalı."""
    u = np.random.default_rng(10 * sira + len(zorluk))
    for _ in range(15):
        s = m.KALIPLAR[zorluk][sira](u)
        dizi = s["simule"](u, 40_000)
        gozlenen = dizi.std() if s["olcu"] == "sapma" else dizi.mean()
        assert abs(gozlenen - s["deger"]) < max(.013, .02 * s["deger"]), s["soru"]
        assert len(set(s["secenekler"])) == 4 and s["secenekler"][s["cevap"]] == m._yaz(m.Fraction(s["deger"]).limit_denominator(2000))


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("OYUN_VERI", str(tmp_path / "duello.db"))


def test_oda_kodu(db):
    u = np.random.default_rng(3)
    kodlar = {veri.oda_kur([0, 1], u) for _ in range(300)}
    assert len(kodlar) == 300 and all(len(k) == 4 and k.isdigit() for k in kodlar)
    for kotu in ("", None, "12", "12345", "12a4", "١٢٣٤"):
        with pytest.raises(GirdiHatasi, match="4 rakam"):
            veri.katil(kotu, "Ada")
    bos = next(str(k) for k in range(1000, 9999) if str(k) not in kodlar)
    with pytest.raises(GirdiHatasi, match="bir oda yok"):
        veri.katil(bos, "Ada")


def test_takma_ad(db):
    kod = veri.oda_kur([0], simdi=1000)
    veri.katil(kod, "IŞIK", simdi=1000)
    with pytest.raises(GirdiHatasi, match="kullanılıyor"):
        veri.katil(kod, " ışık ", simdi=1005)
    veri.katil(kod, "ışık", simdi=1030)  # sayfası yenilenen oyuncu geri dönebilir
    for kotu in ("", "a", "x" * 17):
        with pytest.raises(GirdiHatasi, match="Takma ad"):
            veri.katil(kod, kotu)


def test_cevap_ve_siralama(db):
    kod = veri.oda_kur([4, 5, 6], simdi=0.5)
    for ad in ("Ada", "Bora", "Cem"):
        veri.katil(kod, ad, simdi=1)
    assert not veri.cevap_yaz(kod, "Ada", 0, True, 2)  # düello başlamadan cevap yazılmaz
    veri.durum_yaz(kod, "basladi", 10)
    assert veri.cevap_yaz(kod, "Ada", 0, True, 20) and not veri.cevap_yaz(kod, "Ada", 0, True, 21)  # ikinci tıklama sayılmaz
    veri.cevap_yaz(kod, "Bora", 0, True, 15)
    veri.cevap_yaz(kod, "Cem", 0, False, 12)
    assert [(s["ad"], s["dogru"], s["sure"]) for s in veri.siralama(kod)] == [("Bora", 1, 5), ("Ada", 1, 10), ("Cem", 0, 2)]
    veri.durum_yaz(kod, "bitti")
    assert not veri.cevap_yaz(kod, "Ada", 1, True)
    with pytest.raises(GirdiHatasi, match="bitti"):
        veri.katil(kod, "Dila")


def test_eski_oda_silinir(db):
    eski = veri.oda_kur([0], np.random.default_rng(1), simdi=1000)
    veri.katil(eski, "Ada", simdi=1000)
    veri.oda_kur([0], np.random.default_rng(2), simdi=1000 + veri.ODA_OMRU + 1)
    assert veri.oda_getir(eski) is None and veri.siralama(eski) == []
