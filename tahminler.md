# Tahminler (deneylerden ÖNCE yazıldı — ayrı commit)

**YZM 411 Bilgisayarlı Görü — Grup 4 Üyeleri:**
- **230212925 — Hasan Oso** (D1: Sözlük boyutu)
- **230212908 — Hamza Alaatar** (D2: Eğitim miktarı)
- **230212906 — Abdullah Kennas** (D3: Giriş çözünürlüğü)
- **230212904 — Rama Rayes** (D4: Sınıflandırıcı)

Her deney için çalıştırmadan önce iki cümlelik bir tahmin yazdık. Bu dosya, deney kodu çalıştırılmadan önce
ayrı bir commit olarak yüklendi; sırası `git log` ile görülebilir. Ölçümler yalnız kontrol kümesinde raporlanır.

## Ortak adımlar

**Adım 2–5 — Üç temsil + aynı lojistik regresyon (kontrol accuracy / macro-F1)**
ResNet-18 vektörünün (C) kontrol doğruluğunun %90'ın üstünde, SIFT kelime çantasının (B) %40–55 arasında,
renk histogramının (A) ise %25–40 arasında kalacağını tahmin ediyoruz. Sınıflandırıcı aynı olduğu için
aradaki büyük farkın temsilden geldiğini, A'nın da arka planı benzer sınıfları (ör. golf ball – parachute,
church – garbage truck) en çok karıştıracağını düşünüyoruz.

**Adım 6(i) — Gri tonlama**
Renk histogramı (A) gri görüntüde renk bilgisini kaybedeceği için en çok etkilenecek ve şans düzeyine (%10)
yakın bir değere düşecek. SIFT (B) zaten gri görüntüyle çalıştığı için neredeyse değişmeyecek, ResNet-18 (C)
ise yalnızca birkaç puan (≈2–6) kaybedecek.

**Adım 6(ii) — Merkezden %50 kırpma**
Kırpmanın en çok B'yi (≈10–20 puan kayıp) ve C'yi (≈5–15 puan kayıp) etkileyeceğini tahmin ediyoruz,
çünkü nesnenin bir kısmı kesilir ve anahtar nokta sayısı azalır. A'nın kaybı daha küçük olacak (≈5–10 puan),
çünkü merkezin renk dağılımı tüm görüntününkine benzer.

## Tek değişkenli deneyler (her üye bir tane)

**D1 — Sözlük boyutu K = 50, 200, 800 (Hasan Oso — 230212925, Temsil B)**
K büyüdükçe B'nin accuracy ve macro-F1 değerinin artacağını, ama 200→800 kazancının 50→200 kazancından
küçük olacağını tahmin ediyoruz. K = 800'de, 200'e göre en fazla 3–6 puan artış bekliyoruz.

**D2 — Eğitim miktarı: sınıf başına 20, 50, 100 (Hamza Alaatar — 230212908, üç temsil)**
ResNet-18 (C) 20 görüntüde bile %90 civarında kalacak ve eğrisi en düz olan temsil olacak. A ve B ise az
veriyle daha çok kaybedecek (20 görüntüde, 100'e göre ≈8–15 puan düşüş).

**D3 — Giriş çözünürlüğü: kısa kenar 112, 224, 448 (Abdullah Kennas — 230212906, Temsil C)**
112'de doğruluğun 224'e göre ≈3–8 puan düşeceğini, 448'de ise kaynak görüntüler 160 px olup yeni ayrıntı
eklenmediği için belirgin bir kazanç olmayacağını tahmin ediyoruz. Görüntü başına süre piksel sayısıyla yaklaşık
orantılı artacak (448'de, 224'e göre ≈3–4 kat).

**D4 — Sınıflandırıcı: lojistik regresyon, k-NN (k=5), Random Forest (Rama Rayes — 230212904, Temsil C)**
Temsil güçlü olduğu için üç sınıflandırıcının sonuçları birbirine yakın olacak (fark ≤ 3–4 puan), lojistik
regresyon en iyi, Random Forest ise biraz geride kalacak. Bu da farkın sınıflandırıcıdan değil temsilden
geldiğini gösterecek.

## Hata incelemesi — sonraki kontroller (kontroller çalıştırılmadan önce yazıldı)

**K1 — `val/n03425413/n03425413_430.JPEG` (gas pump → C: chain saw). Kontrol: geliştirme verisini sınıf başına 300'e çıkarmak (`train/` klasöründen, C dondurulmuş)**
Hata az örnekten kaynaklanıyorsa gas pump recall'u artmalı, ancak D2 eğrisi C için zaten düz olduğundan artışın
küçük olacağını (genel doğrulukta ≤ 1–2 puan) tahmin ediyoruz. Yakın çekim pompa tabancası ile testere sapı
benzer göründüğü için gas pump → chain saw karışıklığının büyük kısmı sürecek.

**K2 — `val/n03445777/n03445777_7212.JPEG` (golf ball → C: parachute). Kontrol: test zamanı çoklu görünüm (tam görüntü + yatay çevirme + beş kırpma, olasılık ortalaması)**
Top çok küçük, sahne (gökyüzü, dağ, çim) baskın olduğu için vektör sahneyi kodluyor; köşe kırpmaları topu
büyütüp bazı küçük nesne hatalarını düzeltebilir. Genel doğrulukta küçük bir değişim (±1 puan) ve golf ball
recall'unda en fazla birkaç görüntülük düzelme tahmin ediyoruz.

**K3 — `val/n02979186/n02979186_19322.JPEG` (cassette player → A: garbage truck). Kontrol: A ve B'yi birleştirmek (renk + SIFT, 712 boyut; C doğrulamada seçilir)**
Beyaz arka planlı gri/gümüş ürün fotoğrafları düşük doygunluklu bir histogram verip beyaz/gri kamyonlara
benzediği ve renk tek başına şekil bilgisi taşımadığı için bu karışıklık beklenir. Birleşik temsilin hem A'dan
hem B'den iyi olacağını (kontrol doğruluğu ≈%45–50) ve cassette player → garbage truck karışıklığının
azalacağını tahmin ediyoruz.
