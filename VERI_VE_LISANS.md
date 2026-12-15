# Veri ve Lisans Notu

## Veri seti
| Alan | Değer |
|---|---|
| Ad | Imagenette (`imagenette2-160`, 160 px sürümü) |
| Kaynak | fast.ai — https://github.com/fastai/imagenette , indirme: https://s3.amazonaws.com/fast-ai-imageclas/imagenette2-160.tgz |
| Sürüm | imagenette2 (2. sürüm; train 9469 / val 3925 görüntü) |
| Lisans | Apache License 2.0 (depo lisansı). Görüntüler ImageNet'ten alınmıştır; ImageNet kullanım koşulları (yalnız araştırma/eğitim amaçlı, ticari olmayan) geçerlidir. |
| Atıf | Howard, J. (2019). *Imagenette*. fast.ai. ImageNet: Deng et al., CVPR 2009. |

**Görüntüler bu depoya yüklenmemiştir.** Yalnız indirme adımı (`data_indir.ps1`) ve kullanılan görüntü kimlik listeleri
(`splits/dev_train.txt`, `splits/dev_val.txt`, `splits/control.txt`) yüklenmiştir.

## Bölme (seed = 42)
- Geliştirme: `train/` klasöründen sınıf başına 100 görüntü → 80 eğitim + 20 doğrulama (toplam 800 + 200)
- Kontrol: `val/` klasöründen sınıf başına 50 görüntü (toplam 500)
- Yöntem: her sınıf klasörünün dosya adları sıralanır, `numpy.random.default_rng(42).permutation` ile karıştırılır (`src/g4.py::make_splits`).
- Bütün ayarlar (C, K, şablon vb.) yalnız geliştirme kümesinde seçildi; kontrol kümesine yalnız rapor için bakıldı.

## Modeller ve yazılımlar
| Bileşen | Sürüm | Kaynak | Lisans |
|---|---|---|---|
| ResNet-18 ağırlığı `ResNet18_Weights.IMAGENET1K_V1` | torchvision 0.26.0 | https://download.pytorch.org/models/resnet18-f37072fd.pth | torchvision kodu BSD-3-Clause; ağırlıklar ImageNet üzerinde eğitilmiştir (ImageNet koşulları) |
| PyTorch | 2.11.0 (+cu126) | https://pytorch.org | BSD-3-Clause |
| OpenCV (SIFT, `cv2.SIFT_create`) | 4.10.0 (opencv-python-headless) | https://opencv.org | Apache 2.0 (SIFT patenti 2020'de sona erdi) |
| scikit-learn (LogisticRegression, MiniBatchKMeans, k-NN, RandomForest) | 1.8.0 | https://scikit-learn.org | BSD-3-Clause |
| NumPy / pandas / matplotlib / Pillow | 2.4.6 / 3.0.1 / 3.10.8 / – | – | BSD / BSD / PSF-uyumlu / HPND |

## Bildirilen sayılar
Tüm sayılar bu depodaki defterin (`notebooks/grup4_temsil_karsilastirma.ipynb`) bizim donanımımızdaki çalıştırmasından gelir.
Makale veya model sayfasındaki hiçbir sayı (ör. ResNet-18'in ImageNet top-1 %69,76 değeri) kendi sonucumuz olarak gösterilmemiştir.
