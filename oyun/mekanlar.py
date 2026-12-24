"""Kasabadaki yedi mekânın oyun ekranları."""
import html
import re

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy import stats

from oyun import arayuz as a
from oyun import cizimler as c
from oyun import durum as d
from oyun import hesaplama as h
from oyun import ses
from oyun.sorular import SORULAR, sinav_madalyasi

ORAN = [5, 7]


def _isim():
    return html.escape(st.session_state.isim)


def _soz(mekan, giris):
    """Son sonuca göre kısa değerlendirme; henüz oynanmadıysa giriş cümlesi."""
    s = st.session_state.sonuclar.get(mekan)
    return a.tepki(s["madalya"]) if s and s.get("madalya") else giris


def _nokta(sayi):
    return f"{sayi:,}".replace(",", ".")


# ---------------------------------------------------------------------
# Zar Kahvesi
# ---------------------------------------------------------------------
def _zar_grafigi(s):
    k = len(s["frekans"])
    fig = go.Figure(go.Bar(x=list(range(1, k + 1)), y=s["frekans"], name="Gözlenen", showlegend=False,
                           marker=dict(color=[c.MERCAN if i == s["hedef"] - 1 else c.MAVI for i in range(k)], line=dict(width=1, color=c.MUREKKEP)),
                           hovertemplate="Yüz %{x}: %{y:.4f}<extra></extra>"))
    for deger, ad, renk, cizgi in ((1 / k, f"Teorik 1/{k}", c.MUREKKEP, "dash"), (s["tahmin"], "Senin tahminin", c.MERCAN_KOYU, "dot")):
        fig.add_trace(go.Scatter(x=[.5, k + .5], y=[deger, deger], mode="lines", name=ad, line=dict(color=renk, dash=cizgi, width=3.2), hoverinfo="skip"))
    fig.update_xaxes(title="Zarın yüzü", dtick=1, range=[.4, k + .6])
    fig.update_yaxes(title="Gelme oranı")
    return fig


def zar():
    ss = st.session_state
    ust = st.empty()

    def sahnele():
        with ust.container():
            a.sahne("zar", _soz("zar", f"Masada dürüst bir zar var, {_isim()}. Formülü bilmek kolay; asıl soru, bin atışta ne olacağını önceden söyleyebilmek."))

    sahnele()
    sol, sag = st.columns(ORAN, gap="medium")
    with sol, st.container(key="kagit_zar"):
        st.markdown("## Tahmin et, sonra zarı at")
        st.markdown("Adil bir zarda $k$ yüzün her biri aynı olasılıkla gelir:")
        st.latex(r"P(\text{bir yüz}) = \frac{1}{k}")
        st.markdown("Ama masada saydığın oran bundan biraz sapar. Seçtiğin yüz, atışların **kaçta kaçında** gelecek?")
        c1, c2 = st.columns(2)
        k = c1.selectbox("Zarın yüz sayısı", [4, 6, 8, 12], index=1)
        hedef = c2.number_input("Hedef yüz", min_value=1, max_value=k, value=min(6, k), step=1)
        with st.form("zar_form"):
            n = st.slider("Atış sayısı", 1000, 50000, 1000, step=1000)
            tahmin = st.number_input("Tahminin", value=None, step=.01, format="%.4f", placeholder="0 ile 1 arası, örneğin 0.25")
            atildi = st.form_submit_button("Zarı at", type="primary", width="stretch")
        st.markdown("Altın: fark en çok 0,01 · Gümüş: 0,03 · Bronz: 0,06")
        uyari = st.empty()
    with sag, st.container(key="kagit_zar_sonuc"):
        yer = st.empty()
        if atildi:
            try:
                tahmin = h.olasilik_dogrula(tahmin)
            except h.GirdiHatasi as e:
                uyari.warning(str(e))
            else:
                a.zar_bekle(yer)
                atis = h.zar_at(n, k)
                frekans = np.bincount(atis, minlength=k + 1)[1:] / n
                gercek = float(frekans[hedef - 1])
                madalya, puan = d.tahmin_isle("zar", abs(tahmin - gercek), (.01, .03, .06))
                ss.sonuclar["zar"] = dict(frekans=frekans, hedef=hedef, tahmin=tahmin, n=n, ilk=atis[:10], gercek=gercek, madalya=madalya, puan=puan)
        s = ss.sonuclar.get("zar")
        with yer.container():
            if not s:
                a.bekleme("".join(c.zar_svg(v, 74) for v in (2, 6, 3)), "Zarlar hazır. Önce tahminini yaz.")
            else:
                k = len(s["frekans"])
                a.sonuc_goster("zar", s["madalya"], s["puan"])
                a.dizi(c.zar_svg(int(v), 46, int(v) == s["hedef"], i) for i, v in enumerate(s["ilk"]))
                a.olculer(("Tahminin", a.sayi(s['tahmin'], 4)), (f"{_nokta(s['n'])} atışta çıkan", a.sayi(s['gercek'], 4)), (f"Teorik 1/{k}", a.sayi(1 / k, 4)))
                a.grafik(_zar_grafigi(s), 330)
                st.info("Atış sayısı arttıkça oran 1/k'ya yaklaşır; tipik sapma √(p(1−p)/n) kadardır. En iyi strateji bu yüzden 1/k'nın kendisini söylemektir.")
    sahnele()


