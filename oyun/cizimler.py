"""Oyun parçalarının çizimleri: amblem, yıldız, zar, para, kavanoz, çadır, kart, madalya.

Her fonksiyon bir SVG metni döndürür. Karakterler ve harita ise static/ klasöründeki görsellerdir.
"""
import math

import numpy as np

# ---------------------------------------------------------------------
# Palet: ahşap, taş, yosun, kiremit
# ---------------------------------------------------------------------
MUREKKEP = "#2A2F26"
KREM = "#FBF7EC"
ADACAYI = "#93A57F"
ADACAYI_KOYU = "#5E7446"
AMBER = "#CF9A3A"
MERCAN = "#B8583E"
MERCAN_KOYU = "#A0432B"
MAVI = "#4F7385"


def amblem_svg(boy=40, renk="currentColor"):
    """Kasabanın mührü: iki zar gözlü, tek çizgi baykuş."""
    return (f'<svg class="amblem" width="{boy}" height="{boy}" viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="{renk}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">'
            f'<path d="M10 8 Q17 13 24 12 Q31 13 38 8 L38 28 Q38 41 24 43 Q10 41 10 28Z"/><rect x="13" y="16" width="9.500" height="9.500" rx="2"/><rect x="25.500" y="16" width="9.500" height="9.500" rx="2"/>'
            f'<path d="M22 28 L24 31 L26 28 M17 34 q7 5 14 0"/><g fill="{renk}" stroke="none"><circle cx="17.750" cy="20.750" r="1.500"/><circle cx="28.500" cy="19" r="1.200"/><circle cx="32" cy="22.500" r="1.200"/></g></svg>')


# ---------------------------------------------------------------------
# Küçük çizim yardımcıları
# ---------------------------------------------------------------------
def _yol(d, dolgu="none", kalin=1.7, renk=MUREKKEP, ek=""):
    return (f'<path d="{d}" fill="{dolgu}" stroke="{renk}" stroke-width="{kalin}" '
            f'stroke-linejoin="round" stroke-linecap="round" {ek}/>')


def _dik(x, y, w, h, dolgu, r=3, kalin=1.7, ek=""):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{dolgu}" '
            f'stroke="{MUREKKEP}" stroke-width="{kalin}" {ek}/>')


def _daire(x, y, r, dolgu, kalin=1.7, ek=""):
    cizgi = f'stroke="{MUREKKEP}" stroke-width="{kalin}"' if kalin else ""
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{dolgu}" {cizgi} {ek}/>'


def _elips(x, y, rx, ry, dolgu, kalin=1.7, ek=""):
    cizgi = f'stroke="{MUREKKEP}" stroke-width="{kalin}"' if kalin else ""
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{dolgu}" {cizgi} {ek}/>'


def _yazi(x, y, metin, boy=14, renk=MUREKKEP, kalinlik=700, ek=""):
    return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Alegreya,serif" font-size="{boy}" '
            f'font-weight="{kalinlik}" fill="{renk}" {ek}>{metin}</text>')


ZAR_NOKTALARI = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)],
                 4: [(0, 0), (2, 0), (0, 2), (2, 2)], 5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
                 6: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)]}


# ---------------------------------------------------------------------
# Yıldız ve kilit
# ---------------------------------------------------------------------
def _yildiz(x, y, r, dolu):
    n = " ".join(f"{x + (r if i % 2 == 0 else r * .46) * math.sin(i * math.pi / 5):.1f},{y - (r if i % 2 == 0 else r * .46) * math.cos(i * math.pi / 5):.1f}" for i in range(10))
    return f'<polygon points="{n}" fill="{AMBER if dolu else "#DDD6C2"}" stroke="{"#7A5514" if dolu else "#8D866F"}" stroke-width="1.2" stroke-linejoin="round"/>'


def yildizlar_svg(adet, boy=26, toplam=3):
    return (f'<svg class="yildizlar" height="{boy}" viewBox="0 0 {toplam * 26} 26" role="img" aria-label="{toplam} yıldızdan {adet}">'
            + "".join(_yildiz(13 + 26 * i, 14, 11, i < adet) for i in range(toplam)) + "</svg>")


