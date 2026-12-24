"""Görsel kimlik: renkler, üst çubuk, kâğıt kartlar, harita bileşeni, sonuç ve grafik düzeni."""
import html
import json
import os
import time

import numpy as np
import streamlit as st

from oyun import cizimler as c
from oyun import durum as d
from oyun import hesaplama as h
from oyun import lottiler
from oyun import modlar as m
from oyun import ses
from oyun.harita import EK_DURAKLAR, MEKANLAR, yol_bul

G = "app/static/"  # görsellerin adresi (enableStaticServing)

# Orman zemini üzerinde eş yükselti çizgileri: haritacılık hissi veren sakin bir doku
_DESEN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='640' height='480' viewBox='0 0 640 480'%3E%3Cg fill='none' stroke='%23405645' stroke-width='1.2'%3E"
          "%3Cpath d='M0 90C90 40 170 120 260 80S450 20 640 90M0 130C100 80 170 165 270 120S460 60 640 130M0 175C110 130 180 210 280 165S470 105 640 175M0 330C120 280 220 390 340 330S540 290 640 330M0 370C120 330 230 430 350 372S540 335 640 370M0 415C130 380 230 470 360 416S550 385 640 415'/%3E"
          "%3Cpath d='M430 235c30-30 90-26 104 4s-30 52-66 46-62-26-38-50zM452 243c18-16 54-14 62 4s-18 30-40 26-36-16-22-30zM90 240c26-22 74-18 84 6s-26 40-54 34-52-20-30-40z'/%3E%3C/g%3E%3C/svg%3E")

