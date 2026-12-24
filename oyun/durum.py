"""Oyuncunun durumu: hangi ekranda, kim, kaç puanı ve yıldızı var. Her şey st.session_state'te tutulur."""
import numpy as np
import streamlit as st

from oyun import hesaplama as h
from oyun import modlar as m
from oyun import ses

VARSAYILAN_TOHUM = 42
SIRA = ["zar", "para", "nokta", "can", "kutu", "monty", "sinav"]

# Seri, doğruluk, Sezgi Puanı ve rozet koşulları için tutulan sayılar
ISTATISTIK = dict(seri=0, en_uzun=0, dogru_sayisi=0, cevap_sayisi=0, sezgi=[], bayes_altin=0, monty_cozdu=False,
                  hiz_dogru=0, kusursuz=False, rekor=0, rozetler=[])


def baslat():
    ss = st.session_state
    for ad, deger in dict(ekran="acilis", karakter=None, isim="", konum="zar", tohum=VARSAYILAN_TOHUM, kayitlar=[], yildizlar={},
                          sonuclar={}, yeni_sonuc=None, hepsi_acik=False, bayes=None, bayes_bekliyor=False, bayes_mesaj=None,
                          bayes_rapor=None, bayes_gecmis=[], bayes_karar=None, monty=None, monty_gecmis=[], sinav=None,
                          **ISTATISTIK, efektler=[], efekt_no=0, bildirimler=[], tur=None, duello=None).items():
        ss.setdefault(ad, deger.copy() if isinstance(deger, (list, dict)) else deger)
    ss.setdefault("rng", np.random.default_rng(VARSAYILAN_TOHUM))
    h.uretec_kaynagi_ayarla(lambda: st.session_state.rng)


def git(ekran, konum=None):
    st.session_state.ekran = ekran
    if konum:
        st.session_state.konum = konum


def acik():
    return h.acik_mekanlar(SIRA, st.session_state.yildizlar, st.session_state.hepsi_acik)


def tohum_ayarla(tohum):
    st.session_state.tohum = int(tohum)
    st.session_state.rng = np.random.default_rng(int(tohum))


def toplam_puan():
    return sum(p for _, _, p in st.session_state.kayitlar)


def toplam_yildiz():
    return sum(st.session_state.yildizlar.values())


def kaydet(mekan, madalya, puan):
    """Puanı ve en iyi yıldızı işler; bu sonuçla yeni açılan mekânı (varsa) döndürür."""
    ss = st.session_state
    once = acik()
    ss.kayitlar.append((mekan, madalya, puan))
    ss.yildizlar[mekan] = max(ss.yildizlar.get(mekan, 0), h.yildiz_sayisi(madalya))
    ss.yeni_sonuc = mekan
    yeni = acik() - once
    ss.acilan_mekan = next(iter(yeni), None)
    return ss.acilan_mekan


def cevap_isle(dogru, sezgi=None):
    """Bir cevabı seriye ve doğruluk oranına işler, rozetleri denetler.

    Doğru = tahmin oyunlarında en az bronz, sorularda doğru şık.
    sezgi: yalnızca tahmin oyunlarında, tahminin 0-100 puanı.
    """
    ss = st.session_state
    ss.seri, ss.en_uzun = m.seri_isle(ss.seri, ss.en_uzun, dogru)
    ss.cevap_sayisi += 1
    ss.dogru_sayisi += bool(dogru)
    if sezgi is not None:
        ss.sezgi.append(sezgi)
    ses.ekle("dogru" if dogru else "yanlis")
    rozetleri_denetle()


def tahmin_isle(mekan, hata, esikler, oran=None):
    """Tahminin madalyasını verir ve bütün kayıtları tutar. oran = hata / bronz eşiği."""
    madalya, puan = h.madalya_ver(hata, esikler)
    kaydet(mekan, madalya, puan)
    yildiz = h.yildiz_sayisi(madalya)
    ss = st.session_state
    ss.bayes_altin += mekan == "kutu" and yildiz == 3
    ss.monty_cozdu |= mekan == "monty" and yildiz >= 2
    cevap_isle(yildiz >= 1, m.tahmin_puani(hata / esikler[-1] if oran is None else oran))
    return madalya, puan


def rozetleri_denetle():
    ss = st.session_state
    ist = {ad: ss[ad] for ad in ISTATISTIK} | {"yildizli_mekan": sum(v > 0 for v in ss.yildizlar.values())}
    for ad in m.rozet_kontrol(ist):
        if ad not in ss.rozetler:
            ss.rozetler.append(ad)
            ss.bildirimler.append(f"Yeni rozet: **{m.ROZETLER[ad][0]}**")
            ses.ekle("rozet")


def rekor_isle(puan):
    """En yüksek skoru günceller; yeni rekorsa True."""
    ss = st.session_state
    if puan <= ss.rekor:
        return False
    ss.rekor = puan
    ses.ekle("rekor")
    return True


def sifirla():
    ss = st.session_state
    ss.kayitlar, ss.yildizlar, ss.sonuclar, ss.monty_gecmis = [], {}, {}, []
    ss.bayes = ss.monty = ss.sinav = ss.bayes_rapor = ss.bayes_karar = ss.bayes_mesaj = None
    ss.bayes_gecmis, ss.bayes_bekliyor, ss.konum, ss.tur = [], False, "zar", None
    for ad, deger in ISTATISTIK.items():
        ss[ad] = deger.copy() if isinstance(deger, list) else deger
