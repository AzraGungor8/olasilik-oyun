"""Mekân dışındaki oyun ekranları: Yarış Kulübesi, Düello İskelesi ve oyuncunun defteri."""
import html
import time

import plotly.graph_objects as go
import streamlit as st

from oyun import arayuz as a
from oyun import cizimler as c
from oyun import durum as d
from oyun import hesaplama as h
from oyun import modlar as m
from oyun import veri
from oyun.sorular import SORULAR


def _isim():
    return html.escape(st.session_state.isim)


def _siklar(soru, anahtar, on_click, no):
    """Dört şıkkı yan yana düğme olarak çizer."""
    a.yaz(f'<div class="soru">{soru["soru"]}</div>')
    for i, sutun in enumerate(st.columns(4)):
        sutun.button(soru["secenekler"][i], key=f"{anahtar}_{no}_{i}", on_click=on_click, args=(no, i), width="stretch")


# ---------------------------------------------------------------------
# Yarış Kulübesi: Zamana Karşı ve Zorluk turları
# ---------------------------------------------------------------------
def _tur_basla(mod):
    """mod: 'zaman' ya da bir zorluk adı."""
    ss = st.session_state
    yaris = m.Yaris(time.time()) if mod == "zaman" else None
    zorluk = m.yaris_zorlugu(0) if yaris else mod
    ss.tur = dict(mod=mod, yaris=yaris, no=0, dogru=0, puan=0, seri=0, geri=None, bitti=False, rekor=False, soru=m.hizli_soru(h.rng(), zorluk))


def _tur_bitir():
    ss = st.session_state
    t = ss.tur
    if t["bitti"]:
        return
    t["bitti"], t["rekor"] = True, t["puan"] > 0 and d.rekor_isle(t["puan"])
    if t["mod"] == "zaman":
        ss.hiz_dogru = max(ss.hiz_dogru, t["dogru"])
    else:
        ss.kusursuz |= t["dogru"] == m.TUR_SORUSU
    d.rozetleri_denetle()


def _tur_cevapla(no, i):
    ss = st.session_state
    t = ss.tur
    if not t or t["bitti"] or no != t["no"]:  # eski ekrandan gelen ikinci tıklama sayılmaz
        return
    soru = t["soru"]
    dogru = i == soru["cevap"]
    if t["yaris"] and not t["yaris"].cevap(dogru, time.time()):
        _tur_bitir()
        return
    t["seri"] = t["seri"] + 1 if dogru else 0
    puan = m.soru_puani(soru["zorluk"], t["seri"]) if dogru else 0
    t["dogru"] += dogru
    t["puan"] += puan
    t["no"] += 1
    t["geri"] = dict(dogru=dogru, puan=puan, cevap=soru["secenekler"][soru["cevap"]], aciklama=soru["aciklama"])
    d.cevap_isle(dogru)
    if not t["yaris"] and t["no"] == m.TUR_SORUSU:
        _tur_bitir()
    else:
        t["soru"] = m.hizli_soru(h.rng(), m.yaris_zorlugu(t["no"]) if t["yaris"] else t["mod"], soru["soru"])


def _tur_kapat():
    st.session_state.tur = None


@st.fragment(run_every=1)
def _sure_goster():
    """Saniyede bir yalnızca bu parça yenilenir; kalan süre her seferinde sunucu saatinden okunur."""
    t = st.session_state.tur
    if not t or t["bitti"]:
        return
    kalan = t["yaris"].kalan(time.time())
    a.sayac(kalan, m.YARIS_SURESI)
    if kalan <= 0:
        _tur_bitir()
        st.rerun()


def _geri_bildirim(g):
    if not g:
        return
    if g["dogru"]:
        a.yaz(f'<p class="geri">Doğru{f", +{g['puan']} puan" if g["puan"] else ""}{a.seri_yaz()}</p>')
    else:
        a.yaz(f'<p class="geri yanlis titre">Doğrusu {g["cevap"]}. {g["aciklama"]}</p>')