CSS = f"""
<style>
:root {{ --murekkep:#1F271E; --kagit:#F6F1E4; --kagit2:#E8E0CC; --cizgi:#B9AF97; --orman:#2B3D31; --koyu:#1E2C23; --yosun:#5E7446; --toprak:#CF9A3A; --kiremit:#A0432B; --arduvaz:#3F5A68; }}
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stExpandSidebarButton"], [data-testid="stStatusWidget"], footer {{ display:none !important; }}
.stApp {{ background:var(--orman) url("{_DESEN}"); }}
[data-testid="stMainBlockContainer"] {{ max-width:1240px; padding:16px 22px 124px; }}
[data-testid="stMain"] p, [data-testid="stMain"] li, [data-testid="stMain"] label {{ color:var(--murekkep); font-weight:500; line-height:1.55; }}
[data-testid="stMain"] strong {{ font-weight:700; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 {{ font-family:Alegreya,serif; font-weight:800; color:var(--murekkep); line-height:1.12; padding:0; letter-spacing:-.005em; }}
[data-testid="stMain"] h2 {{ font-size:1.75rem; margin:0 0 .3rem; }} [data-testid="stMain"] h3 {{ font-size:1.35rem; }}
[data-testid="stHeaderActionElements"], [data-testid="InputInstructions"] {{ display:none; }}
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, .sezgi, .sezgi-cumle, .sayac b, .soru, .liste, .vitrin b, .kod {{ font-variant-numeric:lining-nums !important; }} .sonuc h3 .seri {{ font:650 1rem/1.5 SourceSans,sans-serif; vertical-align:middle; }}
.katex {{ font-size:1.12em; color:var(--murekkep); }}
.ham {{ margin-bottom:1rem; }}

/* Kâğıt yüzeyler */
[class*="st-key-kagit"] {{ background:var(--kagit); border:1px solid var(--cizgi); border-radius:6px; padding:24px 26px 26px; box-shadow:0 2px 10px rgba(10,18,12,.28); }}

/* Düğmeler */
.stButton button, .stFormSubmitButton button, [data-testid="stPopoverButton"] {{ background:#FFFDF6; color:var(--murekkep); border:1px solid #8D866F; border-radius:5px; min-height:46px; box-shadow:0 1px 2px rgba(20,28,20,.18); transition:background .15s, border-color .15s; }}
.stButton button p, .stFormSubmitButton button p, [data-testid="stPopoverButton"] p {{ font-weight:650 !important; font-size:1.02rem; color:inherit !important; line-height:1.2 !important; }}
.stButton button:hover, .stFormSubmitButton button:hover, [data-testid="stPopoverButton"]:hover {{ background:#F0E7D0; color:var(--murekkep); border-color:var(--murekkep); }}
.stButton button:active, .stFormSubmitButton button:active {{ background:#E2D7BA; color:var(--murekkep); box-shadow:none; }}
.stButton button:focus-visible, .stFormSubmitButton button:focus-visible, [data-testid="stPopoverButton"]:focus-visible {{ outline:3px solid #7FB0C4; outline-offset:2px; }}
[data-testid="stMain"] button[kind="primary"], [data-testid="stMain"] button[kind="primaryFormSubmit"] {{ background:var(--toprak); border-color:#8E651C; color:#1C1607; }}
[data-testid="stMain"] button[kind="primary"]:hover, [data-testid="stMain"] button[kind="primaryFormSubmit"]:hover {{ background:#DDAA4C; }}
.stButton button:disabled, .stButton button:disabled p {{ color:#4B4F45 !important; }} .stButton button:disabled {{ background:var(--kagit2); box-shadow:none; }}

/* Girdi alanları */
[data-testid="stForm"] {{ border:0; padding:0; }}
[data-testid="stWidgetLabel"] p {{ font-weight:650 !important; }}
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"], [data-testid="stSelectbox"] [role="group"] {{ background:#fff !important; border:1px solid #8D866F !important; border-radius:5px !important; }}
[data-testid="stNumberInputContainer"] input, [data-testid="stTextInputRootElement"] input, [data-testid="stSelectbox"] input {{ font-weight:600; color:var(--murekkep); background:#fff; }}
[data-testid="stNumberInputContainer"] input::placeholder, [data-testid="stTextInputRootElement"] input::placeholder {{ color:#6A6A5C; font-weight:500; opacity:1; }}
[data-testid="stTabs"] [role="tab"] {{ padding:8px 18px; height:auto; }} [data-testid="stTabs"] [role="tab"] p {{ font-weight:650; font-size:1.05rem; color:#D9DCCB !important; }} [data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color:#fff !important; }}
[data-testid="stAlertContainer"] {{ background:#EFE5C8; border-left:4px solid var(--toprak); border-radius:4px; color:var(--murekkep); }}
[data-testid="stExpander"] details {{ background:#FBF7EC; border:1px solid var(--cizgi); border-radius:5px; }}
[data-testid="stToast"] {{ background:var(--kagit); border:1px solid var(--cizgi); border-left:4px solid var(--toprak); border-radius:5px; }} [data-testid="stToast"] p {{ color:var(--murekkep); font-weight:600; }}
[data-testid="stPopoverBody"] {{ background:var(--kagit); border:1px solid var(--cizgi); border-radius:6px; }}
[data-testid="stMain"] table {{ background:#fff; }} [data-testid="stMain"] th, [data-testid="stMain"] td {{ color:var(--murekkep) !important; border-color:#CFC6AE !important; }}

/* Üst çubuk */
.st-key-hud {{ background:var(--koyu); border:1px solid #44594A; border-radius:6px; padding:8px 14px 9px; box-shadow:0 2px 10px rgba(10,18,12,.35); }}
.hud {{ display:flex; align-items:center; gap:10px 34px; flex-wrap:wrap; color:#F3EEDF; }}
.hud .kim {{ display:flex; align-items:center; gap:12px; }} .hud .kim b {{ font:800 1.35rem/1.05 Alegreya,serif; display:block; }} .hud .kim small {{ font-size:.95rem; color:#CFD3BF; }}
.yuz {{ border-radius:50%; background:#8C9A86; border:2px solid var(--toprak); object-fit:cover; flex:none; }}
.hud .deger {{ font-size:1.3rem; font-weight:700; font-variant-numeric:tabular-nums; display:flex; align-items:center; gap:7px; }} .hud .deger span {{ font-size:.98rem; font-weight:500; color:#CFD3BF; }}
.hud .cubuk {{ width:124px; height:5px; border-radius:3px; background:#47594B; overflow:hidden; margin-top:4px; }} .hud .cubuk i {{ display:block; height:100%; background:var(--toprak); }}

/* Mekân sahnesi: haritadan kesit */
.sahne {{ position:relative; border-radius:6px; overflow:hidden; border:1px solid #44594A; min-height:250px; display:flex; align-items:flex-end; background-size:cover; background-position:center; box-shadow:0 2px 10px rgba(10,18,12,.35); margin-bottom:12px; }}
.sahne::before {{ content:""; position:absolute; inset:0; background:linear-gradient(90deg, rgba(20,30,23,.93) 0%, rgba(20,30,23,.82) 38%, rgba(20,30,23,.12) 72%); }}
.sahne > div {{ position:relative; padding:26px 30px; max-width:620px; }}
.sahne h1 {{ font-size:clamp(2rem,3.8vw,2.9rem) !important; color:#FBF6E6 !important; }} .sahne .konu {{ font-size:1.05rem; font-weight:600; color:#E9C67C; margin:2px 0 10px; }} .sahne .soz {{ font-size:1.12rem; line-height:1.5; color:#F1ECDC; }}

/* Sonuç */
.sonuc {{ display:flex; align-items:center; gap:16px; }} .sonuc h3 {{ font-size:1.7rem !important; margin:0; }} .sonuc p {{ margin:2px 0 0; }}
.olculer {{ display:flex; flex-wrap:wrap; gap:8px 34px; margin:6px 0 12px; }} .olculer div {{ font-weight:550; color:var(--murekkep); }} .olculer b {{ display:block; font-size:1.7rem; font-weight:700; line-height:1.2; font-variant-numeric:tabular-nums; }}
.dizi {{ display:flex; flex-wrap:wrap; gap:7px; margin:4px 0 12px; min-height:44px; }}
.bekleme {{ text-align:center; padding:34px 20px; }} .bekleme p {{ font-size:1.1rem; margin:14px auto 0; max-width:36ch; color:var(--murekkep); }}
.raf {{ display:flex; justify-content:space-around; align-items:flex-end; gap:12px; border-bottom:9px solid #7A5636; margin-bottom:16px; padding:0 6px; }}
.kavanoz {{ margin:0; text-align:center; flex:0 1 180px; min-width:0; }} .kavanoz svg {{ max-width:100%; height:auto; max-height:210px; display:block; margin:auto; }} .kavanoz figcaption {{ font-weight:650; font-size:1.05rem; color:var(--murekkep); }}
.cadir {{ display:block; margin:0 auto; max-width:100%; height:auto; max-height:230px; }}
.st-key-cadirlar [data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap; gap:12px; }} .st-key-cadirlar [data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; }}
.soru {{ font-family:Alegreya,serif; font-size:1.55rem; font-weight:700; line-height:1.32; color:var(--murekkep); margin:4px 0 12px; }}

/* Seri, rozet vitrini, tur ve liderlik tablosu */
.seri {{ display:inline-block; margin-left:12px; padding:1px 10px 2px; border-radius:4px; background:var(--yosun); color:#fff; font-weight:650; }}
.vitrin {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:18px 14px; margin-top:10px; }}
.vitrin div {{ text-align:center; }} .vitrin svg {{ display:block; margin:0 auto 4px; }} .vitrin b {{ display:block; font:800 1.14rem/1.15 Alegreya,serif; }} .vitrin small {{ display:block; font-size:.95rem; line-height:1.35; margin-top:3px; }} .vitrin .kapali b {{ color:#5F6255; }}
.sezgi {{ font:800 4.2rem/1 Alegreya,serif; color:var(--kiremit); }} [data-testid="stMain"] .sezgi-cumle {{ font:700 1.35rem/1.3 Alegreya,serif; margin:4px 0 0; }}
.sayac {{ display:flex; align-items:center; gap:14px; font-variant-numeric:tabular-nums; }} .sayac b {{ font:800 2.3rem/1 Alegreya,serif; min-width:3.1ch; }} .sayac.az b {{ color:var(--kiremit); }} .sayac .cubuk {{ flex:1; height:9px; border-radius:5px; background:#D8CFB8; overflow:hidden; }} .sayac i {{ display:block; height:100%; background:var(--yosun); transition:width 1s linear; }} .sayac.az i {{ background:var(--kiremit); }}
.geri {{ border-left:4px solid var(--yosun); padding:4px 12px; margin:0; }} .geri.yanlis {{ border-color:var(--kiremit); }}
.kod {{ font:800 clamp(3.4rem,9vw,5.6rem)/1 Alegreya,serif; letter-spacing:.12em; color:var(--kiremit); font-variant-numeric:lining-nums; }}
.liste {{ width:100%; border-collapse:collapse; font-variant-numeric:tabular-nums; }} .liste td, .liste th {{ border:0; border-bottom:1px solid #CFC6AE; padding:8px 10px; text-align:right; }} .liste td:nth-child(2), .liste th:nth-child(2) {{ text-align:left; overflow-wrap:anywhere; }} .liste td:nth-child(1) {{ font:800 1.2rem Alegreya,serif; text-align:left; width:2.4em; font-variant-numeric:lining-nums; }} .liste .ben {{ background:#EFE0B6; }}
[class*="st-key-efekt_yeri"], .st-key-efektler {{ display:none; }} .st-key-ses_yeri {{ position:absolute; height:0; }}
[data-testid="stToastContainer"] {{ top:auto !important; bottom:120px !important; }}

/* Hareketler */
@keyframes yuvarlan {{ 0% {{ transform:translate(-90px,-50px) rotate(-420deg); opacity:0; }} 30% {{ opacity:1; }} 100% {{ transform:none; }} }}
@keyframes cevir {{ 0% {{ transform:translateY(-30px); opacity:0; }} 35% {{ transform:translateY(-20px) scaleX(.1); opacity:1; }} 70% {{ transform:scaleX(.6); }} 100% {{ transform:none; }} }}
@keyframes dus {{ 0% {{ transform:translateY(-26px); opacity:0; }} 100% {{ transform:none; }} }}
@keyframes titre {{ 0%,100% {{ transform:none; }} 25% {{ transform:translateX(-5px); }} 60% {{ transform:translateX(4px); }} }}
.yuvarlan {{ animation:yuvarlan .7s cubic-bezier(.2,.7,.3,1) backwards; }} .cevir {{ animation:cevir .55s ease-out backwards; }} .dus, .kart-oyun {{ animation:dus .4s ease-out backwards; }}
.titre {{ animation:titre .4s ease-in-out; }}
@media (max-width:640px) {{
  [data-testid="stMainBlockContainer"] {{ padding:8px 10px 124px; }} [class*="st-key-kagit"] {{ padding:18px 16px 20px; }}
  .sahne::before {{ background:linear-gradient(0deg, rgba(20,30,23,.94) 45%, rgba(20,30,23,.15)); }} .sahne {{ min-height:320px; }} .sahne > div {{ padding:18px; }}
  .st-key-sonuc_satiri [data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap; gap:4px; }} .st-key-sonuc_satiri [data-testid="stColumn"] {{ min-width:0 !important; }} .st-key-sonuc_satiri .yuz {{ width:64px; height:64px; }}
  [data-testid="stMain"] .katex-display {{ font-size:.8em; overflow-x:auto; overflow-y:hidden; padding:4px 0; }}
  .hud {{ gap:6px 20px; }} .hud .cubuk {{ width:84px; }}
  .st-key-hud [data-testid="stHorizontalBlock"] {{ gap:8px 12px; }} .st-key-hud [data-testid="stColumn"]:not(:first-child) {{ min-width:0 !important; flex:1 1 28% !important; }}
}}
@media (prefers-reduced-motion:reduce) {{ *, *::before, *::after {{ animation:none !important; transition:none !important; }} }}
</style>
"""