# ---------------------------------------------------------------------
# Malzemeler: ışık ve gölgeyi veren renk geçişleri
# ---------------------------------------------------------------------
def _gecis(ad, *duraklar, tur="linear", ek='x1="0" y1="0" x2="0" y2="1"'):
    ic = "".join(f'<stop offset="{o}" stop-color="{r}"/>' for o, r in duraklar)
    return f'<{tur}Gradient id="{ad}" {ek}>{ic}</{tur}Gradient>'


_ISIK = 'cx=".35" cy=".28" r=".85"'
_KEMIK = "<defs>" + _gecis("kemik", (0, "#FBF4E2"), (.6, "#E9DBBC"), (1, "#C9B48A"), tur="radial", ek=_ISIK) + _gecis("kemik_v", (0, "#F6D98F"), (.6, "#DDAE4E"), (1, "#AD7B22"), tur="radial", ek=_ISIK) \
    + _gecis("oyuk", (0, "#0F120E"), (1, "#4A4335")) + "</defs>"
_METAL = "<defs>" + _gecis("pirinc", (0, "#F3D68C"), (.35, "#C9973A"), (.6, "#E7C271"), (1, "#8A611C"), ek='x1="0" y1="0" x2="1" y2="1"') \
    + _gecis("celik", (0, "#EEF1EF"), (.35, "#A9B2B1"), (.6, "#D9DFDD"), (1, "#717C7C"), ek='x1="0" y1="0" x2="1" y2="1"') \
    + _gecis("bakir", (0, "#E5B08A"), (.35, "#A9673B"), (.6, "#D0946A"), (1, "#6E3C1C"), ek='x1="0" y1="0" x2="1" y2="1"') + "</defs>"
_TOP = "<defs>" + _gecis("top_k", (0, "#E59A83"), (.45, "#B8583E"), (1, "#6E2A18"), tur="radial", ek=_ISIK) + _gecis("top_m", (0, "#9DBCCA"), (.45, "#4F7385"), (1, "#23404E"), tur="radial", ek=_ISIK) + "</defs>"


# ---------------------------------------------------------------------
# Oyun parçaları: zar, para, top, kavanoz, çadır, iskambil
# ---------------------------------------------------------------------
def zar_svg(deger, boy=52, vurgu=False, sira=None):
    """Kemik zar. sira verilirse yuvarlanarak gelir."""
    ic = (_KEMIK + _elips(36, 63, 27, 4, "#1F271E", 0, 'opacity=".22"') + f'<path d="M58,17 L66,11 Q68,11 68,14 L68,46 Q68,52 63,55 L58,58Z" fill="#A9946B"/><path d="M12,12 L20,5 Q22,4 25,4 L62,4 Q67,4 67,9 L58,17Z" fill="#F3E9D0"/>'
          + f'<rect x="8" y="10" width="51" height="51" rx="9" fill="url(#{"kemik_v" if vurgu else "kemik"})" stroke="#8C7A55" stroke-width=".9"/>')
    if deger in ZAR_NOKTALARI:
        ic += "".join(f'<circle cx="{33.5 + (a - 1) * 14.5}" cy="{35.5 + (b - 1) * 14.5}" r="4.700" fill="url(#oyuk)" stroke="#fff" stroke-opacity=".35" stroke-width=".8"/>' for a, b in ZAR_NOKTALARI[deger])
    else:
        ic += _yazi(33.5, 46, deger, 30, kalinlik=800)
    anim = f'class="zar yuvarlan" style="animation-delay:{sira * .06:.2f}s"' if sira is not None else 'class="zar"'
    return f'<svg {anim} width="{boy}" height="{boy}" viewBox="4 0 68 68" role="img" aria-label="Zar {deger}">{ic}</svg>'


def _sikke(metal, koyu, ic):
    return (f'<circle cx="31" cy="32" r="27" fill="#1F271E" opacity=".22"/><circle cx="30" cy="30" r="27" fill="url(#{metal})" stroke="{koyu}" stroke-width="1"/>'
            f'<circle cx="30" cy="30" r="24.500" fill="none" stroke="{koyu}" stroke-width="1.600" stroke-dasharray=".9 1.700" opacity=".7"/><circle cx="30" cy="30" r="21.500" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1"/>{ic}')


