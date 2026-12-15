# Bireysel Not — Hamza Alaatar (230212908)

## Çalıştırılan Deney ve Dosya
- **Deney:** D2 — Eğitim miktarı (öğrenme eğrisi): sınıf başına `n ∈ {20, 50, 100}` geliştirme görüntüsü ile üç temsilin (A, B, C) kontrol doğruluğu.
- **Dosya / Hücre:** `notebooks/grup4_temsil_karsilastirma.ipynb` (Bölüm 6 — *D2 Eğitim miktarı*), çıktı `results/D2_egitim_miktari.json` ve grafik `results/figures/D2_ogrenme_egrisi.png`.
- **Sabit tutulan ayarlar:** Yalnız veri miktarını değiştirmek için her temsilin `C` parametresi ana deneyde doğrulamada seçilen değerde (`C_A = 0,01`, `C_B = 0,001`, `C_C = 0,001`) ve görsel sözlük (`K = 200`) sabit tutuldu; alt kümeler seed=42 sırasıyla iç içe seçildi.

## Önceki Tahmin (`tahminler.md`)
> ResNet-18 (C) 20 görüntüde bile %90 civarında kalacak ve eğrisi en düz olan temsil olacak. A ve B ise az veriyle daha çok kaybedecek (20 görüntüde, 100'e göre ≈8–15 puan düşüş).

## Ölçülen Sonuç (Kontrol Kümesi, 500 Görüntü)
| Sınıf Başına Eğitim (Toplam) | Temsil A Acc / F1 | Temsil B Acc / F1 | Temsil C Acc / F1 |
|---:|---:|---:|---:|
| 20 (200 görüntü) | **0,280** / 0,281 | **0,372** / 0,357 | **0,938** / 0,937 |
| 50 (500 görüntü) | **0,262** / 0,261 | **0,368** / 0,350 | **0,942** / 0,942 |
| 100 (1000 görüntü) | **0,306** / 0,304 | **0,406** / 0,391 | **0,956** / 0,956 |

## Açıklama ve Yorum
Temsil C hakkındaki tahminimiz tam olarak doğrulandı: sınıf başına yalnız 20 örnekle bile kontrol doğruluğu **%93,8**'e ulaştı ve 100 örneğe çıkıldığında yalnız +1,8 puan arttı; önceden öğrenilmiş gömme uzayında sınıflar doğrusal olarak zaten ayrışmış durumdadır. Buna karşılık A ve B'de `20 → 100` farkı (+2,6 ve +3,4 puan) beklediğimiz 8–15 puandan daha küçük çıktı ve `n = 50`'de hafif bir dalgalanma görüldü. Bunun nedeni güçlü düzenlileştirmenin (`C = 0,01` ve `0,001`) düşük örneklem varyansını bastırması, fakat temsilin kendisi sınıfları ayıramadığı için 100 örnekte bile erken doyuma ulaşmasıdır.

## Sonraki Kontrol
İki kontrol planlanabilir: (1) `n = 20` noktasında tek bir rastgele alt küme yerine geliştirme kümesinden **5 farklı seed ile örnekleme** yaparak ortalama ± standart sapma raporlamak (`n = 50`'deki küçük düşüşün örnekleme gürültüsü olduğunu doğrulamak); (2) Temsil B'de sözlüğü de yalnız o `n` görüntüden yeniden öğrenerek sözlük verisi ile sınıflandırıcı verisinin etkisini ayırmak. (Ayrıca hata kontrolü K1'de Temsil C için veriyi `300/sınıf`'a çıkardığımızda doğruluk **0,956 → 0,976**'ya yükselmiştir.)