# Açılış ve karakter seçimi: vadinin kendisi arka plandır
CSS_ACILIS = f"""
<style>
.stApp {{ background:linear-gradient(90deg, rgba(16,26,19,.94) 0%, rgba(16,26,19,.80) 40%, rgba(16,26,19,.38) 100%), url("{G}acilis.webp") center/cover no-repeat fixed; }}
[data-testid="stMainBlockContainer"] {{ max-width:1320px; }}
.st-key-acilis {{ min-height:calc(100vh - 90px); justify-content:center; max-width:560px; }}
.giris {{ color:#F6F1E4; }} .giris .amblem {{ color:#E3B45C; display:block; margin-bottom:12px; }}
.giris h1 {{ font-size:clamp(3.1rem,6.6vw,5.4rem) !important; font-weight:900 !important; line-height:.95 !important; color:#FBF6E6 !important; margin:0 0 16px; }}
[data-testid="stMain"] .giris p {{ font-size:1.28rem; line-height:1.5; color:#EDE8D8; max-width:32ch; margin:0 0 10px; }}
.st-key-acilis .stButton button {{ min-height:56px; }} .st-key-acilis .stButton button p {{ font-size:1.2rem; }}
.kahramanlar {{ position:fixed; right:3vw; bottom:-24vh; height:112vh; display:flex; align-items:flex-end; pointer-events:none; filter:drop-shadow(0 12px 24px rgba(0,0,0,.45)); }}
.kahramanlar img {{ height:100%; width:auto; }} .kahramanlar img:last-child {{ margin-left:-3vw; height:103%; }}
@media (max-width:900px) {{
  .stApp {{ background:linear-gradient(180deg, rgba(16,26,19,.95) 30%, rgba(16,26,19,.35) 100%), url("{G}acilis.webp") center/cover no-repeat fixed; }}
  .st-key-acilis {{ justify-content:flex-start; padding-top:4vh; min-height:0; }} .kahramanlar {{ left:0; right:0; justify-content:center; height:min(60vh,132vw); bottom:-13vh; }} .kahramanlar img {{ flex:none; }}
}}
</style>
"""