# ---------------------------------------------------------------------
# Dilek Şelalesi
# ---------------------------------------------------------------------
def _para_grafigi(oranlar, giris=None, tahmin=None):
    idx = np.unique(np.geomspace(1, len(oranlar), 2500).astype(int)) - 1  # çizim için seyreltme
    fig = go.Figure(go.Scatter(x=idx + 1, y=oranlar[idx], mode="lines", name="Tura oranı", line=dict(color=c.MERCAN_KOYU, width=3),
                               hovertemplate="%{x}. atış: %{y:.4f}<extra></extra>"))
    fig.add_hrect(y0=.49, y1=.51, fillcolor=c.AMBER, opacity=.45, line_width=0, layer="below")
    fig.add_hline(y=.5, line=dict(color=c.MUREKKEP, dash="dash", width=2))
    if giris:
        fig.add_vline(x=giris, line=dict(color=c.MUREKKEP, width=3))
        fig.add_annotation(x=np.log10(giris), y=.335, text=f"Yerleşti: {_nokta(giris)}", showarrow=False, xanchor="right", xshift=-8)
    if tahmin:
        fig.add_vline(x=tahmin, line=dict(color="#2F7E95", dash="dot", width=3))
        fig.add_annotation(x=np.log10(tahmin), y=.675, text=f"Tahminin: {_nokta(tahmin)}", showarrow=False, xanchor="right", xshift=-8)
    fig.update_xaxes(type="log", title="Atış numarası (her adım 10 kat)", tickvals=[1, 10, 100, 1000, 10000], ticktext=["1", "10", "100", "1.000", "10.000"])
    fig.update_yaxes(range=[.3, .7], title="Tura oranı")
    fig.update_layout(showlegend=False)
    return fig


def para():
    ss = st.session_state
    ust = st.empty()

    def sahnele():
        with ust.container():
            a.sahne("para", _soz("para", f"Şelaleye her gün yüzlerce para atılıyor, {_isim()}. Tek bir atışı kimse bilemez, ama hepsi birden şaşırtıcı derecede tahmin edilebilir."))

    sahnele()
    oyna, dene = st.tabs(["Oyna", "Deney masası"])
    with oyna:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_para"):
            st.markdown("## Oran ne zaman durulur?")
            st.markdown(r"Parayı atmaya devam ettikçe tura oranı $\hat p_i$ yarıya yaklaşır. Büyük Sayılar Yasası:")
            st.latex(r"\hat p_i \xrightarrow[i \to \infty]{} 0{,}5")
            st.markdown(f"Havuza {_nokta(h.YARIS_N)} para atacağız. Oran, **0,49 ile 0,51 arasına** hangi atıştan sonra girip bir daha hiç çıkmaz?")
            with st.form("para_form"):
                tahmin = st.number_input("Atış numarası tahminin", min_value=0, max_value=10**7, value=None, step=100, placeholder="örneğin 5000")
                basla = st.form_submit_button("Paraları at", type="primary", width="stretch")
            st.markdown("Altın: gerçeğin 1,5 katı içinde · Gümüş: 3 katı · Bronz: 6 katı")
            uyari = st.empty()
        with sag, st.container(key="kagit_para_sonuc"):
            yer = st.empty()
            if basla:
                try:
                    tahmin = int(h.pozitif_dogrula(tahmin, "Atış numarası"))
                    if tahmin > h.YARIS_N:
                        raise h.GirdiHatasi(f"Tahmin en fazla {_nokta(h.YARIS_N)} olabilir.")
                except h.GirdiHatasi as e:
                    uyari.warning(str(e))
                else:
                    a.zar_bekle(yer)
                    oranlar = h.para_at(h.YARIS_N)
                    giris = h.kalici_giris(oranlar)
                    ilk = np.rint(np.diff(np.concatenate([[0], oranlar[:12] * np.arange(1, 13)]))).astype(int)
                    s = dict(oranlar=oranlar, giris=giris, tahmin=tahmin, ilk=ilk, madalya=None)
                    if giris is not None:
                        s["kat"] = max(tahmin, giris) / min(tahmin, giris)
                        # hata "kaç kat" olarak ölçülür: 1 kat kusursuz, 6 kat bronz sınırı
                        s["madalya"], s["puan"] = d.tahmin_isle("para", s["kat"], (1.5, 3, 6), oran=np.log(s["kat"]) / np.log(6))
                    ss.sonuclar["para"] = s
            s = ss.sonuclar.get("para")
            with yer.container():
                if not s:
                    a.bekleme(c.para_svg(True, 84) + c.para_svg(False, 84), "Mühürlü yüz tura, sayılı yüz yazı. Sence hangi atışta durulur?")
                else:
                    if s["madalya"]:
                        a.sonuc_goster("para", s["madalya"], s["puan"])
                    else:
                        st.warning("Bu yarışta oran sonuna kadar bandın dışında kaldı. Çok nadir olur; tekrar dene.")
                    a.dizi(c.para_svg(bool(t), 42, i) for i, t in enumerate(s["ilk"]))
                    if s["giris"]:
                        a.olculer(("Tahminin", _nokta(s["tahmin"])), ("Gerçekte", f"{_nokta(s['giris'])}. atış"), ("Aradaki fark", a.sayi(s['kat'], 1) + " kat"))
                    a.grafik(_para_grafigi(s["oranlar"], s["giris"], s["tahmin"]), 360)
                    st.info("Yaklaşacağı kesindir, ne zaman yaklaşacağı rastgeledir. ±0,01 için kabaca 2.500 atış gerekir, kalıcı giriş genellikle birkaç kat geç olur. "
                            "Para geçmişi hatırlamaz (**kumarbaz yanılgısı**): fazla gelen turalar telafi edilmez, yeni atışların arasında erir.")
    with dene:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_para_dene"):
            st.markdown("## Her yarış başka bir yol")
            st.markdown("Kaydırıcıyı oynat; her seferinde yeni bir yarış çizilir. Hepsi 0,5'e gider ama hiçbiri aynı yoldan gitmez.")
            n = st.slider("Atış sayısı", 100, 50000, 2000, step=100, key="para_n")
        with sag, st.container(key="kagit_para_dene_sonuc"):
            oranlar = h.para_at(n)
            a.grafik(_para_grafigi(oranlar, h.kalici_giris(oranlar)))
    sahnele()


