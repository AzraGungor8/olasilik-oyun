"""Hesaplama testleri ve bütün ekranların baştan sona oynandığı arayüz testleri."""
import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

os.environ["OYUN_HIZLI"] = "1"
APP = str(Path(__file__).parent.parent / "app.py")


def test_hesaplamalar():
    from oyun.ozdenetim import testleri_calistir
    assert len(testleri_calistir()) == 9


def test_harita_yollari():
    """Her mekândan her mekâna, bağlı noktalar üzerinden bir yol vardır; bütün konumlar haritanın içindedir."""
    from oyun.durum import SIRA
    from oyun.harita import BAGLAR, EK_DURAKLAR, NOKTALAR, yol_bul
    from oyun.harita import MEKANLAR as YEDI
    assert set(SIRA) == set(YEDI)
    MEKANLAR = YEDI | EK_DURAKLAR
    bag = {frozenset((NOKTALAR[a], NOKTALAR[b])) for a, b in BAGLAR}
    for a in MEKANLAR:
        assert all(0 <= v <= 100 for n in MEKANLAR[a]["alan"] + [MEKANLAR[a]["etiket"]] for v in n)
        for b in MEKANLAR:
            yol = [tuple(n) for n in yol_bul(a, b)]
            assert yol[0] == NOKTALAR[MEKANLAR[a]["durak"]] and yol[-1] == NOKTALAR[MEKANLAR[b]["durak"]]
            assert all(frozenset(q) in bag for q in zip(yol, yol[1:]))


def bas(at, metin):
    dugme = next(b for b in at.button if metin in b.label)
    dugme.click().run()
    assert not at.exception, [e.value for e in at.exception]


def tikla(at, anahtar):
    at.button(key=anahtar).click().run()
    assert not at.exception, [e.value for e in at.exception]


def alan(at, metin):
    return next(w for w in at.number_input if metin in w.label)


@pytest.fixture
def oyun():
    at = AppTest.from_file(APP, default_timeout=120).run()
    bas(at, "Yolculuğa başla")
    return at


def yerlestir(at, mekan):
    ss = at.session_state
    ss["karakter"], ss["isim"], ss["ekran"], ss["konum"] = "erkek", "Deniz", "mekan", mekan
    at.run()
    assert not at.exception, [e.value for e in at.exception]


def test_karakter_secimi_ve_isim(oyun):
    bas(oyun, "Kasabaya gir")
    assert "karakter seç" in oyun.warning[0].value
    bas(oyun, "Haritacı olarak")
    bas(oyun, "Kasabaya gir")
    assert "adı olmalı" in oyun.warning[0].value
    oyun.text_input[0].set_value("x" * 21)
    bas(oyun, "Kasabaya gir")
    assert "en fazla 20" in oyun.warning[0].value
    oyun.text_input[0].set_value("<b>Elif</b>")
    bas(oyun, "Kasabaya gir")
    assert oyun.session_state["ekran"] == "harita"
    assert "&lt;b&gt;Elif" in " ".join(m.value for m in oyun.markdown)  # isim HTML olarak çalışmaz


@pytest.mark.parametrize("mekan, etiket, deger, dugme, sonraki", [
    ("zar", "Tahminin", .1667, "Zarı at", "para"), ("para", "Atış numarası", 5000, "Paraları at", "nokta"),
    ("nokta", "Alan tahminin", .7854, "Yağmuru başlat", "can"), ("can", "Standart sapma", .2, "Ölçümleri başlat", "kutu")])
def test_tahmin_oyunlari(oyun, mekan, etiket, deger, dugme, sonraki):
    yerlestir(oyun, mekan)
    bas(oyun, dugme)  # boş tahmin uyarı verir, puan yazılmaz
    assert oyun.warning and not oyun.session_state["kayitlar"]
    alan(oyun, etiket).set_value(deger)
    bas(oyun, dugme)
    assert len(oyun.session_state["kayitlar"]) == 1
    if mekan != "para":  # para yarışının sonucu şansa bağlıdır
        assert oyun.session_state["yildizlar"][mekan] == 3


def test_bayes(oyun):
    yerlestir(oyun, "kutu")
    bas(oyun, "Yeni tur")
    for _ in range(4):
        bas(oyun, "Bir top")
        oyun.slider(key="b_tahmin").set_value(round(100 * oyun.session_state["bayes"].onsel_A))
        bas(oyun, "Tahminimi kaydet")
    assert oyun.session_state["yildizlar"]["kutu"] == 3
    bas(oyun, "Bu A kavanozu")
    assert oyun.session_state["bayes_karar"]
    bas(oyun, "Yeni tur")


def test_monty(oyun):
    yerlestir(oyun, "monty")
    for karar in ("geçiyorum", "kalıyorum"):
        bas(oyun, "2. çadır")
        bas(oyun, karar)
        bas(oyun, "Tekrar oyna")
    oyun.slider[0].set_value(67)
    bas(oyun, "1.000 oyunu")
    assert oyun.session_state["yildizlar"]["monty"] >= 2


def test_sinav_tam_puan(oyun):
    from oyun.sorular import SORULAR
    yerlestir(oyun, "sinav")
    bas(oyun, "Sınava başla")
    for i, s in enumerate(SORULAR):
        oyun.button(key=f"secenek_{i}_{s['cevap']}").click().run()
        bas(oyun, "Simüle et")
        oyun.button(key=f"ileri_{i}").click().run()
        assert not oyun.exception
    assert oyun.session_state["yildizlar"]["sinav"] == 3 and oyun.session_state["kayitlar"][-1][2] == 30