CSS_KARAKTER = f"""
<style>
.stApp {{ background:linear-gradient(rgba(16,26,19,.86), rgba(16,26,19,.80)), url("{G}acilis.webp") center/cover no-repeat fixed; }}
[data-testid="stMainBlockContainer"] {{ max-width:1000px; }}
[data-testid="stMain"] .st-key-secim_baslik h1 {{ color:#FBF6E6; font-size:clamp(2.1rem,4.4vw,3.2rem); }} [data-testid="stMain"] .st-key-secim_baslik p {{ color:#E6E2D2; font-size:1.12rem; }}
[class*="st-key-kagit_k_"] {{ padding:0 0 20px; overflow:hidden; }} [class*="st-key-kagit_k_"] .stButton {{ padding:0 22px; }}
[class*="st-key-kagit_k_"][class*="secili"] {{ outline:3px solid var(--toprak); }}
.kisi {{ text-align:center; }} .kisi .cerceve {{ height:min(39vh,430px); background:linear-gradient(#C9CDB9,#9DA88F); overflow:hidden; display:flex; justify-content:center; border-bottom:1px solid var(--cizgi); }}
.kisi img {{ height:172%; width:auto; margin-top:16px; }} .kisi h3 {{ font-size:1.6rem !important; margin:14px 0 2px; }} .kisi p {{ margin:0 auto; max-width:34ch; padding:0 14px; }}
@media (max-width:640px) {{ .st-key-kisiler [data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap; gap:10px; }} .st-key-kisiler [data-testid="stColumn"] {{ min-width:0 !important; flex:1 1 0 !important; }} .kisi .cerceve {{ height:250px; }} .kisi p {{ font-size:.95rem; min-height:6.4em; }} [class*="st-key-kagit_k_"] .stButton {{ padding:0 10px; }} }}
</style>
"""