def yaris():
    ss = st.session_state
    t = ss.tur
    if t and t["yaris"] and not t["bitti"] and t["yaris"].kalan(time.time()) <= 0:
        _tur_bitir()
    if not t:
        a.sahne("yaris", f"Haritada süre yoktu, {_isim()}. Burada istersen var. Sorular her turda yeniden üretilir; ezber işe yaramaz.")
        sol, sag = st.columns(2, gap="medium")
        with sol, st.container(key="kagit_zaman"):
            st.markdown("## Zamana Karşı")
            st.markdown(f"{m.YARIS_SURESI} saniyen var. Her doğru **+{m.EK_SURE} saniye** kazandırır, sorular giderek zorlaşır.")
            st.markdown("Süreyi sunucu tutar: ekranı yenilemek zaman kazandırmaz.")
            st.button("Süreyi başlat", on_click=_tur_basla, args=("zaman",), type="primary", width="stretch")
            st.markdown(f"En yüksek skorun: **{ss.rekor}**" if ss.rekor else "Henüz skorun yok.")
        with sag, st.container(key="kagit_zorluk"):
            st.markdown("## Zorluk turu")
            st.markdown(f"{m.TUR_SORUSU} soru, süre yok. Hatasız bitirirsen **Kusursuz Bölüm** rozeti senin.")
            for ad, (baslik, konu, puan) in m.ZORLUKLAR.items():
                st.button(f"{baslik}: {konu}", key=f"zorluk_{ad}", on_click=_tur_basla, args=(ad,), width="stretch")
            st.markdown("Kolay soru 10, orta 15, zor 20 puan. Seri sürdükçe her soruya 10 puana kadar ek gelir.")
        return
    with st.container(key="kagit_tur"):
        if t["bitti"]:
            st.markdown(f"## {'Yeni rekor' if t['rekor'] else 'Süre doldu' if t['yaris'] else 'Tur bitti'}")
            a.olculer(("Skor", t["puan"]), ("Doğru", f"{t['dogru']} / {t['no']}"), ("En yüksek skor", ss.rekor), ("En uzun seri", ss.en_uzun))
            _geri_bildirim(t["geri"])
            c1, c2 = st.columns(2)
            c1.button("Bir tur daha", on_click=_tur_basla, args=(t["mod"],), type="primary", width="stretch")
            c2.button("Modlara dön", on_click=_tur_kapat, width="stretch")
            return
        if t["yaris"]:
            _sure_goster()
        else:
            st.progress(t["no"] / m.TUR_SORUSU, text=f"{m.ZORLUKLAR[t['mod']][0]} tur, soru {t['no'] + 1} / {m.TUR_SORUSU}")
        a.olculer(("Skor", t["puan"]), ("Doğru", t["dogru"]), ("Seri", t["seri"]))
        _siklar(t["soru"], "tur", _tur_cevapla, t["no"])
        _geri_bildirim(t["geri"])
        st.button("Turu bırak", on_click=_tur_bitir)


# ---------------------------------------------------------------------
# Düello İskelesi: Sınıf Düellosu
# ---------------------------------------------------------------------
def _duello_kapat():
    st.session_state.duello = None


def _oda_kur():
    n = st.session_state.duello_soru
    kod = veri.oda_kur(h.rng().permutation(len(SORULAR))[:n])
    st.session_state.duello = dict(rol="ogretmen", kod=kod)


def _odaya_gir():
    ss = st.session_state
    try:
        kod, ad, no = veri.katil(ss.duello_kod, ss.duello_ad)
    except h.GirdiHatasi as e:
        ss.duello_uyari = str(e)
    else:
        ss.duello_uyari = None
        ss.duello = dict(rol="oyuncu", kod=kod, ad=ad, no=no, geri=None)


def _duello_cevapla(no, i):
    x = st.session_state.duello
    if no != x["no"]:
        return
    oda = veri.oda_getir(x["kod"])
    if not oda or oda["durum"] != "basladi":  # öğretmen bitirdiyse ekran kendiliğinden sonuçlara geçer
        return
    soru = SORULAR[oda["sorular"][no]]
    dogru = i == soru["cevap"]
    if veri.cevap_yaz(x["kod"], x["ad"], no, dogru):
        d.cevap_isle(dogru)
        x["geri"] = dict(dogru=dogru, puan=0, cevap=soru["secenekler"][soru["cevap"]], aciklama=soru["aciklama"])
    x["no"] += 1


