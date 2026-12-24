# Olasılık Kasabası

Lise ve üniversite öğrencileri için, tahmin ederek olasılık öğreten bir keşif oyunu. Oyuncu her durakta önce sezgisiyle bir sonuç söyler, sonra binlerce denemelik simülasyonun ne dediğine bakar.

**Canlı sürüm:** https://olasilik-oyun.streamlit.app

![Harita](ekranlar/harita.webp)

| Açılış | Karakter seçimi | Zar Kahvesi |
|---|---|---|
| ![](ekranlar/acilis.webp) | ![](ekranlar/karakter.webp) | ![](ekranlar/zar.webp) |
| **Kutu Atölyesi** | **Monty Hall Kampı** | **Sezgi Puanı ve rozetler** |
| ![](ekranlar/atolye.webp) | ![](ekranlar/kamp.webp) | ![](ekranlar/defter.webp) |

## Duraklar

| Durak | Konu |
|---|---|
| Zar Kahvesi | Göreli frekans ve klasik olasılık |
| Dilek Şelalesi | Büyük Sayılar Yasası, kumarbaz yanılgısı |
| Nokta Kumsalı | Monte Carlo ile alan tahmini |
| Çan Gözlemevi | Merkezi Limit Teoremi |
| Kutu Atölyesi | Koşullu olasılık ve Bayes teoremi |
| Monty Hall Kampı | Yeni bilgi gelince fikrini değiştirmeli misin? |
| Ustalar Kütüphanesi | 15 özgün soru; her biri çözümlü ve simülasyonla sınanabilir |
| Yarış Kulübesi | Zamana Karşı ve üç düzeyde Zorluk turu |
| Düello İskelesi | Oda koduyla sınıf yarışması |

Altın 3, gümüş 2, bronz 1 yıldız kazandırır. Bir mekânda en az 1 yıldız alınca sıradaki açılır. Sunum yaparken **Ayarlar > Bütün mekânları aç** kilitleri kaldırır.

## Projenin özgün katkıları

### Sezgi Puanı
Oyuncunun olasılık sezgisini 0-100 arasında ölçer ve zamanla nasıl geliştiğini gösterir ("Olasılık sezgin %19'dan %63'e çıktı").

1. Oyunların hataları farklı birimlerdedir. Bu yüzden her hata, o oyunun bronz eşiğine bölünür: `oran = hata / bronz eşiği`. Dilek Şelalesi'nde hata "kaç kat" olarak ölçüldüğü için oran logaritmayla alınır: `log(kat) / log(6)`.
2. Tek tahminin puanı `100 · (1 − oran / 2)`'dir, 0'ın altına inmez. Kusursuz tahmin 100, bronz sınırı 50, sınırın iki katı 0 eder.
3. Sezgi Puanı bu puanların ağırlıklı ortalamasıdır. Son tahminin ağırlığı 1, bir öncekinin 0,8, ondan öncekinin 0,64'tür.
4. Başlangıç düzeyi ilk üç tahminin puanıdır; cümle bugünkü puanı onunla karşılaştırır.

Bu, projenin kendi ölçüsüdür; bilimsel olarak geçerliği sınanmış bir test değildir. Kod: `oyun/modlar.py`.

### Sınıf Düellosu
Öğretmen 4 haneli bir oda kodu üretir, öğrenciler takma adla katılır. Herkese aynı sorular gelir, liderlik tablosu iki saniyede bir yenilenir. Takma ad dışında bilgi istenmez.

### Simülasyonla doğrulanan sorular
Ustalar Kütüphanesi'ndeki her soruda oyuncu çözümü okumakla kalmaz, cevabı 3.000 denemeyle kendisi sınar. Yarış Kulübesi'ndeki sorular ise 14 kalıptan, her seferinde farklı sayılarla üretilir.

## Oyun kuralları

- **Doğru:** Tahmin oyunlarında en az bronz, sorularda doğru şık. Seri ve doğruluk oranı buna göre işler.
- **Zamana Karşı:** 60 saniye, her doğru +5 saniye. Süreyi sunucu tutar; tıklamak ya da yenilemek süreyi uzatmaz.
- **Rozetler:** 5'li Seri, 10'lu Seri, Bayes Ustası, Monty Hall'u Çözdü, Hız Canavarı, Kusursuz Bölüm, Kasabanın Kâşifi.