# ---------------------------------------------------------------------
# Nokta Kumsalı (Monte Carlo)
# ---------------------------------------------------------------------
def _mc_grafigi(sekil, n):
    f, x0, x1, yuk = h.SEKILLER[sekil]
    alan, x, y, ic = h.monte_carlo_alan(f, x0, x1, n, yuk)
    m = min(n, 5000)  # çizim hızı için en fazla 5000 nokta
    x, y, ic = x[:m], y[:m], ic[:m]
    fig = go.Figure()
    for maske, ad, renk in ((ic, "Eğrinin altında", c.ADACAYI_KOYU), (~ic, "Dışarıda", c.MERCAN)):
        fig.add_trace(go.Scattergl(x=x[maske], y=y[maske], mode="markers", name=ad, marker=dict(size=5, color=renk, opacity=.8), hoverinfo="skip"))
    xx = np.linspace(x0, x1, 300)
    fig.add_trace(go.Scatter(x=xx, y=f(xx), mode="lines", showlegend=False, line=dict(color=c.MUREKKEP, width=4), hoverinfo="skip"))
    fig.update_xaxes(range=[x0, x1])
    fig.update_yaxes(range=[0, yuk])
    return fig, alan, h.kesin_alan(f, x0, x1)


def _hata_grafigi(sekil):
    f, x0, x1, yuk = h.SEKILLER[sekil]
    ns = np.unique(np.logspace(2, 5, 13).astype(int))
    fig = go.Figure(go.Scatter(x=ns, y=h.hata_egrisi(f, x0, x1, yuk, ns), mode="lines+markers", name="Ortalama hata", line=dict(color=c.MERCAN_KOYU, width=3), marker=dict(size=9, line=dict(width=2, color=c.MUREKKEP))))
    fig.add_trace(go.Scatter(x=ns, y=(x1 - x0) * yuk / np.sqrt(ns) * .5, mode="lines", name="1/√n eğimi", line=dict(color=c.MUREKKEP, dash="dash", width=2.4)))
    fig.update_xaxes(type="log", title="Nokta sayısı", tickvals=[100, 1000, 10000, 100000], ticktext=["100", "1.000", "10.000", "100.000"])
    fig.update_yaxes(type="log", title="Hata", nticks=4)
    return fig


def nokta():
    ss = st.session_state
    ust = st.empty()

    def sahnele():
        with ust.container():
            a.sahne("nokta", _soz("nokta", f"Yağmur nereye düşeceğini seçmez, {_isim()}. İşte bu yüzden kumsalda bir şeklin alanını ölçmek için cetvele gerek yok."))

    sahnele()
    oyna, dene = st.tabs(["Oyna", "Deney masası"])
    with oyna:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_nokta"):
            st.markdown("## Yağmurla alan ölç")
            st.markdown("Kumdaki dikdörtgene rastgele $n$ damla düşüyor. Eğrinin altına düşenlerin oranı bize alanı verir:")
            st.latex(r"\text{Alan} \approx (b-a)\,h \cdot \frac{\text{altta kalan}}{n}")
            st.markdown("Önce sen söyle: eğrinin altındaki alan kaç?")
            with st.form("mc_form"):
                sekil = st.selectbox("Eğri", list(h.SEKILLER))
                n = st.slider("Damla sayısı", 100, 100000, 2000, step=100)
                tahmin = st.number_input("Alan tahminin", value=None, step=.1, format="%.4f", placeholder="örneğin 0.80")
                sacildi = st.form_submit_button("Yağmuru başlat", type="primary", width="stretch")
            st.markdown("Altın: hata en çok %5 · Gümüş: %15 · Bronz: %30")
            uyari = st.empty()
        with sag, st.container(key="kagit_nokta_sonuc"):
            yer = st.empty()
            if sacildi:
                try:
                    tahmin = h.pozitif_dogrula(tahmin, "Alan tahmini")
                except h.GirdiHatasi as e:
                    uyari.warning(str(e))
                else:
                    a.zar_bekle(yer)
                    fig, alan, gercek = _mc_grafigi(sekil, n)
                    hata = abs(tahmin - gercek) / gercek
                    madalya, puan = d.tahmin_isle("nokta", hata, (.05, .15, .30))
                    ss.sonuclar["nokta"] = dict(fig=fig, hata_fig=_hata_grafigi(sekil), alan=alan, gercek=gercek, tahmin=tahmin, hata=hata, madalya=madalya, puan=puan, daire="daire" in sekil)
            s = ss.sonuclar.get("nokta")
            with yer.container():
                if not s:
                    a.bekleme(c.damla_svg(), "Kum kuru, bulutlar hazır. Önce alanı tahmin et.")
                else:
                    a.sonuc_goster("nokta", s["madalya"], s["puan"])
                    a.olculer(("Tahminin", a.sayi(s['tahmin'], 4)), ("Gerçek alan", a.sayi(s['gercek'], 4)), ("Damlaların bulduğu", a.sayi(s['alan'], 4)))
                    a.grafik(s["fig"], 360)
                    with st.expander("Damla sayısı artınca hata nasıl küçülüyor?"):
                        a.grafik(s["hata_fig"], 320)
                    ek = f" Çeyrek dairenin alanı π/4'tür; damlalar π için {a.sayi(4 * s['alan'], 4)} diyor." if s["daire"] else ""
                    st.info("İntegrali bir **olasılık** gibi okuduk: rastgele bir damlanın eğri altına düşme olasılığı = alan / dikdörtgenin alanı. Hatayı 10 kat azaltmak için 100 kat fazla damla gerekir." + ek)
    with dene:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_nokta_dene"):
            st.markdown("## Kaç damla yeter?")
            st.markdown("Damla sayısını artır ve bulunan alanın gerçeğe nasıl yaklaştığını izle.")
            sekil = st.selectbox("Eğri", list(h.SEKILLER), key="mc_sekil")
            n = st.slider("Damla sayısı", 100, 100000, 500, step=100, key="mc_n")
        with sag, st.container(key="kagit_nokta_dene_sonuc"):
            fig, alan, gercek = _mc_grafigi(sekil, n)
            a.olculer(("Damlaların bulduğu", a.sayi(alan, 4)), ("Gerçek alan", a.sayi(gercek, 4)))
            a.grafik(fig)
    sahnele()