@st.fragment(run_every=2)
def _canli(durum):
    """Tabloyu iki saniyede bir yeniler; odanın durumu değişince bütün ekranı tazeler."""
    x = st.session_state.duello
    if not x:
        return
    if x["rol"] == "oyuncu":
        veri.goruldu(x["kod"], x["ad"])
    oda = veri.oda_getir(x["kod"])
    if not oda or oda["durum"] != durum:
        st.rerun()
    liste = veri.siralama(x["kod"])
    if liste:
        a.liderlik(liste, len(oda["sorular"]), x.get("ad"))
    else:
        st.markdown("Henüz kimse katılmadı.")


def _duello_giris():
    ss = st.session_state
    a.sahne("duello", f"Aynı sorular, aynı anda, bütün sınıf. Sezgin arkadaşlarınınkine karşı nasıl duruyor, {_isim()}?")
    sol, sag = st.columns(2, gap="medium")
    with sol, st.container(key="kagit_katil"):
        st.markdown("## Odaya katıl")
        with st.form("duello_form"):
            st.text_input("Oda kodu", key="duello_kod", max_chars=4, placeholder="4 rakam")
            st.text_input("Takma ad", key="duello_ad", max_chars=16, placeholder="Gerçek adını yazman gerekmez")
            st.form_submit_button("Katıl", on_click=_odaya_gir, type="primary", width="stretch")
        if ss.get("duello_uyari"):
            st.warning(ss.duello_uyari)
    with sag, st.container(key="kagit_kur"):
        st.markdown("## Öğretmen: oda aç")
        st.markdown("Sorular Ustalar Kütüphanesi'nden rastgele seçilir. Kodu tahtaya yazın, sınıf hazır olunca düelloyu başlatın.")
        st.selectbox("Soru sayısı", [5, 10, 15], index=1, key="duello_soru")
        st.button("Oda kodu üret", on_click=_oda_kur, type="primary", width="stretch")
        st.markdown("Takma ad dışında bilgi toplanmaz. Odalar bir gün sonra silinir.")


def duello():
    ss = st.session_state
    x = ss.duello
    if not x:
        _duello_giris()
        return
    oda = veri.oda_getir(x["kod"])
    if not oda:
        with st.container(key="kagit_yok"):
            st.warning("Bu oda artık yok. Sunucu yeniden başlamış olabilir; yeni bir oda açın.")
            st.button("Geri dön", on_click=_duello_kapat, type="primary")
        return
    n, durum, ogretmen = len(oda["sorular"]), oda["durum"], x["rol"] == "ogretmen"
    sol, sag = st.columns([1, 1] if ogretmen or durum != "basladi" else [3, 2], gap="medium")
    with sol, st.container(key="kagit_oda"):
        if ogretmen:
            st.markdown(f"## {({'bekliyor': 'Oda açık', 'basladi': 'Düello sürüyor', 'bitti': 'Düello bitti'})[durum]}")
            a.yaz(f'<div class="kod">{x["kod"]}</div>')
            if durum == "bekliyor":
                st.markdown(f"Öğrenciler **Düello İskelesi**'nde bu kodu yazsın. {n} soru hazır.")
                st.button("Düelloyu başlat", on_click=veri.durum_yaz, args=(x["kod"], "basladi"), type="primary", width="stretch")
            elif durum == "basladi":
                st.markdown("Herkes kendi hızında ilerler. Eşitlikte önce bitiren öndedir.")
                st.button("Düelloyu bitir", on_click=veri.durum_yaz, args=(x["kod"], "bitti"), type="primary", width="stretch")
            st.button("Odadan çık", on_click=_duello_kapat, width="stretch")
        elif durum == "bekliyor":
            st.markdown(f"## Hazırsın, {html.escape(x['ad'])}\nÖğretmenin düelloyu başlatınca sorular kendiliğinden gelecek.")
        elif durum == "basladi" and x["no"] < n:
            st.progress(x["no"] / n, text=f"Soru {x['no'] + 1} / {n}")
            _siklar(SORULAR[oda["sorular"][x["no"]]], "duello", _duello_cevapla, x["no"])
            _geri_bildirim(x["geri"])
        else:
            liste = veri.siralama(x["kod"])
            yer = next((i for i, s in enumerate(liste, 1) if s["ad"] == x["ad"]), len(liste))
            st.markdown(f"## {'Sorular bitti' if durum == 'basladi' else 'Düello bitti'}")
            st.markdown("Arkadaşların hâlâ çözüyor olabilir; tablo canlı güncellenir." if durum == "basladi" else f"Sıralaman: **{yer}.** Çözümlere aşağıdan bakabilirsin.")
            _geri_bildirim(x["geri"])
            if durum == "bitti":
                for i, s in enumerate(oda["sorular"], 1):
                    with st.expander(f"{i}. soru: {SORULAR[s]['secenekler'][SORULAR[s]['cevap']]}"):
                        st.markdown(f"{SORULAR[s]['soru']}\n\n{SORULAR[s]['aciklama']}")
            st.button("Odadan çık", on_click=_duello_kapat, width="stretch")
    with sag, st.container(key="kagit_tablo"):
        st.markdown("## Liderlik tablosu")
        _canli(durum)


