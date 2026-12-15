# Bireysel Not — Rama Rayes (230212904)

## Çalıştırılan Deney ve Dosya
- **Deney:** D4 — Sınıflandırıcı karşılaştırması: aynı Temsil C (512 boyutlu ResNet-18 avgpool vektörü) üzerinde Lojistik Regresyon (`C = 0,001`), k-NN (`k = 5`, standartlaştırılmış Öklid) ve Random Forest (500 ağaç).
- **Dosya / Hücre:** `notebooks/grup4_temsil_karsilastirma.ipynb` (Bölüm 6 — *D4 Sınıflandırıcı*), sınıflandırıcı kurulumu `src/g4.py::make_clf`, çıktı `results/D4_siniflandirici.json`.
- **Sabit tutulan ayarlar:** Aynı 1000 geliştirme ve 500 kontrol özellik vektörü (`(N, 512)`), seed = 42, başka hiçbir ön işleme veya özellik değişikliği yapılmadı.

## Önceki Tahmin (`tahminler.md`)
> Temsil güçlü olduğu için üç sınıflandırıcının sonuçları birbirine yakın olacak (fark ≤ 3–4 puan), lojistik regresyon en iyi, Random Forest ise biraz geride kalacak. Bu da farkın sınıflandırıcıdan değil temsilden geldiğini gösterecek.

## Ölçülen Sonuç (Kontrol Kümesi, 500 Görüntü)
| Sınıflandırıcı (Temsil C üzerinde) | Kontrol Accuracy | Kontrol macro-F1 | Eğitim + Tahmin Süresi |
|---|---:|---:|---:|
| Lojistik regresyon (`C = 0,001`) | **0,956** | **0,956** | 1,12 s |
| Random Forest (`500 ağaç`) | **0,944** | **0,944** | 1,12 s |
| k-NN (`k = 5`, standartlaştırılmış, Öklid) | **0,936** | **0,936** | 0,06 s |

## Açıklama ve Yorum
Üç farklı karar ailesi (doğrusal hiperdüzlem, eksen-paralel ağaç topluluğu, yerel komşuluk) arasındaki en büyük fark yalnız **2,0 puan** (`0,936 – 0,956`) olmuştur; buna karşılık sınıflandırıcıyı sabit tutup temsili değiştirdiğimizde fark **65,0 puana** (`0,306 → 0,956`) çıkmaktadır. Bu sonuç çalışmanın ana sorusunu (H1 ve ders slaytı 17) doğrudan yanıtlar: **başarı farkı sınıflandırıcıdan değil, temsilden kaynaklanmaktadır.** Lojistik regresyonun küçük farkla önde olması, derin ağların son katman öncesi özellik uzayının doğrusal ayrılabilirlik için optimize edilmiş olmasıyla; k-NN'in 2 puan geride kalması ise 512 boyutta Öklid uzaklığının gürültülü boyutlara duyarlı olmasıyla açıklanır.

## Sonraki Kontrol
İki tamamlayıcı kontrol öneriyoruz: (1) k-NN'de standartlaştırma + Öklid yerine gömme uzayına daha uygun olan **L2-normalize özellikler üzerinde kosinüs uzaklığı** ve doğrulamada seçilen `k ∈ {1, 5, 15}` kullanmak; (2) Aynı üç sınıflandırıcıyı zayıf temsiller (A ve B) üzerinde de çalıştırarak doğrusal olmayan sınıflandırıcının (Random Forest) zayıf temsili kurtarıp kurtaramadığını ölçmek.