# ---------------------------------------------------------------------
# Çan Gözlemevi (Merkezi Limit Teoremi)
# ---------------------------------------------------------------------
def _mlt_grafigi(dag, n, adet):
    ort, tek = h.ornek_ortalamalari(dag, n, adet), h.ornek_ortalamalari(dag, 1, 20000)
    mu, s = h.teorik_ortalama_std(dag, n)
    zarmi = dag.startswith("Zar")
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=.1, subplot_titles=["Tek tek değerler", f"{n}'li ortalamalar"])
    cizgi = dict(color=c.KREM, width=1)
    fig.add_trace(go.Histogram(x=tek, histnorm="probability density", showlegend=False, marker=dict(color=c.AMBER, line=cizgi),
                               xbins=dict(start=.5, end=6.5, size=1) if zarmi else None, nbinsx=None if zarmi else 40), 1, 1)
    kutu = dict(start=1 - .5 / n, end=6 + .5 / n, size=1 / n) if zarmi and n <= 10 else None
    fig.add_trace(go.Histogram(x=ort, histnorm="probability density", showlegend=False, marker=dict(color=c.MAVI, line=cizgi), xbins=kutu, nbinsx=None if kutu else 50), 1, 2)
    xx = np.linspace(ort.min(), ort.max(), 300)
    fig.add_trace(go.Scatter(x=xx, y=stats.norm.pdf(xx, mu, s), mode="lines", name="Normal dağılım", showlegend=False, line=dict(color=c.MERCAN_KOYU, width=4)), 1, 2)
    return fig, float(ort.std(ddof=1)) if len(ort) > 1 else 0., s


def can():
    ss = st.session_state
    ust = st.empty()

    def sahnele():
        with ust.container():
            a.sahne("can", _soz("can", f"Tek tek ölçümler dağınıktır, {_isim()}. Ortalamalarını alınca hep aynı eğri belirir; istatistiğin yarısı bu gözlemin üstünde durur."))

    sahnele()
    oyna, dene = st.tabs(["Oyna", "Deney masası"])
    with oyna:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_can"):
            st.markdown("## Ortalamalar neden çan çizer?")
            st.markdown(r"Herhangi bir dağılımdan $n$ sayı çekip ortalamasını al. Bunu binlerce kez yaparsan ortalamalar çan eğrisi çizer:")
            st.latex(r"\bar X \sim \mathcal{N}\!\left(\mu,\ \frac{\sigma^2}{n}\right)")
            st.markdown("| Dağılım | σ |\n|---|---|\n| Düzgün U(0,1) | 0,2887 |\n| Üstel (λ=1) | 1 |\n| Zar (tek atış) | 1,7078 |")
            st.markdown("Bu ortalamaların **standart sapması** kaç olur?")
            with st.form("mlt_form"):
                dag = st.selectbox("Dağılım", list(h.DAGILIMLAR), index=1)
                n = st.slider("Kaç sayının ortalaması (n)", 1, 100, 25)
                tahmin = st.number_input("Standart sapma tahminin", value=None, step=.01, format="%.4f", placeholder="ipucu: σ ile √n")
                calindi = st.form_submit_button("Ölçümleri başlat", type="primary", width="stretch")
            st.markdown("Altın: hata en çok %5 · Gümüş: %15 · Bronz: %30")
            uyari = st.empty()
        with sag, st.container(key="kagit_can_sonuc"):
            yer = st.empty()
            if calindi:
                try:
                    tahmin = h.pozitif_dogrula(tahmin, "Standart sapma")
                except h.GirdiHatasi as e:
                    uyari.warning(str(e))
                else:
                    a.zar_bekle(yer)
                    fig, gozlenen, teorik = _mlt_grafigi(dag, n, 5000)
                    madalya, puan = d.tahmin_isle("can", abs(tahmin - teorik) / teorik, (.05, .15, .30))
                    ss.sonuclar["can"] = dict(fig=fig, gozlenen=gozlenen, teorik=teorik, tahmin=tahmin, madalya=madalya, puan=puan)
            s = ss.sonuclar.get("can")
            with yer.container():
                if not s:
                    a.bekleme(c.egri_svg(), "Teleskop ayarlandı. Tahminini yaz, 5.000 ölçümü başlatalım.")
                else:
                    a.sonuc_goster("can", s["madalya"], s["puan"])
                    a.olculer(("Tahminin", a.sayi(s['tahmin'], 4)), ("Doğrusu σ/√n", a.sayi(s['teorik'], 4)), ("5.000 ortalamada", a.sayi(s['gozlenen'], 4)))
                    a.grafik(s["fig"], 360)
                    st.info("Kırmızı çizgi, formülün söylediği normal dağılımdır. Ortalama almak dalgayı yatıştırır: n'yi 4 katına çıkarırsan yayılma yarıya iner. Başlangıç dağılımı ne kadar çarpık olursa olsun, n ≈ 30'da çan eğrisi belirginleşir.")
    with dene:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_can_dene"):
            st.markdown("## Eğriyi kendi elinle şekillendir")
            st.markdown("Üstel dağılımı seç ve $n$'yi 1'den 50'ye yavaşça çek.")
            dag = st.selectbox("Dağılım", list(h.DAGILIMLAR), index=1, key="can_dag")
            n = st.slider("n", 1, 100, 1, key="can_n")
            adet = st.slider("Kaç ortalama", 100, 10000, 2000, step=100, key="can_adet")
        with sag, st.container(key="kagit_can_dene_sonuc"):
            fig, gozlenen, teorik = _mlt_grafigi(dag, n, adet)
            a.olculer(("Gözlenen sapma", a.sayi(gozlenen, 4)), ("Teorik σ/√n", a.sayi(teorik, 4)))
            a.grafik(fig)
    sahnele()