# ---------------------------------------------------------------------
# Defter: Sezgi Puanı, istatistikler, Rozet Vitrini
# ---------------------------------------------------------------------
def _sezgi_grafigi(puanlar):
    y = m.sezgi_gecmisi(puanlar)
    x = list(range(1, len(y) + 1))
    fig = go.Figure(go.Scatter(x=x, y=puanlar, mode="markers", name="Tek tahmin", marker=dict(size=9, color=c.MAVI, opacity=.75), hovertemplate="%{x}. tahmin: %{y:.0f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="Sezgi Puanı", line=dict(color=c.MERCAN_KOYU, width=3.4), marker=dict(size=7), hovertemplate="Sezgi Puanı: %{y:.0f}<extra></extra>"))
    fig.update_xaxes(title="Tahmin", range=[.5, max(5, len(y)) + .5], tickformat="d", nticks=8)
    fig.update_yaxes(range=[-4, 104])
    return fig


def profil():
    ss = st.session_state
    sol, sag = st.columns([2, 3], gap="medium")
    with sol, st.container(key="kagit_defter"):
        a.yaz(f'<div class="sonuc">{a.yuz(ss.karakter, 92)}<div><h2>{_isim()}</h2><p>{h.seviye(d.toplam_puan()).split()[0]}, {d.toplam_puan()} puan</p></div></div>')
        oran = f"%{100 * ss.dogru_sayisi / ss.cevap_sayisi:.0f}" if ss.cevap_sayisi else "–"
        a.olculer(("Doğruluk", oran), ("Cevap", ss.cevap_sayisi), ("Seri", ss.seri), ("En uzun seri", ss.en_uzun), ("En yüksek skor", ss.rekor), ("Yıldız", f"{d.toplam_yildiz()} / {3 * len(d.SIRA)}"))
        st.markdown("Doğru sayılan: tahmin oyunlarında en az bronz, sorularda doğru şık.")
    with sag, st.container(key="kagit_sezgi"):
        st.markdown("## Sezgi Puanı")
        if not ss.sezgi:
            a.bekleme(c.egri_svg(), "Henüz tahmin yok. Haritadaki bir tahmin oyununu oyna, gelişimin burada çizilmeye başlasın.")
        else:
            a.yaz(f'<div class="sezgi">{m.sezgi_puani(ss.sezgi):.0f}</div><p class="sezgi-cumle">{m.sezgi_cumlesi(ss.sezgi)}</p>')
            a.grafik(_sezgi_grafigi(ss.sezgi), 300)
            with st.expander("Bu puan nasıl hesaplanıyor?"):
                st.markdown("Her tahminin hatası, o oyunun bronz eşiğine bölünür. Kusursuz tahmin 100, tam bronz sınırı 50, sınırın iki katı ve ötesi 0 puandır. "
                            "Sezgi Puanı bunların ağırlıklı ortalamasıdır: son tahmin en çok, her önceki tahmin %20 daha az sayılır.")
    with st.container(key="kagit_vitrin"):
        st.markdown("## Rozet Vitrini")
        st.markdown(f"{len(ss.rozetler)} / {len(m.ROZETLER)} rozet kazandın.")
        a.rozet_vitrini(ss.rozetler)