## Çalıştırma

Python 3.12 önerilir.

```
pip install -r requirements.txt
streamlit run app.py
```

Testler: `pip install pytest`, ardından `pytest`.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `app.py` | Açılış, karakter seçimi, ekranlar arası geçiş |
| `oyun/hesaplama.py` | Olasılık hesapları (arayüzden bağımsız) |
| `oyun/modlar.py` | Seri, Sezgi Puanı, rozetler, süre, hızlı soru üretici (arayüzden bağımsız) |
| `oyun/durum.py` | Oyuncunun puanı, yıldızları, istatistikleri |
| `oyun/veri.py` | Sınıf Düellosu'nun SQLite verisi |
| `oyun/harita.py` | Haritadaki alanlar, levhalar ve yollar (yüzdeyle) |
| `oyun/mekanlar.py` | Yedi mekânın ekranları |
| `oyun/ekranlar.py` | Yarış Kulübesi, Düello İskelesi, oyuncunun defteri |
| `oyun/sorular.py` | 15 sınav sorusu ve simülasyonları |
| `oyun/ses.py` | Müzik, efektler, altın tozu |
| `oyun/arayuz.py`, `oyun/cizimler.py`, `oyun/lottiler.py` | Görsel kimlik, SVG çizimleri, animasyonlar |
| `oyun/ozdenetim.py`, `tests/` | Testler |

**Müzik neden kesilmiyor?** Streamlit her tıklamada Python dosyasını baştan çalıştırır. Ses motoru bu yüzden tarayıcıda tek kez kurulur; Python ona yalnızca hangi mekânda olunduğunu bildirir. Mekân değişmedikçe motor hiçbir şey yapmaz.

## Ticari model (öneri)

Temel oyun ücretsizdir: yedi mekân, Zamana Karşı ve Sınıf Düellosu. Ücretli olması düşünülenler:

| Paket | İçerik |
|---|---|
| YKS paketi | Konu konu soru setleri ve deneme sınavları |
| İlerleme raporu | Sezgi Puanı'nın haftalık gelişimi, zayıf konuların listesi |
| Okul lisansı | Sınıf yönetimi, kalıcı düello sonuçları, öğretmen paneli |

Bu paketler henüz geliştirilmedi; ödeme altyapısı yoktur.

## Kaynaklar ve lisanslar

- **Harita ve karakter görselleri:** Proje ekibi tarafından yapay zekâ ile (Gemini) üretildi. Mekân başlıklarındaki görseller aynı haritanın kesitleridir.
- **Müzik ve efektler:** Hazır ses kullanılmadı; `oyun/ses.py` içinde Web Audio API ile kodla üretilir.
- **Zar, para, kavanoz, çadır, kart ve rozet çizimleri:** Bu proje için kodla (SVG) çizildi.
- **Animasyonlar:** `oyun/lottiler.py` içinde kodla üretildi.
- **Yazı tipleri:** Alegreya (The Alegreya Project Authors) ve Source Sans 3 (Adobe), SIL Open Font License 1.1. Lisans metni: `static/FONT-LISANSI-OFL.txt`.

## Bilinen sınırlılıklar

- Puan, yıldız ve rozetler tarayıcı oturumunda tutulur; sayfa yenilenince oyun baştan başlar.
- Düello verisi sunucudaki bir SQLite dosyasındadır. **Streamlit Community Cloud yeniden başlarsa ya da uygulama uyursa odalar ve sonuçlar silinebilir.** Kalıcı kullanım için harici bir veritabanı gerekir.
- Düelloda sayfası yenilenen öğrenci 20 saniye sonra aynı takma adla kaldığı yerden devam edebilir. Öğretmen sayfayı yenilerse oda yönetimini kaybeder ve yeni oda açması gerekir.
- Telefonda kare harita kullanılır; telefona özel dikey harita görseli henüz yok.