# ---------------------------------------------------------------------
# Kutu Atölyesi (Bayes)
# ---------------------------------------------------------------------
def _yeni_tur():
    ss = st.session_state
    ss.bayes_bekliyor, ss.bayes_rapor, ss.bayes_gecmis, ss.bayes_karar, ss.bayes_mesaj = False, None, [], None, None
    ss.sonuclar.pop("kutu", None)
    try:
        ss.bayes = h.KutuOyunu(ss.b_ak, ss.b_am, ss.b_bk, ss.b_bm)
        ss.bayes_kavanoz = (ss.b_ak, ss.b_am, ss.b_bk, ss.b_bm)
        ss.b_tahmin = 50
    except h.GirdiHatasi as e:
        ss.bayes, ss.bayes_mesaj = None, str(e).replace("kutuda", "kavanozda")


def _top_cek():
    ss = st.session_state
    ss.bayes.top_cek()
    ss.bayes_bekliyor, ss.bayes_rapor = True, None
    ses.ekle("zar")


def _bayes_gonder():
    ss = st.session_state
    dogru = ss.bayes.onsel_A
    madalya, puan = d.tahmin_isle("kutu", abs(ss.b_tahmin / 100 - dogru), (.03, .08, .15))
    ss.bayes_gecmis.append(dogru)
    ss.bayes_bekliyor = False
    ss.bayes_rapor = dict(latex=ss.bayes.son_metin, tahmin=ss.b_tahmin, dogru=dogru, madalya=madalya, puan=puan)
    ss.sonuclar["kutu"] = dict(madalya=madalya)


def _bayes_karar(secim):
    ss = st.session_state
    oyun = ss.bayes
    if ss.bayes_bekliyor:
        ss.bayes_gecmis.append(oyun.onsel_A)
        ss.bayes_bekliyor = False
    oyun.bitti = True
    dogru = secim == oyun.gizli
    if dogru:
        d.kaydet("kutu", "✅ Doğru kavanoz", 5)
    ss.bayes_rapor = None
    ss.bayes_karar = dict(secim=secim, gizli=oyun.gizli, dogru=dogru, son=oyun.onsel_A)