def test_ayarlar_ve_notlar(oyun):
    yerlestir(oyun, "zar")
    oyun.toggle(key="hepsi_acik").set_value(True).run()
    assert oyun.session_state["hepsi_acik"]
    bas(oyun, "Öğretmen notları")
    bas(oyun, "Testleri çalıştır")
    assert "9 test grubunun hepsi geçti" in oyun.success[0].value
    bas(oyun, "Harita")
    assert oyun.session_state["ekran"] == "harita"
    bas(oyun, "Puanları sıfırla")


def test_ayni_tohum_ayni_sonuc():
    sonuc = []
    for _ in range(2):
        at = AppTest.from_file(APP, default_timeout=120).run()
        yerlestir(at, "zar")
        alan(at, "Tahminin").set_value(.17)
        bas(at, "Zarı at")
        sonuc.append(at.session_state["sonuclar"]["zar"]["gercek"])
    assert sonuc[0] == sonuc[1]


def _turu_oyna(at, adet, dogru=True):
    for _ in range(adet):
        t = at.session_state["tur"]
        tikla(at, f"tur_{t['no']}_{t['soru']['cevap'] if dogru else (t['soru']['cevap'] + 1) % 4}")


def test_zorluk_turu_seri_ve_rozetler(oyun):
    yerlestir(oyun, "yaris")
    tikla(oyun, "zorluk_kolay")
    _turu_oyna(oyun, 10)
    ss = oyun.session_state
    assert ss["tur"]["bitti"] and ss["tur"]["dogru"] == 10 and ss["seri"] == ss["en_uzun"] == 10
    assert set(ss["rozetler"]) == {"seri5", "seri10", "kusursuz"}
    assert ss["rekor"] == ss["tur"]["puan"] == 10 * 10 + 0 + 2 + 4 + 6 + 8 + 5 * 10
    bas(oyun, "Bir tur daha")
    _turu_oyna(oyun, 1, dogru=False)
    assert ss["seri"] == 0 and ss["en_uzun"] == 10
    bas(oyun, "Turu bırak")
    assert ss["rekor"] == 170  # düşük skor rekoru bozmaz


def test_zamana_karsi_suresi(oyun, monkeypatch):
    """Süre sunucu saatiyle akar: doğru +5 sn verir, yenileme ve yanlış cevap vermez."""
    import time
    saat = [1000.]
    monkeypatch.setattr("oyun.ekranlar.time", type("S", (), {"time": staticmethod(lambda: saat[0])}))
    assert time.time() > 1e9
    yerlestir(oyun, "yaris")
    bas(oyun, "Süreyi başlat")
    y = oyun.session_state["tur"]["yaris"]
    assert y.bitis == 1060
    for _ in range(3):
        saat[0] += 5
        oyun.run()
    assert y.bitis == 1060
    _turu_oyna(oyun, 1, dogru=False)
    assert oyun.session_state["tur"]["yaris"].bitis == 1060
    _turu_oyna(oyun, 1)
    assert oyun.session_state["tur"]["yaris"].bitis == 1065
    saat[0] = 1065
    onceki = oyun.session_state["tur"]["dogru"]
    _turu_oyna(oyun, 1)  # süre dolduktan sonra gelen doğru cevap sayılmaz
    assert oyun.session_state["tur"]["bitti"] and oyun.session_state["tur"]["dogru"] == onceki


def test_profil(oyun):
    yerlestir(oyun, "zar")
    for deger in (.9, .5, .4, .17, .1667):
        alan(oyun, "Tahminin").set_value(deger)
        bas(oyun, "Zarı at")
    bas(oyun, "Defterim")
    metin = " ".join(m.value for m in oyun.markdown)
    assert "Olasılık sezgin %0'dan %5" in metin and "çıktı" in metin and "2 rozet" not in metin
    assert "Üst üste 5 doğru yap." in metin


def test_duello_iki_oyuncu(tmp_path, monkeypatch):
    from oyun import veri
    from oyun.sorular import SORULAR
    monkeypatch.setenv("OYUN_VERI", str(tmp_path / "d.db"))
    og, bir, iki = (AppTest.from_file(APP, default_timeout=120).run() for _ in range(3))
    for at in (og, bir, iki):
        yerlestir(at, "duello")
    og.selectbox(key="duello_soru").set_value(5).run()
    bas(og, "Oda kodu üret")
    kod = og.session_state["duello"]["kod"]

    def gir(at, k, ad):
        at.text_input(key="duello_kod").set_value(k)
        at.text_input(key="duello_ad").set_value(ad)
        bas(at, "Katıl")
    gir(bir, "12", "Mavi Kare")
    assert "4 rakamdan" in bir.warning[0].value
    gir(bir, "0000", "Mavi Kare")
    assert "bir oda yok" in bir.warning[0].value
    gir(bir, kod, "Mavi Kare")
    gir(iki, kod, "mavi kare")
    assert "kullanılıyor" in iki.warning[0].value
    gir(iki, kod, "<b>Işık</b>")
    bas(og, "Düelloyu başlat")
    sorular = veri.oda_getir(kod)["sorular"]
    for at, dogru in ((bir, True), (iki, False)):
        at.run()
        for no, s in enumerate(sorular):
            tikla(at, f"duello_{no}_{(SORULAR[s]['cevap'] + (not dogru)) % 4}")
        assert "Sorular bitti" in " ".join(m.value for m in at.markdown)
    assert [(s["ad"], s["dogru"], s["cevap"]) for s in veri.siralama(kod)] == [("Mavi Kare", 5, 5), ("<b>Işık</b>", 0, 5)]
    og.run()
    assert "&lt;b&gt;Işık" in " ".join(m.value for m in og.markdown)  # takma ad HTML olarak çalışmaz
    bas(og, "Düelloyu bitir")
    bir.run()
    assert "Düello bitti" in " ".join(m.value for m in bir.markdown)
