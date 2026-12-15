# Bireysel Not — Hasan Oso (230212925)

## Çalıştırılan Deney ve Dosya
- **Deney:** D1 — Görsel sözlük boyutu: `K ∈ {50, 200, 800}` (Temsil B: SIFT + görsel kelime çantası + lojistik regresyon).
- **Dosya / Hücre:** `notebooks/grup4_temsil_karsilastirma.ipynb` (Bölüm 6 — *D1 Sözlük boyutu*), yardımcı işlevler `src/g4.py` (`learn_vocab`, `bovw`), ham çıktı `results/D1_sozluk_boyutu.json`.
- **Sabit tutulan ayarlar:** Ortak ön işleme (kısa kenar 224 px), `cv2.SIFT_create()` betimleyicileri (sözlük yalnız 800 geliştirme-eğitim görüntüsündeki 471.914 betimleyiciden öğrenildi), `StandardScaler + LogisticRegression` (`C` her `K` için yalnız geliştirme-doğrulamada seçilip donduruldu).

## Önceki Tahmin (`tahminler.md`)
> K büyüdükçe B'nin accuracy ve macro-F1 değerinin artacağını, ama 200→800 kazancının 50→200 kazancından küçük olacağını tahmin ediyoruz. K = 800'de, 200'e göre en fazla 3–6 puan artış bekliyoruz.

## Ölçülen Sonuç (Kontrol Kümesi, 500 Görüntü)
| Sözlük Boyutu (K) | Seçilen C (doğrulama acc) | Kontrol Accuracy | Kontrol macro-F1 | k-means + BoVW Süresi |
|---:|---:|---:|---:|---:|
| 50 | 0,1 (0,455) | **0,360** | **0,360** | 3,3 s |
| 200 | 0,001 (0,485) | **0,406** | **0,391** | 1,7 s |
| 800 | 0,001 (0,520) | **0,424** | **0,417** | 27,3 s |

## Açıklama ve Yorum
Sonuçlar önceki tahminimizi doğruladı: `K = 50 → 200` geçişi kontrol doğruluğunda **+4,6 puan** kazandırırken, sözlüğü dört kat büyütmek (`200 → 800`) yalnız **+1,8 puan** (+2,6 macro-F1) sağladı ve kümeleme süresini yaklaşık 16 kat artırdı. Küçük sözlükte (`K = 50`) farklı nesne parçalarına ait SIFT yamaları aynı merkeze düştüğü için görsel eş-anlamlılık (synonymy/aliasing) oluşur; çok büyük sözlükte (`K = 800`) ise 800 eğitim görüntüsü başına histogram seyrelir ve aşırı düzenlileştirme gerekir (`C = 0,001`, ızgaranın alt sınırı). Her durumda `K = 800` bile (%42,4) öğrenilen ResNet-18 temsilinin (%95,6) çok gerisinde kalmıştır; yani darboğaz sözlük boyutu değil, uzamsal düzeni ve üst düzey anlamsal yapıyı taşımayan yerel SIFT çantasıdır.

## Sonraki Kontrol
İki somut kontrol öneriyoruz: (1) Histogram seyrekliğini ve arka plan yamalarının ağırlığını azaltmak için ham L1 frekansı yerine **TF-IDF ağırlıklandırma ve L2 normalizasyonu** veya 1×1 + 2×2 **Uzamsal Piramit Eşleme (Spatial Pyramid Matching)** denemek; (2) `K = 200` ve `800`'de seçilen `C = 0,001` ızgaranın alt sınırına dayandığı için geliştirme kümesinde `C ∈ {10⁻⁵, 10⁻⁴, 10⁻³}` aralığını taramak. (Defterde ayrıca K3 kontrolünde Temsil B'yi renk histogramıyla birleştirdiğimizde doğruluk 0,406'dan **0,476**'ya çıkmıştır.)