def para_svg(tura, boy=44, sira=None):
    """Tura yüzünde kasabanın mührü, yazı yüzünde rakam bulunan metal para."""
    if tura:
        ic = _sikke("pirinc", "#6B4A12", f'<g transform="translate(14.500,15) scale(.65)">{amblem_svg(48, "#FBE9B8")}</g><g transform="translate(14,14.300) scale(.65)">{amblem_svg(48, "#543809")}</g>')
    else:
        ic = _sikke("celik", "#4E5858", _yazi(30.6, 41.6, "1", 33, "#F7FAF9", 800) + _yazi(30, 41, "1", 33, "#3B4545", 800))
    anim = f'class="para cevir" style="animation-delay:{sira * .05:.2f}s"' if sira is not None else 'class="para"'
    return f'<svg {anim} width="{boy}" height="{boy}" viewBox="0 0 60 60" role="img" aria-label="{"Tura" if tura else "Yazı"}">{_METAL}{ic}</svg>'


def _kure(x, y, r, renk):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="url(#top_{renk})" stroke="#1F271E" stroke-opacity=".45" stroke-width=".8"/>'


def top_svg(renk, boy=34, sira=None):
    anim = f'class="top dus" style="animation-delay:{(sira or 0) * .05:.2f}s"' if sira is not None else 'class="top"'
    return (f'<svg {anim} width="{boy}" height="{boy}" viewBox="0 0 40 40" role="img" aria-label="{renk} top">{_TOP}' + _elips(21, 36, 13, 2.5, "#1F271E", 0, 'opacity=".22"')
            + _kure(20, 20, 16, "k" if renk == "kırmızı" else "m") + "</svg>")