def kutu():
    ss = st.session_state
    ss.setdefault("b_tahmin", 50)
    oyun, karar = ss.bayes, ss.bayes_karar
    suruyor = oyun is not None and not oyun.bitti
    if karar:
        soz = f"Doğru kavanoz! Kanıtı iyi okudun, {_isim()}." if karar["dogru"] else f"Bu sefer olmadı, {_isim()}. Bazen kanıt yanıltır; önemli olan inancını doğru güncellemek."
    else:
        soz = _soz("kutu", f"Örtünün altında bir kavanoz var, {_isim()}. A ya da B. İçine bakamazsın ama top çekebilirsin; her top bir kanıt.")
    a.sahne("kutu", soz)
    sol, sag = st.columns(ORAN, gap="medium")
    with sol, st.container(key="kagit_kutu"):
        st.markdown("## Örtünün altında hangisi var?")
        st.markdown("Gizli kavanoz yarı yarıya A ya da B. Çektiğin her topun rengine bakıp **A olma olasılığını** yeniden tahmin et. Top her seferinde geri konur.")
        st.latex(r"P(A \mid \text{renk}) = \frac{P(\text{renk} \mid A)\,P(A)}{P(\text{renk})}")
        if not suruyor:
            with st.expander("Kavanozlardaki top sayılarını değiştir"):
                c1, c2 = st.columns(2)
                c1.number_input("A: kırmızı", 0, 20, 3, key="b_ak")
                c1.number_input("A: mavi", 0, 20, 1, key="b_am")
                c2.number_input("B: kırmızı", 0, 20, 1, key="b_bk")
                c2.number_input("B: mavi", 0, 20, 3, key="b_bm")
            st.button("Yeni tur başlat", on_click=_yeni_tur, type="primary", width="stretch")
            if ss.bayes_mesaj:
                st.warning(ss.bayes_mesaj)
        elif ss.bayes_bekliyor:
            renk = oyun.gecmis[-1]
            a.yaz(f'<div class="sonuc">{c.top_svg(renk, 72, 0)}<div><h3>{renk.capitalize()} top çıktı</h3><p>Peki şimdi kavanozun A olma olasılığı yüzde kaç?</p></div></div>')
            st.slider("A olma olasılığı", 0, 100, step=1, key="b_tahmin", format="%%%d")
            st.button("Tahminimi kaydet", on_click=_bayes_gonder, type="primary", width="stretch")
        else:
            st.button("Bir top çek" if not oyun.gecmis else "Bir top daha çek", on_click=_top_cek, type="primary", width="stretch")
            if oyun.gecmis:
                st.markdown("Eminsen kararını ver (doğruysa +5 puan):")
                c1, c2 = st.columns(2)
                c1.button("Bu A kavanozu", on_click=_bayes_karar, args=("A",), width="stretch")
                c2.button("Bu B kavanozu", on_click=_bayes_karar, args=("B",), width="stretch")
        st.markdown("Altın: fark en çok 3 puan · Gümüş: 8 · Bronz: 15")
    with sag, st.container(key="kagit_kutu_sonuc"):
        ak, am, bk, bm = ss.bayes_kavanoz if oyun is not None else (ss.get("b_ak", 3), ss.get("b_am", 1), ss.get("b_bk", 1), ss.get("b_bm", 3))
        vurgu = {karar["secim"]: "dogru" if karar["dogru"] else "yanlis"} if karar else {}
        if karar:
            gizli = c.kavanoz_svg(f"Gizli olan: {karar['gizli']}", *((ak, am) if karar["gizli"] == "A" else (bk, bm)))
        else:
            gizli = c.kavanoz_svg("Gizli kavanoz", 0, 0, gizli=True)
        a.yaz(f'<div class="raf">{c.kavanoz_svg("A kavanozu", ak, am, vurgu=vurgu.get("A"))}{gizli}{c.kavanoz_svg("B kavanozu", bk, bm, vurgu=vurgu.get("B"))}</div>')
        if oyun is not None and oyun.gecmis:
            st.markdown("Çektiğin toplar:")
            a.dizi(c.top_svg(r, 38, 0 if i == len(oyun.gecmis) - 1 else None) for i, r in enumerate(oyun.gecmis))
        if ss.bayes_rapor:
            r = ss.bayes_rapor
            a.sonuc_goster("kutu", r["madalya"], r["puan"])
            a.olculer(("Tahminin", f"%{r['tahmin']}"), ("Bayes'in dediği", "%" + a.sayi(100 * r['dogru'], 1)))
            st.latex(re.sub(r"(\d)\.(\d)", r"\1{,}\2", r["latex"]))
        if karar:
            ss.yeni_sonuc = None
            st.info(f"Kanıtların son sözü: A olasılığı %{a.sayi(100 * karar['son'], 1)}. Olasılık %90 iken bile 10 turun 1'inde yanılırsın. Bu kötü bir karar değil, **belirsizliğin** doğasıdır.")
        if ss.bayes_gecmis:
            y = [50] + [100 * v for v in ss.bayes_gecmis]
            fig = go.Figure(go.Scatter(x=list(range(len(y))), y=y, mode="lines+markers", line=dict(color=c.MERCAN_KOYU, width=3.4), marker=dict(size=13, color=c.AMBER, line=dict(width=2.6, color=c.MUREKKEP)), hovertemplate="%{x}. top: %%{y:.1f}<extra></extra>"))
            fig.add_hline(y=50, line=dict(color=c.MUREKKEP, dash="dash", width=2))
            fig.update_xaxes(title="Çekilen top", dtick=1)
            fig.update_yaxes(title="A olasılığı (%)", range=[-4, 104])
            a.grafik(fig, 290)


# ---------------------------------------------------------------------
# Monty Hall Kampı
# ---------------------------------------------------------------------
def _cadir_sec(no):
    ss = st.session_state
    ss.monty = h.MontyHall()
    ss.monty.cadir_sec(no)
    ss.sonuclar.pop("monty", None)


def _monty_karar(degistir):
    ss = st.session_state
    kazandi = ss.monty.karar_ver(degistir)
    ss.monty_gecmis.append((degistir, kazandi))


def _monty_yeniden():
    st.session_state.monty = None
    st.session_state.sonuclar.pop("monty", None)


