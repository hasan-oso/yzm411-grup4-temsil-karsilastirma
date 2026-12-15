# Bireysel Not — Abdullah Kennas (230212906)

## Çalıştırılan Deney ve Dosya
- **Deney:** D3 — Giriş çözünürlüğü: kısa kenar `S ∈ {112, 224, 448}` piksel için Temsil C'nin (ResNet-18 avgpool + lojistik regresyon) kontrol doğruluğu ve görüntü başına çıkarım süresi.
- **Dosya / Hücre:** `notebooks/grup4_temsil_karsilastirma.ipynb` (Bölüm 6 — *D3 Giriş çözünürlüğü*), dönüşüm işlevi `src/g4.py::ResNetFeat.make_transform`, çıktı `results/D3_cozunurluk.json`.
- **Sabit tutulan ayarlar:** Ağırlığın standart ön işleme oranı korundu (`resize = round(S × 256 / 224)`, merkez kırpma `S × S`, ImageNet mean/std), `eval()` + `torch.inference_mode()`, GPU ısınma turu sonrası `torch.cuda.synchronize()` ile RTX 3050 Laptop GPU üzerinde batch=64 süre ölçümü.

## Önceki Tahmin (`tahminler.md`)
> 112'de doğruluğun 224'e göre ≈3–8 puan düşeceğini, 448'de ise kaynak görüntüler 160 px olup yeni ayrıntı eklenmediği için belirgin bir kazanç olmayacağını tahmin ediyoruz. Görüntü başına süre piksel sayısıyla yaklaşık orantılı artacak (448'de, 224'e göre ≈3–4 kat).

## Ölçülen Sonuç (Kontrol Kümesi, 500 Görüntü)
| Kısa Kenar (Model Girişi) | Seçilen C | Kontrol Accuracy | Kontrol macro-F1 | Görüntü Başına Süre (GPU) |
|---:|---:|---:|---:|---:|
| 112 (`112×112`) | 0,01 | **0,904** | **0,904** | **1,28 ms** |
| 224 (`224×224`) | 0,001 | **0,956** | **0,956** | **3,34 ms** |
| 448 (`448×448`) | 0,001 | **0,938** | **0,938** | **11,94 ms** |

## Açıklama ve Yorum
Hem doğruluk hem süre tahminimiz birebir doğrulandı: `112×112` girişte doğruluk `224`'e göre **−5,2 puan** düştü (tahmin: −3…−8), çünkü ince nesne ayrıntıları kayboldu ve son evrişim katmanının uzamsal haritası `7×7` yerine `4×4`'e indi. `448×448` girişte ise süre **3,57 kat** arttığı hâlde (tahmin: 3–4×) doğruluk artmak yerine **−1,8 puan** geriledi. İki nedeni vardır: (1) `imagenette2-160` kaynak görüntüleri zaten 160 px olduğundan 448'e bilineer büyütme gerçek yüksek frekanslı bilgi eklemez; (2) ResNet-18 `224×224` ölçeğinde eğitildiği için sabit alıcı alanlar (receptive field) aşırı büyütülmüş ve bulanıklaşmış nesne parçalarını normalden farklı ölçekte görür.

## Sonraki Kontrol
Gerçek çözünürlük etkisini büyütme artefaktından ayırmak için aynı deneyi **tam çözünürlüklü Imagenette (`imagenette2`, orijinal >320 px)** kontrol kümesinde tekrarlamak; özellikle küçük nesne içeren `golf ball` sınıfında 448 px'in gerçek kazanç sağlayıp sağlamadığını ölçmek.