def kavanoz_svg(ad, kirmizi, mavi, gizli=False, vurgu=None, boy=210):
    """İçi toplarla dolu cam kavanoz; gizli=True ise üstü keten bir örtüyle kapalıdır."""
    govde = "M30,58 Q15,70 15,92 L15,186 Q15,206 35,206 L125,206 Q145,206 145,186 L145,92 Q145,70 130,58Z"
    toplar = ""
    if not gizli:
        n = kirmizi + mavi
        r = 17 if n <= 12 else 13.5 if n <= 24 else 10.5
        renkler = ["k"] * kirmizi + ["m"] * mavi
        np.random.default_rng(n * 7 + kirmizi).shuffle(renkler)
        satir = max(1, int(124 // (2 * r)))
        for i, renk in enumerate(renkler):
            s, k = divmod(i, satir)
            toplar += _kure(80 - (satir - 1) * r + k * 2 * r + (r * .35 if s % 2 else -r * .35), 203 - r - s * r * 1.78, r - .6, renk)
    cizgi = {"dogru": ADACAYI_KOYU, "yanlis": MERCAN_KOYU}.get(vurgu, "#6F8583")
    tanim = "<defs>" + _gecis("cam", (0, "#FFFFFF"), (.5, "#DDE8E5"), (1, "#B7C9C6"), ek='x1="0" y1="0" x2="1" y2="0"') + _gecis("mantar", (0, "#C79B6B"), (.5, "#A97C4C"), (1, "#7A5531")) \
        + _gecis("keten", (0, "#6E7F63"), (.5, "#566A4F"), (1, "#36463A"), ek='x1="0" y1="0" x2="1" y2="1"') + "</defs>" + _TOP
    ic = (tanim + _elips(82, 209, 66, 6, "#1F271E", 0, 'opacity=".28"') + f'<path d="{govde}" fill="url(#cam)" opacity=".75"/>' + toplar
          + '<path d="M27,92 Q25,130 27,172" stroke="#fff" stroke-width="5" stroke-linecap="round" fill="none" opacity=".8"/><path d="M134,96 Q136,130 134,184" stroke="#fff" stroke-width="2.500" stroke-linecap="round" fill="none" opacity=".55"/>'
          + f'<path d="{govde}" fill="none" stroke="{cizgi}" stroke-width="{4 if vurgu else 1.8}"/><rect x="27" y="46" width="106" height="13" rx="4" fill="url(#cam)" stroke="#6F8583" stroke-width="1.400"/><path d="M36,46 L39,28 Q80,24 121,28 L124,46Z" fill="url(#mantar)" stroke="#5B3F22" stroke-width="1"/>')
    if gizli:
        ic += ('<path d="M22,26 Q80,8 138,26 Q146,110 156,188 Q147,199 137,188 Q124,203 111,189 Q96,205 80,191 Q64,205 49,189 Q35,203 23,188 Q13,199 4,188 Q14,110 22,26Z" fill="url(#keten)" stroke="#2A372D" stroke-width="1.200"/>'
               '<path d="M42,32 Q34,110 27,180 M62,26 Q58,110 54,184 M98,26 Q104,110 108,184 M118,32 Q126,110 133,180" stroke="#2A372D" stroke-opacity=".5" stroke-width="2.500" fill="none"/>' + _yazi(80, 132, "?", 70, "#F3EEDF", 800))
    renk = f"{kirmizi} kırmızı, {mavi} mavi top" if not gizli else "gizli"
    return (f'<figure class="kavanoz"><svg height="{boy}" viewBox="0 0 160 218" role="img" aria-label="{ad}: {renk}">{ic}</svg><figcaption>{ad}</figcaption></figure>')


def damla_svg(boy=90):
    damla = "".join(f'<g transform="translate({x},{y}) scale({k})"><path d="M0,-16 C9,-3 12,3 12,9 A12,12 0 0 1 -12,9 C-12,3 -9,-3 0,-16Z" fill="url(#top_m)" stroke="#23404E" stroke-width="1"/><path d="M-6,8 q0,6 5,8" stroke="#fff" stroke-opacity=".7" stroke-width="2" fill="none" stroke-linecap="round"/></g>' for x, y, k in ((28, 34, 1), (62, 26, .7), (92, 42, 1.15)))
    return f'<svg height="{boy}" viewBox="0 0 120 80" aria-hidden="true">{_TOP}{damla}<path d="M6,72 Q34,62 60,69 T114,67" fill="none" stroke="#B08D57" stroke-width="4" stroke-linecap="round"/></svg>'


def egri_svg(boy=90):
    """Ölçüm sütunları ve üstlerinden geçen çan eğrisi."""
    y = [70 - 56 * math.exp(-((x - 60) / 22) ** 2 / 2) for x in range(10, 111, 10)]
    sutun = "".join(f'<rect x="{6 + 10 * i}" y="{v:.1f}" width="8" height="{72 - v:.1f}" fill="#4F7385" opacity=".55"/>' for i, v in enumerate(y))
    egri = " ".join(f"{x},{70 - 56 * math.exp(-((x - 60) / 22) ** 2 / 2):.1f}" for x in range(4, 117, 2))
    return f'<svg height="{boy}" viewBox="0 0 120 80" aria-hidden="true">{sutun}<polyline points="{egri}" fill="none" stroke="{MERCAN_KOYU}" stroke-width="2.600"/><path d="M2,73 H118" stroke="{MUREKKEP}" stroke-width="1.800"/></svg>'


def _sandik():
    altin = "".join(f'<circle cx="{x}" cy="{y}" r="5.500" fill="url(#pirinc)" stroke="#6B4A12" stroke-width=".8"/>' for x, y in [(84, 117), (93, 113), (102, 116), (111, 113), (117, 118), (98, 120), (108, 120), (89, 121)])
    return (_METAL + '<ellipse cx="100" cy="116" rx="44" ry="34" fill="#F3D68C" opacity=".28"/><path d="M78,118 V143 H122 V118Z" fill="#7A5230" stroke="#3A2615" stroke-width="1.200"/><path d="M78,116 Q78,96 88,95 L112,95 Q122,96 122,116Z" fill="#5C3B20" stroke="#3A2615" stroke-width="1.200"/>'
            + altin + '<path d="M78,122 H122" stroke="#B98A34" stroke-width="4"/><rect x="95" y="121" width="10" height="11" rx="1.500" fill="url(#pirinc)" stroke="#6B4A12" stroke-width=".8"/><path d="M86,124 V143 M114,124 V143" stroke="#B98A34" stroke-width="2.500"/>')


def cadir_svg(no, icerik=None, secili=False, acik=False, boy=210):
    """Kanvas kamp çadırı. acik=True ise perdeler yana toplanır, içerik ('bos' / 'odul') görünür."""
    tanim = "<defs>" + _gecis("kanvas", (0, "#F0E4C6"), (.55, "#D9C79D"), (1, "#A8936A"), ek='x1="0" y1="0" x2="1" y2="1"') + _gecis("kanvas2", (0, "#C9B78C"), (1, "#8F7B54")) \
        + _gecis("icerisi", (0, "#1A1C17"), (1, "#4A4030")) + _gecis("tahta", (0, "#A97C4C"), (1, "#6A4727")) + "</defs>"
    ic = (tanim + _elips(100, 158, 92, 6, "#1F271E", 0, 'opacity=".28"') + '<path d="M100,20 L6,146 M100,20 L194,146" stroke="#6A5A3C" stroke-width="1.200"/>'
          '<path d="M12,144 H188 L194,157 H6Z" fill="url(#tahta)" stroke="#3A2615" stroke-width="1"/><path d="M52,144 L49,157 M100,144 V157 M148,144 L151,157" stroke="#3A2615" stroke-opacity=".6"/>'
          '<path d="M100,12 V24" stroke="#5B3F22" stroke-width="4" stroke-linecap="round"/><path d="M100,18 Q74,72 22,144 H178 Q126,72 100,18Z" fill="url(#kanvas)" stroke="#6A5A3C" stroke-width="1.300"/>'
          '<path d="M100,50 Q88,96 62,144 H138 Q112,96 100,50Z" fill="url(#icerisi)"/>')
    if acik:
        ic += (_sandik() if icerik == "odul" else '<g opacity=".9"><path d="M88,143 l6,-14 h13 l6,14 M91,136 h19" stroke="#8A6A42" stroke-width="2.500" fill="none"/><rect x="90" y="126" width="21" height="4" rx="1.500" fill="#A97C4C"/></g>')
        ic += '<path d="M100,50 Q90,92 62,144 L50,144 Q74,112 78,96 Q92,78 100,50Z M100,50 Q110,92 138,144 L150,144 Q126,112 122,96 Q108,78 100,50Z" fill="url(#kanvas2)" stroke="#6A5A3C" stroke-width="1"/>'
    else:
        ic += ('<path class="perde" d="M100,50 Q88,96 62,144 H138 Q112,96 100,50Z" fill="url(#kanvas2)" stroke="#6A5A3C" stroke-width="1"/><path d="M100,54 V143" stroke="#5E4F33" stroke-width="1.600"/>'
               '<path d="M96,84 l8,5 m0,-5 l-8,5 M95,104 l10,6 m0,-6 l-10,6 M94,125 l12,7 m0,-7 l-12,7" stroke="#5E4F33" stroke-width="1.400"/>')
    ic += f'<path d="M166,157 V116" stroke="#5B3F22" stroke-width="4"/><rect x="149" y="98" width="34" height="27" rx="2.500" fill="url(#tahta)" stroke="#3A2615" stroke-width="1"/>' + _yazi(166, 119, no, 23, "#FBF3DC", 800)
    if secili:
        ic += f'<path d="M100,18 Q74,72 22,144 M178,144 Q126,72 100,18" fill="none" stroke="{MERCAN_KOYU}" stroke-width="4.500" stroke-linecap="round"/>'
    durum = "açık, " + ("ödül sandığı" if icerik == "odul" else "boş") if acik else "kapalı"
    return f'<svg class="cadir" height="{boy}" viewBox="0 6 200 160" role="img" aria-label="Çadır {no}: {durum}{", seçili" if secili else ""}">{ic}</svg>'


def iskambil_svg(deger, tur, boy=104, sira=0):
    """tur: kupa, karo, maca, sinek."""
    sekil = {"kupa": "M0,12 C-22,-4 -14,-20 0,-9 C14,-20 22,-4 0,12Z", "karo": "M0,-15 L12,0 L0,15 L-12,0Z",
             "maca": "M0,-15 C20,2 14,14 3,7 L6,15 L-6,15 L-3,7 C-14,14 -20,2 0,-15Z",
             "sinek": "M-3,5 A7,7 0 1 1 -6,-5 A7,7 0 1 1 6,-5 A7,7 0 1 1 3,5 L6,15 L-6,15Z"}[tur]
    renk = MERCAN_KOYU if tur in ("kupa", "karo") else MUREKKEP
    return (f'<svg class="kart-oyun" style="animation-delay:{sira * .08:.2f}s" height="{boy}" viewBox="0 0 80 112" role="img" aria-label="{tur} {deger}">'
            f'<rect x="5" y="5" width="73" height="105" rx="6" fill="#1F271E" opacity=".22"/><rect x="3" y="3" width="73" height="105" rx="6" fill="#FCF8EC" stroke="#8D866F" stroke-width="1"/>'
            + _yazi(15, 25, deger, 22, renk, 700) + f'<g transform="translate(15,38) scale(.5)"><path d="{sekil}" fill="{renk}"/></g><g transform="translate(41,64) scale(1.600)"><path d="{sekil}" fill="{renk}"/></g></svg>')


# ---------------------------------------------------------------------
# Rozetler: metal madalya
# ---------------------------------------------------------------------
_ROZET_SIMGE = {
    "seri5": '<text x="50" y="71" text-anchor="middle" font-family="Alegreya,serif" font-weight="800" font-size="36">5</text>',
    "seri10": '<text x="50" y="71" text-anchor="middle" font-family="Alegreya,serif" font-weight="800" font-size="33">10</text>',
    "bayes": '<path d="M41,46 h18 M43,46 v5 q-7,4 -7,11 v7 q0,5 5,5 h18 q5,0 5,-5 v-7 q0,-7 -7,-11 v-5" fill="none" stroke-width="3"/><circle cx="45" cy="67" r="3.500"/><circle cx="54" cy="67" r="3.500"/><circle cx="50" cy="60" r="3.500"/>',
    "monty": '<path d="M50,42 L33,74 H67Z M50,54 L43,74 M50,54 L57,74" fill="none" stroke-width="3" stroke-linejoin="round"/>',
    "hiz": '<circle cx="50" cy="61" r="14" fill="none" stroke-width="3"/><path d="M50,61 V52 M50,61 L57,64 M46,42 h8 M50,42 v5" fill="none" stroke-width="3" stroke-linecap="round"/>',
    "kusursuz": '<path d="M36,60 l10,11 l19,-24" fill="none" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>',
    "kasif": '<circle cx="50" cy="59" r="16" fill="none" stroke-width="3"/><path d="M50,46 L55,59 L50,72 L45,59Z"/>',
}
_ROZET_METAL = {"seri5": "bakir", "seri10": "pirinc", "bayes": "pirinc", "monty": "celik", "hiz": "celik", "kusursuz": "pirinc", "kasif": "bakir"}


def rozet_svg(kimlik, kazanildi=True, boy=110):
    metal = _ROZET_METAL[kimlik]
    koyu = {"pirinc": "#543809", "celik": "#36403F", "bakir": "#4E250D"}[metal]
    serit = '<path d="M32,4 L44,4 L56,34 L46,40Z" fill="#3F5A68"/><path d="M68,4 L56,4 L44,34 L54,40Z" fill="#55788A"/>'
    dis = " ".join(f"{50 + (31 if i % 2 else 28.5) * math.sin(i * math.pi / 24):.1f},{60 - (31 if i % 2 else 28.5) * math.cos(i * math.pi / 24):.1f}" for i in range(48))
    govde = (f'<ellipse cx="51" cy="63" rx="30" ry="30" fill="#1F271E" opacity=".25"/><polygon points="{dis}" fill="url(#{metal})" stroke="{koyu}" stroke-width="1"/>'
             f'<circle cx="50" cy="60" r="24" fill="none" stroke="#fff" stroke-opacity=".5"/><g fill="#fff" stroke="#fff" stroke-width="0" opacity=".45" transform="translate(.8,1)">{_ROZET_SIMGE[kimlik]}</g><g fill="{koyu}" stroke="{koyu}" stroke-width="0">{_ROZET_SIMGE[kimlik]}</g>')
    if not kazanildi:
        serit, govde = '<path d="M32,4 L44,4 L56,34 L46,40Z M68,4 L56,4 L44,34 L54,40Z" fill="#C9C1AB"/>', f'<circle cx="50" cy="60" r="30" fill="#DDD5C0" stroke="#A39B84" stroke-width="1.500" stroke-dasharray="4 4"/><g fill="#A39B84" stroke="#A39B84" stroke-width="0">{_ROZET_SIMGE[kimlik]}</g>'
    return f'<svg class="rozet" width="{boy}" height="{boy}" viewBox="0 0 100 96" aria-hidden="true">{_METAL}{serit}{govde}</svg>'