def _monty_grafigi(kal, degistir):
    n = np.arange(1, len(kal) + 1)
    fig = go.Figure()
    for dizi, ad, renk in ((degistir, "Hep değiştirenler", c.MERCAN_KOYU), (kal, "Hep kalanlar", "#2F7E95")):
        fig.add_trace(go.Scatter(x=n, y=100 * np.cumsum(dizi) / n, mode="lines", name=ad, line=dict(color=renk, width=3.6), hovertemplate="%{x} oyun: %%{y:.1f}<extra></extra>"))
    for y in (200 / 3, 100 / 3):
        fig.add_hline(y=y, line=dict(color=c.MUREKKEP, dash="dash", width=1.8))
    fig.update_xaxes(title="Oynanan oyun")
    fig.update_yaxes(title="Kazanma oranı (%)", range=[0, 100])
    return fig


def monty():
    ss = st.session_state
    oyun = ss.monty
    ust = st.empty()

    def sahnele():
        with ust.container():
            a.sahne("monty", _soz("monty", f"Bir seçim yapacaksın, {_isim()}. Sonra sana yeni bir bilgi verilecek. Mesele şu: bilgi geldikten sonra fikrini değiştirir misin?"))

    sahnele()
    with st.container(key="kagit_cadirlar"):
        if oyun is None:
            baslik, metin = "Bir çadır seç", "Çadırlardan birinde ödül sandığı var, öteki ikisi boş."
        elif oyun.son_secim is None:
            baslik, metin = f"{oyun.acilan}. çadır boş çıktı", f"Sen {oyun.secim}. çadırı seçmiştin. Kapalı kalan öteki çadıra geçebilirsin. Ne yapıyorsun?"
        else:
            kazandi = oyun.son_secim == oyun.odul
            baslik = "Sandığı buldun" if kazandi else "Boş çadır"
            metin = f"{'Çadırını değiştirdin' if oyun.son_secim != oyun.secim else 'Çadırında kaldın'}, ödül {oyun.odul}. çadırdaydı. Şans mıydı, yoksa strateji mi? Aşağıda öğrenelim."
        st.markdown(f"## {baslik}\n{metin}")
        with st.container(key="cadirlar"):
            for no, sutun in zip((1, 2, 3), st.columns(3)):
                acik = oyun is not None and (no == oyun.acilan or oyun.son_secim is not None)
                icerik = None if oyun is None else "odul" if no == oyun.odul else "bos"
                secili = oyun is not None and no == (oyun.son_secim or oyun.secim)
                with sutun:
                    a.yaz(c.cadir_svg(no, icerik if acik else None, secili, acik))
                    if oyun is None:
                        st.button(f"{no}. çadır", key=f"cadir_{no}", on_click=_cadir_sec, args=(no,), type="primary", width="stretch")
        if oyun is not None and oyun.son_secim is None:
            c1, c2 = st.columns(2)
            c1.button(f"{oyun.secim}. çadırda kalıyorum", on_click=_monty_karar, args=(False,), width="stretch")
            c2.button(f"{6 - oyun.secim - oyun.acilan}. çadıra geçiyorum", on_click=_monty_karar, args=(True,), width="stretch")
        elif oyun is not None:
            st.button("Tekrar oyna", on_click=_monty_yeniden, width="stretch")
    if ss.monty_gecmis:
        sol, sag = st.columns(ORAN, gap="medium")
        with sol, st.container(key="kagit_monty"):
            st.markdown("## Peki 1.000 kişi oynasa?")
            st.markdown("Hepsi boş çadırı gördükten sonra **çadırını değiştirse**, yüzde kaçı ödülü bulur? Sezgini söyle, sonra 1.000 oyunu birlikte izleyelim.")
            with st.form("monty_form"):
                tahmin = st.slider("Değiştirenlerin kazanma oranı", 0, 100, 50, format="%%%d")
                basla = st.form_submit_button("1.000 oyunu oynat", type="primary", width="stretch")
            st.markdown("Altın: fark en çok 3 puan · Gümüş: 8 · Bronz: 18")
            for degistir, ad in ((True, "Değiştirdiğinde"), (False, "Kaldığında")):
                oy = [k for g, k in ss.monty_gecmis if g == degistir]
                if oy:
                    st.markdown(f"{ad}: {len(oy)} oyunda **{sum(oy)} ödül**")
        with sag, st.container(key="kagit_monty_sonuc"):
            yer = st.empty()
            if basla:
                a.zar_bekle(yer)
                kal, degistir = h.monty_simule(1000)
                oran = 100 * degistir.mean()
                madalya, puan = d.tahmin_isle("monty", abs(tahmin - oran), (3, 8, 18))
                ss.sonuclar["monty"] = dict(kal=kal, degistir=degistir, tahmin=tahmin, madalya=madalya, puan=puan)
            s = ss.sonuclar.get("monty")
            with yer.container():
                if not s:
                    a.bekleme(c.cadir_svg("?", boy=130), "Bin kişi sırada bekliyor. Tahminin ne?")
                else:
                    a.sonuc_goster("monty", s["madalya"], s["puan"])
                    a.olculer(("Tahminin", f"%{s['tahmin']}"), ("Değiştirenler", "%" + a.sayi(100 * s['degistir'].mean(), 1)), ("Kalanlar", "%" + a.sayi(100 * s['kal'].mean(), 1)))
                    a.grafik(_monty_grafigi(s["kal"], s["degistir"]), 340)
                    st.info("İlk seçimin 3'te 1 olasılıkla doğrudur, demek ki ödül 3'te 2 olasılıkla **öteki iki çadırdadır**. Sunucu bunlardan boş olanı eler; o 2/3 olasılık tek çadırda toplanır. Bu yüzden değiştirmek kazandırır.")
    sahnele()


