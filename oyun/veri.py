"""Sınıf Düellosu'nun verisi: odalar, takma adlar ve cevaplar (SQLite).

Takma ad dışında kişisel bilgi tutulmaz; bir günden eski odalar yeni oda açılırken silinir.
Not: Streamlit Community Cloud diski kalıcı değildir. Uygulama yeniden başlarsa odalar silinebilir.
"""
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from oyun.hesaplama import GirdiHatasi, rng

ODA_OMRU = 24 * 3600
AYRILMA_SURESI = 20  # bu kadar saniye görünmeyen oyuncunun adı yeniden alınabilir (sayfa yenileme)

_SEMA = """
CREATE TABLE IF NOT EXISTS oda (kod TEXT PRIMARY KEY, sorular TEXT NOT NULL, durum TEXT NOT NULL, acildi REAL NOT NULL, basladi REAL);
CREATE TABLE IF NOT EXISTS oyuncu (kod TEXT NOT NULL, ad TEXT NOT NULL, anahtar TEXT NOT NULL, goruldu REAL NOT NULL, PRIMARY KEY (kod, anahtar));
CREATE TABLE IF NOT EXISTS cevap (kod TEXT NOT NULL, anahtar TEXT NOT NULL, no INTEGER NOT NULL, dogru INTEGER NOT NULL, zaman REAL NOT NULL, PRIMARY KEY (kod, anahtar, no));
"""


def _dosya():
    return Path(os.environ.get("OYUN_VERI") or Path(__file__).parent.parent / "veri" / "duello.db")


@contextmanager
def _baglan():
    yol = _dosya()
    yol.parent.mkdir(parents=True, exist_ok=True)
    b = sqlite3.connect(yol, timeout=10)
    b.row_factory = sqlite3.Row
    try:
        b.executescript(_SEMA)
        with b:  # hata olursa geri alır, olmazsa kaydeder
            yield b
    finally:
        b.close()


def _anahtar(ad):
    """Aynı adın büyük/küçük harfli yazımlarını eşitler (Türkçe I/İ dahil)."""
    return ad.replace("İ", "i").replace("I", "ı").lower()


def kod_dogrula(kod):
    kod = (kod or "").strip()
    if len(kod) != 4 or not (kod.isascii() and kod.isdigit()):
        raise GirdiHatasi("Oda kodu 4 rakamdan oluşur (örneğin 4821).")
    return kod


def takma_ad_dogrula(ad):
    ad = " ".join((ad or "").split())
    if not 2 <= len(ad) <= 16:
        raise GirdiHatasi("Takma ad 2 ile 16 karakter arasında olmalı.")
    return ad


def oda_kur(soru_nolari, uretec=None, simdi=None):
    """Yeni oda açar ve 4 haneli kodunu döndürür."""
    simdi, uretec = simdi or time.time(), uretec or rng()
    with _baglan() as b:
        for (eski,) in b.execute("SELECT kod FROM oda WHERE acildi < ?", (simdi - ODA_OMRU,)).fetchall():
            for tablo in ("oda", "oyuncu", "cevap"):
                b.execute(f"DELETE FROM {tablo} WHERE kod = ?", (eski,))
        for _ in range(200):
            kod = f"{int(uretec.integers(1000, 10000))}"
            if b.execute("INSERT OR IGNORE INTO oda VALUES (?, ?, 'bekliyor', ?, NULL)", (kod, json.dumps([int(i) for i in soru_nolari]), simdi)).rowcount:
                return kod
    raise GirdiHatasi("Şu an boş oda kodu bulunamadı. Biraz sonra yeniden dene.")


def oda_getir(kod):
    """Odanın bilgisi; oda yoksa None."""
    with _baglan() as b:
        s = b.execute("SELECT * FROM oda WHERE kod = ?", (kod,)).fetchone()
    return dict(s) | {"sorular": json.loads(s["sorular"])} if s else None


def katil(kod, ad, simdi=None):
    """Oyuncuyu odaya ekler; (kod, ad, daha önce verdiği cevap sayısı) döndürür."""
    kod, ad, simdi = kod_dogrula(kod), takma_ad_dogrula(ad), simdi or time.time()
    with _baglan() as b:
        oda = b.execute("SELECT durum FROM oda WHERE kod = ?", (kod,)).fetchone()
        if not oda:
            raise GirdiHatasi(f"{kod} kodlu bir oda yok. Kodu öğretmeninle kontrol et.")
        if oda["durum"] == "bitti":
            raise GirdiHatasi("Bu düello bitti. Öğretmeninden yeni bir kod iste.")
        a = _anahtar(ad)
        # Koşul ile yazma aynı komutta: iki kişi aynı anda aynı adı alamaz.
        if not b.execute("INSERT INTO oyuncu VALUES (?, ?, ?, ?) ON CONFLICT (kod, anahtar) DO UPDATE SET goruldu = excluded.goruldu WHERE oyuncu.goruldu < ?",
                         (kod, ad, a, simdi, simdi - AYRILMA_SURESI)).rowcount:
            raise GirdiHatasi(f"“{ad}” adı bu odada kullanılıyor. Başka bir takma ad seç. Sayfan yenilendiyse {AYRILMA_SURESI} saniye sonra aynı adla dönebilirsin.")
        return kod, ad, b.execute("SELECT COUNT(*) FROM cevap WHERE kod = ? AND anahtar = ?", (kod, a)).fetchone()[0]


def goruldu(kod, ad, simdi=None):
    with _baglan() as b:
        b.execute("UPDATE oyuncu SET goruldu = ? WHERE kod = ? AND anahtar = ?", (simdi or time.time(), kod, _anahtar(ad)))


def durum_yaz(kod, durum, simdi=None):
    with _baglan() as b:
        b.execute("UPDATE oda SET durum = ?, basladi = CASE WHEN ? = 'basladi' THEN ? ELSE basladi END WHERE kod = ?", (durum, durum, simdi or time.time(), kod))


def cevap_yaz(kod, ad, no, dogru, simdi=None):
    """Cevabı bir kez yazar. Oda oynanmıyorsa ya da soru daha önce cevaplandıysa False döndürür."""
    with _baglan() as b:
        return bool(b.execute("INSERT OR IGNORE INTO cevap SELECT ?, ?, ?, ?, ? WHERE EXISTS (SELECT 1 FROM oda WHERE kod = ? AND durum = 'basladi')",
                              (kod, _anahtar(ad), int(no), int(dogru), simdi or time.time(), kod)).rowcount)


def siralama(kod):
    """Çok doğrudan aza; eşitlikte son cevabını daha erken veren önde."""
    with _baglan() as b:
        s = b.execute("""SELECT o.ad, COALESCE(SUM(c.dogru), 0) AS dogru, COUNT(c.no) AS cevap, MAX(c.zaman) - d.basladi AS sure
                         FROM oyuncu o JOIN oda d ON d.kod = o.kod LEFT JOIN cevap c ON c.kod = o.kod AND c.anahtar = o.anahtar
                         WHERE o.kod = ? GROUP BY o.anahtar ORDER BY dogru DESC, sure IS NULL, sure, o.ad""", (kod,)).fetchall()
    return [dict(x) for x in s]