def yaz(metin):
    """Satır sonlarını temizleyerek ham HTML/SVG basar."""
    st.markdown(f'<div class="ham">{" ".join(metin.split())}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------
# HUD
# ---------------------------------------------------------------------
def yuz(kisi, boy):
    """Oyuncunun yuvarlak portresi."""
    return f'<img class="yuz" src="{G}{kisi}_yuz.webp" width="{boy}" height="{boy}" alt="">'


def hud_bilgi(yer):
    """HUD'un sol yarısı; oyun sırasında puan değişince aynı yere yeniden yazılır."""
    ss = st.session_state
    puan = d.toplam_puan()
    alt, ust = (0, 30) if puan < 30 else (30, 80) if puan < 80 else (80, 80)
    oran = 100 if ust == alt else 100 * (puan - alt) / (ust - alt)
    kalan = "En üst seviye" if ust == alt else f"Sonraki seviyeye {ust - puan} puan"
    with yer.container():
        yaz(f'<div class="hud"><div class="kim">{yuz(ss.karakter, 52)}<div><b>{html.escape(ss.isim)}</b><small>{h.seviye(puan).split()[0]}</small></div></div>'
            f'<div><div class="deger">{puan} <span>puan</span></div><div class="cubuk" title="{kalan}"><i style="width:{oran:.0f}%"></i></div></div>'
            f'<div class="deger">{c.yildizlar_svg(1, 22, 1)} {d.toplam_yildiz()} <span>/ {3 * len(d.SIRA)} yıldız</span></div>'
            f'<div class="deger">{ss.seri} <span>seri</span></div></div>')


def hud():
    """Üst çubuğu çizer; bilgilerin yazıldığı yeri döndürür."""
    ss = st.session_state
    with st.container(key="hud"):
        sol, sag1, sag3, sag2 = st.columns([6.6, 1.7, 1.5, 1.5], vertical_alignment="center")
        yer = sol.empty()
        hud_bilgi(yer)
        if ss.ekran != "harita":
            (sag3 if ss.ekran == "profil" else sag1).button("Harita", key="haritaya", on_click=d.git, args=("harita",), width="stretch")
        if ss.ekran != "profil":
            sag3.button("Defterim", key="defterim", on_click=d.git, args=("profil",), width="stretch")
        with sag2.popover("Ayarlar", width="stretch"):
            st.toggle("Bütün mekânları aç (sunum modu)", key="hepsi_acik", help="Kilitleri kaldırır; oyunu tanıtırken kullanışlıdır.")
            tohum = st.number_input("Tohum (aynı sayı, aynı sonuçlar)", value=ss.tohum, step=1, format="%d")
            if st.button("Tohumu uygula", width="stretch"):
                d.tohum_ayarla(tohum)
                st.toast(f"Rastgelelik {int(tohum)} tohumuyla baştan başladı.")
            st.button("Karakteri değiştir", on_click=d.git, args=("karakter",), width="stretch")
            st.button("Öğretmen notları", on_click=d.git, args=("notlar",), width="stretch")
            st.button("Puanları sıfırla", on_click=d.sifirla, width="stretch")
    return yer


# ---------------------------------------------------------------------
# Harita bileşeni
# ---------------------------------------------------------------------
_HARITA_CSS = """
.kok { display:grid; grid-template-columns:minmax(0, calc(100vh - 124px)) minmax(300px, 1fr); gap:18px; align-items:start; min-height:520px; font:500 1rem/1.45 SourceSans,sans-serif; color:#1F271E; }
.harita { position:relative; aspect-ratio:1; border-radius:6px; overflow:hidden; border:1px solid #44594A; box-shadow:0 2px 14px rgba(10,18,12,.45); user-select:none; }
.harita > img { width:100%; height:100%; display:block; } .harita > svg { position:absolute; inset:0; width:100%; height:100%; }
.alan { cursor:pointer; fill:rgba(255,238,190,0); stroke:rgba(255,246,218,0); stroke-width:.45; stroke-linejoin:round; transition:fill .2s, stroke .2s; outline:none; mix-blend-mode:soft-light; }
.cizgi { fill:none; stroke:rgba(255,247,222,0); stroke-width:.4; stroke-linejoin:round; transition:stroke .2s; pointer-events:none; }
.isik .alan { fill:rgba(255,240,200,.75); } .isik .cizgi { stroke:rgba(255,247,222,.95); }
.sis { fill:#D5DDD6; opacity:.66; pointer-events:none; transition:opacity .25s; } .isik .sis { opacity:.48; }
button { font:inherit; color:inherit; cursor:pointer; }
.levha { position:absolute; transform:translate(-50%,-50%); display:flex; flex-direction:column; align-items:center; background:rgba(246,241,228,.95); border:1px solid #8D866F; border-radius:4px; padding:3px 11px 5px; box-shadow:0 1px 5px rgba(10,18,12,.5); white-space:nowrap; transition:background .15s; }
.levha b { font:800 1.08rem/1.2 Alegreya,serif; } .levha:hover, .levha.vurgu { background:#fff; border-color:#1F271E; } .levha.kapali { background:rgba(222,223,212,.93); } .levha.kapali b { color:#45493F; }
.levha svg, .satir svg { display:block; } .levha .kilit { position:absolute; left:-9px; top:-9px; }
button:focus-visible { outline:3px solid #7FB0C4; outline-offset:2px; }
.isaret { position:absolute; width:0; height:0; pointer-events:none; z-index:3; } .isaret div { position:absolute; left:-25px; top:-68px; width:50px; height:50px; border-radius:50% 50% 50% 0; transform:rotate(-45deg); background:#A0432B; border:2px solid #F6F1E4; box-shadow:0 3px 8px rgba(0,0,0,.5); }
.isaret img { position:absolute; inset:3px; width:44px; height:44px; border-radius:50%; background:#A9B39D; transform:rotate(45deg); object-fit:cover; } .isaret::after { content:""; position:absolute; left:-9px; top:-4px; width:18px; height:8px; border-radius:50%; background:rgba(0,0,0,.4); }
.defter { background:#F6F1E4; border:1px solid #B9AF97; border-radius:6px; padding:20px 20px 12px; box-shadow:0 2px 10px rgba(10,18,12,.28); }
.defter h2 { font:800 1.75rem/1.1 Alegreya,serif; margin:0 0 4px; } .defter p { margin:0 0 12px; }
.satir { display:grid; grid-template-columns:1fr auto; gap:0 12px; align-items:center; width:100%; text-align:left; background:none; border:0; border-top:1px solid #D3CAB3; padding:11px 8px; border-radius:0; }
.satir b { font:700 1.18rem/1.2 Alegreya,serif; } .satir small { font-size:.98rem; color:#4A5145; grid-column:1; } .satir .durum { grid-row:1 / span 2; grid-column:2; } .satir:hover, .satir.vurgu { background:#EADFC2; } .satir.kapali b { color:#5B6055; }
.levha.ek { background:rgba(43,61,49,.94); border-color:#1B261E; color:#F6F1E4; } .levha.ek:hover, .levha.ek.vurgu { background:#1E2C23; border-color:#CF9A3A; } .defter h3 { font:800 1.2rem/1.2 Alegreya,serif; margin:16px 0 6px; }
.satir.burada { box-shadow:inset 4px 0 0 #CF9A3A; }
@media (max-width:900px) { .kok { grid-template-columns:1fr; } }
@media (max-width:640px) { .levha { padding:1px 6px 2px; } .levha b { font-size:.74rem; } .levha svg.yildizlar { height:10px; } .levha .kilit { width:15px; height:15px; left:-7px; top:-6px; } .isaret div { transform:rotate(-45deg) scale(.7); transform-origin:0 100%; } .defter { padding:16px 14px 8px; } }
@media (prefers-reduced-motion:reduce) { * { transition:none !important; } }
"""
_HARITA_JS = """
export default function({ data, parentElement, setTriggerValue }) {
  const kok = parentElement.querySelector('.kok');
  if (!kok || kok.dataset.surum === data.surum) return;
  kok.dataset.surum = data.surum;
  kok.innerHTML = data.govde;
  const isaret = kok.querySelector('.isaret');
  const yer = ([x, y]) => ({ left: x + '%', top: y + '%' });
  let yuruyus = null;
  const vurgula = (ad, var_) => {
    kok.querySelector(`g[data-mekan=${ad}]`).classList.toggle('isik', var_);
    kok.querySelectorAll(`button[data-mekan=${ad}]`).forEach((b) => b.classList.toggle('vurgu', var_));
  };
  const git = (ad) => {
    if (data.kilit[ad]) { setTriggerValue('secilen', 'kilit:' + ad); return; }
    if (yuruyus) { yuruyus.finish(); return; }            // ikinci tıklama yürüyüşü atlar
    const yol = data.yollar[ad], uz = [0];
    for (let i = 1; i < yol.length; i++) uz.push(uz[i - 1] + Math.hypot(yol[i][0] - yol[i - 1][0], yol[i][1] - yol[i - 1][1]));
    const toplam = uz[uz.length - 1];
    if (!toplam || matchMedia('(prefers-reduced-motion: reduce)').matches) { setTriggerValue('secilen', ad); return; }
    yuruyus = isaret.animate(yol.map((n, i) => ({ ...yer(n), offset: uz[i] / toplam })), { duration: Math.min(2400, 500 + toplam * 26), easing: 'ease-in-out', fill: 'forwards' });
    yuruyus.onfinish = () => setTriggerValue('secilen', ad);
  };
  kok.querySelectorAll('[data-mekan]').forEach((e) => {
    const ad = e.dataset.mekan;
    e.addEventListener('mouseenter', () => vurgula(ad, true)); e.addEventListener('mouseleave', () => vurgula(ad, false));
    e.addEventListener('focus', () => vurgula(ad, true)); e.addEventListener('blur', () => vurgula(ad, false));
    e.addEventListener('click', () => git(ad));
  });
}
"""
_KILIT = ('<svg class="kilit" width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9.500" fill="#3F5A68"/><path d="M7 9V7a3 3 0 0 1 6 0v2" fill="none" stroke="#fff" stroke-width="1.600"/>'
          '<rect x="5.500" y="9" width="9" height="6" rx="1" fill="#fff"/></svg>')


def _harita_govdesi(acik):
    ss = st.session_state
    alanlar = levhalar = satirlar = ""
    onceki = dict(zip(d.SIRA[1:], d.SIRA))
    for ad in d.SIRA:
        b, kapali, yildiz = MEKANLAR[ad], ad not in acik, ss.yildizlar.get(ad, 0)
        nokta = " ".join(f"{x},{y}" for x, y in b["alan"])
        sis = f'<polygon class="sis" points="{nokta}" filter="url(#sis)"/>' if kapali else ""
        alanlar += f'<g data-mekan="{ad}"><polygon class="alan" points="{nokta}"/>{sis}<polygon class="cizgi" points="{nokta}"/></g>'
        durum = "kilitli" if kapali else f"{yildiz} yıldız"
        x, y = b["etiket"]
        sinif = " kapali" if kapali else ""
        levhalar += (f'<button class="levha{sinif}" data-mekan="{ad}" style="left:{x}%;top:{y}%" aria-label="{b["ad"]}, {durum}"><b>{b["ad"]}</b>'
                     f'{_KILIT if kapali else c.yildizlar_svg(yildiz, 15)}</button>')
        alt = f"{MEKANLAR[onceki[ad]]['ad']} için 1 yıldız gerekli" if kapali else b["konu"]
        satirlar += (f'<button class="satir{sinif}{" burada" if ad == ss.konum else ""}" data-mekan="{ad}"><b>{b["ad"]}</b><small>{alt}</small>'
                     f'<span class="durum">{_KILIT if kapali else c.yildizlar_svg(yildiz, 19)}</span></button>')
    satirlar += '<h3>Yarışmak istersen</h3>'
    for e, b in EK_DURAKLAR.items():
        nokta = " ".join(f"{x},{y}" for x, y in b["alan"])
        alanlar += f'<g data-mekan="{e}"><polygon class="alan" points="{nokta}"/><polygon class="cizgi" points="{nokta}"/></g>'
        x, y = b["etiket"]
        levhalar += f'<button class="levha ek" data-mekan="{e}" style="left:{x}%;top:{y}%" aria-label="{b["ad"]}"><b>{b["ad"]}</b></button>'
        satirlar += f'<button class="satir{" burada" if e == ss.konum else ""}" data-mekan="{e}"><b>{b["ad"]}</b><small>{b["konu"]}</small></button>'
    x, y = yol_bul(ss.konum, ss.konum)[0]
    return (f'<div class="harita"><img src="{G}harita.webp" alt="Olasılık Kasabası haritası" draggable="false"><svg viewBox="0 0 100 100"><defs><filter id="sis" x="-20%" y="-20%" width="140%" height="140%">'
            f'<feGaussianBlur stdDeviation="1.500"/></filter></defs>{alanlar}</svg>{levhalar}<div class="isaret" style="left:{x}%;top:{y}%"><div><img src="{G}{ss.karakter}_yuz.webp" alt=""></div></div></div>'
            f'<div class="defter"><h2>Yol defteri</h2><p>Nereye gidiyoruz, {html.escape(ss.isim)}? Haritadan ya da buradan seç.</p>{satirlar}</div>')


def harita():
    """Tıklanabilir haritayı çizer; seçilen mekânın kimliğini (ya da 'kilit:kimlik') döndürür."""
    ss, acik = st.session_state, d.acik()
    bilesen = st.components.v2.component("kasaba_haritasi", html='<div class="kok"></div>', css=_HARITA_CSS, js=_HARITA_JS)
    veri = {"govde": _harita_govdesi(acik), "kilit": {m: m not in acik for m in d.SIRA}, "yollar": {m: yol_bul(ss.konum, m) for m in [*sorted(acik), *EK_DURAKLAR]}}
    veri["surum"] = str(hash(json.dumps(veri)))
    return bilesen(key="harita_bileseni", data=veri, on_secilen_change=lambda: None).secilen


# ---------------------------------------------------------------------
# Sahne, sonuç ve küçük parçalar
# ---------------------------------------------------------------------
def sahne(mekan, soz):
    b = (MEKANLAR | EK_DURAKLAR)[mekan]
    yaz(f'<div class="sahne" style="background-image:url({G}sahne_{mekan}.webp)"><div><h1>{b["ad"]}</h1><div class="konu">{b["konu"]}</div><div class="soz">{soz}</div></div></div>')


def tepki(madalya):
    """Sonuca göre kısa değerlendirme."""
    ad = html.escape(st.session_state.isim)
    return {3: f"Tam isabet, {ad}. Bu artık şans değil.", 2: f"Yaklaştın, {ad}. Aradaki farkın adı büyük ihtimalle rastgelelik.",
            1: f"Yönün doğru, {ad}. Aşağıdaki not farkı kapatır.",
            0: f"Sezgi bu sefer yanılttı, {ad}. Sorun değil, bu kasaba tam da bunun için var."}[h.yildiz_sayisi(madalya)]


def animasyon(ad, boy=130, dongu=False):
    """Lottie animasyonu; yüklenemezse aynı işi gören SVG çizimi."""
    try:
        from streamlit_lottie import st_lottie
        st_lottie(getattr(lottiler, ad)(), height=boy, loop=dongu, key=f"lottie_{ad}_{len(st.session_state.kayitlar)}")
    except Exception:
        yaz({"kupa": c.yildizlar_svg(3, boy // 2), "carpi": c.amblem_svg(boy, c.MERCAN_KOYU), "donen_zar": c.zar_svg(5, boy, sira=0)}[ad])


def zar_bekle(yer):
    """Simülasyon sırasında kısa süre dönen zarı gösterir, zar sesini çalar."""
    ses.ekle("zar")
    if os.environ.get("OYUN_HIZLI"):
        return
    with yer.container():
        ses.bosalt()
        animasyon("donen_zar", 190, True)
        yaz('<div class="bekleme" style="padding:0"><p>Binlerce deneme yapılıyor…</p></div>')
        time.sleep(1.1)


def seri_yaz():
    """İki ve üstü seride küçük bir etiket."""
    seri = st.session_state.seri
    return f'<span class="seri">{seri} seri</span>' if seri > 1 else ""


def bildirimler():
    """Sıradaki rozet ve rekor bildirimlerini gösterir."""
    ss = st.session_state
    for metin in ss.bildirimler:
        st.toast(metin, icon="🏅")
    ss.bildirimler = []


def sayac(kalan, toplam):
    """Zamana Karşı'nın süre çubuğu; yalnızca gösterir, süreyi sunucu tutar."""
    yaz(f'<div class="sayac{" az" if kalan <= 10 else ""}" role="timer"><b>{int(np.ceil(kalan))}</b><div class="cubuk"><i style="width:{min(100, 100 * kalan / toplam):.0f}%"></i></div></div>')


def rozet_vitrini(kazanilan):
    yaz('<div class="vitrin">' + "".join(f'<div class="{"" if k in kazanilan else "kapali"}">{c.rozet_svg(k, k in kazanilan)}<b>{ad}</b><small>{"Kazanıldı" if k in kazanilan else kosul}</small></div>' for k, (ad, kosul, _) in m.ROZETLER.items()) + "</div>")


def liderlik(siralama, soru_sayisi, ben=None):
    satir = "".join(f'<tr class="{"ben" if s["ad"] == ben else ""}"><td>{i}</td><td>{html.escape(s["ad"])}</td><td><b>{s["dogru"]}</b></td><td>{s["cevap"]}/{soru_sayisi}</td><td>{"–" if s["sure"] is None else f"{s["sure"]:.0f} sn"}</td></tr>' for i, s in enumerate(siralama, 1))
    yaz(f'<table class="liste"><tr><th></th><th>Takma ad</th><th>Doğru</th><th>Cevap</th><th>Süre</th></tr>{satir}</table>')


def sonuc_goster(mekan, madalya, puan):
    """Madalya, animasyon ve oyuncunun sevinci/üzüntüsü. Yeni sonuçta bildirim de çıkar."""
    ss = st.session_state
    yildiz = h.yildiz_sayisi(madalya)
    with st.container(key="sonuc_satiri"):
        sol, sag = st.columns([1, 3], vertical_alignment="center")
    with sol:
        animasyon("kupa" if yildiz else "carpi", 124)
    with sag:
        yaz(f'<div class="sonuc{"" if yildiz else " titre"}">{yuz(ss.karakter, 92)}'
            f'<div>{c.yildizlar_svg(yildiz, 40)}<h3>{madalya.split(" ", 1)[1]}</h3><p>+{puan} puan{seri_yaz()}</p></div></div>')
    if ss.yeni_sonuc == mekan:
        ss.yeni_sonuc = None
        yeni = ss.get("acilan_mekan")
        if yildiz == 3:
            st.toast("Üç yıldız. Daha iyisi yok.", icon="⭐")
        if yeni:
            st.toast(f"{MEKANLAR[yeni]["ad"]} artık açık.", icon="🗺️")


def sayi(x, basamak=4):
    """Ondalıkları Türkçe virgülle yazar: 0.1667 -> 0,1667"""
    return f"{x:.{basamak}f}".replace(".", ",")


def olculer(*ogeler):
    yaz('<div class="olculer">' + "".join(f"<div>{e}<b>{v}</b></div>" for e, v in ogeler) + "</div>")


def dizi(svgler):
    yaz(f'<div class="dizi">{"".join(svgler)}</div>')


def bekleme(svg, metin):
    yaz(f'<div class="bekleme">{svg}<p>{metin}</p></div>')


def grafik(fig, yukseklik=390):
    """Bütün grafiklerin ortak kâğıt görünümü."""
    eksen = dict(linecolor=c.MUREKKEP, linewidth=1.4, ticks="outside", tickcolor=c.MUREKKEP, tickfont=dict(size=14, color=c.MUREKKEP), gridcolor="#DDD4BD", zeroline=False)
    fig.update_layout(separators=",.", height=yukseklik, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="SourceSans, sans-serif", size=15, color=c.MUREKKEP),
                      margin=dict(l=62, r=14, t=40, b=58), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=14, color=c.MUREKKEP)),
                      hoverlabel=dict(bgcolor=c.KREM, font=dict(family="SourceSans", color=c.MUREKKEP)), bargap=.22)
    fig.update_xaxes(title_standoff=12, **eksen)
    fig.update_yaxes(title_standoff=10, **eksen)
    fig.update_annotations(font=dict(family="SourceSans, sans-serif", size=16, color=c.MUREKKEP))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, theme=None)