# ---------------------------------------------------------------------
# Ustalar Kütüphanesi
# ---------------------------------------------------------------------
def _sinav_basla():
    st.session_state.sinav = dict(no=0, cevaplar=[None] * len(SORULAR), sim=None, bitti=False)
    st.session_state.sonuclar.pop("sinav", None)


def _cevapla(i):
    s = st.session_state.sinav
    if s["cevaplar"][s["no"]] is None:
        s["cevaplar"][s["no"]] = i
        d.cevap_isle(i == SORULAR[s["no"]]["cevap"])


def _simule(soru):
    st.session_state.sinav["sim"] = dict(dizi=soru["simule"](h.rng(), 3000), ornek=soru["ornek"](h.rng()) if soru["ornek"] else None)


def _sonraki():
    ss = st.session_state
    s = ss.sinav
    s["sim"] = None
    s["no"] += 1
    if s["no"] == len(SORULAR):
        s["bitti"] = True
        dogru = sum(v == q["cevap"] for v, q in zip(s["cevaplar"], SORULAR))
        madalya, _ = sinav_madalyasi(dogru)
        d.kaydet("sinav", madalya, 2 * dogru)
        ss.sonuclar["sinav"] = dict(madalya=madalya, dogru=dogru, puan=2 * dogru)
        ss.kusursuz |= dogru == len(SORULAR)
        d.rozetleri_denetle()


def sinav():
    ss = st.session_state
    s = ss.sinav
    a.sahne("sinav", _soz("sinav", f"Sorular kısa, tuzaklar tanıdık, {_isim()}. Cevabından emin değilsen simüle et; üç bin deneme iyi bir hakemdir."))
    with st.container(key="kagit_sinav"):
        if s is None:
            st.markdown("## 15 soruluk sınav")
            st.markdown("Her sorudan sonra çözümü görür, istersen cevabı 3.000 denemelik bir simülasyonla sınarsın. Her doğru 2 puan. "
                        "6 doğru bir, 10 doğru iki, 13 doğru üç yıldız kazandırır.")
            st.button("Sınava başla", on_click=_sinav_basla, type="primary")
            return
        if s["bitti"]:
            r = ss.sonuclar["sinav"]
            st.markdown(f"## {r['dogru']} doğru, {len(SORULAR) - r['dogru']} yanlış")
            a.sonuc_goster("sinav", r["madalya"], r["puan"])
            for i, (v, q) in enumerate(zip(s["cevaplar"], SORULAR)):
                if v != q["cevap"]:
                    with st.expander(f"{i + 1}. soru: doğru cevap {q['secenekler'][q['cevap']]}"):
                        st.markdown(f"{q['soru']}\n\n{q['aciklama']}")
            st.button("Baştan çöz", on_click=_sinav_basla, type="primary")
            return
        no, soru = s["no"], SORULAR[s["no"]]
        verilen = s["cevaplar"][no]
        st.progress((no + (verilen is not None)) / len(SORULAR), text=f"Soru {no + 1} / {len(SORULAR)}")
        a.yaz(f'<div class="soru">{soru["soru"]}</div>')
        for i, sutun in enumerate(st.columns(4)):
            im = "" if verilen is None else " ✓" if i == soru["cevap"] else " ✗" if i == verilen else ""
            sutun.button(soru["secenekler"][i] + im, key=f"secenek_{no}_{i}", on_click=_cevapla, args=(i,), disabled=verilen is not None and i not in (verilen, soru["cevap"]),
                         type="primary" if verilen is not None and i == soru["cevap"] else "secondary", width="stretch")
        if verilen is None:
            return
        dogru = verilen == soru["cevap"]
        a.yaz(f'<div class="sonuc{"" if dogru else " titre"}" style="margin-top:14px">{a.yuz(ss.karakter, 84)}<div><h3>{"Doğru" if dogru else "Bu sefer olmadı"}{a.seri_yaz()}</h3><p>{soru["aciklama"]}</p></div></div>')
        c1, c2 = st.columns(2)
        c1.button("Simüle et ve gör", key=f"sim_{no}", on_click=_simule, args=(soru,), width="stretch")
        c2.button("Sonraki soru" if no + 1 < len(SORULAR) else "Sınavı bitir", key=f"ileri_{no}", on_click=_sonraki, type="primary", width="stretch")
        if s["sim"]:
            dizi, ornek = s["sim"]["dizi"], s["sim"]["ornek"]
            if ornek:
                st.markdown("Denemelerden biri:")
                a.dizi([ornek])
            n = np.arange(1, len(dizi) + 1)
            fig = go.Figure(go.Scatter(x=n, y=np.cumsum(dizi) / n, mode="lines", name="Simülasyondaki oran", line=dict(color=c.MERCAN_KOYU, width=3.2)))
            fig.add_trace(go.Scatter(x=[1, len(dizi)], y=[soru["deger"]] * 2, mode="lines", name="Hesaplanan cevap", line=dict(color=c.MUREKKEP, dash="dash", width=2.6)))
            fig.update_xaxes(title="Deneme")
            fig.update_yaxes(range=[0, 1])
            a.olculer(("3.000 denemede çıkan", a.sayi(dizi.mean(), 3)), (f"Hesap: {soru['secenekler'][soru['cevap']]}", a.sayi(soru['deger'], 3)))
            a.grafik(fig, 280)


EKRANLAR = {"zar": zar, "para": para, "nokta": nokta, "can": can, "kutu": kutu, "monty": monty, "sinav": sinav}
