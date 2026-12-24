"""Kısa Lottie animasyonları: kupa, çarpı, dönen zar.

Animasyonlar hazır indirilmedi; bu dosyada kodla üretildi. Bu yüzden lisans sorunu yoktur.
"""
import math


def _renk(h):
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [1]


def _s(k):
    return {"a": 0, "k": k}


def _an(*kareler):
    """[(kare, değer), ...] listesinden yumuşak geçişli animasyon."""
    return {"a": 1, "k": [{"t": t, "s": v if isinstance(v, list) else [v], "i": {"x": [.4], "y": [1]}, "o": {"x": [.6], "y": [0]}} for t, v in kareler]}


def _boya(dolgu=None, cizgi="#3A2F1C", kalin=2):
    r = []
    if cizgi:
        r.append({"ty": "st", "c": _s(_renk(cizgi)), "o": _s(100), "w": _s(kalin), "lc": 2, "lj": 2})
    if dolgu:
        r.append({"ty": "fl", "c": _s(_renk(dolgu)), "o": _s(100), "r": 1})
    return r


def _grup(*sekiller):
    return {"ty": "gr", "it": [*sekiller, {"ty": "tr", "p": _s([0, 0]), "a": _s([0, 0]), "s": _s([100, 100]), "r": _s(0), "o": _s(100)}]}


def _yol(noktalar, kapali=True, giris=None, cikis=None):
    n = len(noktalar)
    return {"ty": "sh", "ks": _s({"c": kapali, "v": noktalar, "i": giris or [[0, 0]] * n, "o": cikis or [[0, 0]] * n})}


def _dik(x, y, w, h, r=4):
    return {"ty": "rc", "p": _s([x, y]), "s": _s([w, h]), "r": _s(r)}


def _elips(x, y, w, h):
    return {"ty": "el", "p": _s([x, y]), "s": _s([w, h])}


def _katman(i, sekiller, p=None, s=None, r=None, o=None, son=60):
    return {"ddd": 0, "ind": i, "ty": 4, "nm": str(i), "sr": 1, "ip": 0, "op": son, "st": 0, "bm": 0, "shapes": sekiller,
            "ks": {"p": p or _s([100, 100, 0]), "a": _s([0, 0, 0]), "s": s or _s([100, 100, 100]), "r": r or _s(0), "o": o or _s(100)}}


def _belge(katmanlar, son=60):
    return {"v": "5.7.4", "fr": 30, "ip": 0, "op": son, "w": 200, "h": 200, "nm": "kasaba", "ddd": 0, "assets": [], "layers": katmanlar}


def kupa():
    yildiz = [[(17 if i % 2 == 0 else 7.5) * math.sin(i * math.pi / 5), -22 - (17 if i % 2 == 0 else 7.5) * math.cos(i * math.pi / 5)] for i in range(10)]
    kadeh = _grup(_yol([[-38, -52], [38, -52], [0, 22]], True, [[0, 0], [0, 0], [34, 0]], [[0, 0], [0, 40], [-34, 0]]), *_boya("#CF9A3A"))
    kadeh["it"][0] = _yol([[-38, -52], [38, -52], [10, 18], [-10, 18]], True, [[0, 0], [0, 0], [24, -14], [0, 0]], [[0, 0], [0, 40], [0, 0], [-24, -14]])
    sekiller = [_grup(_yol(yildiz), *_boya("#F6F1E4", kalin=1.5)), kadeh, _grup(_dik(0, 30, 12, 24), *_boya("#A97722")), _grup(_dik(0, 48, 56, 14, 5), *_boya("#B98A62")),
                _grup(_elips(-40, -30, 28, 34), *_boya(None, kalin=4)), _grup(_elips(40, -30, 28, 34), *_boya(None, kalin=4))]
    katman = [_katman(1, sekiller, p=_s([100, 108, 0]), s=_an((0, [0, 0, 100]), (12, [118, 118, 100]), (18, [94, 94, 100]), (24, [100, 100, 100])),
                      r=_an((0, -20), (14, 8), (22, -4), (30, 0)))]
    for i in range(12):
        a = 2 * math.pi * i / 12
        katman.append(_katman(i + 2, [_grup(_elips(0, 0, 5 + i % 3 * 2, 5 + i % 3 * 2), *_boya(["#A0432B", "#E7C271", "#CF9A3A", "#CF9A3A"][i % 4], None))],
                              p=_an((8, [100, 100, 0]), (34, [100 + 88 * math.cos(a), 96 + 84 * math.sin(a), 0]), (58, [100 + 90 * math.cos(a), 112 + 84 * math.sin(a), 0])),
                              r=_an((8, 0), (58, 260)), o=_an((8, 0), (12, 100), (40, 100), (58, 0))))
    return _belge(katman)


def carpi():
    def kol(d, bas):
        return _grup(_yol([[-24 * d, -24], [24 * d, 24]], False), {"ty": "tm", "s": _s(0), "e": _an((bas, 0), (bas + 8, 100)), "o": _s(0), "m": 1}, *_boya(None, "#F6F1E4", 15))
    return _belge([_katman(1, [kol(1, 10), kol(-1, 16), _grup(_elips(0, 0, 112, 112), *_boya("#A0432B"))],
                           s=_an((0, [0, 0, 100]), (10, [108, 108, 100]), (16, [100, 100, 100])), r=_an((24, 0), (28, -9), (33, 8), (38, -5), (44, 0)))])


def donen_zar():
    benek = [_grup(_elips(x, y, 15, 15), *_boya("#3A2F1C", None)) for x, y in [(-22, -22), (22, 22), (0, 0), (22, -22), (-22, 22)]]
    return _belge([_katman(1, [*benek, _grup(_dik(0, 0, 88, 88, 18), *_boya("#EFE3C8"))], son=36,
                           p=_an((0, [100, 122, 0]), (9, [100, 72, 0]), (18, [100, 122, 0]), (27, [100, 72, 0]), (36, [100, 122, 0])), r=_an((0, 0), (18, 180), (36, 360))),
                   _katman(2, [_grup(_elips(0, 0, 92, 14), *_boya("#1F271E", None))], p=_s([100, 182, 0]), son=36, o=_s(30),
                           s=_an((0, [100, 100, 100]), (9, [62, 62, 100]), (18, [100, 100, 100]), (27, [62, 62, 100]), (36, [100, 100, 100])))], 36)
